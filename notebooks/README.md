# Read the results

1. Open [01_agent_analysis.ipynb](01_agent_analysis.ipynb) first. It begins with the 270-analysis three-study comparison of **general**, **specific**, and **specific + covariate review** instructions, including five repeats. Its later section, **Does the analysis remain stable when the request changes?**, explains the separate 396-analysis robustness experiment: 22 conditions on GSE194273, the same three instruction versions and six model settings, with **one repeat**. Both sections follow the exact prompts through executed programs and numerical tables to final reports. The robustness section includes six figures, numerical causes, covariate choices and concrete reporting limitations.
2. Open [02_published_studies.ipynb](02_published_studies.ipynb) next. The original sections compare **90 specific-plus-covariate outputs** with the full published tables for **GSE194273, GSE322686 and GSE218522**. The later section, **Ten additional publications**, adds **one Opus 5.5 xhigh specific-plus-covariate analysis for each of ten new studies**. Its opening links jump directly to each paper. Every new section shows the first agent output, numerical comparisons, DEG conclusions and an independent investigation. Plain-language findings precede expandable technical details and full numerical tables.

Every figure follows the same order: **experiment design → figure → explanation**. Read the design first, inspect the image, then read the x- and y-axes, marks, denominator and interpretation below it. The saved outputs can be read without running any cells. Expand a box for the exact prompt, executed code, public model/tool conversation or a long numerical table.

To inspect another saved analysis in the original cohort, change the study, instruction, model setting or repeat in the run-inspection cell. Its publication scatter plots start with GPT low, repeat 1, chosen before comparing its outcome; all six settings and all five repeats are included in the accompanying summaries. The new ten-study extension has only one Opus xhigh run per study. A publication-informed reconstruction is labeled separately and never replaces the original agent output.

**Run → Run All Cells** reads saved evidence and redraws figures. It makes no model calls and does not refit DESeq2 models. Replay requires this project's local `data/`, `runs/`, `results/`, `analysis/` and relevant `build/` evidence for the instruction study, robustness and publication-expansion experiments. Large raw and derived evidence is excluded from Git, so a fresh clone alone is sufficient to read embedded outputs but not to replay every cell.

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
.venv/bin/python scripts/run_publication_expansion.py notebook --execute
```

The first command verifies the original 270 identities and their evidence, then archives and rebuilds both base notebooks. The second appends the reviewed 396-analysis robustness section to Notebook01. The third verifies all ten new publication identities, executed artifacts and independent review sources, then appends the publication extension to Notebook02. Each extension can be rebuilt alone with its own command; it preserves the other sections. None of these notebook commands makes model calls.

The receipts are `build/instruction-study-notebooks.json`, `build/robustness-covariate-notebook.json` and `build/publication-expansion-notebook.json`. Plotting functions and PNG/PDF files are in the corresponding `scripts/` and `figures/` experiment directories. The [publication-extension guide](../docs/research/publication-expansion.md) maps its new studies and evidence.

Earlier builders and their receipts apply to archived notebook versions. See the [current study guide](../docs/research/three-instruction-study.md) for the full evidence map.
