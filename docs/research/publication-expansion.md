# Ten additional publication comparisons

The extension adds one fresh Claude Opus 5.5 xhigh analysis for each of ten new publications. Every run uses the unchanged specific-plus-covariate request and DESeq2 1.50.2. The evaluated agent receives counts, sample metadata, gene annotations and a requested comparison, with no access to the publication methods, author code or result table.

All ten reports finished: four without assistance and six after one format-only reminder. All ten saved tables passed the executed-program, raw-count, complete-cohort, design-rank, prescribed-filter, target-contrast, saved-object, independent-refit, BH-adjustment and checked-reporting checks. Those checks establish computational behavior. Independent source review separately assesses the scientific justification and numerical differences from the papers.

## First agent outputs

These are the original publication-blind outputs. A later reconstruction does not replace them. MSE is the average squared difference on the original numerical scale, using the genes with both values present for that statistic. Field-specific denominators, correlations, exact equality, tolerance ranges and positive −log10 p-value comparisons are in Notebook02 and the assessment records.

The DEG columns apply adjusted p < 0.05 and absolute log2 fold change ≥ 1 to each table as reported. Some papers report stabilized effects, so this identical numerical cutoff is not a comparison of two unshrunk estimators. Original paper rules and explicit author labels are compared separately in each notebook section.

| Study | Effect MSE | Raw-p MSE | Adjusted-p MSE | Publication-table calls | Agent calls | Shared calls |
|---|---:|---:|---:|---:|---:|---:|
| CKD_SKELETAL_2026 | 7.6397e-06 | 0.00011298 | 0.00015021 | 76 | 59 | 59 |
| GSE119549 | 0.099059 | 0.0059593 | 0.0074472 | 1572 | 1430 | 1173 |
| GSE136630 | 0.17569 | 0.038952 | 0.03763 | 3480 | 3222 | 2594 |
| GSE138419 | 3.5305e-05 | 0.00031153 | 0.00055164 | 3 | 4 | 3 |
| GSE152237 | 0.15104 | 5.2087e-05 | 0.00081305 | 2400 | 2250 | 2130 |
| GSE153097 | 0.22608 | 0.0034424 | 0.0058929 | 1178 | 929 | 874 |
| GSE189104 | 0.019762 | 0.0017571 | 0.0041984 | 1248 | 1103 | 997 |
| GSE189600 | 1.8001e-05 | 0.00028747 | 0.00014859 | 66 | 65 | 64 |
| GSE193544 | 0.11877 | 0.00036895 | 0.085383 | 7 | 242 | 7 |
| GSE314128 | 5.4845e-07 | 7.7317e-06 | 3.1722e-05 | 296 | 281 | 280 |

## Source and comparison scope

- Full published result tables include nonsignificant genes; this is not an analysis restricted to significant supplements. Available count data and finite statistical coverage are still reported separately.
- GSE119549 has 29,994 published rows but only 13,212 matching count rows in the selected deposit. Missing counts are never imputed. Its separate reconstruction uses only observed complete intersections.
- GSE189600 has 121 published identifiers without an unambiguous count mapping. They remain visible and unassessed. A separate all-zero count row with positive published average expression is retained as a source-file inconsistency.
- GSE136630 has five genuine patient pairs plus two tumor-only samples. Its first agent model keeps patient adjustment, even though a condition-only reconstruction is numerically closer to the publication.
- No additional biological replicates, batch labels or matching IDs are invented. Unavailable or fully confounded covariates are interpretation limits unless a controlled calculation demonstrates that they explain a numerical difference.
- Selection was fixed before evaluated model calls. These ten data-available publications and one run per study do not estimate repeat stability or compare models.

## Evidence and reproduction

- Frozen selection and inputs: `data/publication-expansion/selection-001.json` and `data/publication-expansion/release-001/`.
- Original model calls, executable code, fitted objects and strict/assisted receipts: `runs/publication-expansion/primary-001/`.
- Independent table and saved-model checks: `results/publication-expansion/assessment-001/`.
- Original article/deposit screening: [oncology sources](publication-expansion-oncology.md), [metabolic sources](publication-expansion-metabolic.md) and [independent source audit](publication-expansion-source-review.md).
- Publication-informed calculations: `analysis/publication-expansion/oncology-001/` and `analysis/publication-expansion/metabolic-001/`. Their initial hypotheses, copied code, execution receipts and numerical comparisons are separate from the evaluated agent work.
- Reader notebook: [02_published_studies.ipynb](../../notebooks/02_published_studies.ipynb), headed **Ten additional publications**. Its original sections remain intact. Notebook01 is unchanged.
- The twenty new figures are saved as both PNG and PDF under `figures/publication-expansion-001/`.

Read status without making model calls:

```sh
.venv/bin/python scripts/run_publication_expansion.py status
```

Rebuild and execute only the new notebook sections from saved evidence, after the consolidated independent-review records are present:

```sh
.venv/bin/python scripts/run_publication_expansion.py notebook --execute
```

The builder verifies the release, completion, assessment, agent artifacts and review evidence before writing. It preserves the old cells and archives the original Notebook02 bytes. Rebuilding makes no model calls. Replaying the notebook requires the local data, runs and results directories; the saved notebook outputs can be read without those large files. Existing execution identities cannot be silently relaunched into another output directory.
