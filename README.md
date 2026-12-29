# Multimodal Jupy Logger

Personal general-purpose tooling for logging, preserving, and replaying
multimodal Jupyter/IPython notebook workflows.

Highlights include the ability to:
- Treat notebook outputs as MIME bundles rather than plain text.
- Preserve artifact bytes and MIME metadata separately from rendering.
- Allow replay mechanisms to evolve independently of capture mechanisms.

Quick and accessible descriptions of the technical mechanisms behind these ideas can be found later in this `README`, in 

> § Short descriptions of efficient technical mechanisms

## Install in a notebook environment

Use Python 3.10 or later. From a checkout containing `pyproject.toml`, run
`python -m pip install .` in the kernel's environment. To install the
packaging branch directly with Git available, run this in a terminal.

```powershell
python -m pip install "git+https://github.com/bballdave025/multimodal-jupy-logger.git@pip-installable-mmjl"
python -m pip check
```

Replace the branch with a commit SHA for a reproducible installation.
An existing IPython notebook only needs the base package. From a checkout,
use `python -m pip install ".[notebook]"` for JupyterLab, a kernel and
Matplotlib. The experimental `[pdf]` extra adds the WebPDF dependencies.
PDF export also needs a compatible browser. No ML framework is required.

Restart the kernel after installation. Skip the source-selection cells
below when using the installed package. Start with this notebook cell.

```python
from multimodal_jupy_logger import start_notebook

log = start_notebook("exploration", directory="private_logs")
print(log.root)
```

Put the following magic on the first line of a separate cell.

```python
%%jupy_tee --label example --raise-errors
print("First observation")
```

Save a development checkpoint from another cell.

```python
archive = log.checkpoint("before-review")
print(archive)
```

Continue running tagged cells. A later checkpoint includes earlier captures
and the new results. Each call creates a fresh ZIP under `checkpoints/`.
The ZIP contains `manifest.tsv`, the referenced files in `artifacts/` and
HTML and Markdown in `timelines/`. Extract the whole ZIP before opening
either timeline. The live log keeps its sequence numbers. Run the same
setup cell after restarting the kernel to resume it.

- `directory` selects the parent of `jupy_log_exploration`. If omitted,
  MMJL uses `MMJL_LOG_DIR`, falling back to the kernel's working directory.
  An absolute path keeps the log location stable across launches.
- Use one writer per log. Choose a different slug for each notebook.
  For exact legacy paths, `register_jupy_logger(root=...)` still works.
- Only tagged cells and explicitly logged files enter the timeline.
  Add `--pin-output` to skip the cell source. With `--raise-errors`, a
  failed cell records the traceback and propagates the error to Jupyter.
- `%jupy_checkpoint before-review` creates the same archive. From a shell,
  use `mmjl --root private_logs/jupy_log_exploration validate` or
  `mmjl --root private_logs/jupy_log_exploration checkpoint --label review`.
  Validation exits with status 1 if a listed file is missing.
- Checkpoint headers omit the account and host. **Review the contents
  before sharing.** Code, tracebacks, images and other outputs may still
  contain private information. Only open HTML and SVG from trusted sources.

### Test a built package

The [package workflow](.github/workflows/package.yml) runs the same tests
on Windows and Ubuntu with Python 3.10 and 3.12. Each job builds an sdist,
builds a wheel from that sdist, installs the wheel with the test extra,
checks dependencies and runs `python -I -m pytest -v tests`. In a pull
request, open **Checks**, choose a job and expand the test step to see each
result. The notebook test launches a temporary kernel and verifies that
a plot appears both inline and in a checkpoint. Use a clean environment
that allows local Jupyter connections for this test.

## Portable setup without installing MMJL

Use the [transfer instructions](docs/getting_started/setup_emails/01_email_sagemaker_setup_instructions.md)
when only copy and paste is available. Emails 03 through 06 contain a
standalone source snapshot and requirements. Use the notebook JSON in
email 02 to locate that source and run the smoke test. This snapshot
predates the installed package's new checkpoint API. For the current
features, transfer the entire current `src/multimodal_jupy_logger/`
directory and use the source-selection approach below. IPython is required.
The plotting smoke test also needs Matplotlib and a working Jupyter kernel.

Detailed guides:

- [SageMaker portable setup](docs/getting_started/sagemaker_portable_setup.md)
- [Windows explicit-source setup](docs/getting_started/windows_explicit_source_setup.md)
- [Portable smoke-test workflow](docs/getting_started/portable_smoke_test_workflow.md)
- [Inline environment checks without `environment_checks.py`](docs/getting_started/manual_environment_checks_without_module.md)

### Expected directory layout

A SageMaker-style portable layout keeps MMJL and the notebook project as
siblings:

```text
~
├── multimodal-jupy-logger/
│   └── src/
│       └── multimodal_jupy_logger/
└── mlu-wjupy-lab/
    ├── some_course_notebook.ipynb
    └── jupy_log_<notebook_slug>/
```

A Windows development checkout may instead use an explicit source path.

### Setup cell 1 — locate MMJL and inspect the environment

Use:

```python
USE_EXPLICIT_MMJL_SRC = False
```

for the SageMaker sibling layout.

Use:

```python
USE_EXPLICIT_MMJL_SRC = True
```

with a local `EXPLICIT_MMJL_SRC` for Windows development.

```python
from pathlib import Path
import importlib
import sys

USE_EXPLICIT_MMJL_SRC = False

EXPLICIT_MMJL_SRC = Path(
    r"D:\David\my_repos_dwb\multimodal-jupy-logger\src"
)

starting_dir = Path.cwd().resolve()
candidate_src_paths = []

if USE_EXPLICIT_MMJL_SRC:
    candidate_src_paths.append(
        EXPLICIT_MMJL_SRC.expanduser().resolve()
    )
else:
    for candidate in [starting_dir, *starting_dir.parents]:
        candidate_src_paths.append(candidate / "src")
    ##endof:  for candidate in [...]

    candidate_src_paths.append(
        Path.home() / "multimodal-jupy-logger" / "src"
    )
##endof:  if USE_EXPLICIT_MMJL_SRC

mmjl_src = None

for candidate_src in candidate_src_paths:
    if (
        candidate_src
        / "multimodal_jupy_logger"
    ).is_dir():
        mmjl_src = candidate_src
        break
    ##endof:  if (...).is_dir()
##endof:  for candidate_src in candidate_src_paths

if mmjl_src is None:
    checked_paths = "\n".join(
        f"  - {candidate}"
        for candidate in candidate_src_paths
    )

    raise RuntimeError(
        "Could not find MMJL source.\n"
        "Checked:\n"
        f"{checked_paths}"
    )
##endof:  if mmjl_src is None

if str(mmjl_src) not in sys.path:
    sys.path.insert(0, str(mmjl_src))
##endof:  if str(mmjl_src) not in sys.path

importlib.invalidate_caches()

from multimodal_jupy_logger import (
    print_environment_check,
)

REQUIRED_PACKAGES = {
    "IPython": "ipython",
    "matplotlib": "matplotlib",
}

OPTIONAL_PACKAGES = {
    "nbformat": "nbformat",
    "nbconvert": "nbconvert",
    "traitlets": "traitlets",
    "numpy": "numpy",
    "pandas": "pandas",
    "sklearn": "scikit-learn",
    "torch": "torch",
    "tensorflow": "tensorflow",
}

environment_report = print_environment_check(
    required_packages=REQUIRED_PACKAGES,
    investigation_packages=OPTIONAL_PACKAGES,
    show_import_paths=False,
)

if environment_report["required_missing"]:
    install_text = " ".join(
        environment_report["required_missing"]
    )

    raise RuntimeError(
        "Required packages are missing.\n\n"
        f"Run: %pip install {install_text}\n\n"
        "Then restart the kernel."
    )
##endof:  if environment_report["required_missing"]

print()
print("[PASS] Required notebook environment is ready.")
print("MMJL source mode:", (
    "explicit"
    if USE_EXPLICIT_MMJL_SRC
    else "portable discovery"
))
print("MMJL source:", mmjl_src)
```

The environment report includes:

- Python executable
- Python version
- kernel information
- working directory
- home directory
- platform
- selected package availability and versions

Edit the package maps for the current notebook. For example, move `torch`
into `REQUIRED_PACKAGES` when the notebook must use PyTorch.

### Setup cell 2 — choose a notebook-specific log

A descriptive slug is strongly recommended:

```python
NOTEBOOK_SLUG = "mlu_jupyter_magics_l01"

USE_TIMESTAMP_IF_SLUG_EMPTY = True

ALLOW_DESTRUCTIVE_LOG_RESET = False

MARK_LOG_AS_DISPOSABLE = False
```

The resulting directory is:

```text
jupy_log_mlu_jupyter_magics_l01/
```

If no slug is chosen and timestamp fallback is enabled, MMJL should print a
loud warning and generate a timestamp-based slug.

If the target log already contains `manifest.tsv`, MMJL may safely continue
appending to it across multiple days. The setup should print this state
clearly before registration. Change `NOTEBOOK_SLUG` when a separate record is
desired.

Real notebooks must not delete existing logs automatically.

Destructive reset is reserved for disposable smoke tests and should require:

- an explicit Boolean opt-in
- a disposable-log sentinel
- a visible countdown
- an opportunity to interrupt the kernel before deletion

See the
[portable smoke-test workflow](docs/getting_started/portable_smoke_test_workflow.md)
for the complete guarded-reset cell.

### Setup cell 3 — register MMJL

After registration completes, MMJL is ready for logging.

```python
from pathlib import Path

from multimodal_jupy_logger import (
    register_jupy_logger,
)

log_root = (
    Path.cwd()
    / f"jupy_log_{NOTEBOOK_SLUG}"
)

register_jupy_logger(
    root=log_root,
)

print("MMJL log root:")
print(f"  {log_root.resolve()}")
```

The detailed SageMaker guide contains the complete slug normalization,
timestamp fallback, manifest-state inspection, guarded reset, disposable
sentinel, and countdown cells.

### Record the environment report

After registration, rerun the check under MMJL capture:

```python
%%jupy_capture --label environment-check --pin-output
print_environment_check(
    required_packages=REQUIRED_PACKAGES,
    investigation_packages=OPTIONAL_PACKAGES,
    show_import_paths=False,
)
```

This creates a compact, task-scoped environment record without the noise of a
complete `pip freeze`.

### Continuation-Friendly Logging

MMJL is designed for long-running notebooks that span multiple sessions
or multiple days.

If an existing manifest and log directory are found, MMJL appends new
events rather than overwriting prior history.

This makes it practical to treat notebook logs as an evolving research
record rather than a disposable execution artifact.

Users are encouraged to select descriptive notebook slugs to avoid
accidentally continuing an unrelated log history.

## MMJL Usage Cheat Sheet

### Take a literal note

The cell is stored but not executed. A label is optional; the default is
`cell`.

```python
%%jupy_log --mime text/markdown
### Question

Why does the dual basis appear naturally here?
```

Named note:

```python
%%jupy_log --label projection-note --mime text/markdown
### Projection insight

The residual is orthogonal to the target subspace.
```

#### Automatic Labels for `%%jupy_log`

When no label is supplied, MMJL generates deterministic labels such as:

```text
cell-000001
cell-000002
cell-000003
```

These labels are monotonically increasing during notebook execution and
provide stable references inside manifests and exported timelines.

Explicit labels are still recommended for important notebook events and
research milestones.

### Capture input and output

```python
%%jupy_capture --pin
values = [1, 2, 3, 4]
print(sum(values))
```

A label by itself behaves like `--pin`:

```python
%%jupy_capture --label l2-norm-example
import numpy as np

vector = np.array([3.0, 4.0])
np.linalg.norm(vector)
```


#### Automatic Labels for `%%jupy_capture`

When no label is supplied, MMJL generates deterministic labels such as:

```text
pin-000001
pin-000002
pin-000003
```

These labels are monotonically increasing during notebook execution and
provide stable references inside manifests and exported timelines.

Explicit labels are still recommended for important notebook events and
research milestones.

### Capture input only

```python
%%jupy_capture --label optimizer-setup --pin-input
learning_rate = 0.001
epochs = 100
```

### Capture output only

```python
%%jupy_capture --label final-metrics --pin-output
metrics
```

### Tee visible output

```python
%%jupy_tee --label visible-result
print("Displayed in Jupyter and logged by MMJL.")
```

### Hide notebook output while still logging it

Sometimes the notebook itself should remain clean while MMJL captures the
details.

Typical examples:

- model training logs
- hyperparameter searches
- package installation output
- verbose diagnostics
- large tables
- exploratory debugging output that may be useful later

Use:

```python
%%jupy_capture --label model-training --jupy-display off
history = model.fit(
    train_x,
    train_y,
    epochs=50,
    verbose=1,
)
```

This will:

- execute the cell normally
- capture input
- capture stdout/stderr
- capture rich display output
- write everything to the MMJL log
- suppress replay into the notebook itself

The notebook stays readable while the timeline preserves the complete
record.

As with all `%%jupy_capture` usage, a label by itself implies `--pin`, so:

```python
%%jupy_capture \
    --label training-details \
    --jupy-display off
```

is equivalent to:

```python
%%jupy_capture \
    --label training-details \
    --pin \
    --jupy-display off
```

### Log an existing file

```python
%jupy_file --label trained-model model.pkl
```

High-resolution plot:

```python
plt.savefig(
    "plot_300dpi.png",
    dpi=300,
    bbox_inches="tight",
)
```

Then:

```python
%jupy_file --label high-resolution-plot plot_300dpi.png
```

### Inspect and validate

```python
%jupy_inspect
%jupy_validate
```

Desired validation result:

```text
Missing artifacts: 0
```

### Export

```python
%jupy_markdown
%jupy_html
```

HTML is generally the easiest timeline to read directly. Keep the complete
log directory together so relative artifact links continue to work.

### End-of-session sequence

```python
%jupy_save
%jupy_inspect
%jupy_validate
%jupy_markdown
%jupy_html
```

Then zip and download the complete `jupy_log_<notebook_slug>/` directory.

For the SageMaker use case, this might involve the following, all of which
you should at least try, even if the output is that the step has already been
completed:

1. Install `zip`:

   ```bash
   sudo apt install zip
   ```

2. Move to the course directory:

   ```bash
   cd ~/{YOUR-COURSE-DIRECTORY}/
   ```

3. Create the archive:

   ```bash
   zip -r \
     jupy_log_{NOTEBOOK-SLUG}.zip \
     ./jupy_log_{NOTEBOOK-SLUG}/
   ```

4. Steps 2 and 3 encourage tab completion, as does step 5.

5. In the JupyterLab GUI, select:

   ```text
   ~/{YOUR-COURSE-DIRECTORY}/jupy_log_{NOTEBOOK-SLUG}.zip
   ```

   and click the download button, `⤓`.

After downloading, the safest direct-viewing path is usually:

```text
jupy_log_<notebook_slug>/timelines/timeline.html
```

Open that file in a browser and print it to PDF. This preserves the rendered
text and images without depending on the relative links afterward.

A Markdown editor such as VS Code can preview relative images when the
complete directory structure is intact. However, VS Code does not provide a
universally reliable built-in Markdown-to-PDF workflow. A browser-opened
`timeline.html` is usually the most dependable way to print the rendered
record to PDF.

Another reasonable option is a quick Git commit of the complete
`jupy_log_<notebook_slug>/` directory, then viewing the rendered Markdown on
GitHub before printing or archiving it.

The zipped log remains the authoritative portable record because it preserves
all linked image, video, audio, and other non-text artifacts.

To stop using MMJL, stop adding MMJL magics to cells.

## Purpose

`multimodal-jupyter-logger` is an experimental notebook logging utility for
capturing notebook activity as a durable multimodal event stream, with major goal behaviors being to
- Treat notebook outputs as MIME bundles rather than plain text.
- Preserve artifact bytes and MIME metadata separately from rendering.
- Allow replay mechanisms to evolve independently of capture mechanisms.

It is designed to support:

- source-code logging
- stdout/stderr capture
- rich display output capture
- image, audio, and video artifact logging
- MIME-aware persistence
- HTML and Markdown timeline export
- notebook backup workflows
- optional PDF export support

The guiding idea is that notebook workflows are not just source-code cells.

They are interactive, stateful, multimodal execution traces.

## Status

Early experimental tooling.

The current implementation focuses on a small, inspectable core:

- Jupyter/IPython magics
- manifest-based artifact logging
- MIME-to-file persistence
- replay-oriented HTML/Markdown output
- notebook backup helpers

The project is intentionally lightweight and text-first.

## Rich Artifact Preservation

MMJL records notebook outputs as MIME-aware artifacts.

Examples include:

- text/plain
- text/html
- image/png
- image/jpeg
- markdown
- traceback text
- arbitrary user files

Artifacts are persisted independently of the notebook frontend so that
logs remain useful after notebooks are moved, exported, archived, or
replayed elsewhere.

## Design Principles

- Preserve first; transform later.
- Treat notebook outputs as MIME bundles.
- Keep capture, persistence, replay, and transformation separate.
- Avoid coupling to specific media libraries when possible.
- Prefer deterministic plain-text manifests.
- Make logs useful outside the original notebook frontend.
- Keep employer-specific workflows, data, and implementations out of scope.

## Reliability Features

MMJL is designed to preserve notebook history faithfully, including
partial failures and exploratory dead ends.

### Exception Preservation

If a captured cell raises an exception, MMJL preserves:

- the notebook input cell
- any stdout produced before failure
- the complete traceback
- exception metadata

The notebook cell still fails normally inside Jupyter, preserving
expected interactive behavior.

MMJL attempts to fail gracefully and preserve as much information as
possible rather than silently discarding execution history.

This makes reconstruction of experiments and debugging sessions much
easier days or weeks later.

## Intended Use

This project is intended for:

- personal notebook workflows
- ML/AI experimentation
- multimodal notebook logging
- OCR/HTR experimentation
- educational notebook tooling
- provenance-aware exploratory coding
- workflow reconstruction

## Not Intended For

This repository is not:

- an employer-specific notebook system
- a proprietary workflow implementation
- a confidential data pipeline
- a replacement for full experiment-tracking platforms
- a media transcoding framework

Heavyweight media conversion should generally be delegated to external tools
such as `ffmpeg`.

## IP / Provenance Classification

See the
[classification scheme](https://github.com/bballdave025/dwb-ip-notes/blob/main/IP_Classification_Framework_rev2026-06-08.md)
in my `dwb-ip-notes` repository for more details.

Primary classification:

- D — Personal General-Purpose Tooling

Secondary classification:

- E — Potentially Integrable Independent Tooling

This project is maintained as independent, organization-agnostic tooling.
It does not include proprietary datasets, confidential workflows, internal
systems, or employer-specific implementations.

## Documentation

Situation-specific setup and transfer guidance lives under:

```text
docs/getting_started/
├── README.md
├── sagemaker_portable_setup.md
├── windows_explicit_source_setup.md
├── portable_smoke_test_workflow.md
└── manual_environment_checks_without_module.md
```

Start with the
[getting-started index](docs/getting_started/README.md).

## PDF Export Notes

PDF export support is based on notebook backup/export ideas using Jupyter
`nbconvert`, `WebPDFExporter`, metadata headers, and optional notebook-save
integration. HTML export remains the preferred primary path because it better
preserves multimodal notebook output. PDF support is useful for portable
snapshots and archival/reporting workflows.

Current PDF support should be considered optional and experimental.

Verified:

- importing `jupy_pdf_utils.py` succeeds;
- module help and public PDF symbols load;
- magic registration fails safely outside IPython;
- core MMJL imports do not depend on successful PDF rendering.

Not required for the current MVP:

- reliable PDF rendering in every environment;
- browser or Playwright provisioning;
- active-notebook detection in every Jupyter frontend;
- PDF export from every SageMaker course kernel.

## Short descriptions of efficient technical mechanisms

### Failure-Tolerant Capture

MMJL attempts to preserve execution history even when notebook cells
fail.

Successful output generated before an exception is retained alongside
the traceback itself.

This mirrors how laboratory notebooks preserve both successful and
unsuccessful experiments.

### Deterministic Artifact Naming

Artifacts receive timestamp-based names and stable labels that allow
timelines to be replayed and cross-referenced later.

This makes notebook histories easier to inspect manually and easier to
process programmatically.

### MIME-Aware Persistence

Rather than treating notebook output as undifferentiated text, MMJL
preserves MIME information associated with each artifact.

This allows HTML, images, markdown, tracebacks, plain text, and future
artifact types to coexist naturally in the same logging stream.

## Possibly-needed update text

For above, in case I didn't already weave this in:

Because `environment_checks.py` is now present and exported, this becomes the canonical startup pattern:

```python
from multimodal_jupy_logger import (
    print_environment_check,
)

REQUIRED_PACKAGES = {
    "IPython": "ipython",
    "matplotlib": "matplotlib",
}

OPTIONAL_PACKAGES = {
    "nbformat": "nbformat",
    "nbconvert": "nbconvert",
    "traitlets": "traitlets",
    "numpy": "numpy",
    "pandas": "pandas",
    "sklearn": "scikit-learn",
    "torch": "torch",
    "tensorflow": "tensorflow",
}

environment_report = print_environment_check(
    required_packages=REQUIRED_PACKAGES,
    investigation_packages=OPTIONAL_PACKAGES,
    show_import_paths=False,
)

if environment_report["required_missing"]:
    install_text = " ".join(
        environment_report["required_missing"]
    )

    raise RuntimeError(
        "Required packages are missing.\n\n"
        f"Run: %pip install {install_text}\n\n"
        "Then restart the kernel."
    )
##endof:  if environment_report["required_missing"]

print()
print("[PASS] Required notebook environment is ready.")
```

## License

MIT License.

*End of document*