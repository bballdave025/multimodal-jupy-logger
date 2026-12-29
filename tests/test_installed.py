"""Exercise the distribution in an installed environment, outside src/."""

from importlib.metadata import version
from pathlib import Path
import os
import subprocess
import sys
import sysconfig
from urllib.parse import quote
from zipfile import ZipFile

import pytest
from ipykernel.inprocess.manager import InProcessKernelManager

from multimodal_jupy_logger import MultimodalJupyLogger, start_notebook


def test_cli(tmp_path):
    assert version("multimodal-jupy-logger")
    cli = "mmjl.exe" if os.name == "nt" else "mmjl"
    command = Path(sysconfig.get_path("scripts")) / cli
    root = tmp_path / "a log"
    source = tmp_path / "input.txt"
    source.write_text("hello", encoding="utf-8")

    def run(*args):
        return subprocess.run([command, "--root", root, *args], cwd=tmp_path,
                              capture_output=True, text=True)

    assert run("log-file", "--mime", "text/plain", source).returncode == 0
    for action in ("validate", "inspect", "html", "markdown", "checkpoint"):
        result = run(action)
        assert result.returncode == 0, result.stderr
    assert len(list((root / "checkpoints").glob("*.zip"))) == 1
    next((root / "artifacts").iterdir()).unlink()
    assert run("validate").returncode == 1
    assert subprocess.run(
        [sys.executable, "-I", "-m", "multimodal_jupy_logger.mmjl_cli",
         "--root", root, "validate"], cwd=tmp_path,
    ).returncode == 1


def test_checkpoint_then_resume(tmp_path):
    log = MultimodalJupyLogger(tmp_path / "private lab")
    log.log_text("first <text>")
    # The same PNG bytes must survive a move to a different directory.
    from matplotlib.figure import Figure
    plot = tmp_path / "image.png"
    Figure(figsize=(1, 1)).savefig(plot)
    image = log.log_file(plot)
    (log.staging / "unpublished").write_text("private")
    (log.artifacts / "orphan").write_text("private")
    first = log.checkpoint("P01 / Δ")
    saved = first.read_bytes()

    resumed = MultimodalJupyLogger(log.root)
    resumed.log_text("second")
    second = resumed.checkpoint("P01 / Δ")
    assert first != second and first.read_bytes() == saved
    assert [int(r["artifact_sequence"]) for r in resumed.read_manifest_rows()] == [1, 2, 3]

    with ZipFile(first) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == 5
        archive.extractall(tmp_path / "moved")
    restored = MultimodalJupyLogger(tmp_path / "moved")
    assert len(restored.read_manifest_rows()) == 2
    assert restored.validate_manifest() == []
    assert (restored.artifacts / image.name).read_bytes() == plot.read_bytes()
    for suffix in ("md", "html"):
        content = (restored.timelines / f"timeline.{suffix}").read_text(encoding="utf-8")
        assert "second" not in content
        assert "Machine, user" not in content
        assert f"../artifacts/{quote(image.name)}" in content
    with ZipFile(second) as archive:
        assert b"second" in archive.read("timelines/timeline.html")
        assert len(archive.namelist()) == 6


def test_checkpoint_rejects_missing_and_external_artifacts(tmp_path):
    log = MultimodalJupyLogger(tmp_path / "log")
    output = log.log_text("first")
    output.unlink()
    with pytest.raises(FileNotFoundError):
        log.checkpoint()
    external = tmp_path / "other.txt"
    external.write_text("private")
    log.manifest.write_text(log.manifest.read_text().replace(
        f"artifacts/{output.name}", "../other.txt"))
    with pytest.raises(ValueError):
        log.checkpoint()
    assert not list(log.checkpoints.glob("*.zip"))


def test_write_error_leaves_no_checkpoint(tmp_path, monkeypatch):
    log = MultimodalJupyLogger(tmp_path)
    log.log_text("one")

    def fail(*args):
        raise OSError("simulated full disk")

    monkeypatch.setattr(ZipFile, "write", fail)
    with pytest.raises(OSError, match="full disk"):
        log.checkpoint()
    assert not list(log.checkpoints.iterdir())


@pytest.mark.parametrize("slug", ["", "..", "a/b", r"a\b", "C:tmp", "x" * 65])
def test_invalid_log_name(slug):
    with pytest.raises(ValueError):
        start_notebook(slug)


def test_kernel_capture_and_storage(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("MMJL_LOG_DIR", raising=False)
    manager = InProcessKernelManager()
    manager.start_kernel()
    try:
        shell = manager.kernel.shell
        assert start_notebook("one").root == tmp_path.resolve() / "jupy_log_one"
        base = tmp_path / "lab space"
        monkeypatch.setenv("MMJL_LOG_DIR", str(base))
        other = start_notebook("two")
        assert other.root == base.resolve() / "jupy_log_two"
        log = start_notebook("three", directory=tmp_path)
        assert log.root == tmp_path.resolve() / "jupy_log_three"
        result = shell.run_cell("""%%jupy_tee --label sample --raise-errors
import sys
from IPython.display import HTML, display
print("output")
print("diagnostic", file=sys.stderr)
display(HTML("<b>rich result</b>"))
""")
        result.raise_error()
        rows = log.read_manifest_rows()
        assert {"input", "stdout", "stderr", "display"} <= {r["role"] for r in rows}
        assert "text/html" in {r["mime"] for r in rows}
        assert len({r["capture_sequence"] for r in rows}) == 1
        shell.run_line_magic("jupy_checkpoint", "P01")
        assert len(list(log.checkpoints.glob("*.zip"))) == 1

        result = shell.run_cell("""%%jupy_tee --pin-output --label next --raise-errors
print("continued")
""")
        result.raise_error()
        later = log.read_manifest_rows()[len(rows):]
        assert [r["role"] for r in later] == ["stdout"]
        assert int(later[0]["capture_sequence"]) == 2
        assert other.read_manifest_rows() == []
        result = shell.run_cell("%%jupy_tee --label failure --raise-errors\n1 / 0")
        assert isinstance(result.error_in_exec, ZeroDivisionError)
        assert log.read_manifest_rows()[-1]["role"] == "exception"
        shell.run_cell("%%jupy_capture --label legacy\n1 / 0").raise_error()
    finally:
        manager.shutdown_kernel()
