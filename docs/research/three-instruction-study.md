# Three instructions for agentic differential-expression analysis

The user approved this study on 8 November 2026. Its primary question is whether agents execute and report dependable analyses, and whether general, specific, and specific-plus-covariate instructions change their work. Numerical comparison with published studies is the demonstration of that capability.

## Approved experiment

| Study | Complete fitting cohort | Requested comparison |
|---|---:|---|
| GSE194273 | 8 libraries from 4 paired mice | Selp-high versus Selp-low |
| GSE322686 | 9 independent mice at 3 ages | 30 weeks versus 10 weeks |
| GSE218522 | 24 independent mice in 4 groups | Hypoxia versus normoxia within TAC surgery |

There are 3 studies × 3 instructions × 6 model/effort settings × 5 repeats = **270 fresh episodes**. The settings are GPT-6.1 Sol and Claude Opus 5.5, each at low, medium and xhigh effort. The 90 specific-plus-covariate outputs are also the publication-comparison outputs; there is no duplicate second batch and no selection of the closest repeat.

All arms use DESeq2 and identical input bytes within each study. General requests choose their settings. The two specific arms share the numerical recipe; the third arm may revise its primary covariate design with a metadata-based justification. Missing covariates are not invented. Original publication methods, results, author code and earlier investigations are excluded from the evaluated workspace. Real study identifiers remain visible, so this does not exclude training-time knowledge.

## Verified results

The batch finished on 9 November 2026 with **270/270 final reports**: 252 without format assistance and 18 after one format-only reminder each. No format failures, turn-limit failures or interruptions remain. All 270 identities have saved numerical tables and explicit independent AI review decisions; all 90 covariate-arm outputs enter the publication comparison.

| Check | Verified passes | Assessed analyses |
|---|---:|---:|
| Table produced by successful execution | 270 | 270 |
| Source counts, complete cohort and model structure | 270 | 270 |
| BH adjustment consistent with the reported testing family | 270 | 270 |
| Requested gene claims and total up/down counts agree with the table | 270 | 270 |
| Exact exported row set and saved-model numerical agreement | 268 | 270 |
| Prescribed count filter | 180 | 180 |
| Independent replay of the prescribed calculation, including export shape | 178 | 180 |

The two strict export/replay failures are GSE194273, covariate instruction, Claude low, repeats 2 and 3. Both added 39,823 rows with only missing statistics; their fitted numerical values were unchanged. The independent review found one incomplete metadata inventory and two explanations that overstated the confounding of a numeric source-column identifier. Their actual primary models were valid. Four coding errors were corrected within the recorded agent episodes. These findings remain visible rather than being folded into a single success percentage.

Both specific arms retained the same baseline models and selected the same signed DEG sets within each study: 31 genes in GSE194273, 2,457 in GSE322686 and 336 in GSE218522. Numerical differences between their fitted outputs were zero or small computational differences. In these settings, the additional covariate instruction produced explicit audits and diagnostic work; it did not establish a numerical advantage over the already appropriate specific instructions. General requests used more variable gene filters.

The publication comparisons show three different explanations:

- **GSE194273:** the authors' paired edgeR model, stabilized effect estimates and tested gene set differ from the required DESeq2 recipe. Fresh investigator controls recover the published calls and closely approach the numerical table; the exact upstream author input is unavailable, and the remaining numerical differences are listed gene by gene.
- **GSE322686:** replacing the common count filter with the published-table-compatible total-count filter reproduces the full table to numerical precision. All 2,631 genes selected under the common reporting rule are recovered by that investigator calculation.
- **GSE218522:** the count filter and independent-filtering alpha explain the main gap. The investigator calculation recovers all 388 common-rule genes and the original 1,952-gene Venn set. A different reference-group encoding accounts for small remaining numerical differences.

Those reconstructions use publication information and remain separate from the original blind outputs. Across all 90 original covariate outputs, a separate NumPy/SciPy implementation verified **450 statistic/scale combinations**, including sample counts, MSE, Pearson r, Spearman rho and exact numeric matches. The full 540 within-setting repeat-pair comparisons retain their own coverage counts.

## Files and commands

Run commands from the `ai4de` directory. These paths refer to the approved release; older preparation candidates remain preserved.

| Location | Contents |
|---|---|
| `data/instruction-study/release-002/cases/` | Exact prompts and allowed inputs for the nine study/instruction combinations |
| `data/instruction-study/release-002/schedule.json` | The 270 identities and fixed randomized execution order |
| `data/instruction-study/release-002/private/` | Evaluator-only original numerical tables, source hashes and pre-run metadata decision ledger |
| `data/instruction-study/qualification-002/` | Executed reference fits, runtime boundary checks, six access checks, two arithmetic integration checks and code-bound seal |
| `runs/instruction-study/primary-001/episodes/` | Original provider responses, actions, tool receipts, programs, fitted objects, tables and final reports |
| `results/instruction-study/inspection-001/` | Separate saved-object inspection and independently fitted numerical checks |
| `results/instruction-study/assessment-001/` | Final per-run checks, numerical comparisons, full joined tables and repeat-pair comparisons |
| `results/instruction-study/independent-review-inputs-001/` | Frozen review packets with anonymous setting identifiers |
| `results/instruction-study/independent-review-001/` | Source-first hypotheses, controlled calculations and independent explanations |
| `build/instruction-study-final-numeric-verification.json` | Independent verification of all 90 publication comparisons using NumPy/SciPy |
| `build/instruction-study-notebooks.json` | Executed notebook hashes, figure checks and preserved previous versions |
| `notebooks/01_agent_analysis.ipynb` | Reliability, design, reporting and repeatability walkthrough |
| `notebooks/02_published_studies.ipynb` | Original publication versus agent values, one section per study |

Read current saved counts without making model calls:

```sh
.venv/bin/python scripts/run_instruction_study.py status
```

The coordinator holds an exclusive experiment lock and a persistent schedule/output binding. A second launcher cannot create a second run of the same identities. Resume the existing run only after the previous coordinator and its child writers have exited:

```sh
.venv/bin/python scripts/run_instruction_study.py run --execute --workers 5
```

Do not remove a `STOP` file placed for a user-requested stop. An internal drain for a documented concurrency change is recorded separately in the implementation ledger. It finishes current episodes before a coordinator restart; it does not reset scientific or formatting budgets.

When every scheduled identity has a terminal receipt, the final assessment executes the saved-object checks and independently recalculates the specified analyses:

```sh
.venv/bin/python scripts/run_instruction_study.py assess --execute
```

Assessment verifies the release, runtime, qualification, run bindings, terminal receipts and reference-table hashes. A missing report or a terminal interface failure remains visible. A valid `finish` action is not automatically a successful DE analysis.

After independent review is complete, build and execute both notebooks:

```sh
.venv/bin/python scripts/run_instruction_study.py notebooks --execute
.venv/bin/jupyter lab notebooks
```

The builder archives the current bytes of both notebooks before replacement. Existing user edits are preserved in `notebooks/archive/`. The notebooks display saved evidence only; rerunning their cells does not call a model. Plotting functions are included in individual figure cells, and PNG/PDF copies are saved under `figures/instruction-study/`.

For an independent numerical check, run `scripts/verify_instruction_results.py` using a Python environment containing NumPy and SciPy. The author's existing `analysis/reanalysis/GSE194273/.venv/bin/python` environment was used for the recorded check. This command reads the original tables and saved final metrics without importing the benchmark's metric implementation.

## What is measured

- A final report, with strict and format-assisted outcomes separate.
- A valid full numerical table linked to a successful program execution.
- Agreement between that table and the actual saved fitted object.
- Preservation of source counts, samples, dependence, model identifiability and the requested contrast. Contrast coding is checked against original sample identities.
- Adherence to the required baseline design in the specific arm. Extra adaptive model dimensions require independent evidence; full rank alone does not establish a justified adjustment.
- BH consistency, gene-level report fidelity and up/down totals, checked against the agent’s own table.
- Fresh DESeq2 replay of the two specified numerical recipes, with normalization recalculated rather than copied from a saved fit.
- Variation across all ten pairs of five repeats, with each study shown separately.

Publication comparisons prioritize direction, signed effect size, raw p and adjusted p. They retain MSE, Pearson r, Spearman rho, exact numeric matches, fixed tolerance ranges, gene coverage and missing values. P-values are compared on both the original scale and the negative-log10 scale. Zeros are reported separately; no arbitrary epsilon makes tiny p-values equal. A high correlation is not numerical equality.

The common DEG rule is adjusted p < 0.05 and absolute unshrunk log2 fold change ≥ 1. Publication-specific rules and stabilized author effects are identified separately. Changes from investigator calculations are not substituted for blind agent outputs.

## Preservation and review

The earlier 780 analyses and stopped prompt-robustness experiment remain unchanged. Their narrower cohorts and metadata are historical evidence, not new controls for this extension.

Prelaunch review identified and corrected source-label reversal, fixed-design adherence, malformed-report handling, evidence binding and inherited normalization issues. The corrected suite passed 277 tests; a separate SciPy check reproduced all 15 study/statistic/scale metric combinations. The live qualification passed for the exact launched code.

The independent scientific reviewer recorded primary-source hypotheses before seeing previous interpretations. Original XLSX tables were parsed independently. Its later publication-informed calculations are separated from the evaluated agent work. The completed review covers all 270 explicit case decisions and 90 covariate outputs. Its handoff manifest binds 404 review artifacts; the review also validated 2,701 copied packet artifacts. The two padded-export cases' model labels were disclosed after all explicit judgments were recorded and before final packaging; that timing and the preserved decision hash are documented. No claim of complete reviewer blinding is made.
