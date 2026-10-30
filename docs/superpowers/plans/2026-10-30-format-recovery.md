# Format-only recovery implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Continue 114 failed analyses with at most five format-only recovery rounds each, preserving all original evidence and 780 scheduled identities.

**Architecture:** A standalone continuation loop imports the frozen tools, model adapters and validator. A standalone supervisor binds original selections, writes numbered immutable attempts, enforces the budget, and exports explicitly assisted results. The reporting timer accepts a phase, and a notebook reads the new artifact layout.

**Tech Stack:** Existing Python virtual environment, unittest, standard library, frozen AI4DE modules, existing plotting/notebook packages.

**Spec:** `docs/superpowers/specs/2026-10-30-format-recovery-design.md`

## Global Constraints

- No changes in `src/ai4de`, `prompts`, original runs, release or scores.
- Five recovery rounds per failed case; 32 accepted action slots total; no scientific clarification.
- Preserve all 780 identities and all attempts; retain first completion, never select by grade.
- All writes in ai4de; no duplicate evaluation workers or reporters; no model calls without `--execute`.

## Review Focus

- A killed round has partial filesystem writes; next round must use the last finalized source and consume the interrupted round.
- A source or runtime changes after preflight; launching must reject changed binding.
- A lock contender must not overwrite the real supervisor's status.
- A formatting question includes scientific requests; supplied feedback must remain constant and contain no hidden task information.
- A partial export or old completion receipt must not cause another model call or prematurely stop the new timer.

### Task 1: Continuation and immutable round accounting

**Files:** Create `scripts/format_recovery.py`, `tests/test_format_recovery.py`.

**Interfaces:** `inspect_chain(episode, baseline_record, recovery)` returns attempts/source/selected/eligibility; `reserve_round(job, recovery, policy_hash)` reserves at most five immutable round directories; `continue_episode(episode, source, destination, runtime, amendment)` resumes public transcript/trace/workspace with fixed feedback and remaining action slots.

- [ ] Write tests for preserved original task/history, real file actions after correction, repeat-invalid failures, action-limit exhaustion, five-round cap, completed-case refusal, source mutation and interrupted fallback; mock only transport/runtime validation.
- [ ] Run tests: expected missing implementation failure.
- [ ] Implement independent workspace copies, strict validation, append-only artifacts, policy metadata and five-round accounting.
- [ ] Run focused tests and full suite: expected all pass. Commit.

### Task 2: Supervisor, exports and phase-aware reporting

**Files:** Create `scripts/recover_capability_formats.py`; extend `tests/test_format_recovery.py`, `scripts/schedule_capability_reports.py`; create reporter tests as needed.

**Interfaces:** Supervisor consumes Task 1 chains and existing frozen release/runtime/baseline selection; writes `status.json`, `policy.json`, selections/scores/summaries and completion receipt in new roots. Timer `--phase format-recovery` watches only this phase's completion receipt.

- [ ] Write failing tests for complete 780 identity binding (small fixture schedule), no retry of completed cases, five-round ceiling, partial-export restart, policy/runtime change, duplicate lock and receipt routing.
- [ ] Implement sequential passes, preflight, original binding checks, artifact exports, reporter retargeting and disk guard.
- [ ] Run focused tests and full suite: expected all pass. Commit.

### Task 3: Review, launch and inspectable results

**Files:** Create recovery notebook builder/notebook and research run record; update README status with exact facts.

- [ ] Build a notebook with strict vs assisted labels, original prompts, correction messages, outputs, scores and individual panels; keep model calls disabled.
- [ ] Verify frozen release and original 780-row selection, full suite and dry run; perform fresh whole-change review and one tested fix pass for material findings.
- [ ] Launch exactly one recovery supervisor, verify first saved continuation, continue existing 30-minute reporting with the new phase.
- [ ] On completion verify 780 unique outcomes and budget/lineage, summarize actual successes/failures, execute the results notebook and inspect figures. Do not claim all analyses completed if the budget leaves failures.
