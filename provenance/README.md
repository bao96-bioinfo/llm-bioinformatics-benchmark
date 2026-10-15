# Release checks and provenance

This repository packages two existing scientific notebooks and their required public evidence. The reorganization adds portable paths, separates immutable evidence from generated results, and supplies reproducible setup commands. It does not add model experiments.

| Record | Purpose |
|:--|:--|
| `original_notebooks.json` | Original notebook hashes and the scope of packaging changes. Original source copies are recoverable in the local archive outside Git. |
| `validation.json` | Execution, environment, scientific reference and case-count checks performed for this release. |
| `public_artifacts_sha256.json` | Hashes of every included public artifact, including the frozen metadata snapshot and diagnostic evidence. |
| `../artifacts/original_benchmark_public/PUBLIC_ARCHIVE_MANIFEST.json` | Public episode, fit, mapping and plan coverage. |
| `../artifacts/original_benchmark_public/source_byte_hash_receipts.json` | Historical receipts for original source files. Omitted private transport files cannot be independently verified from these receipts alone. |

Verify the included artifact bytes with Python, without scientific dependencies:

```bash
python scripts/verify_public_artifacts.py
```

The original benchmark's offline rerun verifies current scientific inputs, functions, constants and recorded package versions against the saved plans. It also independently reconstructs all 37 lower F1 scores in the selected audit cohort. This establishes the reproducibility of those declared checks; it does not certify every historical provider session or every exploratory score.

The summary notebook recomputes the paired Wenric reference and regenerates tables and figures from its embedded public records. It does not refit every historical control dataset or re-query the models. The 698 initial cases, 127 prompt groups and 56 conversation continuations have different scopes and should not be pooled into a single accuracy estimate.
