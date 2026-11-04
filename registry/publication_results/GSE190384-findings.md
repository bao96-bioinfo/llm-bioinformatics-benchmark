# GSE190384: original RNA DEG retrieval

Fresh investigation on 2026-11-04 did **not locate an original-author RNA DEG table** for parental MCF7 elacestrant + E2 versus fulvestrant + E2. This is a missing public result table, not a blocked download of a known DEG file. No new model or statistical fit was run.

The [publisher article](https://www.nature.com/articles/s41523-022-00483-1) and [PMC deposit](https://pmc.ncbi.nlm.nih.gov/articles/PMC9709100/) each link exactly four supplementary artifacts. All were freshly downloaded via the [Europe PMC original-deposit archive](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9709100/supplementaryFiles) into `incoming/` and inspected. All nine workbook sheets, including two empty sheets, were examined. The XLSX bytes match the prior downloads.

| Original file in `incoming/` | Content and inspection | RNA DEG eligibility |
| --- | --- | --- |
| `41523_2022_483_MOESM1_ESM.pdf` | All 12 pages checked. Table S1 is cell-line genotype; Figures S1-S7 contain phenotypes, pathway/distribution plots, protein heatmaps and immunoblots. | No gene-level RNA effect/raw p/adjusted p table |
| `41523_2022_483_MOESM2_ESM.xlsx` | Global proteomics; three sheets with 5,855 / 6,118 / 5,977 protein rows. | Assay mismatch |
| `41523_2022_483_MOESM3_ESM.xlsx` | RIME ER-interactome proteomics; three sheets with 3,017 / 3,098 / 3,675 protein rows. | Assay mismatch |
| `41523_2022_483_MOESM4_ESM.xlsx` | Resistant-cell proteomics; Sheet1 has 6,389 protein rows; Sheet2 and Sheet3 empty. | Assay and contrast mismatch |

The first two workbooks do contain `difference (log2)`, `p-value`, and `q-value` for `E2+EL vs E2+ICI`, but those are **protein measurements**, despite the gene-symbol annotation. Figure 3A is an RNA expression plot for selected genes; it supplies no exact RNA differential effect/raw p/q table.

Fresh [GEO GSE190384](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE190384) and [GSE190386 SuperSeries](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE190386) metadata show RAW archives and the RNA/ChIP subseries, not a separate RNA DEG result table. GEO HTSeq gene counts are analysis inputs. Publisher/PMC availability sections, institutional-repository search, and accession/title/author/GitHub searches did not identify original-author code or another result attachment. Search coverage is bounded, so this does not prove that no author-held table exists.

`retrieval.json` records exact verified publisher and PMC supplement hrefs, download timestamps/content types, SHA-256 hashes, sheet headers, and source/search status. `workbook_inventory.json` and `pdf_inventory.json` preserve the detailed inspection. No user download is requested: the public supplements were accessible and lack the requested RNA result table. The remaining input is the authors' original RNA DEG table; no direct public download URL was verified.

Original downloads and detailed local inspection files are under `data/publication_results/GSE190384/`.
