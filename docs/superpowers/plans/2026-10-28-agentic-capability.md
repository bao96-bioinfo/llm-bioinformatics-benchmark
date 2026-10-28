# Agentic Capability Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Launch the computational-reference, ordinary/specific-instruction evaluation without mandatory external analyst recruitment.

**Architecture:** Add a versioned capability suite with computational reference admission, matched primary cases, bounded automated endpoints and a replay notebook. Reuse the current provider adapters, isolated runner and schedule metadata; preserve the older human-reviewed suites.

**Tech Stack:** Existing Python/R environment, NumPy, Matplotlib, nbformat, unittest, pinned Docker runtime and authenticated Codex/Claude CLIs.

**Spec:** `docs/superpowers/specs/2026-10-28-agentic-capability-design.md`

## Global Constraints

- Exactly two primary conditions, six active configurations and five repeats; Wenric separately from 12 new studies.
- Byte-identical visible inputs across instruction conditions; no answer values or reference script in agent inputs.
- Computational admission and endpoints never imply human approval or universal scientific validity.
- Original candidates, past outputs, published branches and old review gates remain traceable; new runs use fresh paths.
- Default notebook and command execution make no model calls; live execution requires an explicit switch and matching preflight.
- No invented performance figures, hidden-score feedback or selection of the best attempt.

## Review Focus

- A missing or stale computation check, sample mismatch or nonestimable design must block admission before model calls.
- Ordinary prompts must not accidentally receive the reference recipe through a shared input file.
- An agent can faithfully report a different analysis; reference mismatch must not contaminate the report-consistency endpoint.
- Duplicate, missing, edited or unexecuted output artifacts must not count as a completed analysis.
- Missing runs, provider outages and work-in-progress folders must remain distinguishable from model failures and complete estimates.

---

### Task 1: Computational reference admission and matched primary cases

**Files:** create `src/ai4de/computational.py`, `src/ai4de/capability_cases.py`, `configs/capability.json`, `tests/test_capability_cases.py`; modify `src/ai4de/protocol.py`.

**Interfaces:** `validate_computational_reference(packet_path)` returns a hash-bound computational validation report and effective contract; `build_capability_cases(packet_path, destination, protocol, paper_claim=None)` writes two cases with `evaluation_mode=computational_protocol` and a common input hash. `validate_protocol` recognizes the exact two-condition capability suite.

- [ ] Write and run failing tests for stale reference evidence, raw-data/sample/design integrity, matched inputs, no recipe leakage and preserved human-review status.
- [ ] Implement the admission and case builders; add a frozen versioned protocol using the existing model matrix.
- [ ] Run `PYTHONPATH=src:tests .venv/bin/python -m unittest discover -s tests -v` and commit.

### Task 2: Separate execution, reporting and reference-agreement outcomes

**Files:** create `src/ai4de/capability_scoring.py`, `src/ai4de/capability_analysis.py`, `tests/test_capability_scoring.py`, `tests/test_capability_analysis.py`; modify the CLI to dispatch the capability suite.

**Interfaces:** `score_capability_episode(run, case)` returns separately labeled endpoint fields and diagnostics. `summarize_capability(schedule, scores)` returns per-study/condition/configuration metrics, equal-domain estimates, paired effects and published-claim comparison rows. Main CLI prepare/score dispatches by declared suite.

- [ ] Write and run failing fixture tests: a valid executed divergent analysis has reporting fidelity but not reference agreement; missing/edited code and invalid tables fail; outages remain holds; partial schedules suppress final aggregates; duplicates/hash mismatches are rejected.
- [ ] Implement scoring and aggregation without a human-review prerequisite for this suite, retaining legacy validation unchanged.
- [ ] Run the whole suite and commit.

### Task 3: Batch preparation, figures and procedure notebook

**Files:** create `src/ai4de/capability_plotting.py`, `scripts/run_capability_evaluation.py`, `scripts/build_capability_notebook.py`, `notebooks/agentic_de_capability.ipynb`, `docs/research/running-capability-evaluation.md`, `tests/test_capability_release.py`; update README/status and superseded-plan notes.

**Interfaces:** Batch `prepare` validates all registry references, saves 26 immutable cases and the 780-episode schedule; `run --execute` refreshes the matching preflight and runs/resumes without overwriting; `summarize` saves a new result version and exports six individual panels plus composition. Defaults are dry and replay-only. `plot_capability_panel(panel, summary, out)` and `plot_capability_overview(summary, out)` never synthesize observations.

- [ ] Write and run failing tests for empty plots, correct dispatch, archived attempt preservation and schedule/input mismatch rejection.
- [ ] Implement the commands, primary notebook and all panel functions; prepare the real candidate batch and inspect reference/paper-claim manifests.
- [ ] Run full tests, replay the primary notebook and check the existing notebook for regressions. Preserve logs and commit.

### Task 4: Independent software review and actual execution

- [ ] Request one fresh whole-change review; fix important findings with regression tests and record decisions.
- [ ] Verify the exact release and publish authorized project updates with normal commits; do not claim unrun results.
- [ ] Launch through the authorized available interface or request the single concrete authenticated-terminal command if the known environment restriction remains.
- [ ] Inspect actual outputs, recompute summaries and export/inspect empirical panels when available. If terminal execution is pending, state exact remaining work and keep prepared artifacts ready.
