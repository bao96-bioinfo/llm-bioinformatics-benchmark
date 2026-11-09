# Three-instruction DESeq2 study implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Complete the approved 270 fresh DESeq2 analyses, independently assess their numerical and design evidence, and deliver two explanatory executed notebooks.

**Architecture:** Add a versioned `scripts/instruction_study/` package, leaving frozen capability/robustness software unchanged. Reuse the bounded append-only action runner, provider transports and restricted Docker executor. Public packets, evaluator-only references/publication tables, primary episodes and derived assessment files remain separate. All implementation stays in the requested ai4de checkout on branch `ai4de-three-instruction-v2`; pre-existing edits are preserved.

**Tech Stack:** Existing Python 3.12 environment, stdlib/numpy/matplotlib/nbformat/nbclient; existing pinned R 4.5.2/DESeq2 1.50.2 container; existing GPT/Claude CLI adapters.

**Spec:** `docs/superpowers/specs/2026-11-08-three-instruction-numerical-comparison-design.md`, approved by the user on 8 November 2026 with explicit instruction to proceed through the completed notebooks without another handoff.

## Global constraints

- Three studies: GSE194273 (8 libraries), GSE322686 (9), GSE218522 (24).
- Three instructions: `general`, `specific`, `specific_covariate`; six existing GPT/Claude configurations; five repeats; exactly 270 identities, of which 90 are publication-comparison cases.
- DESeq2 only. Evaluated agents cannot see author DE methods/code, publications, published values, source-derived claims or prior investigator interpretations.
- The two specific arms share every numerical setting and baseline design; `specific_covariate` may justify a different primary covariate model. Common reporting: adjusted p<.05 and absolute unshrunk LFC>=1.
- Same input bytes across arms; fresh baselines because cohorts/metadata change. No changes to the previous 780 outcomes or stopped robustness run.
- Reuse 32 accepted actions, 600-second model timeout, five format-only rounds, and three recorded operational attempts. No scientific feedback or best-result selection.
- Compute MSE/Pearson/Spearman for effect/raw-p/adjusted-p, original and negative-log10 scales for p-values, full comparable table and publication-DEG subset, with coverage/zero/missing handling explicit.
- Keep exactly two main notebooks; archive their current bytes first. Explain experiment before every figure and axes/denominators/results afterward.

## Review focus

- Full GEO/XLSX/config sources can contain publication answers: public allowlists and contamination fixtures must reject them.
- Extra fitting groups must remain in counts and factor levels while the target contrast/filter minimum still uses the two requested groups.
- Independent filtering, missing statistics and stabilized publication effects must not become fabricated negative calls or exact numerical matches.
- A justified adaptive model must not be failed merely for differing from the fixed reference; distinguish execution, numerical replay, report fidelity and design review.
- Interrupted writes, stale qualification, alternate output directories and provider failure must not duplicate or silently reselect scientific cases.

## Files and interfaces

- `scripts/run_instruction_study.py`: CLI for prepare, qualify, run, status, assess and notebooks.
- `scripts/instruction_study/inputs.py`: deposited source extraction, metadata allowlist, private provenance and deterministic publication-independent report panel.
- `scripts/instruction_study/release.py`: immutable protocol/prompts/cases/schedule, private publication copies, release/hash validation.
- `scripts/instruction_study/qualification.py` and `reference.R`: three full-cohort reference executions, engineering checks and bound qualification receipt.
- `scripts/instruction_study/supervisor.py`: schedule ownership, resume, status, stop and completion identity checks around `robustness.execution.run_episode`.
- `scripts/instruction_study/assessment.py`, `numerics.py`, `inspect_fit.R`: own-table integrity, BH/report checks, numerical comparisons, saved-object inspection and repeated-run summaries.
- `scripts/instruction_study/notebooks.py`: standalone panels plus two readable notebooks and archive/provenance records.
- `configs/instruction_study.json`, `prompts/instruction_study/`: new fixed protocol and exact scientific texts.
- `tests/test_instruction_inputs.py`, `test_instruction_release.py`, `test_instruction_execution.py`, `test_instruction_assessment.py`: meaningful edge/identity/leakage/numerical tests.
- `docs/research/three-instruction-study.md`: commands, output map, assumptions and actual completion state.

## Task 1: public inputs and frozen release

Consumes approved spec, deposited source counts/GEO metadata, existing original result extractions evaluator-side.
Produces `build_inputs(study_id: str, output: Path) -> dict`, `prepare_release(output: Path) -> dict`, `load_release(path: Path) -> dict`; release contains cases, protocol, private references and 270-row schedule.

- [x] Write and run failing tests for full-cohort extraction, target-group filtering minimum, exact sample mapping, deterministic nonpublication panel, prohibited public files/fields, matched-arm input bytes, unique 270 identities and tampered release rejection.
- [x] Implement extraction from raw GEO/counts (never derived publication families), remove documented counters, preserve known constants/redundancy, build field definitions and unavailable-field notes. Verify overlapping source counts against old packets without adopting their reduced cohorts.
- [x] Implement all three prompts and schedule. Preserve common action output contract. Explicitly permit primary covariate revision only in the third arm. Keep fixed numerical settings identical between the two specific arms.
- [x] Prepare `data/instruction-study/release-001`; check counts and allowed files for every case and freeze private metadata-grounded decision ledger before model calls.
- [x] Run `env PYTHONPATH=src:scripts:tests .venv/bin/python -m unittest test_instruction_inputs test_instruction_release -v`, inspect actual public files and commit only task-owned source/tests.

## Task 2: numerical references and release qualification

Consumes `load_release`, pinned runtime, bounded TaskTools/provider APIs. Produces `qualify(release: Path, runtime: Path, output: Path, execute: bool) -> dict` and artifact-bound `seal.json`.

- [x] Write and run failing tests for additional condition levels, required target levels, rank failure, stale software/input bindings and invalid qualification artifacts.
- [x] Add a separate reference R program for complete cohorts, preserving the existing recipe and explicit target-group filter minimum. Save fitted objects, model matrices, counts/coverage, full results and sessionInfo.
- [x] Execute all three evaluator references in restricted containers. Verify raw counts, independent units, design rank and result integrity. Do not expose reference programs or values publicly.
- [x] Run access checks for all six settings and real text/arithmetic code-execution fixtures at low effort for each provider. Save their actual responses and isolation evidence, distinct from scientific cases.
- [x] Bind final release, runtime, scientific execution software and all qualification outputs in a seal; test stale seal rejection. Commit implementation and test changes.

## Task 3: safe concurrent execution and recovery

Consumes release/schedule/qualification, `run_episode(...)`. Produces `supervise(release, runtime, qualification, output, execute=False, workers=3) -> dict` and `status(release, output) -> dict`.

- [x] Write and run failing tests for schedule-wide exclusivity across output directories, partial finalization resume, terminal identity validation, cumulative budgets, stop behavior and truthful failure counts.
- [x] Reuse the frozen event-based runner. Build a single coordinator with persistent schedule ownership, per-episode locking, immutable bindings, six-worker upper bound, and status updates. Refuse orphan writers/containers before resume.
- [x] Preserve strict and assisted results separately. Never rerun terminal scientific failure for a better answer; diagnose operational interruption without resetting budgets or contaminating the transcript.
- [x] Add a resumable CLI and completion verifier requiring all 270 exact identities and preserved artifact receipts. Do not confuse terminal outcomes with 270 completed analyses.
- [x] Run targeted execution tests and the full suite; request one fresh-context prelaunch review of new release/execution/assessment software. Fix important verified defects before scientific launch.

## Task 4: assessment and independent verification

Consumes immutable episodes and private source tables. Produces `assess(release: Path, run: Path, output: Path) -> dict`, per-run/gene metrics, failures ledger, repeat comparisons and numerical source mappings.

- [x] Write and run failing tests for exact versus correlated vectors, ties, missing/zero p-values, duplicate IDs, source-only rows, reversed direction, data-derived genes versus publication-selected subset and valid design changes.
- [x] Implement numerical metrics with explicit comparable denominators and observed source precision. Keep original p-scale and negative-log10 results separate and match same genes in control deltas.
- [x] Verify successful code/result receipts, parent-driver artifacts, own-table BH, declared cohort/contrast and report claims/counts. Inspect/re-extract saved model objects where available; replay documented models where feasible. Mark unverifiable properties explicitly rather than infer a pass from similar numbers.
- [x] Assess covariate/design evidence against the pre-run ledger for all arms. Require extra audit artifacts only in the third condition. Preserve source-linked reasons and distinguish limitations, abstention and implementation error.
- [x] Compute all five-repeat comparisons within study/model/arm, then summarize by study; no pooled independent-gene inference. Independently recompute critical summary statistics and compare with source tables.
- [x] Commit tested assessment code before frozen scientific launch; post-run changes may repair presentation or verified assessment defects only with versioned provenance and without outcome-driven metric selection.

## Task 5: run the approved experiment and investigate discrepancies

Consumes sealed release and approved 270-case scope; produces saved actual episodes and independently reviewed results.

- [x] Launch one detached resumable coordinator after prelaunch review and qualification. Keep it in this project's new run directory and maintain user-requested progress reporting without duplicate timers/workers.
- [x] Monitor saved outcomes and live status through all 270 cases, diagnosing actual operational blockers. Continue independent artifact/notebook work while jobs run. No increase of repetitions, format budgets or scientific feedback.
- [x] Verify all identities and terminal/completed counts; assess saved tables only. Report any genuine terminal failure without concealing it.
- [x] Dispatch a fresh independent numerical-gap reviewer to read primary sources, first record hypotheses, then investigate new covariate-arm results with controlled calculations. Reused earlier reconstructions remain explicitly secondary evidence. Reviewer outputs never enter evaluated episodes.
- [x] Summarize verified causes, unresolved missing information and sample/gene examples. Preserve all original results and each diagnostic calculation.

## Task 6: complete the two notebooks and handoff

Consumes current results and review evidence; produces updated 01/02 notebooks, figures, reader guide and manifest.

- [x] Archive the existing two notebook files byte-for-byte with hashes before replacement, including pre-existing user edits. Do not create extra top-level notebooks.
- [x] Build each panel from a standalone plotting function and an individual notebook cell. Add full experiment explanation before each figure and simple axis/denominator/numerical interpretation afterward. Include exact prompt, chosen covariates, executed code, model responses and per-gene inspection links.
- [x] Notebook 01 covers all three instructions and preserves clearly labeled historical evidence. Notebook 02 has one section per eligible study, with actual publication-versus-agent effect/raw-p/adjusted-p panels and controlled discrepancy explanations.
- [x] Execute both notebooks, inspect every figure and check no cell errors, broken artifact links, missing identity coverage or unsupported completion claims. Independently compare displayed numbers with saved assessment files.
- [x] Update README/run guide and approved design status. Commit only task-owned changes; integrate into the requested checkout without overwriting unrelated edits. Provide concise final counts and clickable notebook links, with any actual unresolved limitation.

## Plan self-review

The plan covers public blinding, full cohorts, all three instruction packages, unchanged numerical specification, 270-case accounting, strict/assisted distinction, adaptive-model assessment, full-table numeric metrics, independent post-run review, and two completed explanatory notebooks. New code is versioned outside frozen paths. Source preparation and observed outcomes remain separate from prior studies. Approval and execution are already supplied by the user's latest message; no additional plan or execution-method permission is required.

## Completion record — 9 November 2026

All six tasks are complete. The final batch contains 270 reports (252 strict, 18 after one format-only reminder), 90 original publication comparisons and 540 repeat-pair comparisons. All 270 cases and all 90 covariate outputs received an explicit independent review. Both notebooks executed successfully: 74 code cells, 35 embedded and visually checked figures, no cell errors or broken local Markdown links. The final software suite passed 284 tests; a separate NumPy/SciPy implementation verified 450 statistic/scale combinations. Strict export/replay failures and review findings remain visible. See `registry/instruction-study-completion-001.json` and `docs/research/three-instruction-study.md`. The prior stopped robustness experiment was not resumed.
