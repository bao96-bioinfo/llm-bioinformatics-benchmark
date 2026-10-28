# Complete pilot and one analyst handoff

## User authorization and outcome

The user requests the major project to be ready before contacting analysts, with one self-contained request covering the required work. On 27 October 2026 they explicitly included the human-supervision experiment. The prepared scope is the agreed pilot: Wenric as a separate worked example plus 12 new studies across four development areas, the six-configuration capability evaluation, reference validation, the paired supervision experiment and blinded assessment. Confirmatory sample size and withheld-domain enrollment still follow pilot calibration; no invented final sample size or completed human work is implied.

The user authorizes retiring the current `bao96-bioinfo/llm-bioinformatics-benchmark` branch to `archive`, publishing the new project on `main`, and a minimal analyst-facing branch named `analyst-request`. Preserve repository privacy. The current remote `main` is `4c291d5fc13c7b09d2c7ab5413c951047889e77a`; verify it again before publication. The original local checkout will remain on `archive` with its files intact; `ai4de` remains the working directory for new research. Do not send invitations or messages to analysts.

## Approach and constraints

The requested three-branch arrangement is the selected approach. Preserve the old head first, then import the new project with a history-preserving merge whose tree is the AI4DE tree. Publish a minimal generated analyst tree on its own branch, preferably without inherited working-tree clutter or irrelevant history. A separate new GitHub repository would not match the requested destination; a folder inside the full main tree would expose unnecessary project material to the analyst.

The analyst branch is generated from an explicit allowlist. It contains data required for the assigned analysis, source/provenance notes, portable runtime instructions, reference/scientific contracts, a small standard-library Python client, analysis scripts and structured return forms. It excludes model credentials, API clients, local absolute paths, old exploratory outputs, large redundant R objects, development ledgers and unrelated planning history. Downloading a branch ZIP must work; Git, this original checkout, a Python virtual environment and API credentials must not be prerequisites for analyst work. Docker is the supported reproducible analysis environment; setup and long-running commands report actionable progress and preserve logs.

Use relative paths and hash manifests. Include compact public count/metadata inputs when feasible; no missing local-only dependency may be described as self-contained. If an asset cannot be bundled, its immutable URL/hash and automated retrieval must be part of setup, and the limitation visible. Do not expose credentials in Git or copy restricted source material without a permitted sharing route.

## Source preparation

Continue the original oncology, noninfectious-inflammation and metabolic/endocrine/cardiovascular frames in deterministic rank order. The user-approved 27 October amendment replaces infection with aging/senescence, using a newly frozen query with the same seed and publication cutoff; preserve the original infection records as incomplete historical screening. No model outcomes preceded this change. Screen the first 20 per area, then extend the same captured UID ranking if fewer than three eligible studies remain. Record every inspected candidate, exclusion and unresolved fact. Required source properties remain human/mouse bulk gene-level integer counts, a source-backed two-group contrast, biological replication, usable metadata and an accessible linked paper. Do not relabel RSEM/StringTie estimated abundances, single-cell/pseudobulk or normalized expression as raw bulk counts.

For pilot feasibility, the curator proposes at least three independent units per group or three pairs. This is an explicit practical selection rule, not a claim that all smaller studies are scientifically invalid. Select primary domain by experimental question, not a keyword match; preserve secondary tags and keep withheld areas out of task development. Check the historical GSE103001/GSE102088/GSE176078 cohorts and within-pilot overlaps. Source curation remains provisional until independent review.

Prepare exact sample mappings, gene identity provenance, count snapshots and declared designs. Generic fitting/checking supports both independent groups and paired/covariate designs. Do not force the Wenric design, cohort size or condition labels onto other studies. A reference failure or missing applicability leaves that study visibly incomplete. Preview construction never grants approval.

## Ordered assignment and roles

One request describes all pilot phases; it does not pretend human-dependent results already exist. The work proceeds:

1. Independent source/design/reference validation and review of task applicability.
2. Reference freeze and author-run capability episodes.
3. Source-grounded expert feedback at the design and draft checkpoints of the supervision experiment, paired with neutral self-review branches.
4. Blinded output assessment, disagreement handling and a structured final return bundle.

For a given study, a supervisor must not have authored or accessed its hidden reference. Reference curators may later assess outputs; the pilot's references and primary outcomes receive two independent assessments. Conventional-workflow timing requires a person who has not seen that study's references or agent outputs; its time cannot be replaced by reference-curation time. The roster enforces conflicts by study and role. Unassigned people remain placeholders, never fabricated reviewers. A team can rotate roles across different studies if the no-exposure constraints hold.

Branch access alone is not a blinding security boundary. Generate role-specific workspaces and keep answer keys/model identities out of supervisor and blinded-assessor exports. Record blinding breaks or inferred identities. No automatic upload, GitHub comment or external message is authorized by completing a local return form.

## Supervision protocol implementation choices

Use all six requested GPT/Claude configurations for the pilot, with two repeats of the paired supervision experiment. This extends the earlier two-configuration pilot recommendation consistently with the user's six-configuration rerun request. The 12 new studies imply 144 shared initial proposals and 288 continued trajectories; Wenric adds 12 proposals and 24 trajectories reported separately. Capability repeats remain five, with per-study condition eligibility determining the actual denominator.

Save a common initial proposal, public transcript and workspace before branching into self-review versus expert-review continuations. Both use the same authored tools and predeclared resource policy. Each arm has two checkpoints, one review opportunity and one revision opportunity per checkpoint. Expert time is proposed at 15 active minutes per checkpoint, measured and calibrated in the pilot. Waiting time and active work are separate. Record assistance beyond the allowance, substantive contributions and human takeover. Never use hidden scores to select a retry or continuation.

The client and orchestration must preserve initial, feedback and final artifacts as immutable events, support interruption/resume, and reject duplicate or stale feedback by hash. Provider/interface failures remain distinct from scientific errors. Token reporting depends on actual returned metadata; do not claim an enforced token ceiling or matched compute where a CLI cannot support it. Requested limits, observed usage and enforcement scope must be explicit at protocol freeze.

Blinded adjudication and imported approvals bind to exact artifacts. An unresolved reference or reviewer disagreement blocks a final resolved estimate and remains in the denominator. Build quality/time and supervision plots from real reviewed outputs only; empty views remain clearly pending. Extend the master notebook to show the complete pilot, role assignments, supervision events, return validation and panel construction.

## Conventional comparator and additional controlled checks

Resolve the earlier designs' remaining allocation choices before model outputs: the first eligible new study in each development area's frozen rank order supplies the conventional-workflow subset (four studies). Its conventional analyst must be unexposed to that study's reference and agent outputs, and cannot subsequently serve as its live supervisor. Record input-curation time separately; do not call it free preparation or reuse reference-construction time as conventional analysis time.

Eligible paired studies also receive the design-specific omitted-pairing starter condition outside the 18-condition core, with the existing correct starter as its matched control, all six configurations and five repeats. This tests whether the requested paired design is retained; legitimate alternative analyses remain separately adjudicated.

Use the same prespecified four-study subset for five additional controlled checks: requested contrast reversal, row-order invariance, removal of all samples from one requested group, constructed complete condition/batch confounding, and reduction to two biological units per group (or two complete pairs). Keep numerical counts unchanged apart from explicitly recorded sample/row selection. Select requested feature IDs once from the base reference and retain them across variants; use each variant's own results, with filtered-out targets explicitly undetermined. Record fresh-fit numerical drift and reporting-decision agreement for reversal and row order rather than assuming bitwise identity. The last three do not imply errors in the source study. Reduced sample size is not an automatic-refusal task. Record applicability and independently compute/check references before runs. Run these checks with the self-review workflow, all six configurations and two repeats, with their own unchanged controls and denominators. They are supplementary to the primary paired supervision comparison and A–F capability suite. No hidden-score-based subset or variant selection is permitted.

## Readiness and delivery

Before inviting analysts, the delivery checker must confirm all selected source packets exist, reference computations/checks are available, the pilot protocols and review forms are complete, role conflicts are enforceable, exports have no hidden local dependencies, and a fresh extracted analyst ZIP passes offline validation. Live container and scientific-interface checks must be evidenced, not inferred from unit tests. A user-terminal execution may still be needed because this agent session cannot access Docker or the existing CLI logins.

The package may be published as a development checkpoint with explicit unresolved readiness, but must not be called ready to send until those checks pass. Model experiments remain gated by actual independent reference approval. Main-study precision planning and future withheld-domain tasks are documented continuations of the one assignment, not already completed work.
