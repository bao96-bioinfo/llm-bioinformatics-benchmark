# Read the results

1. Open [01_agent_analysis.ipynb](01_agent_analysis.ipynb) first. It begins with the 270-analysis three-study comparison of **general**, **specific**, and **specific + covariate review** instructions, including five repeats. Its later section, **Does the analysis remain stable when the request changes?**, explains the separate 396-analysis robustness experiment: 22 conditions on GSE194273, the same three instruction versions and six model settings, with **one repeat**. Both sections follow the exact prompts through executed programs and numerical tables to final reports. The robustness section includes six figures, numerical causes, covariate choices and concrete reporting limitations.
2. Open [02_published_studies.ipynb](02_published_studies.ipynb) next. The original sections compare **90 specific-plus-covariate outputs** with the full published tables for **GSE194273, GSE322686 and GSE218522**. **Ten additional publications** adds one Opus 5.5 xhigh analysis per study. **Five additional cases: can the agent identify omitted covariates?** adds GSE52778, GSE134901, GSE58434, Roy2025/GSE159984 and GSE130443, again with one Opus xhigh analysis each. Those original sections cover **105 analyses across 18 publications**. The subsequent **publication-scaleup** sections add reviewed batches of fresh Opus 5.5 xhigh analyses with the same specific-plus-covariate instructions. The final summary gives the current number of publications, verified tables and supported covariate issues. Each study shows the first agent output, numerical comparisons, DEG conclusions and an independent investigation. Plain-language findings precede expandable technical details and full numerical tables.

Every figure follows the same order: **experiment design → figure → explanation**. Read the design first, inspect the image, then read the x- and y-axes, marks, denominator and interpretation below it. The saved outputs can be read without running any cells. Expand a box for the exact prompt, executed code, public model/tool conversation or a long numerical table.

Notebook02 now covers **100 distinct publications and 187 analyses**, including 49 fresh Opus 5.5 xhigh runs added to the earlier 51-publication collection. All 187 produced tables; 184 passed every recorded automated execution, replay and reporting check. One additional analysis, GSE266132, has separate independent verification of its nested comparison and replay because the automated extractor cannot handle that design. Its two unsupported checks remain unset, and 17 genes with coefficients that did not converge remain explicitly identified. The two earlier Opus-low failures remain in the results and denominators. Every publication therefore has at least one analysis with automated or separately documented independent verification.

The final summary identifies **13 supported covariate-control issues**; the publication-blind agent included the supported adjustment in 12. The aspirational target of 20 issues was not reached. A documented omitted term with a justified, estimable adjustment and controlled numerical consequences does not automatically invalidate a paper's findings. For example, SPEAQeasy's age adjustment changes estimates and precision, but does not establish that its two reported genes were false positives. GSE266132's finding concerns a secondary within-genotype time comparison. Donor, culture, source-label and shared-cohort limitations are stated for each study. The targeted selection of papers cannot estimate how often covariate problems occur in the literature.

None of the 187 comparisons reproduces the entire published table exactly, and five reproduce the same signed DEG set on the jointly assessable genes under the common rule. These counts have different meanings: tables can be internally reproducible while differing from a publication because of its estimator, fitting cohort, filtering, missing values, covariates or decision rule. Each study separates those explanations and retains unresolved differences.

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

Then append the five covariate cases and the current overall summary:

```sh
.venv/bin/python scripts/run_covariate_validation.py notebook --execute
```

The first command verifies the original 270 identities and their evidence, then archives and rebuilds both base notebooks. The second appends the reviewed 396-analysis robustness section to Notebook01. The third appends the ten-publication extension to Notebook02. The final command verifies and appends the five covariate investigations. Each extension can be rebuilt alone with its own command; it preserves the other scientific sections. None of these notebook commands makes model calls.

The current expansion is indexed in [results/publication-scaleup/summary.json](../results/publication-scaleup/summary.json). The cumulative [exploration-records.tsv](../analysis/publication_scaleup/expansion100/exploration-records.tsv) records accepted, rejected and unresolved sources, including earlier searches; [exploration-catalog.json](../analysis/publication_scaleup/expansion100/exploration-catalog.json) links each entry to its original register. Screening records can contain repeated candidates and are separate from the count of completed publication comparisons. Distinct publication DOIs also do not imply independent donors or cohorts.

For each completed scaleup batch, append or rebuild its reviewed section with the command below, replacing `batch-001` with that batch. Run completed batches in numerical order after rebuilding the earlier sections. The builder verifies the assessment and independent-review evidence, archives the preceding notebook and preserves the other scientific sections. It makes no model calls.

```sh
.venv/bin/python scripts/run_publication_scaleup.py notebook \
  --release data/publication-scaleup/batch-001/release \
  --run runs/publication-scaleup/batch-001 \
  --assessment results/publication-scaleup/batch-001/assessment --execute
```

This command also refreshes the current overall summary. `scripts/append_publication_summary.py` is the earlier 18-publication summary builder and does not include the scaleup batches.

The saved notebook also contains a visible correction to two publication-informed normalization calculations in batch015. The original agent outputs and earlier calculations remain preserved. The correction and its evidence are in `results/publication-scaleup/batch-015/independent-review/human-normalization-correction-001.json`; its executed notebook receipt is `build/publication-scaleup-normalization-correction-notebook.json`. A complete rebuild from the base notebook must retain this correction using `analysis/publication_scaleup/expansion100/append_normalization_correction.py`, rather than presenting the older follow-up calculations alone. The current batch builder retains the complete independent investigation beneath each plain-language summary and includes the GSE266132 verification qualifications.

The five-case evidence is under `data/covariate-validation/`, `runs/covariate-validation/` and `results/covariate-validation/`. Source-aware controlled fits are separate from agent outputs. The independently verified Cuffdiff source-table correction is preserved in `results/covariate-validation/source-corrections-001/`; it masks undefined effect-ratio sentinels and retains valid p-values. To assess this frozen run in a fresh output directory, use `scripts/assess_covariate_validation.py --output <fresh-directory> --execute`. This runs saved-model inspection and replay, not additional model calls.

The receipts are `build/instruction-study-notebooks.json`, `build/robustness-covariate-notebook.json`, `build/publication-expansion-notebook.json` and `build/covariate-validation-notebook.json`. Plotting functions and PNG/PDF files are in the corresponding `scripts/` and `figures/` experiment directories. The [publication-extension guide](../docs/research/publication-expansion.md) maps its ten studies and evidence.

Earlier builders and their receipts apply to archived notebook versions. See the [current study guide](../docs/research/three-instruction-study.md) for the full evidence map.
