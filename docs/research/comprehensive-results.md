# Agent DE capability: comprehensive results and publication reconstructions

The two current entry points are the [stability and reliability notebook](../../notebooks/agentic_de_format_recovery.executed.ipynb) and the [published-manuscript reanalysis notebook](../../notebooks/published_manuscript_reanalysis.executed.ipynb). Both are executed, explanatory notebooks. The first preserves the original six evaluation panels and adds complete failure diagnoses, independent numerical checks, ordinary-request agreement and repeatability. The second contains one substantive section for each of the 13 papers, with source/data/code inspection, actual saved agent work, controlled reconstructions, numerical outcomes, figures and attribution.

## Manuscript result 1: agents execute complete, auditable workflows

Across 13 studies, six model/effort settings, two prompt types and five repetitions, the suite contains 780 unique scheduled cases. The original strict interface completed 666 analyses and stopped 114 on extra prose surrounding an otherwise valid JSON action. Format-only continuation recovered all 114: 108 in one round and six in two rounds. These assisted outcomes remain separate from strict-interface reliability; the original 666 completed cases were not rerun.

All 780 final result tables are linked to successful recorded execution: 769 directly through the declared script and 11 through verified driver scripts. Independent recalculation reproduces each table's BH adjustment over its reported adjustment family, and all 780 declared sample sets match the supplied comparison. Inspection of 290 saved DESeqDataSet objects independently confirms their stored counts and samples against those inputs. This is object-level verification of those 290 runs, not an assertion that all 780 scripts were independently replayed.

Reporting deserves its own endpoint. Most strict reporting flags concern unavailable values, conservative decisions, rounding or schema representation. Two explicit substantive mismatches remain: one report's up/down split is wrong despite a correct total, and one unavailable requested result is labeled not supported instead of undetermined. The complete case ledger preserves all flags and reported-versus-computed evidence.

## Manuscript result 2: guidance stabilizes a workflow; ordinary requests need a broader assessment

The main cohort contains 12 new studies and 720 analyses; Wenric's 60 development runs remain separate. Among 360 specified-workflow runs, 358 complete tables match the frozen tolerance and two contain extra wholly unassessed rows while every reference-tested value agrees. The tolerance is 0.5% relative or 0.000001 absolute, not bitwise equality. Original score endpoints are unchanged.

Among 360 ordinary-request runs, 88 complete tables meet the same tolerance and three add only unassessed rows. The other 269 differ in numerical values or gene family. This whole-table comparison alone understates the coherence of their results: median shared-effect direction agreement is 99.864%, median effect-rank correlation is 0.999999, and median full-union DEG Jaccard overlap is 0.875 (range 0.491–1.000). All reference gene identifiers are present in these ordinary tables. All shared finite effects whose reference magnitude is at least one log2 unit agree in direction; adjusted-p-value availability and DEG membership remain separate checks.

Within each study/configuration/prompt, five repeats yield ten pairwise DEG comparisons. We summarize those pairs within study before comparing configurations. For ordinary prompts, the mean of the 12 study-level median overlaps ranges from 0.930 to 0.958 across configurations; the specified-workflow value is 1.000. The 1,560 pair comparisons across all studies are dependent observations, not 1,560 independent experiments. These descriptive results do not establish a monotonic benefit from greater reasoning effort.

The case-by-case audit identifies feature filtering, independent filtering and batch-model choice as the main method differences. Pairing aliases are verified against sample groupings or literal code assignments. All paired studies retain the relevant pairing structure. In GSE254695, 15 ordinary outputs choose donor-only adjustment while 15 ordinary and all 30 specific outputs include batch. Several donor-only agents explicitly inspect the single cross-batch donor and execute batch/drop-donor sensitivities. These are substantive choices to assess, rather than automatic computational failures.

## Manuscript result 3: publication comparisons explain agreement and disagreement

The following reconstructions were performed by the project investigators after the evaluated agent outputs were frozen. They explain agent results; they are not additional measured achievements of the original agents.

| Study | Demonstrated result and implication |
|---|---|
| GSE103001 — Wenric development example | Published normalized counts and arithmetic patient ratios are reconstructed. On a fixed 6,576-gene intersection, replacing arithmetic mean ratios with mean log ratios reduces direction mismatches from 804 to 93. Distinct effect definitions and sparse-pair conditioning explain apparent disagreements. |
| GSE190384 | All 45 deposited RNA libraries are reconstructed with nine verified groups. All 60 agents recover all five named effect directions; TFF3's direction does not imply adjusted significance. Retrieved protein tables are not substituted for a missing full RNA DEG table. |
| GSE200616 | Independent pairwise Wald fits, BH over 36,381 tests across three contrasts, and q<.05 / abs(LFC)>1.5 / baseMean>5 recover exactly 1,320 source-selected genes, with no extras. The written looser cutoffs produce 4,171. Test, adjustment-family and selection descriptions explain the source/agent differences. |
| GSE239853 | Independently reconstructed RPKM effects closely match the source, but source uncertainty strongly follows patient-effect removal followed by unpaired testing. Proper patient adjustment changes TRIM9 q from approximately .03 to .983 under the same family. Exact source-code attribution is inferred, with explicit algebraic limitations and retained symbol/copy exceptions. |
| GSE184233 | Historical edgeR, DESeq2, time adjustment and filtering controls consistently support a modest positive Cldn4 effect. The task's additional abs(LFC)≥1 cutoff explains its not-supported marker label. |
| GSE271603 | Reconstructed paired limma-trend supports all ten named genes. The frozen filter removes Il17f and Csf2; 23/30 ordinary agents retain and support both, whereas 30/30 specific agents leave both unassessed. This is relevant recovery beyond exact reference matching. |
| GSE322686 | All nine mice and the inferred total-count>20 family reproduce the full 17,342-gene source table and all 5,640 q<.05 calls. The maximum absolute q residual is 7.51e-7. Cohort-dependent dispersion chiefly explains the uncertainty shift; HTSeq counters make a much smaller contribution. |
| GSE218522 | All 24 mice, the 19,864-gene total-count>20 family and results(alpha=.1) reproduce published effects and all q<.05/.1 calls. Myh6's significance difference is chiefly due to dispersion estimation across the fitting cohort, with a separate effect-cutoff difference. |
| GSE254695 | Protein-coding restriction sharply improves effect agreement; batch/drop-donor controls explain another part. Of 1,170 published FDR-positive genes, 1,045 fail the benchmark magnitude cutoff. A near-matching 12,935-gene filter is rejected because it omits two published DEGs; original adjustment-family membership remains specifically unresolved. |
| GSE96566 | A fresh source download confirms that all nonzero MI/TAC counts lie on chromosome 8. Nppb and Ctgf are unassessable, not nonsignificant. Original Table S2 remains the requested input for full published-result comparison; separate animals are not substituted. |
| GSE194273 | Conditional execution of the retrieved author paired edgeR procedure with the published family recovers all 162 source FDR<.01 DEGs. Pairing, feature-family and version controls quantify their separate effects. Cebpb direction agrees in all 60 agents; the benchmark magnitude rule explains the marker label. |
| GSE305898 | A reconstructed four-condition LRT plus ashr closely explains source p-values/effects, while the benchmark contrast is kept distinct. Source-family PCA reproduces rounded 31%/12% labels. All 60 agent CD44 effects are positive; four ordinary borderline calls are explained by independent filtering/BH-family choices. |
| GSE240483 | Every one of 373,752 deposited Raw_count cells equals rounded DESeq2-normalized Norm_count. The frozen task used already normalized values. Corrected-input fits for all 60 observed workflows give DEG Jaccard 0.952–1.000 and preserve the Nppa decision. Original marker ANOVA is separately reconstructed across the two time points. |

## Manuscript result 4: reference agreement cannot certify input validity

The GSE240483 normalization finding is a definite benchmark staging defect. GSE96566's deposited chromosome restriction is a definite source/admission limitation. Two additional studies contain HTSeq counter rows; their removal leaves GSE254695's 147 real-gene reference DEGs unchanged and changes one boundary gene in GSE322686. Frozen evaluation scores are preserved, and corrections are presented as diagnostic sensitivities rather than replacement agent successes.

The supported AI claim is therefore conditional and concrete: agents can execute useful DE analyses across the staged settings, analytical guidance improves reproducibility, and ordinary requests can produce coherent alternatives that require method-aware assessment. Source validation, uncertainty interpretation and faithful reporting are separate requirements. The benchmark does not measure autonomous source acquisition or measured human-expert performance, and its post hoc reconstructions should not be attributed to the original evaluated agents.

## Evidence and reproducibility

- `registry/reliability-assessment-001.json`: all 780 cases and all 1,560 repeat pairs, with code/result hashes and diagnoses. Final numerical assessment is `results/capability/reliability-003/assessment.json`; earlier diagnostic iterations are retained.
- `registry/reliability-rds-001.json`: independent inspection of all 381 saved RDS files, including the 290 fitted objects.
- `registry/manuscript_reanalysis/`: 13 portable numerical dossiers; `analysis/reanalysis/`: all executed diagnostic scripts and controlled alternatives.
- `registry/published-reanalysis-notebook-001.json` and `docs/research/manuscript-reanalysis/figures/`: portable evidence/figures for replaying the paper notebook without raw data.
- The original strict/assisted selections, release inputs, prompts, scientific scoring and archived completion receipts are unchanged.
