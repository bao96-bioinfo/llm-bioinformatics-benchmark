# What the completed agents did, and how their results compare with the papers

This is a **post-run audit of all 780 final analyses**, not a replacement for the frozen evaluation. There were 666 completed analyses under the strict interface; 114 additional analyses completed after format-only assistance. No new model calls were made for this audit. The 13 studies comprise 12 new studies (720 runs) and Wenric as a development example (60 runs). There has been no independent human validation.

## What the evidence supports

The agents produced trace-backed analysis artifacts in all 780 cases: 769 directly executed the declared script, and 11 used a recorded driver that generated/sourced the declared script and produced the matching result hash. This verifies recorded execution evidence; it is not an independent replay of all 780 scripts or proof that every analytical choice was correct.

For the 12 main studies, the specified workflow matched all reference-tested numerical results under the frozen tolerance in 360/360 runs. The frozen reference endpoint passed 358/360 because two runs also exported filtered-out genes as explicitly missing rows. Under ordinary instructions, the original endpoint passed 87/360; 88 had a whole result table matching the frozen tolerance and three more preserved all tested numbers while adding missing rows. The extra matching table used documented aliases for the contrast labels. The frozen numerical tolerance is 0.5% relative or 0.000001 absolute, with missing values required to match. This is protocol agreement, not bitwise identity. These distinctions explain strict checker failures without rewriting their scores.

Only six studies supplied matched numerical publication tables; three are complete exported tables and three contain selected genes. Wenric supplies a different fold-change quantity, so only descriptive direction is compared. The other six studies retain limited or unavailable comparisons. A table that we could not retrieve is not assumed absent.

## Publication comparison, study by study

The numerical columns below compare the standardized reference with the paper on exact matched IDs. Every applicable agent output is compared separately in the notebook and saved comparison records. “Direction agreement” means the same sign of log2 fold change among finite matched effects; it does not require the same p-value, significant-gene set or effect magnitude. The comparison is restricted to available rows and is not a whole-paper reproduction.

| Study | Published table coverage | Shared / published rows | Direction agreement | Median absolute log2FC difference |
|---|---|---:|---:|---:|
| [GSE103001](manuscript-audit/GSE103001.md) | selected gene pairs | 6,576 / 15,373 | 87.77% | different estimand |
| [GSE184233](manuscript-audit/GSE184233.md) | named gene | — | unassessed genome-wide | — |
| [GSE190384](manuscript-audit/GSE190384.md) | named gene | — | unassessed genome-wide | — |
| [GSE194273](manuscript-audit/GSE194273.md) | complete tested table | 15,533 / 22,286 | 99.24% | 0.0013 |
| [GSE200616](manuscript-audit/GSE200616.md) | selected DEGs | 924 / 1,320 | 97.94% | 0.0262 |
| [GSE218522](manuscript-audit/GSE218522.md) | complete tested table | 14,390 / 19,864 | 99.85% | 0.0016 |
| [GSE239853](manuscript-audit/GSE239853.md) | selected DEGs | 353 / 467 | 100.00% | 0.0880 |
| [GSE240483](manuscript-audit/GSE240483.md) | expression and ANOVA | — | unassessed genome-wide | — |
| [GSE254695](manuscript-audit/GSE254695.md) | selected DEGs | 1,159 / 1,170 | 100.00% | 0.0076 |
| [GSE271603](manuscript-audit/GSE271603.md) | named gene | — | unassessed genome-wide | — |
| [GSE305898](manuscript-audit/GSE305898.md) | named gene | — | unassessed genome-wide | — |
| [GSE322686](manuscript-audit/GSE322686.md) | complete tested table | 15,658 / 17,342 | 98.39% | 0.0174 |
| [GSE96566](manuscript-audit/GSE96566.md) | unassessed | — | unassessed genome-wide | — |

Each of the 11 assessable prespecified named genes had the published direction in all 60 runs (660/660 direction checks). This is a deliberately narrow, one-gene-per-study check. Five of those genes fail the task’s q<0.05 and |log2FC|>=1 rule in every run, and CD44 fails it in four ordinary runs. Agreement in direction therefore does not mean agreement in DEG classification. Nppb in GSE96566 is unassessable in all 60 runs.

## Why results differ

| Study | Evidence-backed interpretation |
|---|---|
| [GSE103001](manuscript-audit/GSE103001.md) | Published MeanFC averages positive within-patient ratios. Our DESeq2 coefficient estimates a different quantity. Compare descriptive direction only; the paper table covers selected antisense/protein-coding pairs. |
| [GSE184233](manuscript-audit/GSE184233.md) | Original edgeR quasi-likelihood analysis differs from our DESeq2 workflow. Cldn4 direction agrees, but the task magnitude rule does not classify it as DE. Published effect-cutoff wording is ambiguous; no matched full table/code was found. |
| [GSE190384](manuscript-audit/GSE190384.md) | TFF1 direction agrees. Retrieved differential spreadsheets are protein assays, not this RNA contrast. Paper and GEO treatment doses differ, leaving an unresolved source-metadata inconsistency. |
| [GSE194273](manuscript-audit/GSE194273.md) | Original paired edgeR code and full results were recovered. Cebpb points in the same direction, but its magnitude is below our abs(log2FC)>=1 rule. Exact author-input preprocessing is missing. A figure-axis/code label discrepancy concerns reporting, not proof that the DE fit is wrong. |
| [GSE200616](manuscript-audit/GSE200616.md) | The source contrast is reversed relative to our task; its effect was negated once with explicit source evidence. Only a selected published table is available. Filtering/model details remain incomplete. |
| [GSE218522](manuscript-audit/GSE218522.md) | Myh6 effect sizes are very close, but adjusted p-values differ. The original full cohort, DESeq2 version and filtering differ or are underspecified; these are plausible contributors, not individually proven causes. |
| [GSE239853](manuscript-audit/GSE239853.md) | Original patient-adjusted limma and standardized DESeq2 give aligned directions but different magnitudes/q-values. Selected-table rows conflict with the stated effect-size cutoff, and one Excel identifier is date-converted. These establish reporting/data-representation issues, not an incorrect limma fit. |
| [GSE240483](manuscript-audit/GSE240483.md) | The marker source uses both timepoints and an ANOVA main effect; our task uses ZT10-only DESeq2. Source values labelled normalized equal the deposited raw-count file. This is a reporting/deposition ambiguity, not a valid same-test p-value comparison. |
| [GSE254695](manuscript-audit/GSE254695.md) | Original analysis restricts protein-coding genes and uses donor+batch adjustment; ordinary agents sometimes choose donor-only with sensitivity fits. Five HTSeq counters entered all agent/reference fits. Removing them leaves the standardized DEG set unchanged. |
| [GSE271603](manuscript-audit/GSE271603.md) | Original paired limma-trend differs from standardized DESeq2. Ccl5 direction agrees. A single agent misreported its up/down totals despite an unchanged combined total; that is an agent reporting error. |
| [GSE305898](manuscript-audit/GSE305898.md) | The available published table concerns early versus late passage, not doxorubicin. CD44 direction agrees, but exact original doxorubicin design/version and donor-pool mapping remain unresolved. A separate filtered-row serialization issue explains one specified-workflow score failure. |
| [GSE322686](manuscript-audit/GSE322686.md) | Published 30week/10week table is comparable, but original filtering and whether the third time group entered fitting are unknown. Three HTSeq counters entered every agent/reference fit; removing them changes one standardized DEG call. |
| [GSE96566](manuscript-audit/GSE96566.md) | Fresh GEO download confirms that only chromosome 8 has nonzero counts in the deposited MI/TAC matrix. Nppb cannot be assessed. This compromises benchmark admission and transcriptome breadth; it does not establish that the original manuscript used the same damaged matrix. |

### Concrete examples

- **An agent reporting error:** run `6cc652d5c0f00824db8ffcf1` reported 758 up and 648 down. Its saved table contains 819 up and 587 down under the stated rule. The total is 1406 in both cases, so checking only the total would miss the error.
- **A second reporting error:** run `1ab22a64e8f75c7a4f492075` reports `not_supported` for ENSMUSG00000000031.16 although its own available values require `undetermined` under the task rule. The 39 runs that withhold an available effect when q is unavailable, 30 conservative missing-value decisions, two rounding-compatible differences, four text-form settings and one multi-path source field are documented separately. Categories overlap and are not a blanket correctness verdict.
- **Same direction, different threshold:** Cebpb is about −0.579 log2FC in both the original edgeR table and DESeq2 reference. The paper uses FDR<0.01 without a magnitude cutoff; our task additionally requires |log2FC|>=1. Calling this “not supported by the task rule” is not a contradiction of the published decrease.
- **Close effect, different q:** Myh6 is +0.3631 in the paper and +0.3618 in the standardized reference, but q changes from 0.02615 to 0.21717. The paper’s cohort/model/filter/version are not sufficiently specified to isolate one cause. TRIM9 similarly changes from +0.5397, q=0.03021 (limma) to +0.5845, q=0.13965 (DESeq2).
- **A method choice with saved sensitivity evidence:** half of the 30 ordinary GSE254695 runs use donor-only as their declared primary design, whereas the original paper and reference include batch. Some agents explicitly provide both fits. In the diagnostic example selected for the lowest reference direction agreement, adding batch to the same saved analysis changes agreement from 89.77% to 99.86%. This demonstrates a design contribution to the discrepancy; it does not prove that a primary model choice is universally wrong.

### Benchmark and source quality issues

**GSE96566 should not support a genome-wide capability claim in its present form.** A fresh GEO download has the same SHA256 as the original file and nonzero counts only on chromosome 8. The frozen selected data reproduce that anomaly. All 780 outcomes are retained; the notebook separately shows the original 12-study results and an 11-study sensitivity analysis excluding this compromised input. The exclusion is post hoc and is never hidden in the denominator.

**Two inputs contain HTSeq summary counters treated as genes.** Every final agent table retained five fitted counters for GSE254695 or three for GSE322686, as did the frozen references. Four isolated R fits first reproduced both references, then removed only the counters. The 147 standardized DEGs in GSE254695 were unchanged; GSE322686 changed from 2356 to 2357 true-gene DEGs. These are input/reference issues with measured small effects in this diagnostic, not evidence that the agents alone failed.

**Several paper/source reporting inconsistencies are directly documented**, including a selected table whose rows violate a stated effect cutoff, a figure axis labelled FDR while linked code plots PValue, and expression values called normalized that match the deposited raw-count matrix. We have not established that any original paper’s DE computation was wrong. Exact original code, input and historical environment would be needed for stronger attribution.

## Original code: what was actually recovered

The exact paired Selp edgeR script for GSE194273 was retrieved and inspected at a fixed Git revision. It uses TMM normalization, a paired design, robust dispersion estimation and a likelihood-ratio test. The agents instead execute the standardized DESeq2 Wald workflow. The author’s required preannotated input file and upstream feature selection were not available, so the original script was **not executed or claimed reproduced**. Other retrieved repositories concern upstream processing, single-cell/spatial analysis, or different contrasts; those are not presented as recovered bulk DEG code.

Each study dossier records public URLs, downloaded-file hashes, code revisions, table orientation, searches performed and unresolved inputs. No authors were contacted.

## What this means for the agentic-AI paper

The strongest supported claim is that explicit analytical instructions make the agents reproduce a specified executable DE workflow very consistently, while ordinary instructions expose differences in modeling and filtering decisions. Matched published effects generally have high directional agreement, but this does not establish identical DEGs, equal p-values, biological truth, or complete replication of all 13 papers. Reliability should be shown as separate execution, numerical, reporting, method-choice and source-quality checks.

Before manuscript submission, correct the counter-bearing inputs, resolve or replace the chromosome-restricted study, and prospectively evaluate corrected tasks without mixing them into the existing frozen run. Retain this audit as the transparent explanation of what changed. Broader claims about choosing the scientifically best workflow still require an independent method review or stronger prespecified computational adjudication.

## Open the procedure and evidence

- [Executed walkthrough notebook](../../notebooks/agentic_de_audit.executed.ipynb) and [editable notebook](../../notebooks/agentic_de_audit.ipynb). Each panel explains the calculation, denominator, axes and limits before plotting.
- [Portable audit snapshot](../../registry/full-results-audit-003.json), including all 780 identities and compact per-run metrics.
- Local detailed records: `results/capability/audit-003/runs/`; publication comparison: `results/capability/audit-003/publication-002`; counter-removal fits: `results/capability/audit-003/staging-sensitivity-001/`.
- Rebuild source comparisons with `scripts/compare_manuscripts.py` into a new output directory. Build the snapshot/report with `scripts/summarize_manuscript_audit.py --publication <that directory>`, then the notebook with `scripts/build_audit_notebook.py`. This performs no model calls.

The user’s existing recovery notebook and all frozen prompts, source code, inputs, selections and original scores were preserved. Cumulative timing sums recorded attempt intervals; one interrupted segment has no usable duration and remains missing rather than being imputed.
