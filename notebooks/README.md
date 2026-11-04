# Read the results

1. Open [01_agent_analysis.ipynb](01_agent_analysis.ipynb) first. It introduces the biological task and the agent experiment, then explains completion, numerical agreement, reporting errors and consistency across repeated analyses.
2. Open [02_published_studies.ipynb](02_published_studies.ipynb) next. Each of its 13 study sections starts with original-publication results beside actual agent results, followed by what matches, what differs and why. The later figures show our investigations of those differences. A gene lookup near the end lets you inspect individual published and agent values.

The figures and outputs are already saved. Every figure follows the same order: **experiment design → figure → explanation**. Read the design first, inspect the image, then read the panel definitions, x- and y-axes, points or bars, results and notes below it. Expand a box when you want the exact prompt, code, full study account or detailed table. The same files can be replayed with **Run → Run All Cells**. This reads saved evidence and redraws figures; it makes no model calls and does not repeat the statistical fits. A fresh clone includes the evidence needed for replay. The optional individual-run inspector can show additional raw files when the original local run directories are present.

From the project directory, start JupyterLab with:

```sh
.venv/bin/jupyter lab notebooks/01_agent_analysis.ipynb
```

The previous notebooks are in [archive/](archive/). They are historical records, not additional steps in the reading order.

For maintainers: `scripts/build_readable_notebooks.py` builds and executes both current notebooks from the complete author workspace. `scripts/readable_notebooks/paper_figures.py` regenerates the paper figures from cached numerical investigations using the analysis environment with pandas. `scripts/verify_readable_notebooks.py --portable` checks preserved evidence and replays the notebooks without raw run files. Older notebook builders and their verification receipts describe the archived versions and are retained for history.
