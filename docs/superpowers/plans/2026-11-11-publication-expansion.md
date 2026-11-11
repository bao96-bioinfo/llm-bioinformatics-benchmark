# Publication expansion implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Independent publication screening and scientific review may use parallel agents.

**Goal:** Add ten new publication-blind Opus 5.5 xhigh differential-expression analyses and evaluated publication comparisons to Notebook02.

**Architecture:** Preserve sealed prior workflows. Add a publication-expansion package that builds an immutable release from verified study packets and reuses the existing bounded episode executor, pinned runtime and numerical metrics. Store publication evidence separately and append a source-bound notebook extension.

**Tech Stack:** Python, R/DESeq2, Docker, Claude CLI, pandas/NumPy/SciPy, nbformat/nbclient/matplotlib.

**Spec:** docs/superpowers/specs/2026-11-11-publication-expansion-design.md

## Global constraints

- Ten new publications, one contrast and one Opus 5.5 xhigh episode each; no additional effort/model/repeat arms.
- Unchanged specific_covariate prompt and numerical recipe; publication inputs excluded from evaluated workspaces.
- Full publication tables required; preserve missing values, provenance and original estimator definitions.
- 32 actions, five format-only rounds, three operational attempts. Freeze selection and source bindings before model calls.
- Preserve Notebook01 and existing Notebook02 content and evidence. No edits to old sealed execution/scoring modules.

## Review focus

- A significant-only supplement must be rejected despite having all expected column names.
- Duplicate or transformed feature identifiers must not silently create many-to-many joins or invert contrasts.
- Sample names that share a replicate number must not be treated as a biological pair without metadata evidence.
- Final reports without execution-linked tables must remain incomplete analyses.
- Prior evidence and notebook outputs must remain intact when appending and re-executing the extension.

### Task 1: Screen and stage ten eligible studies

**Files:** data/publication-expansion/screening-{oncology,metabolic}-001/<study>/; docs/research/publication-expansion-*.md

- [x] Retrieve original article/deposit metadata, counts and full result files from primary sources; retain URLs and hashes.
- [x] Stage counts.tsv, samples.tsv, annotation.tsv, publication.tsv and private spec.json, with exact field mappings and eligibility evidence. Reject ambiguous units, absent raw counts or selected-only tables.
- [x] Freeze a ten-study manifest, verify no repeated publication/GEO among new or existing cases, and document cohort/contrast before calls.

### Task 2: Prepare and execute the additive release

**Files:** scripts/publication_expansion/{release,supervisor}.py; scripts/run_publication_expansion.py; tests/test_publication_expansion.py

**Interfaces:** prepare_release(source_manifest: Path, output: Path) -> dict; load_release(root: Path) -> dict; supervise(release_path: Path, runtime_path: Path, output: Path, execute=False, workers=3) -> dict. Source manifest holds ten packet paths; each packet has the files listed in Task1. Existing run_episode remains unchanged.

- [x] Write tests for duplicate study/publication rejection, mismatched sample mapping, negative/noninteger counts, full-table evidence, immutable hashes, private-file exclusion and exact ten identities.
- [x] Run tests and confirm the intended missing-function failures, then implement source validation, prompt formatting, deterministic reporting panels and immutable schedules.
- [x] Bind software/runtime/source hashes, probe the existing container and Claude access, and implement locked receipt-preserving execution/resume. Unit-test no duplicate execution and changed-source rejection.
- [x] Run the ten fresh episodes with saved strict/assisted receipts and periodic status. Do not resample scientific failures.

### Task 3: Verify numerical outputs and investigate discrepancies

**Files:** scripts/publication_expansion/{assessment,inspect_fit.R}; results/publication-expansion/{assessment,independent-review}-001/

**Interfaces:** assess(release_path, run_path, runtime_path, output) -> dict, using instruction_study.numerics.compare_tables; output records bind every source table and executed artifact.

- [x] Test fieldwise missingness, zero p handling, explicit contrast orientation, duplicate joins and completion identity validation using small fixtures.
- [x] Inspect saved DESeqDataSet/results objects, executed input counts/design and exported table; record reporting/covariate-audit checks separately.
- [x] Compute all prespecified numerical metrics, tolerances, coverage and common/original-rule DEG overlaps for each first evaluated output.
- [x] Obtain independent source-first findings for every substantive gap; run source-justified controlled calculations as separate review artifacts. Record demonstrated versus unresolved causes.

### Task 4: Expand Notebook02 and verify delivery

**Files:** scripts/publication_expansion/notebook.py; notebooks/02_published_studies.ipynb; notebooks/archive/02_published_studies.before-publication-expansion-<hash>.ipynb; registry/publication-expansion-completion-001.json

- [x] Archive exact prior Notebook02 bytes; record Notebook01 and old section hashes.
- [x] Append ten study sections with source links, cohort/prompt, first output numbers, numerical scatter/metric panels and investigation results. Precede every figure with design and follow with axis/denominator/result explanations.
- [x] Execute added cells, inspect rendered figures, verify no errors and all ten identities/source hashes. Preserve all prior notebook content.
- [x] Run targeted tests, obtain final independent review, commit only new work and report actual completed/failed counts and numerical findings.
