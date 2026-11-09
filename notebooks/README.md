# Read the results

1. Open [01_agent_analysis.ipynb](01_agent_analysis.ipynb) first. It explains the three-instruction experiment: **general**, **specific**, and **specific + covariate review**. It follows the agents from the exact prompts through executed programs and numerical tables to final reports. The figures explain each reliability check, metadata decisions and variation across five repeats.
2. Open [02_published_studies.ipynb](02_published_studies.ipynb) next. It compares the **90 specific-plus-covariate outputs** with the original full published tables for **GSE194273, GSE322686 and GSE218522**. Each study starts with the original blind results and a numerical summary of the investigation. It then shows effect sizes, raw p-values, adjusted p-values, gene coverage, DEG conclusions and controlled explanations of the gaps.

Every figure follows the same order: **experiment design → figure → explanation**. Read the design first, inspect the image, then read the x- and y-axes, marks, denominator and interpretation below it. The saved outputs can be read without running any cells. Expand a box for the exact prompt, executed code, public model/tool conversation or a long numerical table.

To inspect another saved analysis, change the study, instruction, model setting or repeat in the run-inspection cell. The publication scatter plots always start with GPT low, repeat 1, chosen before comparing its outcome; all six settings and all five repeats are included in the accompanying summaries. A publication-informed reconstruction is labeled separately and never replaces the original agent output.

**Run → Run All Cells** reads saved evidence and redraws figures. It makes no model calls and does not refit DESeq2 models. Replay requires this project's local `data/instruction-study/`, `runs/instruction-study/`, `results/instruction-study/` and relevant `build/` evidence files. Large raw and derived evidence is excluded from Git, so a fresh clone alone is sufficient to read embedded outputs but not to replay every cell.

From the project directory, start JupyterLab with:

```sh
.venv/bin/jupyter lab notebooks/01_agent_analysis.ipynb
```

The previous notebooks are in [archive/](archive/). They preserve the earlier 780-run study and the wider publication-source investigation. They are historical records, not additional steps in the reading order. The separate prompt-variation experiment remains stopped.

For maintainers, the current builder is:

```sh
.venv/bin/python scripts/run_instruction_study.py notebooks --execute
```

It requires the complete assessment and independent review, verifies their file hashes and all 270 identities, executes both notebooks in staging, then archives and replaces the current files. The build receipt is `build/instruction-study-notebooks.json`. Individual plotting functions are in `scripts/instruction_study/notebooks.py`; PNG and PDF figures are in `figures/instruction-study/`. The investigator's controlled-comparison figures and their source calculations are in `results/instruction-study/independent-review-001/` and `analysis/independent_review/instruction_v2/`.

Earlier builders and their receipts apply to archived notebook versions. See the [current study guide](../docs/research/three-instruction-study.md) for the full evidence map.
