# Coordinator workflow

This guide covers one analyst engagement with staged task delivery. The analyst needs only the `analyst-request` ZIP and their assignment ZIP. Do not send invitations until `check_readiness.py` reports ready. Readiness never replaces independent scientific approval.

## 1. Finish and verify author preparation

The authoritative pilot is `registry/pilot_studies.json`. Keep source specifications, frozen search ranks, exact count/metadata hashes, candidate reference versions and preview eligibility. The 27 October domain amendment preserves the old incomplete infection search and adds a prospective aging/senescence frame. No new-study slot is filled with an unresolved source.

For a fresh author checkout, `scripts/fetch_study_sources.py --spec configs/studies/STUDY.json` shows the acquisition plan; add `--execute --record NEW_RECORD_JSON --stage-output NEW_STAGED_DIRECTORY` to retrieve exact hashed source bytes and stage them. Derived annotation reconstruction is explicit in `registry/source-retrieval.json`; existing files are verified and never overwritten. Remote source changes cause a hash failure, not silent substitution. Wenric retains its dedicated acquisition script.

Candidate preparation uses `scripts/prepare_pilot.py`; supplementary candidates use `scripts/prepare_review_release.py`. The latter accepts `--study` and `--skip-corrected-check` to avoid repeating completed fits. `scripts/refresh_review_previews.py` rebuilds fixed-target supplementary previews from preserved fits without new fits or model calls. Original failures remain intact. Save terminal outputs in a new directory for every attempt. The agent session cannot access Docker or authenticated CLIs; execute reviewed live commands in the normal authenticated terminal.

Run software checks and notebook replay before the fresh toolkit export:

```sh
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python scripts/check_notebook.py notebooks/clean_rerun.ipynb --output build/notebook-verified.ipynb
.venv/bin/python scripts/check_readiness.py --output build/readiness.json
```

The readiness command exits 2 while incomplete. All evidence must come from actual checks. Live integration uses benign software fixtures in a separate directory; it is not an evaluated biological task or human approval. Final execution also needs a matching preflight and a separately recorded interface-isolation review; never edit an earlier runtime record to imply review.

## 2. Assign people and prior exposure

Create local `data/reviews/roster.json`: a list of objects with `study_id`, `person_id`, and `roles` (reference, assessment, supervision, conventional). Combine a person's same-study roles in one row. Use stable real identifiers supplied by the team; do not fabricate signed people. Keep identities private when publishing.

Create `data/reviews/exposures.json`: a list of `study_id`, `person_id`, `kind` records. Allowed kinds are reference, model_output, model_identity, supervision, conventional. `model_output` denotes prior exposure outside the person's authorized current supervision checkpoints and disqualifies a same-study supervisor. Record participation in the assigned checkpoints as `supervision`. An empty list is valid only after asking the team about prior exposure. Check the completed roster:

```sh
.venv/bin/python scripts/handoff.py check-roster --roster data/reviews/roster.json --exposures data/reviews/exposures.json
```

Two reference reviewers, two assessors and a supervisor are required per study; the four comparator studies also need a conventional analyst. The same supervisor performs both checkpoints of a trajectory. Reference reviewers may assess outputs, but supervisors cannot take other same-study roles. Record accidental exposure before any further assignment.

## 3. Distribute neutral toolkit and exact assignments

The toolkit export allowlists count/metadata/annotation inputs, source notes, runtime recipe, client and forms. Large fitted R objects, answer tables, model logs, credentials and development plans are excluded. Original metadata and counts are gzip-compressed without changing their bytes. Role-specific tasks carry extra material. Branch access is not a security boundary; instruct blinded participants not to browse main or others' assignments.

Export the toolkit with `scripts/handoff.py export --packet PACKET_JSON ... --readiness build/readiness.json --output NEW_DIRECTORY`. Fresh-download checks must extract and validate that exact export before `analyst-request` is published. No task is assigned merely by downloading the neutral branch.

Reference assignment example (replace paths and IDs with the actual registry entry and named people):

```sh
.venv/bin/python scripts/handoff.py reference-task --source CANDIDATE_PACKET_JSON --previews REVIEW_CASES_DIRECTORY --person REVIEWER_1 REVIEWER_2 --roster data/reviews/roster.json --exposures data/reviews/exposures.json --output data/assignments/REFERENCE_TASK
```

Deliver separate copies to the two reviewers; they independently record decisions before discussing differences. For structural missing-group/confounding variants, assign the checked variant packet. The reviewer produces design/rank diagnostics instead of an impossible fit. Base and transformed references require their own exact approvals; an unchanged control reuses the approved base.

Conventional assignments use `conventional-task` with the same roster/exposure arguments and one person. Supply the approved no-starter analysis task through the `--case` option so input files and instructions match the agent task. This person must remain unexposed to references; any eventual role change is recorded. Collect full code/results/report and separate active work from unattended runtime. Compare results to approved references only after their task is sealed.

## 4. Import and resolve reference reviews

Analysts run the standalone README procedure: doctor → start → offline form → validate → bundle. Keep each original returned ZIP under a unique versioned local path.

```sh
.venv/bin/python scripts/handoff.py import-returns --task data/assignments/REFERENCE_TASK/task.json --roster data/reviews/roster.json --exposures data/reviews/exposures.json --return-zip RETURN_1.zip RETURN_2.zip --output data/reviews/import-001.json
.venv/bin/python scripts/handoff.py approve-reference --source CANDIDATE_PACKET_JSON --task data/assignments/REFERENCE_TASK/task.json --reviews data/reviews/import-001.json --roster data/reviews/roster.json --exposures data/reviews/exposures.json --output data/approved/STUDY-VERSION
```

Imports verify ZIP inventory/hashes, exact coordinator assignment, person/role, signature, time and required checks. Two positive artifact-bound reviews are needed; disagreement/unresolved/changes-required blocks approval. A new approved copy embeds the declarations and retains the original candidate. If inputs/design change, prepare a new candidate, assignment and independent review. Do not merely change `review.status` in JSON.

## 5. Freeze cases and run core episodes

Build cases only from approved packets, then freeze the eligibility-based schedule:

```sh
.venv/bin/python scripts/ai4de.py prepare --packet APPROVED_PACKET_JSON --output cases/STUDY-VERSION
.venv/bin/python scripts/ai4de.py schedule --eligibility cases/STUDY-VERSION/eligibility.json OTHER_ELIGIBILITY_JSON --output registry/core-schedule.json
.venv/bin/python scripts/ai4de.py preflight --execute --output runs/preflight/FRESH_VERSION
.venv/bin/python scripts/ai4de.py run --schedule registry/core-schedule.json --runtime REVIEWED_RUNTIME_JSON --preflight runs/preflight/FRESH_VERSION/preflight.json --output runs/scientific --execute
```

Use a new protocol ID/hash when freezing or changing any setting and refresh the preflight accordingly. All attempts are preserved. Existing episode directories are skipped rather than overwritten; a failed attempt is not silently retried until success. Record infrastructure failures separately from model/scientific failures. The raw provider envelope may not reveal effective effort; do not claim more than the actual metadata.

Supplementary and omitted-pairing suites use their own protocol, approved variant cases and schedules. Their `build_analysis_case`/`omitted_pairing_cases` builders require `preview=False` for scientific cases; a preview cannot run. Use `--protocol SUITE_PROTOCOL_JSON` before the CLI subcommand when scheduling/running/scoring those suites. For the supplementary suite, scheduling embeds the self-review stage policy in every episode, and `run` automatically executes design → self-review revision → analysis draft → final self-review revision. Immutable stages remain in `.trajectories/EPISODE_ID`; the ordinary episode directory is a separate scoring view retaining the original condition, control and repetition block. No expert arm is launched. Omitted pairing retains the core action loop. Summaries/plots use the suite-specific contrasts, as shown in the notebook.

## 6. Run paired supervision

Create `registry/supervision-schedule.json` from the same approved base eligibility files using `scripts/supervision.py schedule`. Each row has a pair ID; `start` takes `--schedule`, `--pair-id`, `--runtime`, `--preflight`, `--output runs/supervision/PAIR_ID`, and `--execute`. It saves a common initial proposal.

`advance` takes `--pair`, `--arm self_review|expert`, the same runtime/preflight, roster/exposures and optional `--feedback REVIEW_JSON`. Each invocation executes at most one bounded stage. Self-review progresses design_revision → draft → final. Expert review waits before design_revision and final; it never generates its own human feedback.

Export each checkpoint with `handoff.py supervision-task --source runs/supervision/PAIR_ID --checkpoint design|draft --person SUPERVISOR ...`. Import the returned bundle against its exact task. Pass the validated single review JSON to `advance --feedback`; retain the original ZIP and import report. The draft review must come from the same supervisor as the design review. Unresolved feedback pauses that trajectory. Overruns and takeover are measured, not hidden or treated as autonomous completion.

After all stages complete, use `supervision.py materialize` to create a separate scoring/assessment view; original stages remain immutable. `collect` includes waiting, missing or failed arms without silently dropping them. `summarize` and `plot` provide paired quality, active time and takeover panels. Shared-proposal calls are counted once. No equal-token or equal-currency claim is made.

## 7. Blind assessment, adjudication and figures

Export every completed scientific output with `handoff.py assessment-task --source RUN_DIRECTORY --person ASSESSOR_1 ASSESSOR_2 ...`. The coordinator retains the episode-to-anonymized-task mapping privately. The task includes public prompt, artifacts and report, without provider envelopes or episode metadata. Generated prose may still reveal identity; assessors declare blinding breaks.

Import both returns and use `apply-assessment` with the run as `--source`. Checks and decisions must agree to resolve the output. Scoring revalidates both declarations against the exact assignment, roster and output hash; a legacy single-name approval cannot resolve a scientific result. An unresolved decision remains visible and suppresses a final aggregate. Provider outages and interrupted attempts remain execution holds rather than scientific failures. For adjudication, retain initial ZIPs/imports, document discussion, collect revised dated judgments from both reviewers, and apply with `--supersede` only when a previous review exists. The prior decision is preserved outside the immutable run snapshot. Never overwrite a raw return or remove a hard case from the denominator.

Run core `score` to a fresh results version, then replay the notebook. The notebook separately reads core, supervision, supplementary and omitted-pairing schedules/results. Each panel has one question and its own plotting cell; no illustrative scores fill missing empirical data. Wenric is separated from new-study estimates. Equal study weights within domain and equal domain weights prevent large cohorts or more repeats from dominating. Pilot study intervals are only drawn when the prespecified study-level rule is met; one-study-per-domain supplements are descriptive.

## 8. Scope of one engagement

The [team brief](analyst-brief.md) supplies workload arithmetic and all phases up front. Human-dependent artifacts arrive sequentially, so a completed invitation cannot include final supervision feedback or model outputs in advance. Use pilot timings, disagreement rates and study heterogeneity to propose the later main-study/withheld-domain phase; freeze it prospectively rather than claiming a final sample size now.
