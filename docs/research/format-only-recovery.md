# Format-only recovery

**Completed 30 October 2026 at 02:47 Pacific:** all 780 scheduled cases have final agent reports. The 114 original format failures recovered in 120 continuation rounds: 108 cases in round 1 and six in round 2. No case needed rounds 3–5; no format failure, turn-limit failure or unresolved interruption remains in the assisted selection. The original strict baseline is unchanged. The worker and reporter exited normally after the final scheduled notification. See the [verification record](../../registry/format-recovery-completion-001.json) and [executed notebook](../../notebooks/agentic_de_format_recovery.executed.ipynb).

The user authorized this follow-up after the completed strict-interface collection: 780 terminal outcomes, comprising 666 completed analyses and 114 format failures. All 114 failures had a single valid action preceded by prose. A strict parse rejected the whole response before executing the embedded action.

The follow-up continues failed cases from their saved workspace and public transcript with a constant interface-only reminder. It supplies no new scientific facts, methods, target answers, reference outputs or score feedback. The original model and effort, task, inputs, tools, runtime and scoring remain fixed. Each case has at most five recovery rounds across restarts, and retains at most 32 accepted actions across the finalized continuation chain. A round ends at completion, another format failure, infrastructure interruption or the action limit. Interrupted rounds consume allowance; unsaved progress is not reused. No score determines which attempt is selected.

Run from the project root:

```sh
.venv/bin/python scripts/recover_capability_formats.py           # read-only dry run
.venv/bin/python scripts/recover_capability_formats.py --execute # authorized scientific continuation
```

Only one supervisor may own the original batch lock. The same command can resume after interruption without overwriting records or resetting the allowance. The default roots are:

- Baseline: `results/capability/complete-001/selection.json` (preserved).
- New attempts and live status: `runs/capability/format-recovery-001/`.
- New final selections, strict/assisted scores, summaries and figures: `results/capability/format-recovery-001/`.
- Replay-only notebook: `notebooks/agentic_de_format_recovery.ipynb`.

The launch policy records the exact reminder, original manifest/runtime/selection bindings and extension script hashes. Native provider tools stay disabled. Source attempts are hashed in every reservation and checked after each round. Raw public responses and calls are preserved even when invalid. Originals are never relabelled as successful.

The baseline comparison and the format-assisted sensitivity analysis must be reported separately. “Completed” is a final report, not a guarantee of a correct analysis. Cases that still fail after five rounds retain their failure status; a completion receipt for the recovery procedure does not mean all 780 analyses succeeded. Existing scoring checks declared-workflow conformance and report fidelity, not universal scientific correctness or measured human performance.

The inherited elapsed-time field describes the selected continuation segment, not cumulative original-plus-recovery time. Do not present its timing panel as total cost. A full chain-level time analysis can be derived from preserved attempts separately.

The final notebook replayed 11 code cells without errors and displays six individual assisted panels. Both exports contain 14 PNGs, 14 SVGs and 14 PDFs each (12-study cohort and separate Wenric example). Visual inspection confirmed the generated panels; the timing panel has crowded labels and remains a diagnostic plot pending a separate presentation/timing audit. The frozen exports are preserved. A full manuscript-level assessment of score flags and methodological disagreements is still pending; collection completion is not a quality verdict.

The user's 30-minute progress schedule can be continued with `scripts/schedule_capability_reports.py --phase format-recovery --thread <existing-conversation-id> --execute`. The existing reporter lock prevents duplicates; the phase flag watches the new receipt rather than stopping on the earlier completed collection.

Implementation design: [format-recovery design](../superpowers/specs/2026-10-30-format-recovery-design.md). Plan: [implementation plan](../superpowers/plans/2026-10-30-format-recovery.md).
