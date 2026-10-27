# Reference Readiness Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans. Implement the approved next step in the existing ai4de branch; do not repeat the completed harness implementation.

**Goal:** Prepare a reproducible analysis runtime and a fresh, source-documented Wenric candidate reference package for independent computational review.

**Architecture:** A narrowly scoped Docker build supplies R 4.5/Bioconductor 3.22/DESeq2 1.50.2. Public Ensembl release-75 annotation is reconciled by exact stable ID. Reference and standalone starter fits use the same restricted execution boundary, with explicit package/image versions, immutable output directories and computational checks. A human analyst approves the final scientific packet separately.

**Tech Stack:** Existing Python 3.12 package and unittest, R/DESeq2, Docker, original GEO metadata/counts, Ensembl GRCh37 release 75.

**Spec:** [Approved clean-rerun design](../specs/2026-10-27-clean-rerun-design.md), [independent analyst handoff](../../research/independent-analyst-handoff.md), and the user's instruction to proceed with runtime/reference preparation. The execution method remains inline. No additional design approval is needed for these authorized steps.

## Global constraints

- All new scripts, data, records and plans stay in ai4de. Preserve the original project and previously staged inputs.
- Six active GPT/Claude profiles; Gemini deferred. This stage makes no scientific model calls.
- Candidate fits and automated checks are not independent scientific approval. Keep review pending and prevent candidate packets from entering evaluation.
- Reconcile published exclusions and annotation release before freezing the cohort; record unresolved questions rather than guessing.
- Model-written code remains container-only, with immutable image identity, no network, read-only input/root filesystem, unprivileged user and bounded resources.
- The session cannot access the Docker socket even after the user starts the engine. Complete a runnable, reviewable terminal workflow and record this restriction; do not bypass it.

## Review focus

- A locally built image has a content ID but no registry RepoDigest: allow its full immutable sha256 ID, never a mutable tag.
- Missing/ambiguous gene names and version mismatches must remain visible rather than silently becoming invented identity answers.
- A failed container probe/build/fit must preserve logs and must not produce a ready/approved manifest.
- Reference/starter disagreement or malformed p values must prevent computational validation, without masquerading as model failure.
- Changed inputs, existing output directories or unresolved cohort exclusions must not silently alter an earlier candidate packet.

### Task 1: Runtime build and verification

**Files:** `runtime/Dockerfile`, `runtime/install.R`, `runtime/check_runtime.R`, `src/ai4de/runtime.py`, `scripts/prepare_runtime.py`, `tests/test_runtime.py`, `src/ai4de/tools.py`.

**Interfaces:** `validate_image_reference(image) -> str`; `restricted_command(image, input_dir, work_dir, name, arguments) -> list[str]`; `prepare_runtime(output, execute=False) -> dict`. Raw build/probe logs and normalized runtime manifest remain in the requested output directory. No automatic daemon configuration or authentication changes.

- [x] Write failing tests for mutable-tag rejection, immutable local-image acceptance, restricted mounts/user/network, and failed probe/version evidence rejection.
- [x] Implement a minimal container recipe, build record and functional R/Python/isolation probe. Resolve the upstream release tag to a digest before building; record derived image ID and exact installed packages.
- [x] Run the tests and inspect real Docker access. If sandbox access remains denied, provide the identical workflow for the user's normal terminal; do not claim a successful build or probe.

### Task 2: Source-backed annotation and cohort record

**Files:** `src/ai4de/reference.py`, `scripts/prepare_annotation.py`, `tests/test_reference.py`, `registry/GSE103001-annotation.json`, `docs/research/wenric-reference-review.md`.

**Interfaces:** `read_gtf_genes(path) -> dict`; `prepare_annotation(counts, gtf, output) -> dict`. Exact stable-ID joins produce a codebook, coverage report and source hashes; no aliases or version stripping are inferred.

- [x] Write failing tests for conflicting repeated stable IDs, transcript-only rows, missing gene names and unmatched count identifiers.
- [x] Download/verify the original Ensembl release-75 GTF; build the codebook without changing staged counts.
- [x] Inspect original GEO metadata and the primary paper; identify supplemental QC Table S12 for independent exclusion-identity reconciliation and document the remaining scientific question.

### Task 3: Candidate fits, computational checks and analyst package

**Files:** `scripts/starter_wenric.R`, `scripts/check_reference.R`, `scripts/prepare_wenric_reference.py`, `src/ai4de/reference.py`, `tests/test_reference.py`, `docs/research/independent-analyst-handoff.md`, `scripts/build_notebook.py`.

**Interfaces:** `compare_reference_tables(reference, starter) -> dict`; reference preparation writes a versioned packet with input/source/image/script/output hashes and `review.status: pending`.

- [x] Test missing/duplicated/nonfinite result rows, changed signs and adjusted-p discrepancies against hand-specified fixture tables.
- [x] Author the standalone correct starter, run instructions and exact candidate-packet assembly. Execute the fresh fit and starter comparison when a verified runtime is available; otherwise leave the execution stage explicitly pending with one concrete terminal path.
- [x] Add mathematical consistency/reverse-contrast checks, source/sample audit and the original metadata to the analyst package. Computational agreement does not authorize human approval.
- [x] Update notebook/readiness notes from actual artifacts, run the full suite and sequential notebook check, obtain one fresh whole-change code review, fix important findings and commit. Preserve the local branch and scientific review boundary.

## Parallel research preparation

While waiting for runtime execution or the independent analyst, begin a source-backed screening log for the four development areas. The target remains 12 independent new studies; no candidate becomes enrolled merely because it is convenient. Do not develop tasks in the two withheld areas or choose studies from model outcomes.
