# Three-instruction robustness experiment

The user resumed the stopped experiment on 9 November 2026 and added the specific-plus-covariate instruction. The scope is **GSE194273 × 22 conditions × three instruction versions × six model settings × one repeat = 396 episodes**. The original 264-episode schedule contains 83 preserved completed reports. Its remaining 181 episodes resume first, then the additional 132 run automatically. There are no new opening-history calls: the extension uses the twelve saved responses.

The original count matrix, original metadata, requested genes, transformed identifiers and reverse comparison are byte-matched between arms. The newer metadata used for the separate three-study instruction experiment is not added here. General requests retain their original workflow-choice freedom; the two specific versions use the old DESeq2 numerical contract. The covariate version may revise its baseline primary design for an explained metadata-based reason.

This is completion plus extension of an existing experiment, not a simultaneous fresh three-arm run. Preserve start/finish dates when interpreting between-arm differences. Each arm has one observation per condition/model, so this first pass does not estimate repeat variability or establish that any observed difference was caused solely by wording. Within-arm comparisons use the same model/effort and its unchanged C00 case.

## Where to check progress

- `runs/robustness/primary-001/status.json`: original two arms.
- `runs/robustness/covariate-001/status.json`: new arm, present when it starts.
- `runs/robustness/combined-001/status.json`: coordinator status; the new arm waits while the original supervisor is active.
- `build/robustness-covariate-reporting.json`: the one authorized 30-minute reporter.
- `build/robustness-resume-001.log` and `build/robustness-covariate-coordinator.log`: supervisor logs.

Use the read-only command for counts recomputed from saved evidence:

```sh
.venv/bin/python scripts/run_robustness_covariate.py status \
  --release data/robustness/covariate-release-001 \
  --schedule data/robustness/schedules/covariate-repeat-01.json \
  --extension-runs runs/robustness/covariate-001
```

Do not start another launcher or timer while these are active. The recorded restart command is in `build/robustness-covariate-launch.json`. All original seals, source files and the stopped receipt remain unchanged. The resumed run records its authorization and 83 original result hashes in `runs/robustness/primary-001/resume-001.json`.

## Complete the authorized analysis after the jobs finish

1. Verify all 396 unique identities and the strict/assisted/terminal-failure counts. A `finish` action means the model submitted a report; it does not establish that it generated a valid DEG table.
2. Run the final numerical assessment:

   ```sh
   .venv/bin/python scripts/assess_robustness_covariate.py \
     --output results/robustness/covariate-assessment-001
   ```

   It refuses incomplete runs, retains every terminal outcome, checks table execution and numerical validity, privately decodes identifiers/directions and compares each case with its matched unchanged request. Tables remain separate from missing/invalid artifacts. Reference comparisons are secondary; a permitted method/design difference is not automatically an error.

3. Give a separate review agent `review-index.json`, the cases and original run paths. Ask it to inspect source metadata, exact prompts, code, trace and numerical tables before prior investigator explanations, save initial findings, then investigate all failures, reporting mismatches, control differences and covariate justifications. Inspect leading-conclusion cases even if numerical checks pass. Configuration identities are visible in these records: describe this as independent review, not model-blinded review.
4. Save the review in a new directory. Preserve `source-first.md` before controlled calculations. Write `decisions.json` as an object with a `decisions` array containing every 396 episode exactly once. Each entry needs `episode_id`, `classification`, `explanation` and a nonempty `evidence` list of source paths. Final classifications are `no_issue`, `agent_error`, `valid_method_difference`, `reference_numerical_effect`, `terminal_failure`, `not_assessable` or `unresolved`. An unresolved explanation is a final finding; a pending review is not. Do not replace evaluation outputs with diagnostic reruns.

   Once review is finished, write its `completion.json` with `status: completed`, `assessment_sha256`, `decisions_sha256` and `source_first_sha256`. These hashes bind the exact completed assessment and review files. Keep the reviewer identity and any limitations in the review document. The notebook builder rejects pending, duplicate, missing or changed review evidence.

5. Add the completed robustness section to Notebook 01 using the prepared builder:

   ```sh
   .venv/bin/python scripts/build_robustness_covariate_notebook.py \
     --assessment results/robustness/covariate-assessment-001/assessment.json.gz \
     --review results/robustness/covariate-independent-review-001 \
     --execute
   ```

   The builder archives the current exact notebook bytes, preserves the three-study instruction results and leaves Notebook 02 untouched. It shows experiment design before each figure, then explains axes, denominators and observed results. Visually inspect all six added figures after execution.
6. Bind assessment, independent review, figure/notebook hashes and all 396 identities in a new delivery registry. Do not overwrite the earlier three-instruction completion registry.

The reporter queues a continuation request when terminal receipts appear. That message authorizes completing the existing assessment, investigation and notebook task; it does not require the user to request each step again.

## Prelaunch checks

The extension reuses the unchanged executor's executed reference and live engineering qualification. It does not make duplicate arithmetic/history calls. Fresh service access was checked when the original supervisor resumed; the extension also checks access before its own analyses. A separate software reviewer verified the matching input/history evidence and restart fixes. New regression tests cover receipt corruption, custom orphan roots, idempotent completion and preventing new-arm execution while original work remains held.
