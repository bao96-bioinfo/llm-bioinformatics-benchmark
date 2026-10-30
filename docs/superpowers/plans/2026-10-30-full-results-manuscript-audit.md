# Full Results and Manuscript Audit Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans for the integrated audit. Use superpowers:dispatching-parallel-agents for disjoint study-source investigations. Never modify frozen scientific artifacts or the user's open notebook.

**Goal:** Explain the completed agents' performance and their differences from published DE results using verifiable computational and source evidence.

**Architecture:** A separate post-run audit reads frozen selections and produces evidence tables without overwriting scores. Independent study dossiers supply original methods, code and comparable published outputs. One integrated report/notebook connects these sources to actual agent code, tables and claims.

**Tech Stack:** Existing Python environment, pandas/numpy/scipy/matplotlib/nbformat; original pinned R container only for isolated, reviewed reproductions that are necessary and feasible.

**Spec:** `docs/superpowers/specs/2026-10-30-full-results-manuscript-audit-design.md`.

## Global constraints

- Preserve all 780 identities and original strict/assisted selections; no new model calls or score-based selection.
- Keep all new work in ai4de; do not change frozen source, prompts, inputs, references or attempts.
- Match cohort/contrast/identifiers before numerical paper comparison. Unknown information remains unknown.
- Separate actual computational/reporting errors, checker limitations, alternative methods and unresolved judgments.
- Original-paper error attribution requires direct evidence; disagreement alone is insufficient.
- Do not contact authors. Preserve user notebook edits and create a separate audit notebook.

## Review focus

- A different cohort/contrast or filtered-only table must not become an apparent whole-transcriptome disagreement.
- Identifier duplicates, version stripping, zero counts and absent genes must not be silently repaired or counted as concordant.
- Executed driver evidence and non-dictionary settings need interpretation without replacing the original score.
- Missing adjusted p-values and conservative/rounded reporting differ from invented data.
- A report's claimed method is not proof of the executed code; timing must include original/recovery segments without double-counting copied traces.

### Task 1: Source evidence across all 13 studies

- [x] Investigate primary paper, GEO, supplements and linked code for each study in disjoint study groups.
- [x] Save source dossiers using the spec interface; archive accessible code/result files with hashes and exact comparison notes.
- [x] Verify source findings, classify comparability, and expose unresolvable gaps without imputing answers.

### Task 2: Full computational audit

**Files:** `analysis/capability_audit.py`, `scripts/audit_capability_results.py`, `tests/test_capability_audit.py`.

**Interfaces:** `audit_run(episode, selected_path, original_score) -> dict` reads actual artifacts and records evidence/metrics; `compare_result_tables(agent_rows, published_rows, mapping) -> dict` enforces declared identifiers/contrast and reports comparison coverage. CLI writes new results and provenance.

- [x] Add meaningful fixture tests for matched/changed gene universes, reversed contrasts, missing values, rounded reports, execution through a recorded driver and incomparable published tables; confirm failures before implementation.
- [x] Implement the read-only audit and descriptive comparison helpers, retaining source evidence and original score fields.
- [x] Run the audit over all 780 selected outcomes, inspect discrepancy groups and validate all denominators against the frozen schedule.
- [x] Investigate actual flagged code/report examples and independent numerical checks; reserve unresolved categories for judgments unsupported by the available evidence.

### Task 3: Paper comparison and investigation

- [x] Compare matched original tables and prespecified claims with every relevant agent table/report; distinguish absent, filtered and unassessed cases.
- [x] Inspect original code where retrieved and compare it with executed agent code. Use isolated reproductions only where inputs/settings are identifiable; record code versions and limitations.
- [x] Produce a per-study evidence table explaining differences, including agent error, original-paper candidate inconsistency, staging/method/threshold/cohort differences and unresolved causes.

### Task 4: Report, notebook and verification

**Files:** `docs/research/full-results-audit-003.md`, `scripts/build_audit_notebook.py`, `notebooks/agentic_de_audit.ipynb` and `.executed.ipynb`, `registry/full-results-audit-003.json`.

- [x] Generate readable summaries and individual panels with explicit coverage and intuitive walkthrough text.
- [x] Replay the new notebook, verify figures/data against saved audit outputs and original source hashes, and run relevant tests.
- [x] Obtain a fresh whole-change review, resolve material findings, publish the reviewed deliverables and summarize established findings and remaining evidence gaps. Publication is recorded in the final Git commit/remote verification.
