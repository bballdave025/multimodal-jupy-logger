"""End-to-end notebook check using the Python that installed the wheel."""

from zipfile import ZipFile

from ipykernel.kernelspec import write_kernel_spec
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_notebook


def test_live_kernel_tee_plot_and_resume(tmp_path, monkeypatch):
    # Avoid accidentally selecting a user or system kernel from another env.
    spec = tmp_path / "kernels" / "mmjl-test"
    spec.parent.mkdir()
    write_kernel_spec(path=str(spec))
    monkeypatch.setenv("JUPYTER_PATH", str(tmp_path))
    nb = new_notebook(cells=[
        new_code_cell("""%matplotlib inline
from multimodal_jupy_logger import start_notebook
import matplotlib.pyplot as plt
log = start_notebook("plots", directory="private lab")"""),
        new_code_cell("""%%jupy_tee --label example --raise-errors
print("first observation")
plt.plot([0, 1], [1, 0])
plt.show()"""),
        new_code_cell('first = log.checkpoint("first")'),
        new_code_cell('%%jupy_tee --label next --raise-errors\nprint("continued")'),
        new_code_cell('second = log.checkpoint("second")'),
    ])
    NotebookClient(nb, kernel_name="mmjl-test", timeout=60).execute(cwd=str(tmp_path))
    assert any("image/png" in o.get("data", {}) for o in nb.cells[1].outputs)
    checkpoints = tmp_path / "private lab" / "jupy_log_plots" / "checkpoints"
    for label in ("first", "second"):
        archive, = checkpoints.glob(f"*_{label}_*.zip")
        with ZipFile(archive) as z:
            assert any(name.endswith(".png") for name in z.namelist())
            html = z.read("timelines/timeline.html")
            assert b"first observation" in html
            assert (b"continued" in html) == (label == "second")
