# Complete Analyst Handoff Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans for implementation, with independent source-screening tasks under superpowers:dispatching-parallel-agents. The user's explicit migration and full-handoff request authorizes the work. Preserve scientific approval gates; no additional permission menu is needed for already specified branches.

**Goal:** Prepare the full pilot and supervision workflow, publish the new project safely, and provide an analyst branch that works from a fresh download with minimal setup and one complete set of instructions.

**Architecture:** Source-backed per-study specifications feed generic count staging and candidate-reference preparation. An immutable checkpoint/event workflow adds paired expert versus self-review trajectories. An allowlisted portable analyst client exports role-specific tasks, validates signed review bundles and produces a verifiable ZIP/branch. A release-readiness manifest separates software completion, live integration, analyst approval and scientific outcomes.

**Tech Stack:** Existing Python 3.12/unittest/R/DESeq2/Docker; standard-library Python for the analyst client; static local forms where useful; Git/GitHub branches and immutable manifests.

**Spec:** [Complete analyst handoff design](../specs/2026-10-27-complete-analyst-handoff-design.md).

## Global constraints

- New working files remain in ai4de. Original exploration files remain intact on archive; preserve exact old remote head before changing main.
- Six GPT/Claude configurations; Gemini deferred. Capability repeats five; supervision pilot repeats two, with shared proposal prefixes and separately reported Wenric.
- No fabricated independent approval, source fact, model output, timing measurement or final main-study sample size.
- Keep counts/source hashes, role conflicts, immutable initial attempts, unknown outcomes and eligibility denominators auditable.
- Analyst download must not depend on this machine's absolute paths, credentials, development environment or hidden files.
- Preserve privacy and do not send analyst invitations automatically.

## Review focus

- A partial or interrupted source/reference batch must not publish a ready analyst package.
- A stale, duplicate or altered approval/feedback bundle must not authorize a different study, stage or model continuation.
- A supervisor or conventional comparator exposed to the same study's reference/outputs must be rejected by role assignment.
- A fresh branch ZIP without Git or installed ai4de must validate and expose every required input; links and runtime evidence must remain portable.
- Concurrent remote changes must not be overwritten; archive must retain the inspected original commit and the analyst branch must contain only allowlisted files.

### Task 1: Complete prospective source screening and explicit study specifications

**Files:** `data/screening/domain-notes/*/`, `registry/pilot_studies.json`, `configs/studies/*.json`, source acquisition records.
**Interfaces:** Per-study specification provides source URLs/hashes, count format, exact source-column to sample mapping, biological units, factor levels/design, annotations, domain/role, source-backed claim and remaining review questions.

- [ ] Screen in frozen rank order, extending the same frame as needed; verify sources and exclude historical/cohort overlaps.
- [ ] Record proposed minimum replication and primary-domain rules before model outcomes; never fill quotas with unresolved sources.
- [ ] Prepare twelve provisional new study specifications plus the existing Wenric specification; preserve all exclusions and source files.

### Task 2: Generic count staging and reference batches

**Files:** `src/ai4de/staging.py`, `src/ai4de/reference_batch.py`, `scripts/prepare_pilot.py`, generic R starter/check scripts, tests.
**Interfaces:** `stage_study(spec_path, output) -> packet_path`; `prepare_reference(packet_path, runtime_path, output, execute=False) -> status`; batch manifests bind every job's source/script/runtime hashes.

- [ ] RED: mismatched sample IDs, non-integer/estimated inputs, duplicate IDs, rank-deficient designs, changed sources and partial batch readiness.
- [ ] Implement explicit format adapters and mapping validation; no silent rounding/alias inference.
- [ ] Generalize candidate fitting/checks to paired and unpaired studies, without Wenric constants; compare standalone starter and reference outputs.
- [ ] Verify software, stage all studies, and prepare one fixed reviewable terminal batch when live Docker is required. Inspect actual outputs before marking computational readiness.

### Task 3: Role assignments and complete review schemas

**Files:** `src/ai4de/review_workflow.py`, `configs/review_policy.json`, schemas/templates, tests.
**Interfaces:** Role validation consumes study/person/role assignments and exposure records; review bundle validation binds decisions to artifact hashes and records unresolved/disputed status.

- [ ] RED: conflicting same-study roles, missing required reviewers, duplicate reviewers, stale hashes, incomplete responses and fabricated empty approvals.
- [ ] Implement per-study role constraints and distinct reference, supervision, conventional and assessment forms with active-time records.
- [ ] Ensure unresolved outcomes remain visible and cannot become final approvals or model failures by default.
- [ ] Allocate the conventional subset by first eligible frozen rank per area; enforce its separate unexposed role and time record.

### Task 4: Paired supervision execution and resume

**Files:** `src/ai4de/supervision.py`, `configs/supervision_pilot.json`, prompts, CLI entry points, tests.
**Interfaces:** Schedule creates study/configuration/repeat pairs; prepare/advance commands emit immutable proposals, role-specific feedback requests and arm continuations. Imported feedback is validated before advancement.

- [ ] RED: unequal/shared-prefix drift, duplicate resume, stale feedback, hidden-answer leakage, extra checkpoint revisions and budget/waiting-time accounting.
- [ ] Implement design and draft checkpoints, matched self-review prompts, expert feedback waits, one revision per checkpoint, takeover flags and auditable final outputs.
- [ ] Preserve provider failures and interrupted attempts; no paid runs until reference/interface gates pass.
- [ ] Add omitted-pairing cases for eligible paired studies and the five prespecified supplementary transformations on the four-study subset; test missing-group/confounding non-identifiability and preserve reduced-sample uncertainty without blanket refusal.

### Task 5: Minimal portable analyst toolkit and exports

**Files:** `analyst_package/` templates/client, `src/ai4de/analyst_export.py`, `scripts/export_analyst.py`, tests.
**Interfaces:** Export from frozen study/protocol/role manifests to a fresh allowlisted directory; `python3 analyst.py doctor|start|compare|validate|bundle` works without ai4de installation; return bundle has a manifest and no auto-upload.

- [ ] RED: missing files, changed hashes, absolute-path dependency, symlink traversal, role-inappropriate reference/model identity exposure, incomplete return bundles and stale study versions.
- [ ] Bundle necessary compact inputs/source notes, portable runtime recipe, clear task queue, standalone analysis tools, structured forms and return instructions.
- [ ] Keep reference planning, supervisor checkpoints and blinded assessment distinct; document branch-level blinding limits.
- [ ] Extract the ZIP to a new temporary directory and run validation/start/bundle checks with only the documented dependencies.

### Task 6: Summaries, notebook and readiness

**Files:** `src/ai4de/supervision_analysis.py`, plotting additions, `scripts/build_notebook.py`, `src/ai4de/readiness.py`, documentation, tests.
**Interfaces:** Study-weighted supervision estimates consume frozen paired trajectories and reviewed outcomes; readiness emits explicit missing requirements and refuses a ready label for incomplete exports.

- [ ] RED: missing pair arm, pending review/dispute, shared-prefix cost duplication, study weighting, time/takeover distinction and empty-result plots.
- [ ] Add supervision quality/time views and notebook cells from prompt through feedback/public output and figures, with all calls disabled by default.
- [ ] Make a full one-request team brief with roles, ordered phases, deliverables, workload arithmetic and only measured versus explicitly assumed time claims.
- [ ] Run full software/notebook/export checks; one fresh whole-change review and one tested important-fix pass.

### Task 7: Publish the authorized three-branch repository

**Files:** local Git refs, generated analyst tree, `registry/publication.json`, repository README.
**Interfaces:** Original remote head -> archive; reviewed AI4DE tree/history -> main; verified allowlisted export -> analyst-request.

- [ ] Verify clean checkouts and current remote head; scan new tracked/exported content for credentials and local-only dependencies without printing secrets.
- [ ] Preserve original head on remote archive and rename the original local branch to archive.
- [ ] Integrate old history with the AI4DE tree without importing old files; publish main and analyst-request without overwriting concurrent changes.
- [ ] Verify remote heads and fresh-download contents. Report actual readiness and any remaining analyst/live-execution dependency; do not imply scientific experiments are already complete.
