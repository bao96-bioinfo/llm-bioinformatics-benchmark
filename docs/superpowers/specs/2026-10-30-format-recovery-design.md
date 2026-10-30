# Format-only continuation of failed capability episodes

The user authorized retrying failed cases, giving format/process clarification without additional task information, with a budget of five rounds. The verified baseline contains 780 terminal outcomes: 666 completed analyses and 114 format failures. All 114 failures contain explanatory text followed by one otherwise valid action. These are interface failures, not established scientific-analysis errors.

## Decision and scope

Continue each failed case from its saved public transcript and workspace. A recovery round begins with the same fixed format reminder and ends at completion, another invalid response, an execution interruption, or the existing action limit. At most **five recovery rounds per failed case** are allowed, including interrupted rounds. Completed cases are never retried. This interpretation of the round budget is an implementation decision stated to the user before execution.

The first completed continuation is retained. There is no selection by score or reference agreement. A remaining failure after round five stays a failure; the program must not claim 780 completed analyses merely because every case has a terminal record.

## Approaches

Resuming saved work avoids restarting and discarding valid work. Fresh full reruns would add analysis opportunities and obscure which progress was already made. Automatically extracting JSON would bypass the requested clarification and would not measure the model's ability to respond to it. Use actual model resubmission, with the original strict action validator.

## Scientific controls

- Preserve the original release, attempts, 780-row selection, scores and figures unchanged.
- Keep original models, efforts, inputs, task prompts, native-tool isolation, runtime, action tools and scoring functions.
- Add one constant, public format-only message at the start of each continuation round. It supplies no study identifiers, methods, targets, reference outputs, scores or suggested analysis actions.
- Clarification requests receive this same interface reminder; scientific questions receive no additional information. The model may use its existing task and tools.
- Preserve the original limit of 32 accepted action slots across the finalized continuation chain. Rejected format responses consume the five-round recovery allowance, not fresh 32-turn analysis budgets. An uninterrupted successful chain has at most 37 model responses including the original rejected response and all corrections. Calls in interrupted rounds whose progress is discarded are additional physical calls; the five-round ceiling still applies to those interrupted attempts.
- Treat these as **format-assisted secondary results**, not replacements for the frozen strict-interface comparison. Any endpoint remains subject to its original meaning and limitations.

## Storage and interruption behavior

Put extension code under `scripts/` so the frozen scientific source hashes stay unchanged. Use `runs/capability/format-recovery-001/attempts/<episode>/0001/...` through `0005`. Each reservation binds the baseline selection, source tree hash, all previous attempt hashes, amendment and script hashes. Copy the task workspace; never share writable files with a prior attempt. Save complete inherited public transcript and action trace plus new turns. Source CLI turn files remain at their immutable, linked source path.

A completed saved round can supply the next workspace/transcript. If a process dies before writing its final record, preserve that attempt, count its round, and resume from the last finalized source. Do not claim partial unsaved actions were completed. Wait for existing processes and mounted containers before resuming. A single exclusive supervisor lock prevents duplicate workers. Infrastructure failures count against the same five rounds; no hidden extra retries. If an infrastructure error consumes the final accepted action slot, retain its diagnostic as an unresolved outcome, record action-budget exhaustion and continue other cases without reserving an empty round. Pin initial failed source trees before access checks and revalidate those trees and the frozen scientific release afterward, before reserving a round.

The supervisor traverses remaining cases in original schedule order, one round per case per pass. Failures at the action limit are terminal because the user authorized interface help, not additional analysis turns. Preflight checks make no task calls; fail after 20 unavailable checks. All model requests and raw responses remain saved. Insufficient disk space stops launching while preserving completed work.

## Deliverables and verification

An append-only supervisor, tested continuation loop, clear baseline/assisted selection and score exports, a recovery notebook that exposes the exact reminder and public outputs, and the existing 30-minute reporting schedule retargeted to this phase. No new timer or worker may run alongside an existing instance. Verify budget enforcement, copied-state independence, frozen identities, source mutations, interruption accounting, duplicates, unchanged messages, and no selection by grade. Run the full suite and a fresh whole-change review before scientific calls.
