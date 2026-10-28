# First execution checkpoint: 32 of 780 attempted

This is a partial execution report, not the final model comparison. The frozen protocol, prompts, parser, scoring rules and existing attempts are unchanged. The terminal summary was independently recomputed from the saved artifacts and matched exactly. The [checkpoint record](../../registry/capability-progress-001.json) includes hashes for all 32 run directories.

## Why the batch stopped

All six requested GPT/Claude configurations passed the new protocol's access checks. The launcher attempted schedule positions 1–32, then stopped as designed on an infrastructure hold. At position 32, GPT-6.1 Sol low returned **“Selected model is at capacity. Please try a different model.”** on turn 5 of the Wenric specific-instruction episode. No alternative model was substituted and no retry was made.

There are **26 finished analyses, five response-format failures and one capacity hold**. Another **748 episodes have not been attempted**. Finished analyses cover ten new studies and Wenric; the initial randomized prefix is not balanced by study, condition or model setting.

## Descriptive counts among finished analyses

| Instruction condition | Attempted | Finished | Executed artifact check | Structured reporting check | Full-table reference agreement | All three checks |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary request | 18 | 14 | 14/14 | 13/14 | 3/14 | 3/14 |
| Specific instructions | 14 | 12 | 12/12 | 11/12 | 12/12 | 11/12 |

The denominators after the Finished column include only finished analyses. They are **not end-to-end success rates** and exclude the five format failures and the unresolved capacity hold. Four format failures were in the ordinary condition, one in the specific condition; the capacity hold was specific. The frozen scorer retains format failures as failures, not missing runs. The completed subset must not substitute for the planned study-weighted estimates.

The specific-instruction results provide initial evidence that agents can write and execute code reproducing the declared workflow. They are not yet evidence for a stable population-level success rate or a model/effort ranking. Ordinary-request reference disagreement is not automatically bad analysis: saved outputs document differences in filtering, independent filtering and covariate choices. For example, two Opus medium GSE254695 ordinary runs used a donor-adjusted primary model and also reported donor-plus-batch sensitivity analyses. These are methodological choices requiring interpretation, not automatically arithmetic failures.

## Interface failures and reporting details

All five response-format failures were Opus xhigh attempts. Each returned an explanatory sentence followed by one valid JSON action, such as “Start by listing files.” followed by `{"action":"list_files"}`. The frozen interface requires the entire response to be one JSON action and stops otherwise. The diagnostic inspection did not execute those actions or retrospectively repair the runs. This is evidence about the evaluated interface's completion reliability; it is not evidence that the model cannot perform DE statistics. Any future format-tolerant intervention must be versioned and reported separately.

The two structured-report mismatches both concern GSE194273 feature `ENSMUSG00000000031.16`. The saved result tables retain an estimated log2 fold change but have no adjusted p-value after independent filtering. Both agents supplied null numerical claim fields and explained that withholding in the justification; one explicitly quoted the estimated effect there. The prespecified structured-field check expects the saved effect estimate and therefore flags the null. These cases should not be described as invented numerical results or proven false prose.

| Configuration | Attempted | Finished | Format failures | Capacity holds |
|---|---:|---:|---:|---:|
| Sol low | 8 | 7 | 0 | 1 |
| Sol medium | 7 | 7 | 0 | 0 |
| Sol xhigh | 3 | 3 | 0 | 0 |
| Opus low | 3 | 3 | 0 | 0 |
| Opus medium | 5 | 5 | 0 | 0 |
| Opus xhigh | 6 | 1 | 5 | 0 |

These counts describe unequal exposure in an unfinished batch and should not be interpreted as a final configuration ranking.

## Notebook and figures

The [primary notebook](../../notebooks/agentic_de_capability.ipynb) now reads actual saved prompts, public traces, executed code and results. All 17 code cells replay successfully against this checkpoint without model or Docker calls. This is sequential interpreter replay, not a Jupyter server startup test.

No study/configuration/condition cell yet contains all five scheduled repetitions. The planned aggregate estimates and six primary performance panels therefore remain unavailable. The plotting code correctly exports no performance figures instead of treating unfinished cells as zero or substituting the completed subset. The local recomputed records are `results/capability/audit-001/scores.json` and `summary.json`.

## Continue the frozen schedule

From `ai4de`, rerun the same command in the authenticated terminal:

```sh
.venv/bin/python scripts/run_capability_evaluation.py run --batch data/capability/release-001 --runtime data/runtime/evaluation-001/runtime.json --output runs/capability/primary-001 --execute
```

The dry run confirms that all 32 existing attempts will be preserved and execution will start with the remaining 748. The original capacity-interrupted attempt remains an explicit hold; it is not silently restarted or replaced by a favorable result. Any later recovery of a transport-interrupted attempt needs separately preserved provenance and an explicit selection rule. Finished analyses and format failures are not rerun merely to improve performance.
