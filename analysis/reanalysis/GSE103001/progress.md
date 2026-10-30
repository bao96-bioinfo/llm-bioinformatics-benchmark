# Oncology investigation ledger

Plan: docs/superpowers/plans/2026-10-30-comprehensive-notebooks.md

- Source dossiers, AGENTS, spec and plan read.
- Ruling: isolated study folders in shared authorized workspace; root handles branch/workspace/review and notebook integration. No commits or model calls.
- Ruling: diagnostic scientific scripts use numerical invariants and original-source reconstruction checks rather than unit tests that mirror implementation.
- Studies: GSE103001, GSE190384, GSE200616, GSE239853.

- Executed all4 study investigations; current DESeq2; current/historical limma; original full input matrices; all60 final tables per study.
- Ruling: source formula diagnostic identifies total degrees of freedom, not residual/prior degrees of freedom individually. Model attribution uses both exact30 source profiles and independently fitted full-family hyperparameters.
- Ruling: source1320 thresholds were inferred from observed boundaries, then confirmed against independent all-input Wald/pooling reconstruction; no source gene-ID conditioning.
- Diagnostic implementation corrections: scalar DESeq theta unsupported (used explicit fixed quantile BH); joint LRT formula check requires nested matrices/numeric contrast; GSE190384 WT/MUT title classification corrected and asserted before final run; blank all-zero raw header row excluded. All final fits have successful recorded executions.
