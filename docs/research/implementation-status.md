# Implementation and scientific readiness

Updated: 27 October 2026. This is a development implementation, not a completed benchmark or a manuscript result summary.

## Built

- Six active configurations (GPT and Claude, each low/medium/xhigh), 18 condition definitions and reproducibly randomized schedules with matched repetition blocks. Five repetitions yield 540 planned episodes per fully eligible study.
- Reviewed-packet/input hash checks, immutable episode directories, raw CLI request/output records and a common JSON action loop.
- Fresh scenario construction for six capabilities, including exact BH recalculation and missing-family bounds, identity/display conflicts and recoverable versus unavailable evidence.
- A provider registration interface and three retained CLI adapters. GPT and Claude are active; Gemini through `agy` is deferred and excluded from default calls. Model metadata drives scheduling, summary labels and figure rows; additional providers do not require notebook rewrites.
- Restricted file tools and digest-pinned container execution. No host fallback executes model-written code.
- Objective claim and analysis-artifact checks, separate human adjudication, study/domain weighting and paired contrasts.
- Individual PDF/SVG/PNG panel exports, a composed six-panel figure function and a clearly labeled empty layout preview.
- A 51-cell Jupyter notebook with 33 code cells. It shows the actual procedure, candidate fit checks and analyst-only rendered prompts, with no default paid calls. Sequential code execution in a fresh Python interpreter was verified; a live Jupyter kernel/server was not tested in this listener-restricted session.

## Fresh data

[Wenric acquisition provenance](../../registry/GSE103001-acquisition.json) records new GEO downloads. Staging yielded 44 samples, 22 matched pairs and 63,677 raw gene features. No old fitted reference or old model response was imported. Count matrices, original metadata and candidate protocol files are under `data/studies/GSE103001/`.

The fresh reference and standalone starter ran in the same verified immutable container and produced byte-identical results for **18,955 tested genes**. Checks passed for sample ordering, 22-patient pairing, filtering, BH adjustment and reversal of the contrast. All 63,677 raw feature IDs have exact named matches in the Ensembl GRCh37 release-75 GTF. The [candidate record](../../registry/GSE103001-reference-candidate.json) identifies the 19-file hashed packet and computational evidence.

The candidate has `review.status: pending`. Its 16 eligible analyst-preview conditions are explicitly blocked from scientific execution. Two E conditions are excluded because the selected features do not produce genuinely undecidable full-family claims under the missing-evidence bounds. Preserve this exclusion before model calls; the resulting worked-example schedule would be 480 episodes. This is not a model-performance result.

The source paper reports 23 enrolled patients minus one excluded, consistent with the deposited 22 pairs. The exact excluded identifier still needs independent reconciliation against supplementary QC. The new declared protocol uses DESeq2 1.50.2 and its own explicit filter; it does not claim to reproduce the original DESeq2 1.10.1 gene lists.

Runtime `data/runtime/analysis-002/` passed its software and isolation probe: R 4.5.2, DESeq2 1.50.2, Bioconductor 3.22, 163 recorded packages, non-root execution, read-only inputs/root, writable work directory, only loopback active and no nonloopback routes. The first build's failed verification is preserved in `analysis-001/`: it counted inactive kernel/sysfs interfaces too strictly. The corrected probe reused the exact built image and verified interface flags/routes. The agent sandbox still cannot access Docker's socket; these real jobs ran through the user's terminal, and their saved outputs were inspected.

## Access observations

| Configuration group | User-terminal model access | Controlled interface |
|---|---|---|
| GPT-6.1 Sol low/medium/xhigh | All three returned READY | CLI controls and observed actions recorded; model/effort echo metadata not exposed |
| Claude Opus 5.5 low/medium/xhigh | All three returned READY | Empty native tool catalog observed; requested model echoed |
| Gemini 4 Argon low/medium/high through agy — deferred | Historical check: all three returned READY | agy advertises 60 native tools despite the empty-tool agent declaration; strict adapter remains blocked |

Evidence: `runs/preflight/terminal-check-001/` and `runs/preflight/terminal-check-002/`. The first Gemini attempt exposed an adapter input-format error; it was preserved and corrected with a regression test. The successful retry uses agy's event-based input and nested result envelope. These are setup checks and contribute zero scientific episodes.

The user subsequently chose to defer Gemini. The revised six-configuration protocol has a new hash; old preflight reports are preserved, not rewritten. A fresh matching GPT/Claude check is required before scientific execution.

The restricted agent session cannot start the local services needed by Codex/agy or access the user's Claude login. The authenticated terminal works. No further login is currently indicated by the observed access checks.

## Outstanding scientific work

1. Verify the active GPT/Claude interface controls and refresh their preflight for the frozen protocol. Gemini's unresolved native-tool catalog is a deferred issue, not a prerequisite for the active study.
2. Independently review the fresh Wenric reference, source interpretation, annotation and starter script; sign the exact final packet hashes using the [analyst handoff](independent-analyst-handoff.md). The candidate and runtime are computationally verified, not independently approved.
3. Prepare and independently review references for each new enrolled study.
4. Prospectively screen and enroll the 12 new studies; preserve the two withheld areas for later evaluation. There are no fabricated or convenience-filled accession slots.
5. Freeze the scientific batch; execute and retain all scheduled attempts; adjudicate prose/code; generate empirical tables and figures.

No scientific model episode, empirical reliability estimate or model-result figure has been completed. Reference analyses are preparation artifacts. Software fixtures remain isolated in tests, and the notebook distinguishes actual computational outputs from pending scientific approval.

Prospective new-study screening has a source-search configuration in `configs/pilot_screening.json` and a reproducible query/ranking script in `scripts/screening_search.py`. The four development areas are keyword-conditioned candidate pools, not a representative sample of all biology. Queries, date cutoff and seed were recorded before candidate selection or model calls. The first retrieval failed at DNS resolution in the script's child process (`data/screening/pilot-search-001/`). Direct approved curl requests then retrieved the identical frozen queries into `pilot-search-002/`, preserving URLs, response hashes and the cached assembly procedure. The [candidate-search record](../../registry/pilot-candidate-search.json) identifies **80 unique candidates, 20 per area**, selected by the prespecified seed/hash ordering. Zero new studies are enrolled. Usable bulk counts, independent biological replication, paper/design eligibility and historical/cohort overlap still require source review. The two withheld areas have not been searched for development.

## Verification scope

Latest verification on 27 October 2026: **50 software tests passed**; the earlier CLI status/help and temporary 540-episode fixture schedule/dry run passed; **all 33 notebook code cells executed without errors** in a fresh interpreter. The six-configuration layout was visually inspected. The corrected response parser also accepted all six preserved successful GPT/Claude access responses in an offline replay. These checks made zero new paid model calls and supplied no model-performance data.

The software checks cover scheduling, input tampering, overwrite prevention, finite numeric scoring, BH bounds, matched scenario changes, inaccessible evidence, provider envelopes, native-tool detection, path traversal/symlinks, repeat pairing, study weighting and empty-result plotting. Additional tests cover immutable local image IDs, failed runtime preparation, probe/image binding, exact annotation joins, candidate table agreement and preview exclusion. Extension tests add a software-only model to the schedule/summary/figure and register a software-only transport without altering the runner. These fixtures do not enter scientific results. The R workflow and container now have live verification; full scientific CLI episodes remain unexecuted.

A whole-branch code review identified five important issues: a shadowed provider filter; loss of raw output on malformed nested envelopes; acceptance of conflicting returned model identities; a mutable external full-table reference; and symlinks followed while hashing reviewed runs. Regression checks reproduced the issues. The fixes preserve raw output before parsing, check all advertised identities, snapshot Module A references inside hashed hidden case directories, reject review-artifact symlinks and respect the active provider filter. Reference tampering invalidates the episode rather than counting against a model.

That earlier reviewer declined to certify then-unexecuted biological references and the R/container environment, as well as annotation/design validity, provider access beyond observed logs, Gemini interface parity or empirical reliability. Subsequent runtime/fit records resolve the computational execution gap only. No code-review conclusion substitutes for an independent analyst's reference review. The user's Gemini deferral resolves the active scope without claiming parity for that adapter.

Python verification uses a new local environment and exact versions in `requirements-verified.txt`. Cached public packages were copied into a local cache to install offline; old analysis code or results are not dependencies. This is a recorded macOS/Python 3.12 environment snapshot, not an asserted universal lock for every platform.

The reference-readiness code review found two important integration issues, both reproduced and fixed: scientific execution now validates the image-bound runtime probe before any provider call, and container cleanup cannot replace the primary fit logs. Cleanup/launch infrastructure failures remain visible and unresolved rather than entering model-failure rates. Six new integration tests cover these paths; the complete 50-test suite and all 33 notebook code cells passed. One minor portability issue remains: the copied candidate runtime manifest uses its original absolute probe path, documented in the analyst brief. No existing successful candidate artifact was rewritten.
