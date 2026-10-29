# Capability Completion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Recover unfinished scheduled jobs while preserving all original evidence and produce 780 terminal model outcomes.
**Architecture:** A standalone supervisor imports the frozen runner, waits for the current launcher, keeps append-only recovery directories and selects the first terminal outcome. It exports original and recovery-aware summaries separately.
**Tech Stack:** Existing Python 3.12 environment, unittest, psutil, fcntl, frozen AI4DE functions.
**Spec:** docs/superpowers/specs/2026-10-29-capability-completion-design.md

## Global Constraints

No frozen source, prompts, settings, schedule or scorer edits. No retries of terminal model failures. No overwritten attempts. Sequential launch with an exclusive lock and active-process detection. New calls need explicit --execute. Stop honestly if retry ceilings are exhausted.

## Review Focus

- A format failure must never trigger retry-until-success.
- A partially written or corrupt completed result must not be silently discarded.
- A prior attempt's changed files must invalidate recovery lineage.
- Concurrent supervisors/legacy workers must not launch duplicate jobs.
- Summary selection must retain exactly one valid outcome per original schedule row.

### Task 1: Append-only completion supervisor and verification

**Files:** create scripts/complete_capability_evaluation.py and tests/test_capability_completion.py; document operation in docs/research/running-capability-evaluation.md.
**Interfaces:** consumes original release schedule, verified runtime, run_episode, preflight, frozen scorer/summary/plot functions; produces recovery policy, per-attempt lineage receipts, selected manifest, original/recovered exports and completion receipt.

- [x] Write behavioral tests for first-terminal selection, terminal-failure preservation, interruption selection, corrupt-record rejection, retry ceiling, prior-attempt mutation, process exclusion and lock contention. Run and observe failure before implementation.
- [x] Implement the standalone supervisor and dry-run CLI; observe tests pass. Run the complete existing unittest suite and frozen-release validation.
- [x] Obtain one fresh read-only review and resolve important findings before live launch.
- [ ] Commit/publish the operational amendment; launch detached under the user's existing authorization, adopt PID23201 only with matching creation time, and verify live progress/heartbeat.
- [ ] Inspect completion receipt and recompute all 780 selected outcomes; keep this task unfinished while execution remains active.
