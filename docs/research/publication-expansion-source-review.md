# Independent source review of the ten-publication expansion

The source review completed on 11 November 2026 before the evaluated episodes. All ten current packets passed the final source-to-packet audit. The reviewer checked 3,498,814 count cells and 851,685 publication numerical cells, including matching missingness, across 283,895 publication rows. There were no numerical differences. These are data-conversion checks, not differential-expression fits or evidence of evaluated-agent performance.

The authoritative review receipt is [source_review_receipt.json](../../results/publication-expansion/source-review-001/source_review_receipt.json). It records the current packet hashes, initial-review hashes and final-audit hashes. Per-study `initial.json` files preserve the first source-based interpretation; `final_packet_audit.json` files record subsequent source checks and resolutions. The reviewer did not read scout narrative reports, execute scientific models or modify source packets. During review, investigators sent operational readiness messages and some cohort/settings context; this exposure is disclosed in the initial records. No investigator explanation of an evaluated numerical discrepancy was supplied, and no evaluated outputs existed during this review.

| Study | Reviewed count input | Original publication rows retained | Main source qualification |
| --- | --- | ---: | --- |
| GSE153097 | 34,755 features, 12 mice | 13,810 | Four sham, four PPE week 1, four PPE week 2. Target is PPE week 1/sham. Source explicitly gives sham harvest at seven days. Original fitting cohort unknown. |
| GSE189104 | 52,649 features, 10 libraries | 52,649 | Prespecified CTRL/IFNg subset of the original 20-library study. Selected GSM mappings are explicit; donor sharing is unknown. Original effect is CTRL/IFNg. |
| GSE152237 | 27,179 features, 6 mice | 27,179 | Three individual mice per group, exact raw-file/GSM mapping, unique Entrez keys. |
| GSE119549 | 13,212 features, 9 libraries | 29,994 | Count input is the author-exported finite-adjusted-p family. Full publication table is retained, including additional raw-p rows without available counts. Original count-column IDs retained because the per-replicate GSM crosswalk is unavailable. |
| GSE136630 | 26,334 features, 12 tissues | 17,319 | Five genuine patient pairs plus two tumor-only patients. All specimens retained. Source explicitly describes shrunken effects. |
| GSE138419 | 24,940 features, 6 mice | 24,940 | Chow comparison has three mice per genotype. AMLN has only two controls and is excluded. Source p=1 placeholders remain unchanged. |
| CKD_SKELETAL_2026 | 31,148 features, 19 people | 31,148 | Ten CKD and nine healthy controls. Author GitHub workbook identity verified. Matching IDs unavailable; biopsy method is confounded with condition. |
| GSE189600 | 54,446 features, 6 mice | 16,977 | Three bulk-liver libraries per AAV intervention. Unique reference-based symbol mapping for 16,856 rows; 121 unresolved or ambiguous source rows retained. |
| GSE314128 | 61,860 features, 9 cultures | 14,478 | Three cultures per condition; all nine libraries retained. Donor independence and experimental blocks unavailable. |
| GSE193544 | 55,401 features, 6 mice | 55,401 | Three biological replicates per genotype. Versioned Ensembl IDs and the permuted N2196–N2201 sample columns map exactly. |

## Corrections and resolved concerns

The first GSE119549 packet used the 13,212-row comparison sheet. Independent inspection found a 29,994-row original master table, including 6,723 additional rows with finite raw p-values but missing adjusted p-values. The staging agent restored the full master result table. All common original effects and p-values match exactly. Counts remain available only for the smaller family; those missing count observations must remain unassessed in numerical comparisons. This limitation was explicitly accepted before evaluated calls.

The CKD workbook has 22 Excel date-formatted cells in the `gene_name` column. Their serial values had been exported as gene symbols. The staging agent changed these names to unavailable, preserving Ensembl IDs and original source cell coordinates, numeric serials, XML types, styles, format IDs and workbook hash in `annotation_unavailable.tsv`. The reviewer independently checked all 22 against the original workbook XML. Counts, publication statistics and sample data were unchanged.

The initial GSE189104 scan did not include the `Sample_description` field. Reading that additional original field resolved the tentative GSM mapping concern for all ten selected CTRL/IFNg samples. Group mapping is also independently verified by exact aggregate sums for every source gene. Descriptions in unused treatment groups contain errors; no corrections or donor-pair assumptions were invented. The parent explicitly retained the ten-library target cohort before calls. A later publication-informed 20-versus-10 diagnostic is distinct from the blind analysis.

GSE189104 annotations match the original differential-expression table. Some source strings, including `Mar-01` and `Mar-02`, are visibly corrupted or ambiguous. They are unvalidated source names; unique Ensembl IDs remain the comparison keys. GSE189600 mapping was independently reconstructed from GRCm38 release 102 gene annotation with R syntactic-name normalization. All staged assignments and candidate sets agree; ambiguous suffixes were not guessed.

The CKD source biopsy paragraph clarifies that individual stored samples were selected as matched pairs, correcting the initial review's narrower description of demographic matching. The matching IDs are unavailable, so pairs cannot be reconstructed. The public biopsy-method field is supported by the source and is completely confounded with condition.

## Publication estimators, rules and coverage

GSE136630 explicitly reports shrunken log fold changes. Its original `Significant` labels are preserved separately: 2,094 Up, 2,409 Down and 12,816 Not Signif. These labels differ from the benchmark rule for 1,023 genes. The original decision threshold remains unknown; unavailable supplementary downloads do not justify guessing it. A benchmark cutoff applied to this table is a cutoff on stabilized source effects, not on an unshrunk estimator.

Shrinkage status remains undocumented for the other nine sources. A DESeq2 package label or a Wald-statistic column alone does not prove an unshrunk effect estimate. GSE193544 explicitly disabled outlier filtering and independent filtering in its original Galaxy analysis. Those original choices belong only in evaluator evidence and later diagnostics.

The original GSE152237 general RNA-seq rule is adjusted p < .05 and absolute LFC >= 1; its Figure 3C heatmap uses 1.5. GSE189600 Figure 5B uses adjusted p < .1 and absolute LFC > .5. GSE138419 methods specify adjusted p .05 and LFC .585, corresponding to 1.5-fold. GSE314128 uses adjusted p < .05 alone. CKD uses adjusted p < .05 and absolute LFC >= 1. GSE189104 main text and figure legends differ at equality boundaries, which is documented. General gene-level rules remain unknown for GSE153097, GSE119549, GSE136630 and GSE193544; context-specific pathway rules are not substituted.

GSE314128's complete available contact/monolayer result export has 14,478 genes, whereas its normalized-expression table has 17,136. Original statistics for the additional 2,658 genes are unavailable. Likewise, the CKD manuscript mentions 14,506 tested genes while its author workbook contains 31,148 exported rows. Full exported tables are preserved; neither discrepancy establishes that every exported row represents an independent finite statistical test. GSE138419 has 7,271 all-zero features with missing effects and source p=adjusted p=1, all retained unchanged. Exact zero p-values in other sources are also retained.

## Blind-input boundary and reproducibility

Sample mapping, biological replication, pairing and available biological attributes were checked against original GEO records and paper methods. Public sample tables and metadata dictionaries contain no original DESeq2 settings, result values or reviewer conclusions in the audited files. Original papers, full GEO processing descriptions, publication tables, provenance maps and these review files remain evaluator-only. The review does not certify a future release's access controls; the release builder must maintain this separation.

The audit program is [final_packet_audit.py](../../results/publication-expansion/source-review-001/final_packet_audit.py). It reconstructs each packet from original sources, checks every selected count and original result value, audits annotations and identifier mappings, and records current hashes. Earlier descriptive checks are retained alongside it. No scientific differential-expression model was run by the reviewer. Later disagreement investigations must retain these initial records and keep controlled publication-informed calculations separate from the evaluated agents' publication-blind outputs.
