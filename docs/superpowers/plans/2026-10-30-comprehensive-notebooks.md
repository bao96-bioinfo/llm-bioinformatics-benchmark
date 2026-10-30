# Comprehensive notebooks implementation plan

> **For agentic workers:** Use superpowers:executing-plans for integration and superpowers:dispatching-parallel-agents for disjoint paper investigations. The user explicitly requested execution without step-by-step approvals.

**Goal:** Deliver two comprehensive, executed notebooks with per-case reliability diagnoses and substantive per-paper computational reanalysis.

**Architecture:** Read immutable agent outcomes, add a separate reliability ledger and isolated paper-specific diagnostic fits, then render two notebooks from verified portable summaries. Source investigations run in disjoint per-study folders. No new model outputs or original-score changes.

**Tech Stack:** Existing Python/NumPy/Matplotlib/nbformat environment; isolated pinned R/DESeq2 and separately recorded historical edgeR/limma dependencies as needed.

**Spec:** `docs/superpowers/specs/2026-10-30-comprehensive-notebooks-design.md`.

## Global constraints

- Preserve every frozen scientific file and all 780 identities.
- Preserve the existing notebook's prose/panels and source-folding preference while extending it.
- Separate actual author code from reconstructed methods and record exact input/library versions.
- Do not contact authors or silently substitute a different comparison.
- Publish results only after execution, scientific checks, notebook replay, visual review and a fresh whole-change review.

## Review focus

- Gene-family changes must not inflate overlap by hiding absent genes; report shared and union-based quantities.
- Alternative valid methods must not become errors merely because a preferred recipe differs.
- Data-driven reconstruction of the published tested family must be explicitly labelled conditional.
- Statistically incomparable tests and different timepoints/cohorts must stay separate.
- All failure labels must link to saved evidence and distinguish original strict failure from recovered final analysis.

### Task 1: Per-paper computational investigations

**Files:** `analysis/reanalysis/GSE*/`, `registry/manuscript_reanalysis/GSE*.json`, `docs/research/manuscript-reanalysis/GSE*.md`; local outputs under `results/manuscript_reanalysis/GSE*/`.

**Interface:** Each dossier supplies `study_id`, `source_dossier`, `data_checks`, `code_inspection`, `experiments` (ID, hypothesis, fixed/changed factors, script, inputs, environment, outputs, numerical metrics), `agent_comparison`, `conclusions`, `remaining_inputs`, and provenance paths/hashes.

- [x] Inspect existing source files/code and choose tests that can resolve identified discrepancies.
- [x] Retrieve missing original public code/results as necessary, with primary URLs and fixed revisions.
- [x] Execute isolated fits/checks and validate identity, orientation, feature families and numerical summaries.
- [x] Write a substantive conclusion per paper with exact evidence and any specific indispensable missing input.

### Task 2: Reliability beyond exact matching

**Files:** `analysis/reliability.py`, `scripts/assess_reliability.py`, `tests/test_reliability.py`, `registry/reliability-assessment-001.json` and local detailed records.

**Interfaces:** `compare_gene_results(a,b)` returns shared/union feature coverage, effect concordance and DEG overlap; `assess_run(episode,audit)` returns trace/code/metadata checks, diagnoses and evidence; repeated-run comparisons retain the study/configuration/prompt as the unit.

- [x] Add failing tests for filtered-row equivalence, reversed effects, missing q-values, union versus intersection DEG overlap and study-stratified repeatability.
- [x] Audit every strict failure and all final disagreements; record code-level method differences and investigate material groups.
- [x] Compute ordinary-run scientific/integrity checks and repeatability, preserving nonadjudicated choices explicitly.
- [x] Verify the complete 780-case ledger and all group denominators.

### Task 3: Two comprehensive notebooks

**Files:** Extend `scripts/build_format_recovery_notebook.py` and its prose source; create `scripts/build_published_reanalysis_notebook.py`; target the two notebooks named in the spec.

- [x] Preserve and extend the existing reliability walkthrough with failure inspection and ordinary-analysis assessment.
- [x] Build 13 paper sections from actual data/code/comparisons and diagnostic experiments; add evidence-based manuscript synthesis.
- [x] Execute both notebooks, inspect each individual figure, verify figures against saved summaries and check local/portable modes.

### Task 4: Review and publication

- [x] Run relevant/full checks, compare frozen-file hashes, and obtain one fresh whole-change review.
- [x] Resolve material findings and verify deliverables. Publication follows the existing authorization for main; the final response records the pushed commit and specific missing source input.
