# GSE184233: original RNA DEG retrieval

Fresh investigation on 2026-11-04 did **not locate an original-author RNA DEG table** for CIA versus naive mouse colon. The matched study has 30 mice per group across six zeitgeber times. No new statistical fit was run and no reconstructed values are presented as published results.

The [publisher Supporting Information](https://faseb.onlinelibrary.wiley.com/doi/full/10.1096/fj.202201728R) lists two files, `fsb222704-sup-0001-Tables.docx` and `fsb222704-sup-0002-Figures.pdf`. Direct publisher requests returned HTTP 403. Both original-deposited counterparts were freshly downloaded using the [Europe PMC archive](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10107696/supplementaryFiles). Their bytes match the earlier original downloads.

| Original file saved in `incoming/` | Complete inspection | RNA DEG eligibility |
| --- | --- | --- |
| `FSB2-37-e22704-s001.docx` | Four tables: R packages, flow-cytometry antibodies, eight caecal SCFA rhythmicity results, 25 serum metabolite rhythmicity results. No embedded workbook. | No gene effect/raw p/adjusted p table |
| `FSB2-37-e22704-s002.pdf` | All 12 pages checked: Figures S1-S8, including KEGG enrichment, permeability, xCell/flow/histology, microbiome figures and species legends. | No gene-level RNA DEG values |

The DOCX `Adj P` columns belong to **JTK_Cycle metabolite rhythmicity**. Figure S1's adjusted p-values describe **pathway enrichment**. Neither provides RNA differential-expression p-values. The main paper shows a volcano plot and selected gene-expression panels without an exact RNA result table.

Fresh [GEO metadata](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE184233) links only `GSE184233_Colon_fc.txt.gz`. Despite `fc` in its filename, the original file contains raw gene counts in 60 BAM/sample columns, confirmed by reinspection and the [sample format description](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSM5582185). Counts are not published DE effects or p/q values.

Accession/DOI/title/author searches, BioProject, the statistician's publication page and the linked compareRhythms package repository did not reveal an original study DEG archive. compareRhythms is a general software dependency. The statistician's code-index page timed out and remains an unresolved search lead, not a verified DEG download. A later same-lab colitis paper concerns different datasets and reports no original code.

`retrieval.json` records the exact verified publisher/PMC hrefs, failed publisher downloads, intended filenames, recovered counterparts, content types, hashes, all table columns and source/search status. No user download is requested: the actual supplements were recovered and lack the requested results; no direct public RNA DEG file URL was verified. The remaining input is the authors' original edgeR gene-result table.

Original downloads and detailed local inspection files are under `data/publication_results/GSE184233/`.
