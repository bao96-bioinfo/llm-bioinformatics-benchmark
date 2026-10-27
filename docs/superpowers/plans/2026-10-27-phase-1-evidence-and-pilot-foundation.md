# Phase 1 Evidence and Pilot Foundation Implementation Plan

Status: historical plan, superseded in part by the user's clean-rerun instruction. Do not execute Task 1 as a plan to reuse historical experimental results. See the [clean-rerun design](../specs/2026-10-27-clean-rerun-design.md); the revised implementation plan must use fresh model outputs and the nine explicitly requested configurations, including Gemini 4 Argon through the `agy` CLI. This file is retained to document the earlier planning state.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prepare a traceable 12-study candidate pilot and independent-analysis handoff, grounded in a documented account of what the existing explorations already establish.

**Architecture:** Use small Python scripts and versioned JSON records for study registration, cohort overlap checks, source provenance and packet verification. Scientific screening remains evidence-backed curation; independent scientific judgments remain explicit human work. Keep original source files separate from reference-only material, and defer the agent runner to Phase 3.

**Tech Stack:** Python 3.11+ standard library, JSON/JSONL, SHA-256, Markdown and Git; `unittest` for the data-integrity code. The current `python3` reports 3.14.5; record the actual interpreter when executing. R/Bioconductor is a Phase 2 requirement; `Rscript` was not on PATH during planning. A Docker executable exists, but no daemon or scientific container has been verified. No dependency installation, R fit or paid model call is needed to complete Phase 1.

**Spec:** [Research design](../specs/2026-10-27-ai4de-research-design.md). Full-project scope and deferred requirements are mapped in the [roadmap](2026-10-27-ai4de-roadmap.md).

**Original project, read-only:** `/Users/jingxuan.bao/Downloads/260825-MultiAgentSystem/260909-benchmark-perturbation-robustness/llm-bioinformatics-benchmark`. All created/modified project files belong under `ai4de`, including any isolated execution worktree.

## Global Constraints

- “All new plans, scripts, data manifests, and analyses belong in this separate `ai4de` repository.”
- “Maintain broad biological coverage within differential-expression analysis. Keep the paper centered on agentic AI.”
- “Wet-lab work is unavailable. An independent computational analyst can potentially be arranged.”
- “The proposed pilot contains 12 independent studies: three from each of the four development areas.”
- “The two withheld areas receive no prompt tuning, rubric tuning, or worked examples.”
- “Select one primary comparison and one primary, gene-level differential-expression claim per independent study.”
- “Deduplicate at cohort/sample level, not just accession or DOI.”
- “They do not silently repair labels, select samples, fill covariates or supply a completed design.”
- “Pilot studies and their reused cohorts are excluded from confirmatory main evaluation.”
- “LLMs may assist extraction or triage, but they cannot be the only judge of scientific correctness.”

The user has no practical pilot limits on independent analyst time or model/API spending. Do not add a new budget-approval prerequisite. Phase 1 produces candidate material, not signed human references or experimental outcomes.

## Review Focus

1. A second accession or paper reuses the same samples: report cohort overlap and prevent counting it as an independent pilot study. Tests belong to Task 3.
2. A source changes, is truncated, or resolves to an HTML error page: retain the observed failure, never overwrite the verified source, and reject an invalid packet. Tests belong to Task 4.
3. A reference answer or curated design is accidentally listed as an agent input: packet construction must reject it. Tests belong to Task 4.
4. An uncertain reviewer assignment or missing signature looks like completed expert validation: the handoff must remain pending and cannot pass the scientific-readiness check. Tests belong to Task 5.
5. A domain shortage tempts silent replacement with a held-out area or familiar legacy study: the pilot audit must fail visibly and preserve the screening record. Tests belong to Task 6.

## File map and boundaries

| Files | Responsibility |
|---|---|
| `docs/research/existing-evidence-map.md`, `registry/legacy_sources.json` | Historical findings, source hashes, case identifiers, limits and reuse decisions |
| `docs/protocols/pilot-screening.md`, `registry/pilot_policy.json`, `registry/searches.jsonl` | Search/screening rules and dated retrieval records |
| `registry/studies.jsonl`, `registry/screening.jsonl` | Current study descriptions and append-only screening decisions |
| `scripts/validate_registry.py`, `tests/test_registry.py` | Typed validation issues, independent-cohort checks and candidate-roster checks |
| `scripts/build_packet.py`, `tests/test_packets.py` | Explicit source manifests, byte verification, atomic packet construction and replay verification |
| `docs/protocols/independent-reference-handoff.md`, `templates/reference_handoff.json` | Human responsibilities and evidence required for an independent reference |
| `scripts/check_handoff.py`, `tests/test_handoff.py` | Completeness/status checks; no scientific grading or fabricated signatures |
| `scripts/check_pilot_readiness.py`, `tests/test_readiness.py` | Candidate and scientific-readiness audits across the registry and packets |
| `curation/pilot-manifest.json`, `curation/handoffs/`, `docs/research/pilot-feasibility.md` | Selected candidate IDs, pending analyst handoffs and feasibility findings |
| `data/sources/`, `data/packets/`, `artifacts/audits/` | Local source bytes, agent-visible input packets and generated audit outputs; ignored by Git |

Use `scripts/__init__.py` and `tests/__init__.py` so module imports work from the repository root. Tests create their own temporary synthetic records/files; do not commit real large data as test fixtures. Keep reference work under `curation/references/`, outside `data/packets/`. Future run environments mount only approved packets, not the whole repository. A folder name alone is not an access-control mechanism.

## Data contracts shared by the tasks

All top-level records carry `schema_version: 1`. JSON files use UTF-8. JSONL files contain one object per nonblank line. Paths are relative to their declared root; timestamps are timezone-aware ISO 8601 UTC strings. Serialize generated manifests with sorted keys and compact separators. Hash saved files, including manifests, over their exact bytes; do not silently recanonicalize an externally supplied file before checking its recorded hash.

**PilotPolicy** contains `development_domains`, `heldout_domains`, `target_per_domain`, `organisms`, `cutoff_date`, `order_seed`, and `legacy_inventory_path`, with the exact values set in Task 2. **LegacyInventory** contains `repository_commit`, `source_files` (each `{path, sha256}`), and `studies` (each `{accessions, cohort_id, sample_ids, source_locations}`). Unknown legacy sample identities are recorded as an empty list and a documented limitation; known accession/cohort overlaps still exclude a candidate. **SearchRecord** contains `search_id`, `policy_version`, `domain`, `query`, `url`, `retrieved_at`, `cutoff_date`, `accessions`, `complete` (boolean), and `notes`; incomplete retrieval cannot be described as an exhaustive search frame.

**StudyRecord** is a `dict[str, object]` with these required keys: `study_id`, `accessions` (nonempty string list), `doi` (string or null), `primary_domain`, `organism` (`human` or `mouse`), `cohort_id`, `sample_ids` (string list), `overlap_status` (`checked`, `uncertain`), `split` (`legacy`, `pilot`, `main`), `eligibility` (`pending`, `eligible`, `excluded`), `eligibility_reason`, `evidence` (list of `{url, locator, note}`), `primary_claim` (`{source_url, locator, paraphrase}` or null), `design_notes`, `source_manifest` (relative filename or null), and `reference_status` (`pending`, `approved`, `unresolved`). Evidence notes are summaries with precise source locations, not invented facts or long copied passages.

`sample_ids` means repository/depositor sample identities, not inferred participant identities. A curated `cohort_id` and source-backed overlap assessment also cover repeated visits, reused cohorts and papers with different sample naming. Missing sample identifiers or `overlap_status: uncertain` prevent candidate readiness; they do not erase the screened study. A curator must resolve the relationship from source evidence before selection.

**ScreeningRecord** contains `event_id`, `study_id`, `timestamp`, `actor`, `decision` (`pending`, `eligible`, `excluded`), `reason_code`, `evidence`, and `supersedes_event_id` (string or null). Append new decisions; never rewrite an earlier decision to conceal a change. Reasons distinguish assay/count-data ineligibility, inaccessible inputs, no eligible claim, cohort overlap and unresolved evidence.

**SourceManifest** contains `study_id` and `files`. Each file entry contains `path`, `url`, `retrieved_at`, `sha256`, `bytes`, `kind` (`counts`, `metadata`, `paper`, `supplement`, `index`, `reference`), `audience` (`agent`, `reference`), `media_type` and `origin_note`. Paper/source text must be available for the study; store/release copies only where permitted. A checksum proves byte identity, not scientific validity or that the publisher certified a file.

**PacketManifest** contains `schema_version`, `study_id`, `source_manifest_sha256`, and a `files` list containing only agent-permitted entries. Agent-permitted kinds are counts, metadata, paper, supplement and index; `reference` kind is forbidden regardless of its audience label. Each packet entry's `path` is `inputs/` plus the original manifest's relative path and is relative to the packet root. Save the packet manifest as `manifest.json`; it is the only permitted packet file outside the listed input files. Retain originals and copy rather than transform. Candidate packets omit a normalized claim answer or curated analysis design; the future neutral task brief refers to the claim's source location.

**ValidationIssue** is a frozen dataclass defined in `scripts/validate_registry.py` with `code: str`, `study_id: str | None`, and `detail: str`. An empty issue list means only that the requested checks passed. It never certifies scientific correctness.

## Task 1: Make the existing evidence reusable

**Files:** Create `docs/research/existing-evidence-map.md`, `registry/legacy_sources.json`; update `README.md`.

**Interfaces:** Consumes the original repository's read-only `docs/evidence.md`, `docs/interpretation.md`, `results/exploration/all_model_cases_and_reasons.csv`, relevant notebook sections and retained artifact manifests. Produces a five-dimension map with exact source/case pointers and a legacy-source inventory used by Tasks 2 and 6. No runtime import from the old repository.

- [ ] **Step 1:** Read the archived table without executing notebooks. Record the original repository commit, relative source paths and file hashes. Its current public case table has 698 rows; a different source version requires an explicit provenance update, not an assertion that the old count must still hold.
- [ ] **Step 2:** Write the map for evidence adherence, analysis choices, reporting fidelity, evidential limits and operational completion. For each, distinguish observed behavior, evidence limits, useful reusable controls and new evidence needed. Cite stable `id`/`case_id`, `source_family` and `metric_scope` fields rather than relying on row position. Verify excerpts against retained outputs where available.
- [ ] **Step 3:** Record legacy studies/cohorts, including Wenric GSE103001 and Wu GSE176078, in `legacy_sources.json`. Inspect all distinct archived dataset values before declaring the inventory complete. Keep qualitative diagnoses and missing controls visible; do not reinterpret all lower F1 values as scientific errors.
- [ ] **Step 4:** Verify local source pointers and hashes and review the document against the research design. No unit test is needed for prose. Commit the evidence map and source inventory without copying credentials, full notebooks or provider session logs.

## Task 2: Define a reproducible pilot search and screening procedure

**Files:** Create `docs/protocols/pilot-screening.md`, `registry/pilot_policy.json`, `registry/searches.jsonl`, `registry/screening.jsonl`.

**Interfaces:** Consumes Task 1's legacy inventory. Produces the policy consumed by Task 3 and the query/screening audit used in Task 6.

- [ ] **Step 1:** Record the development-domain keys `oncology`, `infection`, `immune_inflammatory`, `metabolic_cardiovascular`, and held-out keys `neuroscience`, `development_regeneration`. Set `target_per_domain: 3`, `organisms: ["human", "mouse"]`, `cutoff_date: "2026-10-27"`, `order_seed: "ai4de-pilot-2026-10-27"`, and the legacy exclusion inventory path. Use no lower publication-date cutoff.
- [ ] **Step 2:** Write exact GEO-linked search queries, aliases and eligibility rules before inspecting model outputs. Query candidates in the four development areas only. Record every query, URL, UTC retrieval time, cutoff, returned accession list and known pagination/truncation. The pilot assesses feasibility, not literature-wide prevalence; changing a query requires a new version and reason.
- [ ] **Step 3:** Specify candidate ordering as ascending SHA-256 of `order_seed + "|" + accession`, with accession as the tie-breaker. Screen in that order, retain all decisions, deduplicate cohorts, and document any design-coverage adjustment before selecting the 12 candidates. Aim to include paired, unpaired and identifiable-covariate cases where available; do not invent a missing stratum.
- [ ] **Step 4:** Define the primary-claim rule: first eligible directional gene-expression claim in the abstract; otherwise main-text results in reading order, with a figure/table locator when applicable. Preserve why earlier claims were ineligible. Exclude pathway-only or mechanistic claims from the primary endpoint. Uncertain reconstructability is recorded rather than silently resolved.
- [ ] **Step 5:** Review the protocol against the design and commit it. GEO distributes source records and supplementary data through documented download mechanisms; avoid treating an HTML challenge page as a data file. Use the official [GEO download documentation](https://www.ncbi.nlm.nih.gov/geo/info/download.html) when acquiring sources. This phase does not need a new autonomous literature crawler.

## Task 3: Validate study records and prevent cohort leakage

**Files:** Create `scripts/__init__.py`, `scripts/validate_registry.py`, `tests/__init__.py`, `tests/test_registry.py` and `registry/studies.jsonl`. Update `.gitignore` for generated data/audits and Python caches.

**Interfaces:** Consumes the record contracts and `pilot_policy.json`. Produces `load_jsonl(path: Path) -> list[dict[str, object]]`, `validate_studies(records: list[dict[str, object]], policy: dict[str, object], legacy: dict[str, object]) -> list[ValidationIssue]`, and `candidate_order(accessions: list[str], seed: str) -> list[str]`. Required issue codes include `invalid_record`, `duplicate_study_id`, `cohort_overlap`, `sample_overlap`, `uncertain_overlap`, `legacy_overlap`, `heldout_in_pilot`, and `missing_claim`.

- [ ] **Step 1:** Write synthetic tests for duplicate study IDs, two accessions sharing a cohort, intersecting sample IDs, unknown overlap, a legacy cohort under a new accession, an eligible study missing a claim, and an excluded study retained without a claim. Pin ordering to input-order independence:

```python
self.assertEqual(candidate_order(["GSE2", "GSE1"], "seed"),
                 candidate_order(["GSE1", "GSE2"], "seed"))
self.assertIn("cohort_overlap", {x.code for x in validate_studies(overlap_records, policy, legacy)})
self.assertIn("heldout_in_pilot", {x.code for x in validate_studies(heldout_records, policy, legacy)})
```

The test method constructs each named fixture inline or through a helper in this test file. Do not rely on unidentified external fixtures.

- [ ] **Step 2:** Run `python3 -m unittest tests.test_registry -v`; confirm failure is due to the missing validation implementation.
- [ ] **Step 3:** Implement the signatures and frozen issue dataclass. Validate types/enums and study-ID uniqueness for every record. Apply independent-cohort, sample-overlap, legacy, claim and split restrictions to eligible records; excluded/pending records remain visible without being counted as candidates. Task 6 applies this validator to the selected roster as well as structural validation of the full registry. Invalid JSON lines report line numbers. Add a CLI accepting `--studies`, `--policy`, and `--legacy`; return exit 0 for no issues, 1 for validation issues and 2 for unreadable/malformed inputs.
- [ ] **Step 4:** Run the registry tests and verify a temporary mixed-status registry retains its excluded records while rejecting an invalid selected candidate. Do not require 12 studies at this stage; roster completeness belongs to Task 6.
- [ ] **Step 5:** Commit the validator and meaningful tests. Generated data and pending reference work must remain separate from code and source manifests.

## Task 4: Build byte-verified packets without reference leakage

**Files:** Create `scripts/build_packet.py`, `tests/test_packets.py`; add acquisition/staging instructions to `docs/protocols/pilot-screening.md`.

**Interfaces:** Consumes `SourceManifest` JSON and a local source root. Produces `build_packet(source_manifest: Path, source_root: Path, destination: Path) -> dict[str, object]` returning `PacketManifest`, and `verify_packet(packet_dir: Path) -> list[ValidationIssue]`. Define `PacketError(ValueError)` in this module. Neither function downloads data or executes analysis code.

- [ ] **Step 1:** Write tests using `tempfile.TemporaryDirectory` for a valid counts/metadata/paper packet, checksum/size mismatch, a counts file containing an HTML error page, forbidden reference input, duplicate destinations, a path escaping its root, a symlink source, an existing output directory, and modification after construction. Assert copied bytes equal source bytes; assert no final packet exists after failure.

```python
with self.assertRaises(PacketError):
    build_packet(reference_as_agent_manifest, source_root, destination)
self.assertFalse(destination.exists())
self.assertIn("hash_mismatch", {x.code for x in verify_packet(tampered_packet)})
```

- [ ] **Step 2:** Run `python3 -m unittest tests.test_packets -v` and confirm the intended failures before implementation.
- [ ] **Step 3:** Implement strict path/hash/size checks and audience/kind filtering. Include only `audience: agent` entries; reject any agent-labeled reference. Require counts, metadata and an accessible paper representation; supplements/indexes are optional. Check content signatures against declared media types; for gzip sources check the decoded prefix before accepting apparent tabular text. This is transport validation, not a claim that a matrix is biologically valid. Stage into a temporary sibling directory and rename only on complete success; never overwrite an existing packet.
- [ ] **Step 4:** Implement `verify_packet` against the saved manifest, including unexpected files and missing members. Add CLI modes `build --manifest PATH --source-root PATH --out PATH` and `verify PACKET_DIR`. Use the same exit convention as Task 3. A failure leaves source files untouched and preserves its audit record; do not silently substitute a newer download.
- [ ] **Step 5:** Run packet tests. Verify excluded reference-only files do not appear in the final manifest or directory, and an unexpected new file causes verification failure. Commit.

Acquisition during Task 6 uses the published source links and available download tools, with URL, time, byte count and observed hash recorded on first capture. Re-fetching changed bytes creates a new source version for review. Inputs are not prefiltered, relabeled or repaired. A necessary file-format conversion must retain originals and a separately versioned transformation; it does not replace the original agent input by default.

## Task 5: Prepare an honest independent-analysis handoff

**Files:** Create `docs/protocols/independent-reference-handoff.md`, `templates/reference_handoff.json`, `scripts/check_handoff.py`, `tests/test_handoff.py`.

**Interfaces:** Consumes the study ID, packet manifest/hash and claim locator. A handoff contains `study_id`, `packet_manifest_sha256`, `status` (`pending`, `approved`, `unresolved`), `reference_author`, `second_reviewer`, `supervisor`, `reference_commit`, `reviewed_at`, `scientific_decisions`, `unresolved_questions`, and `review_evidence` (each unfilled value is null or an empty list). Produces `check_handoff(record: dict[str, object], *, require_approved: bool) -> list[ValidationIssue]`.

- [ ] **Step 1:** Write tests that a structurally valid pending record passes preparation checks but fails `require_approved=True`; approved records lacking author, distinct second reviewer, reference version or dated review evidence fail; a supervisor matching either reference reviewer fails; unresolved primary questions cannot be approved. Fixture names and all identity/status values are synthetic.
- [ ] **Step 2:** Run `python3 -m unittest tests.test_handoff -v`; confirm the missing checker causes failure.
- [ ] **Step 3:** Implement completeness and role-separation checks. A review record contains reviewer identity, UTC timestamp and reference-version hash/commit. Validation checks presence and consistency only; it cannot authenticate a reviewer or decide whether a scientific conclusion is correct. The supervisor may remain unassigned during Phase 1; before scientific readiness it must be a distinct named person. Define issue codes `pending_reference`, `missing_review`, `role_conflict`, and `unresolved_reference`.
- [ ] **Step 4:** Write the analyst instructions: independently reconstruct samples, claim, design and estimand; supply separately authored code and numerical outputs; distinguish acceptable alternatives and non-assessable questions; obtain second review before approval. Specify exactly what the supervisor may see. Leave signatures and substantive judgments pending. Do not send the handoff to anyone without user instruction.
- [ ] **Step 5:** Run handoff tests and manually inspect the blank template for accidental expected answers or a default approval. Commit.

## Task 6: Screen real studies and prepare the candidate pilot

**Files:** Populate `registry/searches.jsonl`, `registry/studies.jsonl`, `registry/screening.jsonl`, `curation/pilot-manifest.json`, `curation/handoffs/<study_id>.json`, `curation/sources/<study_id>.json`; create `docs/research/pilot-feasibility.md`. Create `scripts/check_pilot_readiness.py` and `tests/test_readiness.py`. Local source bytes and packets stay under ignored `data/`.

**Interfaces:** Consumes Tasks 1–5. Produces `audit_pilot(studies: list[dict[str, object]], selected_ids: list[str], policy: dict[str, object], legacy: dict[str, object], packet_root: Path, handoff_root: Path, *, require_references: bool) -> list[ValidationIssue]`. The selected IDs come from `pilot-manifest.json`, which also records policy hash, source-registry hash, creation time and selection rationale. The registry can contain additional eligible reserves; only selected IDs count toward roster completeness.

- [ ] **Step 1:** Write an offline integration test generating 12 synthetic studies, three per development area, with verified packets and pending handoffs. Candidate readiness must pass and scientific readiness must return `pending_reference`. Removing a candidate must return `domain_quota`; replacing it with a held-out or legacy study must fail; selecting the same cohort twice must fail. A handoff bound to a different packet hash must return `stale_handoff`. The registry may retain excluded records and unselected eligible reserves without increasing the roster count.
- [ ] **Step 2:** Run `python3 -m unittest tests.test_readiness -v`; confirm the intended failures. Implement `audit_pilot` by composing the earlier validators and per-packet checks, with explicit selected-ID, eligible-status, 12-total and 3-per-development-area checks. Match each handoff's study ID and packet hash to the verified packet. Add CLI arguments `--studies`, `--selected`, `--policy`, `--legacy`, `--packet-root`, `--handoff-root`, `--stage candidate|scientific`, and `--out`. Before auditing, the CLI verifies the selected manifest's policy/registry hashes against the supplied files. Emit JSON with `stage`, `selected_studies`, `pending_references`, `issues` and `passed`; use the Task 3 exit conventions. Scientific readiness additionally requires consistent approved status in both study and handoff records.
- [ ] **Step 3:** Run registry, packet, handoff and readiness tests together. Confirm candidate-ready cannot be displayed as reference-approved. Commit the tested audit code before using it on real sources.
- [ ] **Step 4:** Execute the recorded pilot search, screen candidates in the recorded order, and inspect the linked paper, metadata and actual count-file evidence. Record organism, assay, sample identities, cohort relationships, count scale/provenance, eligible claim and comparison feasibility with primary-source locators. A GEO title alone does not establish suitability. Distinguish depositor counts from repository-generated counts; use depositor-provided gene-level counts for the initial pilot, and explicitly amend the protocol if a different source is needed.
- [ ] **Step 5:** Acquire sources and build packets for selected candidates using Task 4. If a domain is short, continue its recorded search or document a new query version; do not borrow a withheld area or reuse legacy evidence. Preserve inaccessible and excluded studies in the screening log. Do not invent accession IDs or claim availability from abstracts alone.
- [ ] **Step 6:** Prepare per-study pending handoffs and the selected-ID manifest. Report the resulting design/organism coverage, screening counts, missing metadata, ambiguity and any gap against the target 12. Run the real candidate audit:

```bash
python3 scripts/check_pilot_readiness.py --studies registry/studies.jsonl --selected curation/pilot-manifest.json --policy registry/pilot_policy.json --legacy registry/legacy_sources.json --packet-root data/packets --handoff-root curation/handoffs --stage candidate --out artifacts/audits/pilot-candidate.json
```

Expected for a complete candidate set: exit 0, `stage: candidate`, `selected_studies: 12`, no issues, and explicit pending-reference counts. An incomplete set returns exit 1 with concrete issues; retain the useful work and accurately report what remains.

- [ ] **Step 7:** Run the same command with `--stage scientific` and a different output path. Until actual human references/reviews exist, expect exit 1 with pending-reference issues. Document this as the Phase 2 handoff requirement, not a software failure or completed scientific validation. Commit compact records/manifests and the feasibility report; exclude downloaded bytes and personal reviewer contact information.

## Task 7: Close Phase 1 with an auditable handoff

**Files:** Update `README.md`, `docs/research/pilot-feasibility.md`, and this plan's task checkboxes.

**Interfaces:** Consumes the actual registry, candidate audit, test results and feasibility report. Produces a factual Phase 1 status and the inputs needed to write the Phase 2 execution plan.

- [ ] **Step 1:** Run `python3 -m unittest discover -s tests -v`, the candidate audit above, `git diff --check`, and a read-only `git status --porcelain` in the original repository. Check the old repository against its initial status rather than attributing concurrent user edits to this work.
- [ ] **Step 2:** Inspect the selected roster, hashes and pending handoffs. Verify the report distinguishes candidates, references, agent runs and scientific outcomes; does not claim a complete pilot from merely counting folders; and preserves every screening exclusion.
- [ ] **Step 3:** Record completed deliverables and any genuine gaps, then commit the Phase 1 handoff. Write Phase 2's implementation plan only from the actual study formats, independent analyst requirements and remaining scientific decisions. Do not mark this plan complete if the required candidate evidence is still missing.

## Planning self-review

The roadmap maps every research-design section to an owning phase. This executable plan covers evidence reuse, pilot sampling, source integrity and the independent-analysis handoff; it deliberately does not implement the future reference analyses, supervision runner or inferential statistics. Shared function names, return types and status values are declared above; later tasks consume those contracts. Each of the five review risks has a specific owning test. Documentation tasks use source verification instead of tests that merely mirror prose. No accession, source availability, independent reviewer signature or experimental result has been invented in this plan.
