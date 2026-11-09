# Read the results

1. Open [01_agent_analysis.ipynb](01_agent_analysis.ipynb) first. It begins with the 270-analysis three-study comparison of **general**, **specific**, and **specific + covariate review** instructions, including five repeats. Its later section, **Does the analysis remain stable when the request changes?**, explains the separate 396-analysis robustness experiment: 22 conditions on GSE194273, the same three instruction versions and six model settings, with **one repeat**. Both sections follow the exact prompts through executed programs and numerical tables to final reports. The robustness section includes six figures, numerical causes, covariate choices and concrete reporting limitations.
2. Open [02_published_studies.ipynb](02_published_studies.ipynb) next. It compares the **90 specific-plus-covariate outputs** with the original full published tables for **GSE194273, GSE322686 and GSE218522**. Each study starts with the original blind results and a numerical summary of the investigation. It then shows effect sizes, raw p-values, adjusted p-values, gene coverage, DEG conclusions and controlled explanations of the gaps.

Every figure follows the same order: **experiment design → figure → explanation**. Read the design first, inspect the image, then read the x- and y-axes, marks, denominator and interpretation below it. The saved outputs can be read without running any cells. Expand a box for the exact prompt, executed code, public model/tool conversation or a long numerical table.

To inspect another saved analysis, change the study, instruction, model setting or repeat in the run-inspection cell. The publication scatter plots always start with GPT low, repeat 1, chosen before comparing its outcome; all six settings and all five repeats are included in the accompanying summaries. A publication-informed reconstruction is labeled separately and never replaces the original agent output.

**Run → Run All Cells** reads saved evidence and redraws figures. It makes no model calls and does not refit DESeq2 models. Replay requires this project's local `data/instruction-study/`, `runs/instruction-study/`, `results/instruction-study/`, corresponding `robustness/` directories and relevant `build/` evidence files. Large raw and derived evidence is excluded from Git, so a fresh clone alone is sufficient to read embedded outputs but not to replay every cell.

From the project directory, start JupyterLab with:

```sh
.venv/bin/jupyter lab notebooks/01_agent_analysis.ipynb
```

The previous notebooks are in [archive/](archive/). They preserve the earlier 780-run study, wider publication-source investigation and exact Notebook 01 before the robustness extension. They are historical records, not additional steps in the reading order. The prompt-variation experiment is now complete; its original 83 finished analyses were preserved during resumption.

For maintainers, rebuilding the complete notebooks uses these commands in order:

```sh
.venv/bin/python scripts/run_instruction_study.py notebooks --execute
.venv/bin/python scripts/build_robustness_covariate_notebook.py \
  --assessment results/robustness/covariate-assessment-001/assessment.json.gz \
  --review results/robustness/covariate-independent-review-001 \
  --execute
```

The first command requires the completed three-study assessment and independent review, verifies their hashes and 270 identities, then archives and rebuilds both notebooks. The second archives Notebook 01 and appends the reviewed robustness section after checking all 396 identities and independent evidence hashes; it leaves Notebook 02 unchanged. To rebuild only the robustness section, run only the second command. Receipts are `build/instruction-study-notebooks.json` and `build/robustness-covariate-notebook.json`. Plotting functions and PNG/PDF figures live in the corresponding `scripts/instruction_study/`, `scripts/robustness_covariate/`, `figures/instruction-study/` and `figures/robustness-covariate/` directories.

Earlier builders and their receipts apply to archived notebook versions. See the [current study guide](../docs/research/three-instruction-study.md) for the full evidence map.
