# Tables to inspect without running a notebook

These selected exports accompany the executed notebooks. Full reruns write regenerated tables to `outputs/`; these committed copies provide a small, convenient reading entry point.

| Table | Content |
|:--|:--|
| [Benchmark coverage](benchmark/section7_01_coverage.tsv) | The selected seven-configuration, 182-attempt cohort. |
| [Primary causes](benchmark/section7_02_primary_clusters.tsv) | Cause counts for the 71 lower or unscored F1 cases. |
| [Numerical mechanisms](benchmark/section7_03_numerical_mechanisms.tsv) | Independently reconstructed explanations for the 37 lower scores. |
| [Missing-score causes](benchmark/section7_04_missing_score_causes.tsv) | Reasons an answer did not receive a valid F1. |
| [Cases by request style](benchmark/section7_07_counts_by_prompt.tsv) | Loose and specific request outcomes. |
| [All 71 diagnoses](benchmark/section7_08_all_71_diagnoses.tsv) | Model, prompt, score and attributed cause for every reviewed case. |
| [All exploratory prompt groups](exploration/all_prompt_results.csv) | Prompt-level counts and outcomes. |
| [Exploratory case records](exploration/all_model_cases_and_reasons.csv) | The 698 initial case records. The notebook displays the 56 follow-up turns separately. |
| [Exploratory cause groups](exploration/all_reason_clusters_with_models.csv) | Attributed causes and the affected model configurations. |
| [Findings and inference limits](exploration/findings_and_inference_limits.csv) | What the observations support and what remains unresolved. |
| [Manual gene investigation](exploration/manual_gene_investigation.csv) | Direct expression and reference checks for selected genes. |

Read the score scope and eligibility fields before comparing rows. Exploratory tasks use different gene universes and response types. Missing F1 does not always indicate refusal or an unsuccessful DEG analysis. Follow-up turns are not independent initial cases.
