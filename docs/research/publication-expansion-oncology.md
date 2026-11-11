# Publication expansion: oncology and noninfectious inflammation

Screening date: 2026-11-11. Source packets are in `data/publication-expansion/screening-oncology-001/<GSE>/`. These are prospective availability selections; no evaluated model calls, differential-expression fits, or favorable-outcome selection were performed. The parent experiment owns release and evaluation. Independent source review is recorded separately by `expansion_source_review`.

Every packet contains original files, `counts.tsv`, `samples.tsv`, `annotation.tsv`, `publication.tsv`, `spec.json`, `conversion_mapping.json`, `verification.json`, and `sha256.json`. Count values are exact nonnegative integers. Publication values and missing values are preserved, with no effect-sign inversion. `feature_id` is the authoritative join key. Public metadata carries biology and documented sample structure; methods, statistical settings, source results, and code references remain private.

| Study | Contrast, numerator / denominator | Samples | Count genes | Full publication rows | Nonmissing LFC / p / adjusted p |
|---|---|---:|---:|---:|---:|
| GSE153097 | PPE at one week / saline at one week | 4 + 4, plus 4 PPE at two weeks | 34,755 | 13,810 | 13,810 / 13,810 / 13,810 |
| GSE189104 | CTRL / IFNγ | 5 + 5 | 52,649 | 52,649 | 22,114 / 22,110 / 14,159 |
| GSE152237 | CASTAT5 / empty vector | 3 + 3 | 27,179 | 27,179 | 18,360 / 18,360 / 15,931 |
| GSE119549 | six-hour bypass graft / normal vein | 5 + 4 | 13,212 | 29,994 | 22,038 / 19,935 / 13,212 |
| GSE136630 | colorectal tumor / adjacent normal | 7 + 5 | 26,334 | 17,319 | 17,319 / 17,319 / 17,319 |

All five packets pass `publication_expansion.release.validate_packet` after staging. This is a structural check, distinct from source review. GSE119549 has partial count coverage and requires that explicit limitation to remain visible; its publication table is complete. The other four cover every published feature in their count matrices. All publication tables include nonsignificant rows; GSE189104, GSE152237 and GSE119549 also preserve missing statistics.

Prospective selection decision, recorded before any evaluated model calls: the parent accepted GSE119549 with the corrected 29,994-row full publication reference and explicit 13,212-gene deposited count universe. Its unavailable counts are a source limitation, not agent failure. The downstream comparison must report total publication, count, shared, and missing raw-p coverage separately. Missing genes are never filled with zeros or reconstructed.

## Reproduce staging

Versioned conversion code: `scripts/publication_expansion/staging_oncology.py`. It finds the repository root relative to its own path and reads the packet originals; it does not download data or fit a model. Original downloaded files must be restored at the paths in the packet manifests before running it. Per-GSM raw files are unpacked from the corresponding original GEO `RAW.tar` without numerical conversion.

The actual isolated interpreter was `data/publication-expansion/screening-oncology-001/.venv/bin/python`, Python 3.13.13 packaged by Anaconda (Clang 20.1.8). Conversion dependencies were pandas 3.1.1, numpy 2.5.4, xlrd 2.0.2 and openpyxl 3.1.5. Acquisition additionally used requests 2.34.2, beautifulsoup4 4.15.0 and lxml 6.1.3. The project `.venv` and pinned R runtime were not modified.

An optional isolated environment can be created with Python 3.13.13 and these exact versions:

```sh
python3.13 -m venv data/publication-expansion/screening-oncology-001/.venv
data/publication-expansion/screening-oncology-001/.venv/bin/python -m pip install pandas==3.1.1 numpy==2.5.4 xlrd==2.0.2 openpyxl==3.1.5 requests==2.34.2 beautifulsoup4==4.15.0 lxml==6.1.3
data/publication-expansion/screening-oncology-001/.venv/bin/python scripts/publication_expansion/staging_oncology.py
PYTHONPATH=src:scripts .venv/bin/python -c 'from publication_expansion.release import validate_packet; validate_packet("data/publication-expansion/screening-oncology-001/GSE136630")'
```

Pass one or more GEO IDs to restage only selected cases. `sha256.json` records each preserved source and staged file's byte count and SHA-256. `source_downloads.tsv` lists required source URLs, local names and hashes; its contents and the full hash inventory belong to each packet. `conversion_mapping.json` records original fields and exact sample mappings. No integer rounding, averaging, imputation, or count reconstruction from normalized values occurs.

## GSE153097

**Paper:** *Parallel Murine and Human Aortic Wall Genomics Reveals Metabolic Reprogramming as Key Driver of Abdominal Aortic Aneurysm Progression*. JAHA 2021, DOI [10.1161/JAHA.120.020231](https://doi.org/10.1161/JAHA.120.020231), PMID 34420357. [Primary full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC8649280/); [GEO](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE153097).

Sources: `GSE153097_raw_counts.csv.gz` contains `Geneid` and 12 original sample columns. `GSE153097_DE_week1.csv.gz` contains the RefSeq row identifier, `log2FC`, `pvalue` and `padj`. The deposited two-week result file is preserved but not selected. [Raw counts](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE153nnn/GSE153097/suppl/GSE153097_raw_counts.csv.gz); [one-week results](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE153nnn/GSE153097/suppl/GSE153097_DE_week1.csv.gz).

Exact mappings are `Sham_1`–`Sham_4` → GSM4634048–GSM4634051, `PPE_week1_1`–`PPE_week1_4` → GSM4634052–GSM4634055, and `PPE_week2_1`–`PPE_week2_4` → GSM4634056–GSM4634059, independently matched to the exact GEO sample titles. Four separate mice per group; `~ condition`, unpaired. All 12 same-assay samples are retained for fitting, with third condition `PPE_2weeks`; the requested contrast remains `PPE_1week / saline`. This prospective cohort decision follows the supplied-experiment policy, without assuming the original paper's unknown fitting cohort. All count genes remain; the full source result has 13,810 rows with p and adjusted p extending to 0.999981184. Gene symbols for the complete RefSeq count universe are unavailable and remain `NA`.

Public biological information comes from GEO: male C57BL/6J mice, aorta, saline/PPE, one- or two-week sampling, and age 10 weeks at experiment start from the growth protocol. The treatment protocol explicitly states collection after seven days for saline and PPE-week1, and after 14 days for PPE-week2; saline timing is not inferred. Individual mouse identities beyond GSM, sample-specific batch and exact age variation are unavailable. No covariate measurements were imported from the paper.

Original method reference: **Methods → Transcriptomic Profiling**, in the full text retained as `paper.xml`: mm10 alignment with segemehl, RefSeq annotation, featureCounts and DESeq2. Exact DESeq2 version, original code, filtering settings and shrinkage status were not located. No explicit original gene-level DEG threshold was established; pathway-level criteria are not substituted. The published signed LFC remains as reported.

## GSE189104

**Paper:** *Extracellular nicotinamide phosphoribosyltransferase boosts IFNγ-induced macrophage polarization independently of TLR4*. iScience 2022, DOI [10.1016/j.isci.2022.104147](https://doi.org/10.1016/j.isci.2022.104147), PMID 35402885. [Primary full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC8990213/); [GEO](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE189104).

Sources: `GSE189104_summary_sum.tsv.gz` and `GSE189104_de_summary.tsv.gz`, each 52,649 rows and 65 columns with a two-row header. The 20 original raw-count columns are identical across both files. [Count source](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE189nnn/GSE189104/suppl/GSE189104_summary_sum.tsv.gz); [full results](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE189nnn/GSE189104/suppl/GSE189104_de_summary.tsv.gz).

Selected count labels `1_1`–`5_1` map exactly to CTRL GSM5694593–GSM5694597; `1_2`–`5_2` map to IFNγ GSM5694598–GSM5694602. Each selected GSM's `Sample_description` explicitly gives the original count-column label. Independent review also checked all group sums. Later eNAMPT and combined-treatment sample descriptions have inconsistent labels; these mapping ambiguities justify the predeclared ten-sample target cohort. The other groups are not silently reassigned to inferred metadata. Numeric prefixes do not establish shared donors or pairing. Five biological samples per group; `~ condition`, unpaired; donor relationships remain unknown.

The selected `CTRL__VERSUS__IFNg` block reports CTRL / IFNγ and is retained with this direction. Publication field positions, zero based, are 0 for feature ID, 30 for LFC, 33 for p, 34 for adjusted p. All 52,649 rows remain, including missing statistics and zero-count genes. Maximum p and adjusted p are 0.999972352. Annotation uses the deposited `Name` field of **de_summary**, not the raw summary; 18 display names differ between sources. Several source names have spreadsheet corruption, such as Mar-01/Mar-02. They are preserved as original display strings, not validated modern symbols; Ensembl IDs are authoritative.

Public biological metadata comes from GEO: C57BL6 wild-type peritoneal exudate cells, agent/group, four-hour treatment, IFNγ 200 U/mL (control 0), and 24-hour culture before stimulation. Sample-specific donor, sex, age and batch are unavailable. No biological covariate measurements were imported from the paper.

Original method references: **STAR Methods → RNA sequencing and data analysis**, and **Data and code availability**, retained in `paper.xml`. DESeq2 uses featureCounts output; GEO specifies ContextMap2.7.9, mm9 and GENCODE27. The paper explicitly states no original code is reported. Exact DESeq2 settings and shrinkage status are unspecified. Main Results says at least 1 for LFC whereas Figure 2 uses >1; the staged rule records the strict legend boundary with this textual ambiguity. Methods says FDR <0.05 whereas the figure uses ≤0.05. This ambiguity remains private and documented.

## GSE152237

**Paper:** *Persistent STAT5 activation reprograms the epigenetic landscape in CD4+ T cells to drive polyfunctionality and antitumor immunity*. Science Immunology 2020, DOI [10.1126/sciimmunol.aba5962](https://doi.org/10.1126/sciimmunol.aba5962), PMID 33127608. [Primary full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC8265158/); [GEO](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE152237).

Sources: `GSE152237_RAW.tar`, containing six per-GSM `*.counts.txt.gz` files, and `GSE152237_DESeq2_results_normalized_count_table.csv.gz`. [Raw archive](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE152nnn/GSE152237/suppl/GSE152237_RAW.tar); [full results](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE152nnn/GSE152237/suppl/GSE152237_DESeq2_results_normalized_count_table.csv.gz). Counts are taken from the original integer files, never from normalized expression columns in the results.

Exact per-file GSM mapping gives empty-vector GSM4609795–GSM4609797 and CASTAT5 GSM4609798–GSM4609800. Three separate mouse-derived bulk samples per group, explicitly distinguished from pooled single-cell and some ATAC experiments in the paper. `~ condition`, unpaired. All 27,179 unique Entrez IDs remain in both counts and results. Publication columns are `ENTREZID`, `log2.FC.`, `P.value`, `P.adj`; 8,819 raw p-values and 11,248 adjusted p-values are missing and preserved. Source annotation is `SYMBOL`; missing Ensembl IDs do not affect Entrez joins.

GEO supplies strain BALB/c, sorted CD4+ Thy1.1+ donor T cells, spleen, construct, the A20HA tumor model, cyclophosphamide conditioning at 150 mg/kg one day before transfer, 100,000 transferred cells, and the 6.5-TCR Tg donor model. **One public biological field derives from the paper:** `collection_days_after_transfer=10`, explicitly described in **Materials and Methods → Cell preparations for next-generation sequencing** for the bulk samples. This section also confirms separate mice as biological replicates. Sample-specific sex, age, batch and recipient identity beyond GSM are unavailable; age at purchase described elsewhere is not treated as sample collection age.

Original statistical method reference: **Materials and Methods → RNAseq library preparation, sequencing and analysis**, retained as `paper.source_utf8.bioc.xml` and `paper.bioc.xml`. The fresh UTF-8 source avoids character encoding artifacts in the earlier text copy. Paper methods describe mm10/HISAT2, featureCounts 1.6.3, and Galaxy DESeq2 wrapper 2.11.40.6; GEO specifies DESeq2 1.18.1 / wrapper 2.11.40.2. This version discrepancy remains explicit; original Galaxy history/code was not located. **Results → CASTAT5 drives genome-wide transcriptional and epigenetic remodeling in CD4+ T cells** specifies absolute log2FC ≥1 and adjusted p <0.05 globally. A 1.5 threshold for a particular heatmap is not the global DEG rule. Shrinkage status is unspecified.

## GSE119549

**Paper:** *Hypoxia/reperfusion predisposes to atherosclerosis*. PLoS One 2018, DOI [10.1371/journal.pone.0205067](https://doi.org/10.1371/journal.pone.0205067), PMID 30289932. [Primary full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC6173417/); [GEO](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE119549).

Sources: raw integers are embedded in `GSE119549_control_6hr_all.xls.gz`, sheet `control_6hr_all`; the full numerical reference is **`GSE119549_all_comparisons_w_control.xls.gz`, sheet `master`**. [Count-containing comparison export](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE119nnn/GSE119549/suppl/GSE119549_control_6hr_all.xls.gz); [master publication table](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE119nnn/GSE119549/suppl/GSE119549_all_comparisons_w_control.xls.gz). Other deposited pairwise workbooks are retained as source audit evidence.

Important source correction: the comparison export's 13,212 rows are exactly the finite-adjusted-p subset of the 29,994-row master table. The master includes 6,723 additional finite raw-p rows absent from the count source. Staging therefore retains all 29,994 master rows, including missingness, and only the available 13,212 raw-count rows. The absent 16,782 rows must remain unavailable for reproduction, not negatives or zeros. This is a constrained author-deposited count universe, not an unfiltered gene universe. Publication field names are `6hr_vs_ctrl_log2FoldChange`, `6hr_vs_ctrl_pvalue`, `6hr_vs_ctrl_padj`; their values match the comparison export exactly on common RefSeq IDs. RefSeq joins avoid a conflicting Entrez annotation for Sept1 between original workbooks.

Sample IDs are the original count labels `control_1`–`control_4`, `X6hr_1`–`X6hr_5`; original fields end in `_raw_counts`. Individual GSM correspondence is unknown and is not invented. GEO's control group consists of GSM3377398–GSM3377401; the six-hour graft group consists of GSM3377406–GSM3377410. All attached metadata is identical across every GSM in the relevant group and can be attributed without asserting replicate order. Four normal-vein specimens and five six-hour graft specimens; `~ condition`, unpaired. The paper's surgical method uses a donor vena cava for each graft; cross-specimen shared-donor relationships are not documented.

Public biological metadata comes from GEO: male C57BL/6J, 10–12 weeks old, vena cava/control or bypass graft, and perfusion time. No additional measured covariate was taken from the paper. Missing individual donor/recipient IDs and exact GSM correspondence remain explicit. Public dictionary includes: “All rows available in the deposited count source; genes absent from that source cannot be analyzed.”

Original method references: **Materials and methods → mRNA expression** and **Bypass grafting, carotid artery mobilization and transient ligation procedures**, retained in `paper.xml`. GSNAP 2013-05-09 maps to mm9; HTSeq-count 0.5.4p3 produces raw counts, DESeq2 1.14.1 supplies statistics. Source code and an explicit genome-wide gene DEG rule were not located. Pathway GSEA thresholds are not substituted. Shrinkage status is unspecified.

## GSE136630

**Paper:** *Chromatin state dynamics confers specific therapeutic strategies in enhancer subtypes of colorectal cancer*. Gut 2022 (online 2021), DOI [10.1136/gutjnl-2020-322835](https://doi.org/10.1136/gutjnl-2020-322835), PMID 34059508. [Primary full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC8745382/); [GEO RNA-seq subseries](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE136630), part of GSE136889.

Sources: `GSE136630_RAW.tar` contains 12 per-GSM `ReadsPerGene.out.tab.gz` files; `GSE136630_DEGs_CRCT-Normal_All.txt.gz` contains the complete result. [Raw archive](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE136nnn/GSE136630/suppl/GSE136630_RAW.tar); [full results](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE136nnn/GSE136630/suppl/GSE136630_DEGs_CRCT-Normal_All.txt.gz).

The second STAR field supplies unstranded integer gene counts. Only four named non-gene summary counters (`N_unmapped`, `N_multimapping`, `N_noFeature`, `N_ambiguous`) are removed; all 26,334 unique gene-symbol rows remain. `source_correspondence_evidence.json` independently checks exact zero patterns and a constant raw/source-normalized ratio across all 17,319 published genes for every sample, confirming count-column correspondence without fitting DE models or rounding normalized values.

| GSM | Tissue | Patient / biological unit / pair |
|---|---|---|
| GSM4053401 | Tumor | COAD-001 |
| GSM4053402 | Tumor | COAD-004 |
| GSM4053403 | Tumor | COAD-012 |
| GSM4053404 | Tumor | COAD-014 |
| GSM4053405 | Tumor | COAD-015 |
| GSM4053406 | Tumor | COAD-016 |
| GSM4053407 | Tumor | COAD-017 |
| GSM4053408 | Adjacent normal | COAD-004 |
| GSM4053409 | Adjacent normal | COAD-012 |
| GSM4053410 | Adjacent normal | COAD-014 |
| GSM4053411 | Adjacent normal | COAD-016 |
| GSM4053412 | Adjacent normal | COAD-017 |

All 12 samples are retained: five true pairs and two tumor-only patients. `biological_unit=pair=patient`, each explicit in GEO characteristics. The baseline `~ pair + condition` reflects repeated tissue from the same individual; it is not copied from the publication's unavailable design formula. This supplied design has rank 8 and residual degrees of freedom 4. Partial pairing is explicitly supported by the release validator.

All supplied biological fields derive from GEO: exact title, organism, tissue, source material and patient. The paper Figure 4A displays clinical stage, site, grade, race and gender and references Supplementary Table S1. That table and supplementary methods were linked at PMC but downloads returned access/challenge errors; no measurements were inferred from the figure. Missing sample-specific clinical covariates and batch remain explicit.

Publication fields are `gene`, `log2FoldChange`, `pvalue`, `padj`. All 17,319 rows have finite numerical values; maximum adjusted p is 0.999947487295396. The original `Significant` labels are preserved separately in `publication_original_labels.tsv`: 2,094 Up, 2,409 Down and 12,816 Not Signif. No threshold is guessed from those labels; the original RNA-seq rule remains unknown pending supplement retrieval. Enhancer and external TCGA subgroup rules are different analyses.

Original method references: **Methods**, which directs to supplementary material; **Code availability**; and GEO **Sample_data_processing**. `paper.bioc.xml` retains valid NCBI full text. GEO describes STAR 2.4.2a/hg19, mean raw counts >10, a DESeq2 Wald test and explicitly **shrunken log fold-changes**. The original LFCs remain labeled shrunken; applying the benchmark's numerical cutoff is not a comparison of two unshrunk estimators. Exact DESeq2 version, design and shrinkage implementation are unavailable.

The paper's original code link is [pyflow-ChIPseq v1.0.0, Zenodo 819971](https://zenodo.org/records/819971), DOI 10.5281/zenodo.819971. The downloaded `pyflow-ChIPseq-v1.0.0.zip` is a ChIP-seq Snakemake pipeline; it is not the study's RNA-seq differential-expression script. Both the ZIP and Zenodo record JSON are retained.

## Rejected or incomplete availability leads

These decisions preceded model evaluation and are based on source availability or design, not agreement with published outcomes.

| Lead | Source check and reason not promoted |
|---|---|
| GSE193019; DOI 10.1126/sciadv.abq7598 | 22,706-row result XLSX supplies normalized/fractional sample values and LFC/FDR, no raw p or author raw integer matrix found. |
| GSE265832; PMID 41181110 | Kallisto matrix contains 84,418 fractional values; no integer rounding permitted. |
| GSE287030; DOI 10.1038/s44318-025-00620-z | RSEM source has 55,101 noninteger entries in a 51,912 × 12 matrix. |
| GSE171454; DOI 10.7554/eLife.69705 | Three clone pairs, but downloaded full tables lack raw p, and no raw count matrix found. GSE192527 from the same paper is CUT&RUN. |
| GSE125159; PMID 32699416 | Key RNA-seq comparison has only two replicates per group; result source provides normalized counts. Other triplicate overlap tables are not full numerical tables. |
| GSE213402; PMID 37378317 | GEO supplies TPM/results/RRBS files; an author raw count matrix was not located. |
| GSE153508 | Triplicate macrophage design but no linked published paper and only normalized count table located. |
| GSE133019; DOI 10.1038/s41586-021-03231-w | Two raw-count workbooks available, but twelve downloaded publisher source-data workbooks were figure summaries, not a full numerical DE table. |

Excluded prior-cohort accessions were not reused. GSE216666 and GSE260897 were reserved to the other scout. GSE160764 was only forwarded as a lead to the parent/scout, not staged here.
