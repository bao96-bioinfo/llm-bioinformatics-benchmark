# Robustness Covariate Extension Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Complete the stopped robustness experiment and add a comparable specific_covariate arm, then deliver its assessed results in Notebook 01.

**Architecture:** Preserve all sealed historical source and releases. A versioned extension binds existing inputs/history/reference evidence and uses the already qualified episode executor. A locked coordinator and one reporter cover 264 original plus 132 extension episodes.

**Tech Stack:** Existing Python/R/DESeq2 environment, local GPT/Claude CLIs, Docker, unittest, nbformat/nbclient and matplotlib.

**Spec:** `docs/superpowers/specs/2026-11-09-robustness-covariate-extension-design.md`

## Global Constraints

- GSE194273; 22 conditions; ordinary/specific/specific_covariate; six settings; one repeat = 396 identities.
- Preserve old 83 results, twelve histories, prompt/input hashes, code seals and stopped receipts.
- Same numerical inputs and metadata across arms; no publication leakage; no extra repeats.
- 32 turns, 600-second calls, five format rounds, ten operational attempts, twenty failed readiness checks.
- One science writer and one 30-minute reporter; no automatic retries of unknown tool actions.
- No edits to frozen old robustness, capability or instruction-study scientific source.

## Review Focus

- Mutated inherited cases or history prefixes must be rejected before calls.
- Duplicate/missing identities and repeat-block collisions must be rejected.
- Reverse contrast and hidden/neutral identifiers must remain matched to original private maps.
- A finish action without an executed valid table must not count as a successful analysis.
- Added covariate instructions must allow primary-design revision without a contradictory exact-design requirement.

### Task 1: Freeze the extension and validate inherited evidence

Files: create `scripts/robustness_covariate/release.py`, `__init__.py`, `prompts/robustness_covariate/specific_covariate.txt`, `tests/test_robustness_covariate.py`; preserve old files.

Interfaces: `prepare_release(base_release, base_schedule, histories, output)`, `load_release(root)`, `load_schedule(root, path)`, `append_schedule(root, repeat, output)`; returns ordinary release/schedule dictionaries compatible with the frozen executor.

- [x] Write tests for 132 unique new identities, immutable old data, metadata/identity transformations, exact saved prefixes, tamper rejection and explicit design-revision wording; run and see missing implementation fail.
- [x] Implement release/schedule generation and artifact bindings, copy the approved covariate instructions, and verify repeat 2 gives disjoint IDs without launching it.
- [x] Run tests, inspect actual 22 prompts and private input invariance; commit the deliverable.

### Task 2: Qualify, resume and run through one coordinator

Files: create `scripts/robustness_covariate/supervisor.py`, `scripts/run_robustness_covariate.py`, `scripts/schedule_robustness_covariate_reports.py`; tests in the same test file.

Interfaces: qualification verifies inherited reference and engineering artifacts plus extension software; supervision shares historical locks and calls `robustness.execution.run_episode`; combined status reads receipts from both immutable schedules.

- [x] Write tests for full combined identity accounting, duplicate ownership, strict/assisted counts, no terminal receipt on an unfinished episode and history preservation; run failing tests first.
- [x] Implement bounded supervision using the frozen episode runner, plus combined status/terminal receipt and reporter. Do not reset budgets on restart.
- [x] Check local live services, old seal and the three interrupted transcripts; record resumption authorization and saved-result hashes.
- [x] Reuse and verify the executed arithmetic/format qualification for the unchanged executor, verify new seal and code review, resume original 181 episodes and queue 132 new ones. Start exactly one 30-minute reporter. (All 396 completed; reporter sent its terminal notice and exited.)

### Task 3: Numerical assessment and independent discrepancy review

Files: create extension `assessment.py`; outputs in `results/robustness/covariate-001` and a distinct independent-review folder.

Interfaces: aggregate original frozen assessment with new-arm assessments, condition-to-control numerical comparisons and covariate evidence, bound to 396 IDs.

- [x] Test decoding, sign alignment, missing/zero probabilities, execution receipts, and identical-table vs reference distinctions.
- [x] Assess all outcomes; compute numeric and conclusion metrics; inspect metadata/design artifacts.
- [x] Request a separate source-first scientific review for differences/failures, then calculate controlled explanations as warranted.
- [x] Save immutable counts, metrics, trace links and investigation outcomes; never upgrade terminal failures to successful analyses.

### Task 4: Notebook delivery and final verification

Files: extension notebook builder/section; `notebooks/01_agent_analysis.ipynb`; preserve `02_published_studies.ipynb`; new delivery registry.

- [x] Archive the exact current Notebook 01 under its hash.
- [x] Add experiment scope, exact prompts, agent evidence, numerical/control panels, covariate decisions and investigation. Explain figures before and after with denominators and axes.
- [x] Execute notebook; check errors, figure layout and counts against 396 unique identities; run relevant regressions once.
- [x] Commit completed source/delivery, report actual successful-table and terminal-failure counts and limitations. All jobs and downstream assessment/review/notebook work are complete; the existing reporter finished after its terminal notice.
