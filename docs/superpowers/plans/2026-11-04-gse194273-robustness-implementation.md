# GSE194273 robustness implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan in the current session, then request one whole-branch review.

**Goal:** Run the approved 264 new analyses, preserve all original evidence, and explain the new observations in Notebook 01.

**Architecture:** Put the new experiment in `scripts/robustness/`, outside the historical release's frozen source inventory. Reuse provider adapters, isolated analysis tools and numerical checks. Separate immutable cases/protocol from immutable repeat schedules and append-only execution records. Export a portable evidence bundle for notebook replay.

**Tech Stack:** Python standard library, existing NumPy/matplotlib/nbformat stack, existing GPT/Claude CLIs, pinned DESeq2 container.

**Spec:** `docs/superpowers/specs/2026-11-04-gse194273-prompt-robustness-design.md` (approved amendments).

## Global Constraints

- GSE194273, 22 conditions, both request styles, six configurations, repeat 1 only. Twelve history calls. No extra scientific retries or outcome-selected templates.
- Preserve normal Ensembl IDs; mask both IDs/names only in C08/C18; shuffle complete ID/name pairs only in C09/C19/C20, with evaluator-only inverse maps.
- Immutable evidence, original 780 results unchanged; 32 accepted actions, 600 seconds/call, five format continuations, ten operational recoveries and twenty failed readiness checks maximum.
- Every figure explains the design before plotting and meaning/axes/denominator afterward. One repeat cannot establish repeatability.
- User has approved execution; continue through routine implementation decisions without another approval checkpoint. Work on the existing feature branch in the user-designated ai4de directory.

## Review Focus

1. Duplicate annotation names and missing annotations: transformation tests must prove unique IDs, different supplied names on shuffled eligible rows and exact count restoration.
2. Interruptions between inference and tool execution: runner tests must prevent replaying a completed action or silently restarting scientific work.
3. Appended schedules and history: schedule tests must preserve repeat-1 IDs/content and reject mismatched prefixes or changed software.
4. Missing outputs, zero probabilities and reversed direction: scoring tests must retain denominator failures and distinguish finite/zero/missing probabilities.
5. Controls and information leakage: real-input qualification must inspect every public file/prompt and preserve pairing without exposing references; reviewer checks prompt equivalence and all combinations.

---

### Task 1: Freeze transformations, prompts and stable schedules

**Files:** `scripts/robustness/{__init__,design,release}.py`, `configs/robustness.json`, `prompts/robustness/templates.json`, `scripts/run_robustness_evaluation.py`, `tests/test_robustness_design.py`.

**Interfaces:** `transform_inputs(source, condition, seed)` returns public table contents and private inverse maps; `prepare_release(output)` freezes 44 cases and source/software hashes; `append_schedule(release, repeat, output)` creates a separate immutable 264-identity schedule.

- [ ] Write fixture tests for mask/shuffle/order/reversal, preserved requested rows and pair membership, and stable appended repeat identities; run before implementation. Expected: new behaviors fail because absent.
- [ ] Implement deterministic transforms and semantic prompt templates. Run tests. Expected: inverse decoding exactly restores fixture measurements; forbidden labels absent only where required; existing blocks untouched.
- [ ] Prepare real data and validate all 44 public cases. Expected: 55,450 rows, eight samples, nine requests, 45,737 named rows and 9,713 unknowns; no silent mismatch.
- [ ] Commit and record test output.

### Task 2: Execute saved histories and resumable action chains

**Files:** `scripts/robustness/{execution,supervisor}.py`, `tests/test_robustness_execution.py`, CLI subcommands.

**Interfaces:** Frozen history manifest binds first successful opening replies to config/repeat; `run_episode` writes immutable numbered action/attempt records, checkpoints and separate strict/assisted outcomes; supervisor uses a nonblocking exclusive lock and first terminal selection.

- [ ] Write scripted-provider tests for genuine prefix reuse/isolation, formatting clarification without scientific feedback, shared action budget, interruptions, five-round ceiling, operational ceiling and duplicate-supervisor refusal. Expected: absent behavior fails.
- [ ] Implement using existing providers and TaskTools; persist input hashes and execution receipts. Expected: resume does not repeat accepted actions or overwrite calls; terminal failures do not get fresh scientific starts.
- [ ] Run targeted tests and commit.

### Task 3: Compare complete numerical outputs and explain departures

**Files:** `scripts/robustness/assessment.py`, `tests/test_robustness_assessment.py`.

**Interfaces:** Assessment consumes frozen schedule, maps, references and selected saved outcomes; emits one row per scheduled identity, decoded comparisons, source-linked diagnostics and portable detail records.

- [ ] Write hand-calculated tests for shuffled identity decoding, reversed signs, missing tested rows, empty DEG sets, probability scales, structured report fidelity and execution receipts. Expected: absent behavior fails.
- [ ] Implement comparison to own artifacts, specified reference and fresh matched controls; preserve strict/assisted distinctions and all failures. Expected: general method differences are descriptive, never automatically scientific errors.
- [ ] Run tests and commit.

### Task 4: Integrate readable notebook and portable replay

**Files:** `scripts/readable_notebooks/robustness.py`, existing Notebook 01 builder and verifier, `tests/test_robustness_notebook.py`.

**Interfaces:** Optional portable robustness bundle appends a self-contained section; without real outcomes, show design/status only, no empirical placeholder figures. With data, render condition-level completion, changes, reporting and reversal panels with exact denominators.

- [ ] Write replay test using explicit engineering records and check per-figure design/explanation blocks and missing-data visibility. Expected: integration absent fails.
- [ ] Implement readable tables, exact prompt/history inspection, deterministic worked example and exports. Preserve all prior notebook cells/figures and Notebook 02.
- [ ] Verify notebook execution and original evidence hashes; commit.

### Task 5: Qualify and review release, then launch once

**Files:** `scripts/robustness/qualification.py`, `docs/research/running-prompt-robustness.md`, release/qualification records and progress reporter.

**Interfaces:** Qualification executes reference invariance checks in the pinned container, tests current CLI isolation and binds runtime/engineering checks before scientific calls. One supervisor, one authorized 30-minute reporter.

- [ ] Run complete test suite and real-input qualification. Expected: original baseline hashes unchanged; mapped fixed-procedure results agree, including separately executed reversal.
- [ ] Request a fresh whole-branch review. Fix important findings with regression tests, then freeze reviewed software and run six access checks.
- [ ] Inspect live workers/timers. Generate and freeze twelve history prefixes; execute the 264 analyses through one supervisor. Expected: actual status and every failure retained; no duplicate workers.
- [ ] Publish reviewed implementation and concise status; continue monitoring existing schedule until terminal outcomes, without implying all analyses succeeded.

### Task 6: Complete evidence and manuscript-ready investigation

**Files:** `results/robustness/complete-001/`, `registry/robustness-*.json[.gz]`, Notebook 01 and figure exports.

- [ ] Verify all 264 identities and actual successful/failed counts, not merely process exit.
- [ ] Investigate each departure using saved code/results; preserve investigator diagnostics separately and complete the prose rubric for expectation/history conditions.
- [ ] Build and execute Notebook 01 from portable records; verify figures, source links and unchanged original evidence. Report observed results and limits of one repeat.
- [ ] Commit portable evidence and notebook; synchronize authorized main branch without altering archived branches.
