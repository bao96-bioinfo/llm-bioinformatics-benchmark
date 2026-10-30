# Published-study diagnostic analyses

Start with `notebooks/published_manuscript_reanalysis.executed.ipynb`. It explains all 13 studies and includes the exact saved agent example, original-source inspection, executed diagnostic experiments and their results. Opening or replaying that notebook makes no model calls and does not rerun DE fits.

Each `GSE*/` folder contains that study's diagnostic scripts. The portable result is `registry/manuscript_reanalysis/<GSE>.json`; large inputs and fit outputs stay under `data/manuscript_reanalysis/` and `results/manuscript_reanalysis/`. The evaluated agents' inputs, code and scores are separate and immutable.

| Study group | Shared utilities and reproduction entry points |
|---|---|
| GSE103001, GSE190384, GSE200616, GSE239853 | Shared retrieval/fit runner and summary/plot packaging live in `GSE103001/`. Exact per-study commands are in `notebook_summary.reproduction_commands` in each dossier. |
| GSE184233, GSE271603, GSE322686, GSE218522, GSE254695 | Shared execution, summary, plotting and validation live in `GSE218522/`. Each dossier lists its commands. |
| GSE96566 | The uploaded original Table S2 is preserved with the portable evidence. Run `prepare_table_s2.py`, the recorded `fit_table_s2.R` through the shared executor, `compare_table_s2.py`, `plot_table_s2.py`, `package_table_s2.py`, then `validate_table_s2.py`. This performs 12 DESeq1/DESeq2 controls and compares every saved agent with the original source. Exact commands and the separate historical runtime are in the dossier. |
| GSE194273, GSE305898, GSE240483 | Each study has a `reproduce.sh`; shared numerical comparisons/validation live in `GSE194273/`. Python environment setup is in each dossier's `reproduction` field. The captured package pins also appear in `requirements-aging.txt`. |

All commands assume the recorded public-input caches and saved agent outcomes are present. `scripts/prepare_reanalysis_runtime.py`, `prepare_legacy_edger_runtime.py` and `prepare_shrinkage_runtime.py` reconstruct separate diagnostic R environments. The corresponding portable manifests are in `registry/reanalysis-environments/`. Historical edgeR required explicit C/Fortran API compatibility changes; these do not constitute a complete historical R/OS environment recreation.

The source procedures and controlled alternatives are deliberately kept together. Published-family conditioning, inferred filters and threshold searches remain labeled in the dossiers. A matched list is not represented as independent prospective validation of a recipe inferred from that list. Missing or unassessed values are retained.
