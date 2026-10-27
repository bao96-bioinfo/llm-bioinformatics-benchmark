# Implementation and scientific readiness

Updated: 27 October 2026. This is a development implementation, not a completed benchmark or a manuscript result summary.

## Built

- Explicit nine-configuration protocol, 18 condition definitions and reproducibly randomized schedules with matched repetition blocks.
- Reviewed-packet/input hash checks, immutable episode directories, raw CLI request/output records and a common JSON action loop.
- Fresh scenario construction for six capabilities, including exact BH recalculation and missing-family bounds, identity/display conflicts and recoverable versus unavailable evidence.
- Three CLI adapters; Gemini uses `agy`. Native-tool telemetry is checked, and unsupported interface behavior is not silently accepted.
- Restricted file tools and digest-pinned container execution. No host fallback executes model-written code.
- Objective claim and analysis-artifact checks, separate human adjudication, study/domain weighting and paired contrasts.
- Individual PDF/SVG/PNG panel exports, a composed six-panel figure function and a clearly labeled empty layout preview.
- A 50-cell Jupyter notebook with 32 code cells. It shows the actual procedure and has no default paid calls. Sequential code execution in a fresh Python interpreter was verified; a live Jupyter kernel/server was not tested in this listener-restricted session.

## Fresh data

[Wenric acquisition provenance](../../registry/GSE103001-acquisition.json) records new GEO downloads. Staging yielded 44 samples, 22 matched pairs and 63,677 raw gene features. No old fitted reference or old model response was imported. Count matrices, original metadata and candidate protocol files are under `data/studies/GSE103001/`.

The candidate R script is authored but unexecuted: this session has no Rscript or running analysis container. The study packet has `review.status: pending` and cannot be admitted by the case builder. Annotation/source reconciliation and a separately verified starter script also remain outstanding.

## Access observations

| Configuration group | User-terminal model access | Controlled interface |
|---|---|---|
| GPT-6.1 Sol low/medium/xhigh | All three returned READY | CLI controls and observed actions recorded; model/effort echo metadata not exposed |
| Claude Opus 5.5 low/medium/xhigh | All three returned READY | Empty native tool catalog observed; requested model echoed |
| Gemini 4 Argon low/medium/high through agy | All three returned READY | agy advertises 60 native tools despite the empty-tool agent declaration; strict parity remains unresolved |

Evidence: `runs/preflight/terminal-check-001/` and `runs/preflight/terminal-check-002/`. The first Gemini attempt exposed an adapter input-format error; it was preserved and corrected with a regression test. The successful retry uses agy's event-based input and nested result envelope. These are setup checks and contribute zero scientific episodes.

The restricted agent session cannot start the local services needed by Codex/agy or access the user's Claude login. The authenticated terminal works. No further login is currently indicated by the observed access checks.

## Outstanding scientific work

1. Resolve the declared comparison unit for agy's unavoidable advertised tools; the user has been given the model-plus-CLI versus strict-parity choice. Until resolved, the strict adapter keeps Gemini scientific execution blocked.
2. Establish and verify the pinned R/DESeq2 analysis runtime and container digest.
3. Independently construct/review the references, annotation and starter scripts; sign the exact packet hashes using the [analyst handoff](independent-analyst-handoff.md).
4. Prospectively screen and enroll the 12 new studies; preserve the two withheld areas for later evaluation. There are no fabricated or convenience-filled accession slots.
5. Freeze the scientific batch; execute and retain all scheduled attempts; adjudicate prose/code; generate empirical tables and figures.

No differential-expression reference fit, scientific model episode, empirical reliability estimate or result figure has been completed. Software fixtures remain isolated in tests. The notebook accurately displays pending states.

## Verification scope

The current unit/integration checks cover scheduling, input tampering, overwrite prevention, finite numeric scoring, BH bounds, matched scenario changes, inaccessible evidence, provider envelopes, native-tool detection, path traversal/symlinks, repeat pairing, study weighting and empty-result plotting. The notebook and layout have been inspected separately. The R script, container execution and full scientific CLI episodes still need live integration verification in the intended runtime.

Python verification uses a new local environment and exact versions in `requirements-verified.txt`. Cached public packages were copied into a local cache to install offline; old analysis code or results are not dependencies. This is a recorded macOS/Python 3.12 environment snapshot, not an asserted universal lock for every platform.
