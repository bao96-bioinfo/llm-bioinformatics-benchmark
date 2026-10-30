# Uploaded GSE96566 Table S2: review and verification

The original supplementary workbook supplied on 30 October 2026 is now incorporated into both comprehensive notebooks. Its bytes are preserved in `registry/manuscript_reanalysis/GSE96566-table-s2.xlsx`. This closes the requested source-table comparison; no further user-supplied file is required for the reported results.

A fresh computational reviewer examined the whole change, including the workbook, row mappings, all 60 saved agent outputs, controlled fits, notebook presentation and portable evidence. This is a computational/code review, not an independent human-analyst approval. The reviewer independently checked the numerical evidence and inspected the figures; not every R fit was independently rerun by that reviewer.

The review confirmed:

- 13,937 of 13,939 source rows map by gene and exact genomic locus. All 754 chromosome-8 rows map. Two unresolved source rows remain explicit, including in source-positive denominators. Naive XLOC matching would associate 12,646 apparent matches with the wrong locus.
- Six literal negative-infinity spreadsheet cells, checked against their group means without evaluating arbitrary formulas, restore the paper's 725 upregulated and 401 downregulated stress-response genes.
- The shared JQ1/vehicle criterion identifies 1,497 published DEGs. The 1,434 outside chromosome 8 lack supplied expression counts. All 60 saved agent analyses recover 62 of the 63 assessable source DEGs; Adam32 alone falls just below the twofold effect cutoff.
- Nine sample scaling factors inferred on half the source chromosome-8 genes predict the held-out group means. Twelve separate diagnostic fits distinguish normalization, cohort, gene-family and DESeq/DESeq2 differences. The conditional DESeq1 reconstruction matches all 754 effects and the 63-gene combined-rule set, while adjusted P values remain nonidentical.
- Frozen agent results, code, scores and the original six reliability figure images remain intact. Changes to the other five dossiers are provenance-hash updates for the shared dispatch scripts.

Two review findings were resolved:

1. The editable gene inspector previously allowed a plain XLOC query to match both the published and deposited namespaces. Those namespaces are now explicit: `XLOC_022903` selects deposited Nppb, `source:XLOC_022903` selects published Nppa, and `source:XLOC_022902` selects published Nppb. Tests and a replay against the real source table verify that the inspector cannot silently combine these genes. The aggregate scientific comparisons already used the correct mapping.
2. A saved diagnostic runtime receipt could prevent rebuilding an image after Docker pruning. The preparation command now reuses an available image or permits rebuilding an absent image, preserving the previous receipt. Two tests cover that decision, and the recorded image was verified available locally.

Final checks passed after the fixes: **210 tests**; Table S2 numerical/identity/provenance validation; 780 expected case identities and selected outcome hashes; 1,560 repeat pairs; and both executed notebook schemas and outputs. The reliability notebook has 29 executed code cells and ten embedded figures. The paper notebook has 80 executed code cells and 15 embedded figures. Neither contains an error output.

The paper notebook was also executed in an isolated directory containing only its portable JSON, figures and five Table S2 evidence files: 80 code cells and 15 figures, with zero errors and no local raw-data directory. Final plots were visually inspected for readability. The formal notebook verification receipt is [comprehensive-notebooks-verification-001.json](../../registry/comprehensive-notebooks-verification-001.json); the local detailed study validator is `results/manuscript_reanalysis/GSE96566/table_s2/validation.json`.

The exported TSV files retain empty fields, including trailing tab delimiters, to preserve missing values and the table schema. Those delimiters are excluded from prose/code whitespace checking; they are not trimmed or converted to zero.

The statistical source is unmodified DESeq 1.25.0, built in a separate recorded modern R environment. It is not the authors' unavailable downstream script or a recreation of their entire historical software environment. Group means were never used as biological replicates. The comparisons and conditional chromosome-8 reconstructions do not imply an independent genome-wide raw-read refit or exact recovery of every original adjusted P value.
