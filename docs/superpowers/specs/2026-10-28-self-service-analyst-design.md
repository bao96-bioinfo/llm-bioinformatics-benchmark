# Self-service analyst tasks

The user requests a complete analyst branch with tasks already divided and included. An analyst should finish one task and open the next without the coordinator first creating a roster or specifying person IDs. This supersedes the previous advance-assignment requirement; it does not change the scientific experiments or independent-review requirements.

Use the existing offline Python toolkit. `python3 analyst.py next` asks for the analyst's name once, saves a local profile with an automatically generated identifier, and opens the next eligible packaged task. `finish` validates and packages the active task; the next invocation continues the queue. An explicit task folder can also be opened. Existing named assignments remain supported.

## Approach

Selected implementation: numbered, self-contained task folders with instructions, a task manifest and a compressed assignment archive; a local progress index; identity and prior-exposure declarations in returned reviews. This follows the user's requested sequential workflow. A hosted task board would add accounts, infrastructure and synchronization the user did not request. Retaining separately distributed personal assignments would leave the reported problem unresolved.

The initial release includes all 13 base reference tasks and 20 supplementary reference tasks. Base tasks also include applicable omitted-pairing and unchanged supplementary previews. Each supplementary task includes only its matching transformed scenario. Every task contains the actual inputs, candidate artifacts and rendered questions needed for that task. The catalogue identifies conventional comparison, supervision and output assessment as waiting for approved references or generated model outputs, with no fictitious tasks or results. Future role-specific tasks use the same unassigned format and client.

Analysts enter their own names; no advance coordinator-issued ID is required. A stable local participant UUID and normalized name permit duplicate checks. These are declarations, not authentication. The local task history records exposure when a task is opened, even if unfinished. Same-study role and exposure restrictions are enforced when possible locally and rechecked across returned work by the coordinator. The client records declared outside exposure. Two distinct people are still required for each reference or final assessment. A signed independence declaration accompanies self-service returns. Supervisors must be reserved from same-study answer exposure; a download alone cannot enforce confidentiality.

Coordinator import derives a roster from actual participation and maintains a cumulative participation ledger, rather than demanding one in advance. Existing exact task, artifact, archive and scientific-review checks remain. A task's manifest stays unassigned and immutable; the participant declaration travels in the review. Approval consumes the validated import's generated roster/exposures. Offline downloads do not synchronize task claims between people: duplicate work remains visible and is never silently counted as independent evidence from the same person.

## Constraints and completion

- Python 3.10+, standard library only for analyst setup; preserve the supported R/Docker recipe.
- No new scientific model calls, reference fits, simulated human decisions or changes to model settings.
- Preserve historical releases and returns; publish normal commits on `main` and `analyst-request`.
- All data remain in ai4de; compress assignments and check GitHub file sizes before publication.
- A clean ZIP download must support doctor, task listing, first task, return packaging and next task without the author checkout, a roster or `--person`.
- A ready-to-review release is distinct from scientific approval and from future model-dependent tasks.

Implementation choices: work on a feature branch in the requested ai4de checkout so existing absolute provenance paths remain valid; use per-task ZIPs rather than a hosted service; reserve the current scientific sequencing and blinding rules. No additional user decisions are needed to implement the requested workflow.
