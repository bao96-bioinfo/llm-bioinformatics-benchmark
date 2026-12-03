# Roy/GSE159984 source-aware controls

These are investigator controls, not evaluated-agent performance. All fits used the immutable offline image recorded in execution_provenance.json. R4.5.2, edgeR4.8.2, DESeq2 1.50.2.

Original edgeR: all19,058 original MANE rows and85 donors were supplied. filterByExpr retained15,297 rows, exactly the publication numerical-test membership. The3761 count-only rows remain NA in exported tables. TMM factors and selected genes are fixed across the85-donor edgeR designs.

The reproduced condition-only edgeR fit is close to, but not numerically identical to, the publication: log2FC MSE8.408710738e-11 (maximum absolute difference0.0002518331); raw-p MSE1.244155178e-7 (maximum0.0036516254; median ratio1.00033609); FDR MSE4.626247203e-7 (maximum0.0094636107; median ratio1.00004419). The source software/runtime is not fully pinned, so the small residual disagreement has not been uniquely attributed to software. Both have39 standard-rule DEGs and63 using the publication bulk-Methods rule.

Fixed-input contrasts (standard rule: adjusted p<.05 and |log2FC|>=1):

| Contrast | First DEGs | Second DEGs | Overlap | Comparable decisions |
|---|---:|---:|---:|---:|
| edgeR85: condition vs age/sex | 39 | 43 | 25 | 15297 |
| edgeR84: age/sex vs age/sex/BMI | 37 | 11 | 9 | 15297 |
| Cohort sensitivity:85 vs84 condition-only | 39 | 37 | 36 | 15297 |
| DESeq2 native: condition vs age/sex | 47 | 37 | 22 | 19394 |
| DESeq2 no independent filter | 45 | 37 | 21 | 19776 |
| DESeq2 no replacement/no independent filter | 42 | 37 | 21 | 19685 |

The BMI comparison uses the same84 complete-case donors in both models, the same15,297 features and the same84-donor TMM factors. It does not conflate BMI with removal of the missing-BMI donor. BMI has a different potential causal role from age/sex in this observational diabetes comparison; these controls do not recommend an adjustment set. No verified site covariate was invented.

Effect estimator: fixing original dispersion and model, changing glmFit prior.count from0.125 to0 changed log2FC (MSE1.147265444e-6, maximum0.0263823) but changed neither LRT statistics nor raw-p/FDR (exactly zero difference). One extra standard-rule DEG arises solely from crossing the effect cutoff. Reported edgeR effects are stabilized, so the standard numeric cutoff does not compare two unshrunk estimators.

DESeq2 common filter: count>=10 in>=27 of all85 libraries retained19,845 of39,376 original features. Both designs use identical initial counts and ratio size factors, parametric dispersion fit, Wald test, betaPrior=FALSE, alpha=.05 and Cook filtering. Native minReplicatesForReplace=7 replaces187 cells/140 genes in the condition-only model but none in the continuous-age model. This design-dependent processing is separately examined with replacement disabled in both designs; Cook exclusions still differ and unassessed genes remain unassessed.

Independent filtering: native condition-only q-values cover19,460 genes versus19,845 without independent filtering; age/sex q-values cover19,776, with69 Cook-masked raw p-values. Condition-only standard calls are47 native versus45 without independent filtering. For condition-only, no-independent-filter q-values exactly equal BH using the fixed19,845-feature family because every raw p is available. For age/sex, no-independent-filter BH uses19,776 finite p-values; forcing the fixed19,845-feature family changes q (maximum absolute difference0.0034766735), while retaining37 standard-rule calls. Native adaptive filtering, finite-p BH and fixed-family BH are therefore kept separate.

Original author metadata XLSX and count columns differ in order within ND and T2D, but the58ND/27T2D condition vectors agree. Original condition-only reproduction is unaffected; demographic controls join by sample identifier. The exact order audit and original spreadsheet are under source/.

Interpretation limits: these controls show that changing the model changes conditional numerical associations; they do not establish better validity, donor-population causality, or that demographic omission explains every publication gap. Same-feature DESeq2 versus edgeR also changes normalization, estimation, test and outlier handling. The different83/81/79 residual degrees of freedom and leverage are recorded, all designs full rank. No performance credit is assigned.

All fieldwise MSE, Pearson/Spearman, exact/tolerance, p-ratio and publication-called-subset metrics are in comparisons.json. Fits and native result objects are retained as RDS. An initial post-fit JSON-encoding failure and deterministic rerun are preserved in operational-attempt-001; operational_replay_check.json verifies every pre-existing result table remained byte-identical.
