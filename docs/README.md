# Documentation

The two root notebooks are the main reading path. The documentation explains how to run them and interpret their results.

| Document | Purpose |
|:--|:--|
| [Setup and execution](setup.md) | Create a Python environment, download the data, open JupyterLab and run the saved analyses. |
| [Reading the results](interpretation.md) | Understand the reference, F1 scopes, perturbations and failure categories. |
| [Evidence and reproducibility](evidence.md) | Distinguish source data, recorded model outputs, generated files and the curated archive. |
| [Curated public evidence](../artifacts/original_benchmark_public/) | Inspect retained benchmark prompts, responses, scientific artifacts and provenance receipts. |
| [Summary notebook](../shortcut_diagnosis_summary_en.ipynb) | Read the exploration by scientific question, with prompts, responses and comparisons. |
| [Original benchmark notebook](../3_wenric_breastcancer.ipynb) | Inspect the benchmark implementation and optional model interfaces. |

## Reading the summary notebook

Begin with the count data and reference DEG analysis. The plots show paired samples and the numerical evidence for familiar breast-cancer genes. Each experimental section then states its question, task-specific control, changed input and interpretation.

For a prompt variant, read the highlighted changes and the data-label mapping. The dashboard separates perfect, lower and unavailable F1 scores within the stated scope. The case details contain public answers, captured model-written code and the attributed reason for disagreement. Additional reporting observations can appear even when a direction score is perfect.

The final comparisons retain the distinction between full tested-gene sets, selected panels and tasks without a DEG-list endpoint. Follow-up requests are listed separately because they continue existing conversations.

## Reading the original benchmark

The notebook starts with the scientific data and reference analysis. It then presents original and altered requests, recorded provider responses and their numerical comparisons. The case audit explains the 71 lower or unscored F1 records among the seven selected model configurations.

The credential and live-run cells support additional experiments. The default workflow uses saved results. See [setup](setup.md) before changing model settings.
