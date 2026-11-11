# Publication expansion: metabolic and vascular screening

Screened 2026-11-11. Selection was based on publicly available integer gene counts, independent replication, an identifiable publication contrast, and availability of the authors' full numerical export. No evaluated-model calls or differential-expression fits were performed during screening. The thirteen prior benchmark accessions were excluded. Original files remain under `data/publication-expansion/screening-metabolic-001/`.

The staged TSVs preserve source effects, raw p-values, adjusted p-values, NA entries, and source placeholders. They do not recompute significance or select favorable genes. `spec.json` and `publication.tsv` are private benchmark evidence. Only count data, biological/sample metadata, and annotation may be exposed to the evaluated agent. Each packet has `validation.json` containing input/output SHA-256 hashes and exact conversion rules.

## Accepted packets

| Study | Publication | Target comparison | Fitting cohort | Count rows | Publication rows |
|---|---|---|---|---:|---:|
| GSE138419 | [Neutralization of Oxidized Phospholipids Ameliorates Non-alcoholic Steatohepatitis](https://pmc.ncbi.nlm.nih.gov/articles/PMC7028360/), DOI 10.1016/j.cmet.2019.10.014 | E06-scFv/Ldlr knockout over Ldlr knockout, chow | 3 mice versus 3 mice | 24,940 | 24,940 |
| GSE189600 | [Hepatocytes demarcated by EphB2 contribute to the progression of nonalcoholic steatohepatitis](https://pmc.ncbi.nlm.nih.gov/articles/PMC10234568/), DOI 10.1126/scitranslmed.adc9653 | AAV8-TBG-Ephb2 over AAV8-TBG-GFP | 3 mice versus 3 mice | 54,446 | 16,977 |
| GSE314128 | [Arterial iron regulates vasodilation during anemia via endothelial holo-α-globin](https://pmc.ncbi.nlm.nih.gov/articles/PMC13675883/), DOI 10.1182/blood.2025032905 | Contact coculture over endothelial monolayer | 3 contact, 3 monolayer, 3 no-contact cultures | 61,860 | 14,478 |
| CKD_SKELETAL_2026 | [Transcriptomic suppression of immune and ECM stability in skeletal muscle of patients with chronic kidney disease](https://pmc.ncbi.nlm.nih.gov/articles/PMC12931797/), DOI 10.1371/journal.pone.0328947 | CKD over healthy control muscle | 10 patients versus 9 controls | 31,148 | 31,148 |
| GSE193544 | [Loss of vascular endothelial notch signaling promotes spontaneous formation of tertiary lymphoid structures](https://pmc.ncbi.nlm.nih.gov/articles/PMC9018798/), DOI 10.1038/s41467-022-29701-x | Endothelial Rbpj knockout over control | 3 mice versus 3 mice | 55,401 | 55,401 |

### GSE138419

`GSE138419_Chow_raw.txt.gz` contains six integer-count columns after eight annotation columns. Exact column-to-GSM mapping: LDLR chow replicates 1–3 → GSM4107797–GSM4107799; E06Ldlr chow replicates 1–3 → GSM4107794–GSM4107796. All selected samples are male C57BL/6J mouse liver on chow. Litter/cage identities and individual ages are not provided, so no pairing is invented. The AMLN arm has only two controls and is excluded.

`GSE138419_Chow_diffOutput.txt.gz` has the same 24,940 unique condensed RefSeq identifiers. Source columns `L vs. E Log2 Fold Change`, `L vs. E p-value`, and `L vs. E adj. p-value` are copied. The effect values describe E06Ldlr over LDLR despite the HOMER contrast label; source normalized expression and raw count columns support this direction. There are 17,669 nonmissing effects, 24,940 raw p-values, and 24,940 adjusted p-values. Source p/q=1 placeholders associated with missing effects remain unchanged. Empty physical lines are removed without dropping data rows.

The paper describes STAR/mm10, HOMER `analyzeRepeats` with `-condenseGenes -noadj -count exons`, and DESeq2 through `getDiffExpression.pl`, using adjusted p<0.05 and log2 fold threshold 0.585. DESeq2 version and effect shrinkage are unspecified. No original analysis-code repository was identified.

### GSE189600

`GSE189600_liver_rawread_counts.csv.gz` has 54,446 Ensembl genes and six raw integer columns. AAVGFP.1–3 → GSM5704321–GSM5704323; AAVEphb2.1–3 → GSM5704324–GSM5704326. The source explicitly describes male C57BL/6J mice injected at eight weeks and collected one week later on standard chow. Tissue is whole liver. Batch and litter identities are unavailable.

`GSE189600_liver_Deseq2_output.csv.gz` contains 16,977 tested rows with `baseMean, log2FoldChange, lfcSE, stat, pvalue, padj`. It includes nonsignificant rows and 4,281 missing adjusted p-values; two raw p-values are missing. Figure 5B specifies padj<0.1 and absolute log2FC>0.5. Methods state STAR 2.5.4 `--quantMode GeneCounts`, mm10, and DESeq2; the version/shrinkage settings are not supplied.

The published result identifiers are R-syntactic gene symbols, while counts use Ensembl IDs. An independently downloaded Ensembl GRCm38 release102 GTF provides exact symbol mappings. Deterministic R name conversion (punctuation to dots, leading-digit prefix X) plus uniqueness within count features maps 16,856 rows. The other 121 result rows remain present under `unmapped_publication_symbol:`. No ambiguous symbol, make.unique suffix, renamed-gene guess, or expression-based match is resolved. `publication_identifier_mapping.tsv` records every source identifier, destination, status, and ambiguous candidate set. The independent reference release is explicitly not claimed to be the authors' original annotation version.

### GSE314128

`GSE314128_counts.csv.gz` contains 61,860 Ensembl genes and nine integer columns. CC1–3 → GSM9382210–GSM9382212; EC1–3 → GSM9382204–GSM9382206; NC1–3 → GSM9382207–GSM9382209. The source column order is CC1, CC2, CC3, EC1, EC3, EC2, NC1, NC2, NC3, which is preserved and mapped explicitly. Samples are coronary artery endothelial culture replicates, collected three days after seeding. Donor identities, donor age/sex, passage, lot, and experiment batches are not available. Replicate indices do not establish donor pairing.

The target is contact versus monolayer. All nine libraries are supplied: each exported baseMean agrees with the mean of all nine normalized libraries in Supplemental Table26. GEO `GSE314128_CCvEC.csv.gz` and journal Supplemental Table28 contain identical feature order and all 14,478 numerical rows, with 12,183 nonsignificant adjusted p-values. The source has no NA values. The normalized expression export has 17,136 genes, so the complete differential-expression export omits low-count and possibly independently filtered genes; absent raw-p rows are not reconstructed. This limitation is recorded in the packet. The worksheet is named Supplemental Table28 although its first title cell mistakenly says Table6.

The publication uses STAR 2.7.9a, featureCounts/Subread, DESeq2 1.34.0, and adjusted p<0.05 without an effect cutoff. Shrinkage is not specified. Complete source methods and tables are in the downloaded EPMC archive and the extracted `BLOOD_BLD-2025-032905-mmc1.pdf` and `...-mmc4.xlsx`. No author analysis-code repository was identified.

### CKD_SKELETAL_2026

The article directly links the [author repository](https://github.com/emmawatson0604/CKD-vs-Healthy-control-RNA-seq-data). Its `S1 File.xlsx` is preserved locally as `S1_File.xlsx`. There is no GEO identifier. This single sheet contains unique Ensembl IDs, gene symbols, all 19 raw `_count` columns, normalized columns, FPKM columns, and all numerical results. Only the explicitly named raw `_count` columns are used as input; all 591,812 count values are nonnegative integers. Samples EXT27, EXT35, EXT25, EXT52, EXT33, EXT38, EXT31, EXT37, EXT39, EXT54 are CKD; HC52, HC48, HC49, HC10, HC51, HC35, HC50, HC38, HC36 are controls.

All 31,148 effects, raw p-values, and adjusted p-values are retained, including nonsignificant values and source placeholders. The article says 14,506 genes passed QC/test filtering, whereas the linked full workbook exports 31,148 genes. The source export is preserved without imposing the manuscript's reported count as an undocumented filter.

Source review found 22 `gene_name` cells stored as numeric Excel dates (style2, built-in number-format ID17). These are now `NA` in `annotation.tsv`; no symbol is guessed from a date. `annotation_unavailable.tsv` retains each Ensembl ID, original worksheet/cell, stored serial value, XML cell type/style/number-format ID, and original workbook SHA-256 as private provenance. All count IDs, count values, sample metadata, and published effect/raw-p/adjusted-p values remain byte-identical after this annotation correction. `annotation_correction_validation.json` records that check.

The paper reports HISAT2 2.2.1, featureCounts 2.01, DESeq2 1.38.0, unpaired `~condition`, and FDR<0.05 with absolute log2FC≥1. Subject-level matching IDs and covariates are unavailable despite aggregate group summaries. Matching is therefore not invented. Both groups were fasted; CKD biopsies were collected by micro biopsy and control biopsies by open biopsy. This genuine technical difference is fully confounded with condition and cannot be independently adjusted in a full-rank additive design. The repository contains the workbook, without analysis code.

### GSE193544

`GSE193544_Fleig_EC_Rbpj_KO_featureCounts.txt.gz` contains 55,401 unique versioned Ensembl IDs, original gene symbols, and six integer-count columns. The original sample description provides actual mouse IDs: N2196–N2198 → GSM5814005–GSM5814007, controls; N2199–N2201 → GSM5814008–GSM5814010, endothelial Rbpj knockout. The count source has a shuffled sample order, which is preserved and mapped explicitly. All mice were male, aged 21 weeks at collection, and treated with tamoxifen at eight weeks. Sorted kidney endothelial cells are the bulk sample. Exact litter/cage and sequencing/processing batch identities are unavailable.

The journal `41467_2022_29701_MOESM4_ESM.xlsx` (Supplementary Data1, `DESeq2_results`) contains all 55,401 count IDs with version suffixes intact. Columns `log2(FC) KO vs CTRL`, `P-value`, and `P-adj` define the effect direction and statistics explicitly. There are 38,324 complete effect/p/q triples and 17,077 missing triples, which the sheet identifies as genes with zero counts. All rows and missing entries are retained. No identifier remapping is needed.

Methods report nfcore/rnaseq1.4.2, Trim Galore0.6.4, STAR2.6.1d, featureCounts and GENCODE GRCm38.p6 releaseM25. DESeq2 was run through Galaxy Tool Version2.11.40.2 with outlier filtering and independent filtering disabled. The explicit PCA criterion (Student t-test/variance-filtered, p/FDR<0.02) and pathway GSEA q<0.05 are distinct from a gene-level DESeq2 rule. No unambiguous DESeq2 gene-level decision threshold was established, so that rule is left unknown. This does not prevent comparison of the complete published numerical columns. No original analysis-code repository was identified.

## Screening exclusions and unresolved leads

| Lead | Reason not enrolled |
|---|---|
| GSE260897, CD36 nitrosation | Integer counts are public, but inspected full GEO results contain effects and adjusted p-values only; raw p-values absent. |
| GSE297070, MFAP5 wound study | Available result exports are upregulated-only subsets rather than a full tested family. |
| GSE263155, CKM rat kidney/heart | Full results and covariates are available, but original Salmon gene-count matrix contains fractional estimates; no rounding permitted. |
| GSE169009, CD8 senescence | Raw integer matrix has six pairs, but located results contain 4,149 selected DEGs rather than all tested genes. |
| GSE207816, beta-cell senescence | Full DESeq2 results with normalized counts; raw integer matrix not located. |
| GSE294067, SIRT6 aging liver | Deposited matrix is normalized expression; no eligible raw integer matrix established. |
| GSE221941, metformin/leucine myotubes | Raw counts available, but no full numerical result table established. |
| GSE81875, CPEB4 liver | Full DESeq2 output available (21,201 and 23,634 rows), but public raw count matrix not established. |
| GSE132056, Degs1 liver | Raw counts available; original publication full numerical table not established. A later instructional reanalysis is not substituted. |
| GSE216666, DCA T-cell therapy | Original 12-library/6-mouse edgeR export exists. Final publication links GSE249770, a 6-library/3-mouse Pmel cohort, so the correspondence of the original full-table estimand to final publication is unresolved. Not enrolled. |
| GSE184496, N-glycan aging T cells | Raw counts and author analysis code available; complete published result numbers not located. |
| Cardiac remodeling, DOI10.1371/journal.pgen.1011807 | Full DESeq2 result table and code available; underlying public ready integer-count matrix not established (Salmon-based workflow). |
| GSE331495, aging autophagy | Salmon gene estimates; raw integer input not established. Fibroblast contrasts were considered separately from excluded neuronal data. |
| GSE235189, endothelial obesity | Only normalized bulk counts located; single-cell companion not substituted. |
| GSE126514, adipocyte skin repair | Only two replicates per group; fails replication requirement. |
| GSE196535, Gpr151 liver | Deposited DESeq2 gene matrix contains fractional normalized values, not raw integers. |
| GSE237739, plastic compounds in HepG2 | Two experimental days per group; fails replication requirement. |

## Reproduction and validation

The source-staging program is retained at `scripts/publication_expansion/staging_metabolic.py`. It performs format conversion and source consistency checks only. No gene counts are rounded, averaged, scaled, or fitted. Downloads and SHA-256 values are listed below; the ignored data directory additionally contains exact per-packet `validation.json` inventories. Run the staging program after restoring the listed original sources, then validate each packet with:

Staging was executed with Python 3.13.13 (Anaconda distribution, Clang 20.1.8) and uses only the Python standard library; XLSX numeric strings are read directly from zipped XML. It requires no pandas, openpyxl, or R dependencies. Optional source inspection used an isolated directory `.deps` containing openpyxl 3.1.5, et_xmlfile 2.0.0, pypdf 7.0.1, and xlrd 2.0.2. These inspection packages are not imported by the retained staging program. The project R runtime and project Python environment were not modified.

```sh
PYTHONPATH=src:scripts .venv/bin/python -c 'from publication_expansion.release import validate_packet; validate_packet("data/publication-expansion/screening-metabolic-001/GSE138419")'
```

All five accepted packets passed the same validator after rerunning the retained staging program. The output is saved as `data/publication-expansion/screening-metabolic-001/release_validation.json`. This verifies complete nonnegative integer dimensions, exact sample order, unique features, annotation order, replication counts, overlap with published IDs, and the presence of non-significant published rows and all three numerical columns. Source-table identity and method provenance require the source checks described above in addition to structural validation.

## Original source download manifest

Retrieval date: 2026-11-11. Files are relative to `data/publication-expansion/screening-metabolic-001`. For the two Blood attachment members, download the ZIP and extract the named member unchanged. GEO SOFT sources may change if submitters revise metadata; the hashes pin the reviewed snapshots.

| Original source file | SHA-256 | Download source |
|---|---|---|
| `GSE138419/GSE138419_Chow_raw.txt.gz` | `93ffc09878e690f5f1ebf94b848f3ef5f8d808fbaf0797b5243c0d1bddd7b407` | [Source](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE138nnn/GSE138419/suppl/GSE138419_Chow_raw.txt.gz) |
| `GSE138419/GSE138419_Chow_diffOutput.txt.gz` | `866d2da1ccb34f5ba29bdb60da43505ad5304903e248b48e873fd9ffe050e245` | [Source](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE138nnn/GSE138419/suppl/GSE138419_Chow_diffOutput.txt.gz) |
| `GSE138419/samples.soft.txt` | `1da109578904a9853e9dde0376959c533a663adf4a4effd46f1a8f18318f8e9a` | [Source](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE138419&targ=gsm&view=full&form=text) |
| `GSE138419/series.self.txt` | `cbb32ea9aa6697e2048dcf6111bc70444fb3f00f6c1e235ba98f9083791cea5b` | [Source](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE138419&targ=self&view=full&form=text) |
| `GSE138419/PMC7028360.bioc.xml` | `478618a6bf1c2f5470380b4cc0d00c1d9af5075abe6d28b5f002c4c68d44525d` | [Source](https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/PMC7028360/unicode) |
| `GSE189600/GSE189600_liver_rawread_counts.csv.gz` | `0853dc310b70d251b0c26537da078c5ff8ea437c5efac9ffe4a3987f9e69623e` | [Source](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE189nnn/GSE189600/suppl/GSE189600_liver_rawread_counts.csv.gz) |
| `GSE189600/GSE189600_liver_Deseq2_output.csv.gz` | `3743df358d34079808ba1a636e85afc3a398d21cdcdf0b847c007677941f871c` | [Source](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE189nnn/GSE189600/suppl/GSE189600_liver_Deseq2_output.csv.gz) |
| `GSE189600/Mus_musculus.GRCm38.102.gtf.gz` | `8321415404aaf788c7da79774488ff227ac006d09a57ce6c616573a510338f64` | [Source](https://ftp.ensembl.org/pub/release-102/gtf/mus_musculus/Mus_musculus.GRCm38.102.gtf.gz) |
| `GSE189600/samples.soft.txt` | `a9183406365855e4b49aa41027e015bffebcda3c0359a14f4d91147ee43481e0` | [Source](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE189600&targ=gsm&view=full&form=text) |
| `GSE189600/series.self.txt` | `1d5f2d0f2c9adc24e7feb6ea1167b0d1559c06cecac8eb30f5d831144448e3df` | [Source](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE189600&targ=self&view=full&form=text) |
| `GSE189600/PMC10234568.bioc.xml` | `7dd40156ff36398de152fd8d636bedb2763b8d3e919b668090d629a0c0e15ea5` | [Source](https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/PMC10234568/unicode) |
| `GSE314128/GSE314128_counts.csv.gz` | `072364a48775abfc4e9edbf759a8d07d6f78171284b2fe0f613394531cc0acf6` | [Source](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE314nnn/GSE314128/suppl/GSE314128_counts.csv.gz) |
| `GSE314128/GSE314128_CCvEC.csv.gz` | `8def31a846df4929edd3b93f64a7b3f26800c10efac8718c0c88510399318093` | [Source](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE314nnn/GSE314128/suppl/GSE314128_CCvEC.csv.gz) |
| `GSE314128/series.soft.txt` | `fb32a5befa5e26ef2953dc92eb15c3c9c43083c3526f921b4632747749ff9b1c` | [Source](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE314128&targ=all&view=full&form=text) |
| `GSE314128/PMC13675883.xml` | `2fb477ddcaf1ad9b16267a2ec63170efd4ada1fd3d3d15bf2d801aee9215a67e` | [Source](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13675883/fullTextXML) |
| `GSE314128/BLOOD_BLD-2025-032905-mmc1.pdf` | `e8306c3940a2d451a9e90999e9c1645d11c5d4d404f8f227b78b42096449c383` | [ZIP member: BLOOD_BLD-2025-032905-mmc1.pdf](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13675883/supplementaryFiles) |
| `GSE314128/BLOOD_BLD-2025-032905-mmc4.xlsx` | `281c7a4b47f35a0e28c87909a744028e80cc4193a396537ea5c7b465270ff921` | [ZIP member: BLOOD_BLD-2025-032905-mmc4.xlsx](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13675883/supplementaryFiles) |
| `CKD_SKELETAL_2026/S1_File.xlsx` | `0433f52ea9e5d64ce4c3d7963031bab09ea4cf37a0c30d130fad73187a9999fa` | [Source](https://raw.githubusercontent.com/emmawatson0604/CKD-vs-Healthy-control-RNA-seq-data/main/S1%20File.xlsx) |
| `CKD_SKELETAL_2026/PMC12931797.xml` | `5cd3c343f571527ac8ee58fb1b4c8b5ec7da4252b73cab6f5903b3610e20b746` | [Source](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12931797/fullTextXML) |
| `GSE193544/GSE193544_Fleig_EC_Rbpj_KO_featureCounts.txt.gz` | `f3270f56ecbc7d2c75f9ebe3631515544259e3d54e3eec7face6621da85ee7d6` | [Source](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE193nnn/GSE193544/suppl/GSE193544_Fleig_EC_Rbpj_KO_featureCounts.txt.gz) |
| `GSE193544/41467_2022_29701_MOESM4_ESM.xlsx` | `bf8614d90d4219d29f430122cc395cbce368943cacce90d0bb7b5c76f6663f42` | [Source](https://media.springernature.com/full/springer-static/esm/art%3A10.1038%2Fs41467-022-29701-x/MediaObjects/41467_2022_29701_MOESM4_ESM.xlsx) |
| `GSE193544/series.self.txt` | `cba008c928cc9369f63b638bf3409fd3c303c6b7185ce5a295b40d5c5f00e963` | [Source](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE193544&targ=self&view=full&form=text) |
| `GSE193544/samples.soft.txt` | `f102a7c6623a47965f9bb7bc693cf885db1ad9bc1869b9d54191795cdc1a8bdb` | [Source](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE193544&targ=gsm&view=full&form=text) |
| `GSE193544/PMC9018798.xml` | `12ba860f3002f9d0d2fe2946c5adc1bd1e92f6d278734b7ece85759b5f437f64` | [Source](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9018798/fullTextXML) |
| `GSE314128/PMC13675883_supplementary.zip` | `33c3765bc7c4a4ad438848cf10650fcdf18eedbd6b683e043e97a5040fbea6bd` | [Source](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13675883/supplementaryFiles) |

Staging script SHA-256 at validation: `c45975f2c851aceb81e5de8ff6761b99693c27d7a2251098cbd1a7dac3db6c8e`. The machine-readable equivalent is `download_manifest.json` in the screening directory.
