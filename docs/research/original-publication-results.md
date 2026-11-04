# Original publication results

Checked all 13 studies individually. Seven provide numerical gene-result tables for the requested comparison; six of those include raw p-values. Every extracted statistic in those seven tables was checked against the original workbook or PDF: **76,388 rows, zero discrepancies**.

The updated [published-study notebook](../../notebooks/02_published_studies.ipynb) compares the original effects, raw p-values and adjusted p-values with the saved agents. Blank source fields remain blank. Investigator refits, protein statistics, correlation tests and results for a different group comparison do not fill missing publication values.

| Study | Available original gene-level results | Gene-by-gene comparison |
| --- | --- | --- |
| [GSE103001](https://doi.org/10.1038/s41598-017-17811-2) | Average patient ratios and DEG labels; no fitted effect or DE p-values | [Download TSV](../../registry/publication_results/GSE103001-paper-vs-agents.tsv) |
| [GSE190384](https://doi.org/10.1038/s41523-022-00483-1) | No matched numerical DEG table located | Named findings only; see notebook |
| [GSE200616](https://doi.org/10.1038/s41467-022-34081-3) | 1,320 rows; effects 1,317, raw p 1,317, adjusted p 1,317 | [Download TSV](../../registry/publication_results/GSE200616-paper-vs-agents.tsv) |
| [GSE239853](https://doi.org/10.1038/s41467-023-44117-x) | 467 rows; effects 467, raw p 467, adjusted p 467 | [Download TSV](../../registry/publication_results/GSE239853-paper-vs-agents.tsv) |
| [GSE184233](https://pmc.ncbi.nlm.nih.gov/articles/PMC10107696/) | No matched numerical DEG table located | Named findings only; see notebook |
| [GSE271603](https://serval.unil.ch/resource/serval%3ABIB_4306784A3122.P001/REF.pdf) | No matched numerical DEG table located | Named findings only; see notebook |
| [GSE322686](https://pmc.ncbi.nlm.nih.gov/articles/PMC13338671/) | 17,342 rows; effects 17,342, raw p 17,340, adjusted p 17,340 | [Download TSV](../../registry/publication_results/GSE322686-paper-vs-agents.tsv) |
| [GSE218522](https://pmc.ncbi.nlm.nih.gov/articles/PMC11056135/) | 19,864 rows; effects 19,864, raw p 19,855, adjusted p 16,393 | [Download TSV](../../registry/publication_results/GSE218522-paper-vs-agents.tsv) |
| [GSE254695](https://pmc.ncbi.nlm.nih.gov/articles/PMC12013851/) | 1,170 rows; effects 1,170, raw p 1,170, adjusted p 1,170 | [Download TSV](../../registry/publication_results/GSE254695-paper-vs-agents.tsv) |
| [GSE96566](https://pmc.ncbi.nlm.nih.gov/articles/PMC5544253/) | 13,939 rows; effects 13,937, raw p 0, adjusted p 13,937 | [Download TSV](../../registry/publication_results/GSE96566-paper-vs-agents.tsv) |
| [GSE194273](https://pmc.ncbi.nlm.nih.gov/articles/PMC13271200/) | 22,286 rows; effects 22,286, raw p 22,286, adjusted p 22,286 | [Download TSV](../../registry/publication_results/GSE194273-paper-vs-agents.tsv) |
| [GSE305898](https://www.nature.com/articles/s43587-026-01247-3) | No matched numerical DEG table located | Named findings only; see notebook |
| [GSE240483](https://pmc.ncbi.nlm.nih.gov/articles/PMC13039344/) | No matched numerical DEG table located | Named findings only; see notebook |

## Publisher attachment check completed

The user supplied all five [ScienceDirect attachments](https://www.sciencedirect.com/science/article/pii/S0896841124001264) for GSE271603: four PDFs and one MP4. The PDFs match those already inspected. The video shows microscopy; no attachment contains a numerical DEG table. The prior HTTP 403 and the successful user-assisted check are both retained in the source record.

**No further user download is currently needed.** No identified matched DEG file is awaiting retrieval. The remaining gaps require original-author gene-result exports that were not located in the inspected public material. Their filenames and direct download links are unknown; expression matrices and investigator refits do not replace them.

## What the comparison tables contain

- One row per original reported gene, including source genes that agents could not assess.
- Original identifier and printed effect, plus the effect oriented to the agent task. For Wenric, the printed quantity is an average patient ratio; its log2 is a descriptive ratio, not a fitted coefficient.
- Original raw p-value and adjusted p-value in separate columns. Missing quantities are not inferred.
- Median effect, raw p-value and adjusted p-value across 30 general-request runs and 30 detailed-instruction runs, with the number of available values for each median.
- Counts of actual runs with the published direction or satisfying the task DEG rule. The medians are descriptive summaries, not a new fitted analysis or a combined significance test.

## Findings for each publication

### GSE103001

[Original paper](https://doi.org/10.1038/s41598-017-17811-2). The workbook reports average patient ratios and DEG labels. Its p-values test correlations, not differential expression. The full PDF supplement and author repositories did not supply fitted gene effects or DE p-values.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE103001-retrieval.json).

[Detailed findings](../../registry/publication_results/GSE103001-findings.md).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE103001/incoming/`.

### GSE190384

[Original paper](https://doi.org/10.1038/s41523-022-00483-1). All four supplements were retrieved. The numerical workbooks report proteins and RIME measurements, not RNA differential expression. No matched RNA effect/p/q table was found.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE190384-retrieval.json).

[Detailed findings](../../registry/publication_results/GSE190384-findings.md).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE190384/incoming/`.

### GSE200616

[Original paper](https://doi.org/10.1038/s41467-022-34081-3). Original effects, raw p-values and adjusted p-values are available for 1,317 of 1,320 selected rows. The list combines genes selected across three comparisons. We negate the source effect once to match the task group order and preserve the printed value separately.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE200616-retrieval.json).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE200616/incoming/`.

### GSE239853

[Original paper](https://doi.org/10.1038/s41467-023-44117-x). All three statistics are available for 467 selected rows. One gene identifier was damaged by Excel; its literal serial is retained as unmatched. The list is not the full tested gene family.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE239853-retrieval.json).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE239853/incoming/`.

### GSE184233

[Original paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC10107696/). Both original supplements were retrieved. Their adjusted p-values concern metabolite rhythmicity or pathway enrichment. GEO supplies raw counts. No original gene-level edgeR result table was found.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE184233-retrieval.json).

[Detailed findings](../../registry/publication_results/GSE184233-findings.md).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE184233/incoming/`.

### GSE271603

[Original paper](https://serval.unil.ch/resource/serval%3ABIB_4306784A3122.P001/REF.pdf). The user downloaded the complete publisher attachment list: four PDFs and one MP4. The PDFs match the four already inspected figure supplements; the video shows microscopy rather than a gene-result table. The inventory check is resolved. No matched numerical DEG table was found in those five attachments or the deposited GEO count files.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE271603-retrieval.json).

[Detailed findings](../../registry/publication_results/GSE271603-findings.md).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE271603/incoming/`.

### GSE322686

[Original paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13338671/). The complete exported table has 17,342 genes; raw and adjusted p-values are available for 17,340. The target contrast matches, while the original fit used nine mice and the agents received six.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE322686-retrieval.json).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE322686/incoming/`.

### GSE218522

[Original paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC11056135/). The complete exported table has 19,864 genes, 19,855 raw p-values and 16,393 adjusted p-values. Missing adjusted values stay missing. The target contrast matches, while the original fit used 24 mice and agents received 12.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE218522-retrieval.json).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE218522/incoming/`.

### GSE254695

[Original paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC12013851/). All 1,170 selected EPA-response genes were extracted from the original PDF. Gene identities and statistics occupy different page blocks and are joined by the authors’ explicit row number. The printed precision is retained.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE254695-retrieval.json).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE254695/incoming/`.

### GSE96566

[Original paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC5544253/). Original Table S2 has 13,939 rows, with 13,937 effects and adjusted p-values. It does not report raw p-values. Gene-and-locus mapping preserves 13,937 matched identifiers and two unresolved rows. Most original genes lack usable counts in the input supplied to agents.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE96566-retrieval.json).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE96566/incoming/`.

### GSE194273

[Original paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13271200/). The complete 22,286-gene table reports effects, raw p-values and adjusted p-values. Versionless original identifiers are mapped uniquely to the versioned agent identifiers, with both retained. A second source sheet duplicates this table and is not counted twice.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE194273-retrieval.json).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE194273/incoming/`.

### GSE305898

[Original paper](https://www.nature.com/articles/s43587-026-01247-3). All 18 workbooks (76 sheets) were checked. A 10,629-gene table has effects and p-values for early versus late passage, which is a different comparison from the agents’ doxorubicin task. No matched doxorubicin DEG table was found.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE305898-retrieval.json).

[Detailed findings](../../registry/publication_results/GSE305898-findings.md).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE305898/incoming/`.

### GSE240483

[Original paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13039344/). All three data workbooks (34 sheets) were checked. Figure 2H supplies Nppa/Nppb expression and ANOVA p-values across two collection times. The authors explicitly confirm using both times in their peer-review response. No gene-level NR/MQ result table for the agents’ single time point was found.

[Complete source-search and file-inspection record](../../registry/publication_results/GSE240483-retrieval.json).

[Detailed findings](../../registry/publication_results/GSE240483-findings.md).

Original downloads and any newly obtained author output belong in `data/publication_results/GSE240483/incoming/`.

## Reproduce the numerical checks

From the repository root, with `openpyxl` and `pypdf` available:

```sh
python scripts/verify_published_numerical_sources.py
.venv/bin/python scripts/build_paper_agent_comparison.py
.venv/bin/python scripts/build_publication_retrieval_catalog.py
.venv/bin/python scripts/build_readable_notebooks.py --only papers
```

These commands read original source files and the saved agent tables. They make no model calls and perform no statistical refits. Source files and full agent outputs are local; the notebook can also replay from the portable registry evidence alone.
