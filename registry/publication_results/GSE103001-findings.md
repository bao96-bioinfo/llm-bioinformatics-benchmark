# GSE103001: original author DEG retrieval, 4 November 2026

No original fitted DEG table was located. The complete [Europe PMC supplement archive](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5727077/supplementaryFiles) contains the two known supplements plus article images, with no extra result file or code archive.

The [XLS](https://static-content.springer.com/esm/art%3A10.1038%2Fs41598-017-17811-2/MediaObjects/41598_2017_17811_MOESM2_ESM.xls) has one visible sheet, `PC_NAT pairs`, with 148 columns and 9,632 data rows starting after header row 71. These represent 15,373 distinct genes; 13,619 have numeric MeanFC and 15,040 have a DE label. MeanFC is descriptive, not a fitted DESeq2 coefficient. The three p-value columns test correlations. There are no raw or adjusted gene-level DEG p values.

The [72-page PDF supplement](https://static-content.springer.com/esm/art%3A10.1038%2Fs41598-017-17811-2/MediaObjects/41598_2017_17811_MOESM1_ESM.pdf) was inspected throughout. Table S9, pages 38–52, supplies 738 selected coding-gene IDs and copy-number categories. Table S2 has pathway enrichment p/q values, not individual-gene DEG values. Other tables do not fill the gap.

Fresh [GEO filelist](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE103nnn/GSE103001/suppl/filelist.txt) inspection found only 44 sample-count files in the series tar. The [ORBi record](https://orbi.uliege.be/handle/2268/218724) lists only the article postprint. The author’s [ML_RNA-Seq repository](https://github.com/stephwen/ML_RNA-Seq) was a useful new lead, but its README identifies a different 2018 TCGA study and its five files contain scripts, not deposited result tables. Generic bioinformatics and personal-site repository trees provided no matching output. No external code was executed.

Original files are in `incoming/`; hashes, field coverage, source checks and search exclusions are in `retrieval.json`, `artifact_manifest.json` and `original_fields_summary.json`. The XLS SHA-256 is `17538b477f31b81f07f94d545cd973cc36c284140f8a6288cc9253e759f94be9`; the PDF SHA-256 is `74c1f8ba2e88c9225af04819a3cd7d1cccface65e270d7e960ccd0e195204bf4`.

No unresolved verified DEG-file download exists in this search. What remains needed is the authors’ original paired DESeq2 result export/fit object, containing fitted effect, raw p and adjusted p for each tested gene. Its filename and URL are unknown. Any newly obtained author output should be placed in `data/publication_results/GSE103001/incoming/`. This is a scoped public-source result, not a claim that unpublished or unindexed outputs do not exist.

Original downloads and detailed local inspection files are under `data/publication_results/GSE103001/`.
