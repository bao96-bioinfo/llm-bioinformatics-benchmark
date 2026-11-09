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

The independent scientific reviewer recorded primary-source hypotheses before seeing previous interpretations. Original XLSX tables were parsed independently. Its later publication-informed calculations are separated from the evaluated agent work. The review covers actual new outputs as they arrive and must document final identity coverage before the notebooks are considered complete.
