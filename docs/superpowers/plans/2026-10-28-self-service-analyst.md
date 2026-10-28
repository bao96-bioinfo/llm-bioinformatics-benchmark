# Self-service Analyst Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish a download containing real sequential analyst tasks that require no advance roster or person ID.

**Architecture:** Add self-service task declarations to the existing review format, an offline participant/progress workflow to the client, and a catalogue builder that packages existing validated references and previews. Derive coordinator review roles from returned participation while preserving scientific checks.

**Tech Stack:** Python 3.10+ standard library, unittest, existing HTML form and Git branches.

**Spec:** `docs/superpowers/specs/2026-10-28-self-service-analyst-design.md`

## Global Constraints

- Python 3.10+, standard library only for analyst setup; preserve the supported R/Docker recipe.
- No new scientific model calls, reference fits, simulated human decisions or changes to model settings.
- Preserve historical releases and returns; publish normal commits on `main` and `analyst-request`.
- All data remain in ai4de; compress assignments and check GitHub file sizes before publication.
- A clean ZIP download must support doctor, task listing, first task, return packaging and next task without the author checkout, a roster or `--person`.
- A ready-to-review release is distinct from scientific approval and from future model-dependent tasks.

## Review Focus

- Two profiles belonging to the same named person must not provide two independent approvals; UUID reuse with different names must also be rejected.
- Opening but not finishing a reference task still creates exposure that excludes same-study supervision/comparison.
- A fresh download must contain all exact task inputs and candidate answers, including transformed and omitted-pairing previews.
- Missing/traversing/tampered ZIP members must fail before a workspace is populated.
- A restart must resume active work; completing a task must advance without overwriting a return or counting an unresolved review as approval.

---

### Task 1: Unassigned tasks and participation-bound review import

**Files:** `src/ai4de/review_workflow.py`, `src/ai4de/review_io.py`, `scripts/handoff.py`, `tests/test_self_service_reviews.py`.

**Interfaces:** Task builders accept `people=None` for `assignment_mode=self_service`. Self-service reviews contain a participant declaration, prior roles/exposures and an explicit independence declaration. `participation_context(task, reviews, history=())` returns combined `assignments` and `exposures` from actual returned work. `import-returns` can produce this context without roster flags; approval uses it.

- [ ] Write failing tests for unassigned reference tasks, duplicate normalized names/UUIDs, incompatible prior exposure and two genuine fixture returns approving without an advance roster.
- [ ] Run `PYTHONPATH=src:tests .venv/bin/python -m unittest tests/test_self_service_reviews.py -v`; confirm failures identify missing behavior.
- [ ] Implement the declarations, derived context and optional coordinator roster arguments while preserving legacy named-task behavior.
- [ ] Run the new tests and the full unittest suite; commit the tested change.

### Task 2: Offline next/finish workflow

**Files:** `analyst_package/analyst.py`, `analyst_package/form.html`, `tests/test_self_service_client.py`.

**Interfaces:** `next` initializes a local profile, resumes unfinished work or starts the next eligible catalogue item. `start` accepts a task folder without `--person`; `finish` validates and packages the active workspace. `tasks` lists readiness and local progress. The profile records identity and opened-task exposures; review declarations include that prior history.

- [ ] Write failing isolated-subprocess tests for name-once startup, return validation, resume/next, task eligibility and unsafe archives.
- [ ] Run `PYTHONPATH=src:tests .venv/bin/python -m unittest tests/test_self_service_client.py -v`; confirm the expected failures.
- [ ] Implement the client commands and form independence declaration; keep existing start/validate/bundle commands compatible.
- [ ] Run the new tests and full suite; commit.

### Task 3: Complete reference catalogue and clear instructions

**Files:** `src/ai4de/task_catalog.py`, `src/ai4de/analyst_export.py`, `scripts/handoff.py`, `tests/test_task_catalog.py`, analyst README/TASKS and coordinator docs, notebook builder.

**Interfaces:** A catalogue release contains `task_catalog.json`, numbered `tasks/*/{README.md,task.json,assignment.zip}` and a final manifest covering all bytes. The builder reads the pilot registry and supplementary verification record. It includes 13 base + 20 variant tasks and explicitly describes waiting future phases. Base reference export gains extra preview groups; variant exports filter to their own condition.

- [ ] Write failing tests for exact preview coverage, task archive inventory and complete-download operation.
- [ ] Run `PYTHONPATH=src:tests .venv/bin/python -m unittest tests/test_task_catalog.py -v`; inspect expected failures.
- [ ] Implement builder and instructions, update notebook's handoff procedure, and generate a new release from actual candidate artifacts.
- [ ] Verify all 33 task archives and clean extracted-download operation. Run full tests and notebook replay; commit.

### Task 4: Review, evidence and publication

**Files:** readiness/software/export/publication evidence, implementation status; new generated release under `build/`.

- [ ] Request one fresh whole-change code review under the executing-plans skill; fix important findings with regression tests.
- [ ] Save actual software, notebook, archive and participation-workflow validation evidence; refresh readiness without inventing scientific approval or new live-provider results.
- [ ] Update `main` and `analyst-request` with normal Git commits; retain `archive` unchanged. Verify remote heads and the exact exported manifest/tree.
- [ ] Give the user the actual download link and the `next` / `finish` / `next` procedure, with a short explanation of remaining model-dependent phases.
