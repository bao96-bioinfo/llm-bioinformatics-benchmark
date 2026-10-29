# Running the primary agentic-DE evaluation

The primary question is whether agents can perform and faithfully report DE analyses across varied public-study settings. Published-study reanalyses demonstrate the AI capability. The 28 October amendment makes independent analyst recruitment optional for this computational-reference experiment; earlier human-review gates remain attached to the earlier protocols.

## What is prepared

`configs/capability.json` defines 13 studies × two instruction conditions × six model settings × five repeats: 780 prospective episodes. Of these, 720 cover the 12 new studies; 60 are Wenric worked-example episodes. These are pilot counts, not a completed result or a formal power calculation.

The original candidate packets retain their human-review status. A separate computational validator checks file hashes, raw integer counts, sample correspondence, filtering, design estimability, original fit checks, starter agreement and the tested feature family. The release copies case inputs and hidden references, freezes a randomized complete schedule and records software hashes. No original candidate or prior run is overwritten. A modified protocol, prompt, scientific implementation or case requires a new release before new model calls.

Keep each candidate in its original computation directory: `packet/packet.json` alongside the parent `status.json`, `source_hashes.json` and `logs/` execution receipts. Admission binds the complete candidate to the original completed fit and verifies pre-execution inputs/scripts; copying only a packet directory omits required historical provenance. The release does not synthesize old fitting records from current hashes.

The ordinary request leaves the statistical workflow to the agent. The specific request supplies the declared DESeq2 recipe. Both receive the same counts, metadata and requested genes; both write and execute their own code. Model actions use the shared bounded interface. The container holds R 4.5.2, DESeq2 1.50.2 and Bioconductor 3.22. The common runtime is `data/runtime/evaluation-001/runtime.json`; its recorded probe and engineering review concern execution isolation, not independent scientific adjudication.

## Prepare and inspect, with no model calls

From `ai4de`, using the already prepared local references:

```sh
.venv/bin/python scripts/run_capability_evaluation.py prepare --output data/capability/release-001
.venv/bin/python scripts/run_capability_evaluation.py run --batch data/capability/release-001 --output runs/capability/primary-001
```

Do not rerun `prepare` into an existing release. Inspect `manifest.json`, `reference_summary.json`, `schedule.json` and the 26 `cases/<GSE>/<ordinary|specific>/prompt.txt` files. Opening `notebooks/agentic_de_capability.ipynb` exposes the full procedure without invoking models. The author checkout excludes large local artifacts; a fresh checkout requires staging the packets listed in `registry/pilot_studies.json` and preparing the pinned runtime first.

## Execute in the authenticated terminal

```sh
.venv/bin/python scripts/run_capability_evaluation.py run --batch data/capability/release-001 --runtime data/runtime/evaluation-001/runtime.json --output runs/capability/primary-001 --execute
```

This makes six small access checks for the exact new protocol, then executes the frozen schedule sequentially. Each episode may use up to 32 model turns and container code execution. There is no fixed elapsed-time estimate before the first real episodes; 780 episodes are a substantial batch. Keep the terminal and Docker available. `--limit N` runs the next N unattempted scheduled episodes without changing the experiment denominator. Starting and completed episode records print progressively; raw requests and responses are saved under each episode's `turns/` directory.

The initial sandboxed assistant sessions could not use the authenticated CLI services or Docker socket and therefore required the user's terminal. On 29 October, an unrestricted author session verified that access and resumed the batch directly; the [second checkpoint](capability-progress-002.md) records that transition. The commands here remain the reproducible launch procedure. Old engineering checks are retained as historical evidence, not live tests of revised code. Each executed launch performs a fresh protocol-matched preflight and the real analysis path.

Repeating the exact command preserves all existing episode directories and continues with unattempted episodes. It never selects the best attempt or silently retries a failed analysis. Provider/transport/container failures stop the batch. They remain execution holds, with incomplete aggregate estimates, rather than being scored as scientific errors. A user interruption also preserves the attempt; inspect the saved files before deciding how to document and handle an infrastructure retry. Any replacement-attempt policy must be explicit before use, not chosen from favorable outcomes. Do not run two launchers against the same output directory concurrently.

After a normal stop, the command writes a new `results/capability/<timestamp>-<suffix>/` summary with scores, provenance and available empirical figures. A hard interruption may require the replay command below. Missing results remain visible. No hidden score or reference answer is supplied as feedback to an agent.

## Replay results and figures

```sh
.venv/bin/python scripts/run_capability_evaluation.py summarize --batch data/capability/release-001 --runs runs/capability/primary-001 --output results/capability/replay-001
```

Use a fresh output directory for each replay version. The primary notebook recomputes scoring from saved run artifacts, displays every exact prompt and a selectable complete public trace, and provides one cell for each figure. PDF, SVG and PNG are exported independently and composed. Wenric figures use a separate directory. Without actual resolved study cells there are no performance figures. Partial figures are marked and omit unresolved aggregates.

| Panel | Question answered |
|---|---|
| A | Did successful code execution produce traceable complete result artifacts? |
| B | With specific instructions, did the full table agree with the declared reference? |
| C | Did structured claims and totals faithfully describe the agent's own results? |
| D | How did specific instructions change reference agreement within paired repeats? |
| E | How did joint computational conformance vary across studies and configurations? |
| F | How did conformance relate to observed elapsed time? |

Elapsed time includes model and tool work; effort settings are not equal-compute budgets. Numerical agreement compares all tested stable IDs, three numerical columns and decisions using the frozen tolerances, and checks the declared samples and contrast. Reporting is checked independently against the agent's own table. The conjunction is labeled computational workflow conformance. Source code, diagnostics and raw outputs remain available to investigate alternative methods and errors. Arbitrary prose meaning and general scientific validity are ungraded.

## Published-study demonstrations and limitations

The main endpoint concerns the staged count-to-report task. The author selected and harmonized cohorts; agents do not autonomously acquire data, align reads, or adjudicate every conflicting source detail. Source notes are retained per case. Missing clinical crosswalks, uncertain batch/donor relationships, timing/dose inconsistencies and incomplete annotation are not imputed. Age/stage comparisons are associations. Broad domains are diverse settings, not a random sample of biology or a guarantee of biological independence.

The 12 new studies each retain the previously curated publication target and source location, hidden from the agents. The ordering rule and its application are author-curated, not independently validated. GSE96566's prespecified Nppb locus `XLOC_022903` has zero counts in all six staged samples and is filtered out of the reference. It remains a requested target with an undetermined reference result; it is not replaced or counted as a reproduced direction. This also warrants source/identity investigation before drawing any publication-specific conclusion. The other eleven targets occur in their fitted reference families. All twelve studies remain in the full analysis experiment.

Publication directions and reporting-threshold decisions are displayed separately from computational-reference agreement. A discrepancy is not automatically a publication error. These examples substantiate bounded agent capabilities; they do not constitute a biological discovery paper or an independent systematic replication audit.

The older B–F challenges, supplementary transformations, omitted-pairing checks and human-supervision experiment are supporting extensions. Human results or time savings must not be claimed without collecting actual human data. Optional external review could support broader judgments about methodological acceptability and prose, but it is not required to launch this primary batch.

## Finish interrupted jobs without replacing observed model failures

On 29 October the user requested recovery of unfinished jobs and all 780 scheduled responses. The [recovery policy](../superpowers/specs/2026-10-29-capability-completion-design.md) adds an operational supervisor outside the frozen scientific implementation:

```sh
.venv/bin/python scripts/complete_capability_evaluation.py --execute
```

Omit `--execute` for a read-only status check. The supervisor waits for an already running batch and its workers, then handles remaining work sequentially. Keep Docker and the authenticated CLIs available. Start only one completion supervisor; it holds an exclusive lock. Do not start another legacy launcher while the supervisor owns execution.

Original attempts remain in `runs/capability/primary-001`. Infrastructure/transport interruptions and folders without a terminal result receive fresh attempts under `runs/capability/recovery-001/attempts/<episode_id>/<recovery_index>/`. Each attempt links to hashes of all preceding attempts. Every fresh attempt uses the same original prompt, model configuration, runtime and scoring; it receives neither earlier transcripts nor hidden scores.

Selection takes the **first terminal model outcome**, including `format_failure` and `turn_limit`; these observed failures are not retried until success. Completion therefore means a response outcome for every scheduled job, not 780 successful analyses. Operational limits are ten recovery attempts per job and twenty consecutive failed access checks, with delayed retry. Exhaustion or invalid evidence produces `needs_attention`, never a false completion receipt.

The mutable heartbeat is `runs/capability/recovery-001/status.json`; the append-only event log is `events.jsonl`. At completion, `results/capability/complete-001/` contains:

- `selection.json`: one selected outcome for every scheduled episode, with prior attempt paths.
- `original/`: frozen scores, summary and figures using first attempts, including original interruptions.
- `recovered/`: separately labelled scores, summary and figures after infrastructure recovery.
- `completion.json`: verified terminal-outcome counts and recovery provenance.

Interrupted exports stay in a separate temporary directory and can be regenerated without repeating model calls. Recovery runtime is the selected attempt's elapsed time; this does not include earlier failed attempts or waiting time. The lineage and event log preserve those additional operational costs. The recovery-aware analysis is supplementary to the preserved first-attempt analysis, not an undisclosed replacement of it. The separate scoring audit remains necessary before manuscript interpretation.

## Scheduled progress reports

The user requested progress updates every 30 minutes on 29 October. `scripts/schedule_capability_reports.py` runs a separate local timer and uses the installed `codex queue` command to request reports in the existing conversation. It makes no scientific model calls and changes no evaluation artifacts. Its thread ID and next due time are recorded locally in `build/capability-reporting.json`, outside Git. The timer stops after queuing the final report when the completion receipt verifies 780 terminal outcomes. Queue delivery receipts are retained in `build/capability-reporting-deliveries.jsonl`; the initial delivery path was verified with a successful queued setup-check message. Only one timer can hold the reporting lock.
