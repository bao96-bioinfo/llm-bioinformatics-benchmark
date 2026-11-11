# AI4DE

**Agentic AI for differential-expression analysis, evaluated through executed workflows and comparison with published numerical results.** The studies demonstrate agent capability; new biological discoveries are not the central contribution.

## Ten additional publication comparisons

Notebook02 now includes **ten new publications**, each analyzed once by **Claude Opus 5.5 xhigh with the specific-plus-covariate request**. All ten produced independently checked, reproducible DEG tables. Four reports finished without formatting assistance; six required one format-only reminder. The evaluated agents could not access the publication methods, result tables or author code.

The extension adds twenty figures and a separate investigation for every study. It compares effect sizes, raw p-values and adjusted p-values, then explains differences through controlled changes to sample inclusion, patient adjustment, normalization, gene filtering and effect-size estimation. Some reconstructions closely recover the deposited numbers; others retain substantial unexplained differences or unavailable count rows. Publication-informed calculations never replace the original agent outputs. See the [results and evidence guide](docs/research/publication-expansion.md) and [completion record](registry/publication-expansion-completion-001.json).

The original Notebook02 sections remain intact, and Notebook01 is unchanged. This one-run extension is separate from the repeated multi-model studies below.

## Current study

The approved three-study comparison is complete: **270 fresh analyses**, comprising three studies × three instructions × six model/effort settings × five repeats. All 270 returned executed numerical tables and passed the source-count, cohort/model-structure, BH-adjustment and checked-reporting tests. There were 252 strict-interface reports and 18 reports completed after one format-only reminder. This experiment and its publication comparisons have 35 explained figures across the two notebooks, followed by the six robustness figures described below. See the [three-study guide](docs/research/three-instruction-study.md) for detailed counts, evidence and commands.

The [completion record](registry/instruction-study-completion-001.json) preserves that release's counts, notebook versions and evidence hashes. Both notebooks executed without cell errors in that release; its 284 software tests and 450 independent numerical comparisons passed.

Two exports added all-missing rows, so strict table-shape/replay checks retain those failures despite unchanged fitted values. Independent review also records one incomplete metadata inventory, two overstated covariate explanations and four coding errors corrected during execution. These findings are explained individually. The covariate instructions produced explicit audits but did not improve the primary DEG sets over the specific instructions in these three settings.

The three instructions are:

- **General:** choose and execute a DESeq2 analysis from the supplied counts and metadata.
- **Specific:** follow a fixed statistical design and numerical recipe.
- **Specific + covariate review:** use the same numerical recipe, critically review the metadata, and retain or revise the primary design with a documented justification.

The settings are GPT-6.1 Sol and Claude Opus 5.5, each at low, medium and xhigh reasoning effort. The selected studies have full original published result tables: GSE194273, GSE322686 and GSE218522. Their complete fitting cohorts contain 8 paired libraries, 9 independent mice and 24 independent mice, respectively. All instruction arms receive identical input bytes within a study. The evaluated agents receive no publication methods, author code, published numbers or earlier investigator interpretations.

The **90 specific-plus-covariate outputs are reused** for publication comparison. We compare signed effects, raw p-values and adjusted p-values using MSE, Pearson correlation, Spearman correlation, exact matches, tolerance ranges and explicit gene coverage. P-values are compared on both the original and negative-log10 scales. DEG conclusions are compared separately under a common rule and each publication’s original rule.

A separate AI review agent investigates numerical gaps using source data, available author code and controlled calculations. It records primary-source findings before reading earlier interpretations. Publication-informed diagnostic calculations remain separate from the original blind outputs. Scripted references and AI review are not measured human performance.

## Completed prompt-robustness experiment

The resumed GSE194273 experiment contains **396 analyses**: 22 conditions × general/specific/specific-plus-covariate instructions × six model settings × **one repeat**. All 396 returned reports: 364 without formatting help and 32 after format-only reminders. No terminal format failures, turn-limit failures or interruptions remain. The original 83 completed results and 12 opening histories were preserved.

Independent execution review verified all 396 numerical tables. The unchanged automatic checker recognized 394; two agents executed their analysis through a repair script, which the checker did not follow. All 396 saved tables were exactly reproduced by controlled calculations once the actual filtering, fitting orientation and input ordering were matched. Detailed instructions and detailed instructions plus covariate review each preserved the same 31-DEG set across all 132 analyses. General requests produced 24–38 DEGs through differing analysis choices.

The investigation also found four omitted gene names in one report and one incorrect secondary covariate-estimability statement. Both primary numerical tables were correct. Missing-value labels, withheld structured effects and rounding losses remain separately documented; the raw report-check score was not replaced by a new blanket success rate. These one-repeat observations do not establish a universal model ranking or a benefit from covariate review when the supplied paired model was already appropriate.

Notebook 01 contains six additional figures and the investigation. The [robustness guide](docs/research/running-robustness-covariate-extension.md) maps the immutable evidence and rebuild command; the [delivery record](registry/robustness-covariate-completion-001.json) binds this extension separately from the earlier study.

## Read the two notebooks

1. [01_agent_analysis.ipynb](notebooks/01_agent_analysis.ipynb): how the agents analyze data, what each reliability check means, where disagreements arise, and how results vary across repeated requests.
2. [02_published_studies.ipynb](notebooks/02_published_studies.ipynb): one section per eligible study, with original and agent values side by side, full numerical summaries and controlled explanations of differences.

Each figure has the experiment design before it and an explanation of its axes, marks, denominator and observed result afterward. Exact prompts, programs and model/tool exchanges are available in expandable sections. The [notebook guide](notebooks/README.md) gives the reading order and launch command. Earlier versions are retained in [notebooks/archive/](notebooks/archive/).

From this project directory:

```sh
.venv/bin/jupyter lab notebooks/01_agent_analysis.ipynb
```

Saved notebook outputs can be read without rerunning the experiment. Replaying cells reads saved evidence and redraws figures; it makes no model calls. The complete local evidence directories are required for replay. Large raw data, model runs and derived numerical tables are excluded from Git.

Read current run status without launching evaluation workers:

```sh
.venv/bin/python scripts/run_instruction_study.py status
```

The [study guide](docs/research/three-instruction-study.md) documents qualification, controlled execution, numerical assessment and notebook regeneration. The [approved design](docs/superpowers/specs/2026-11-08-three-instruction-numerical-comparison-design.md), [protocol](configs/instruction_study.json) and [project requirements](AGENTS.md) define the scope. Providers remain extensible; see [adding models](docs/research/adding-models.md).

## Earlier experiments

The earlier **780-case study** covered 13 studies, two instructions, six settings and five repeats. It produced 666 strict-interface reports and 114 format failures. A separately recorded format-only continuation recovered all 114, giving 780 final reports. A final report is not the same as a verified numerical analysis. Its [completion record](registry/format-recovery-completion-001.json), [full audit](docs/research/full-results-audit-003.md), [detailed findings](docs/research/comprehensive-results.md) and [original publication-source search](docs/research/original-publication-results.md) remain available.

The fresh three-study instruction comparison uses corrected, complete cohorts and curated metadata. Historical model outputs were not reused as new controls for that experiment. The prompt-variation experiment was subsequently resumed at the user's request and extended as described above; it retains its original inputs and completed observations.

External analyst recruitment and the earlier human-supervision workflow remain optional extensions. The [analyst brief](docs/research/analyst-brief.md) and [coordinator workflow](docs/research/coordinator-workflow.md) describe them; they are not prerequisites for this approved computational study.

## Repository map

| Directory | Contents |
|---|---|
| `scripts/instruction_study/` | Versioned inputs, release, qualification, execution, assessment and notebook functions |
| `scripts/publication_expansion/`, `analysis/publication-expansion/` | Ten additional Opus analyses, publication comparisons and independent controlled investigations |
| `prompts/instruction_study/`, `configs/instruction_study.json` | Exact three-instruction texts and protocol |
| `analysis/independent_review/instruction_v2/` | Separate source audits and diagnostic calculations |
| `src/ai4de/` | Shared providers, bounded tools, runtime and artifact utilities |
| `notebooks/` | Two reader-facing notebooks; older versions in `archive/` |
| `docs/`, `registry/` | Research designs, guides and historical records |
| `tests/` | Software fixtures; never scientific observations |
| `data/`, `runs/`, `results/`, `figures/` | Local frozen inputs, actual model runs and derived evidence |

The GitHub repository retains [main](https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark/tree/main) for the project, [archive](https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark/tree/archive) for the original explorations, and [analyst-request](https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark/tree/analyst-request) for the optional analyst toolkit. Earlier release records apply to their recorded commits.
