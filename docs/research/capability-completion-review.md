# Completion supervisor verification

The user requested recovery of unfinished jobs on 29 October 2026. One fresh read-only code review identified one critical and three important issues before the supervisor was activated. All were fixed with regressions that failed before the corresponding fix and passed afterward.

- The launch event passed a duplicate keyword and would have raised `TypeError`. A complete temporary-directory supervisor workflow now covers both a recovery launch and an unattempted launch while preserving an existing format failure.
- Recovery did not enforce the original `primary-001/batch.json` runtime binding. Initial and repeated checks now reject a different runtime or a runtime changed during preflight before model execution.
- A Docker client or daemon-owned container could survive its launcher with the repository as its working directory. Takeover now checks bind-mount sources in both host processes and running containers. Unavailable container inventory prevents takeover.
- Interruption while writing a reservation could leave an unreadable numbered attempt. Reservations now publish atomically from a separate staging directory; interrupted staging evidence remains preserved and does not consume an attempt number.

The full suite passes **151 tests**, including **17 completion-supervisor tests**. Additional tests cover terminal-failure preservation, corruption rejection, prior-attempt mutation, retry ceilings, exclusive locking, status ownership and restart after an interrupted export. A real dry run detects the current legacy worker without making model calls. Read-only Docker inventory works on this host, and the original frozen release still validates all 780 scheduled episodes.

This is software verification, not a claim that the 780 outcomes are complete. The first-attempt and recovery-aware analyses remain separate. Statistical scoring interpretation is deferred to the previously documented scoring audit. Do not manually start a new legacy launcher while the completion supervisor owns execution: the frozen legacy launcher does not participate in the new supervisor lock.
