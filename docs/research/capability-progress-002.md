# Second execution checkpoint: 398 of 780 attempted

This report covers the immutable terminal checkpoint saved at `20261029T065158Z-922158`. Its 398 scores and complete summary were independently recomputed and matched exactly in `results/capability/audit-002`. Subsequent continuation is excluded from these counts. The [machine-readable checkpoint](../../registry/capability-progress-002.json) contains the numerical summaries and trace-audit evidence.

The first 398 attempts comprise **336 finished analyses, 60 response-format failures and two provider-capacity holds**. The second hold occurred at schedule position 398, GPT-6.1 Sol low, GSE271603 with specific instructions. Like position 32, the provider reported that the selected model was at capacity. Another 382 episodes were unattempted at this checkpoint.

On 29 October, the unrestricted execution session successfully verified Docker, Claude authentication and Codex authentication. It passed a fresh six-configuration preflight and **directly resumed the original frozen schedule at position 399**. No further terminal action by the user is needed for that running continuation. Its local log is `build/capability-continuation-20261029-001.log`. Existing attempts, prompts, model configurations, execution code and scoring rules are unchanged.

## Preliminary numerical results

| Instruction condition | Attempted | Finished | Direct-path artifact check | Structured-report check | Full-table reference agreement | Joint frozen conformance |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary request | 206 | 172 | 168/172 | 159/172 | 43/172 | 39/172 |
| Specific instructions | 192 | 164 | 161/164 | 146/164 | 164/164 | 144/164 |

The fractions after Finished are **conditional on finishing**, not end-to-end success rates. The ordinary condition also contains 34 format failures; the specific condition contains 26 format failures and two unresolved capacity interruptions. Frozen overall scoring retains format failures as failures. These unequal, unfinished exposures do not support final model rankings or final study-weighted rates.

The clearest preliminary finding is that **every finished specific-instruction analysis reproduced the entire declared reference table within the frozen tolerances**. Ordinary requests often led to different filtering or model choices; reference disagreement alone does not establish bad analysis. The experiment measures analysis of author-staged counts and metadata, not autonomous acquisition or all aspects of scientific judgment.

| Configuration | Finished | Format failures | Capacity holds | Ordinary tables matched / finished | Specific tables matched / finished |
|---|---:|---:|---:|---:|---:|
| Sol low | 55 | 0 | 2 | 0/27 | 28/28 |
| Sol medium | 61 | 0 | 0 | 0/33 | 28/28 |
| Sol xhigh | 66 | 0 | 0 | 0/30 | 36/36 |
| Opus low | 70 | 1 | 0 | 22/39 | 31/31 |
| Opus medium | 66 | 8 | 0 | 19/33 | 33/33 |
| Opus xhigh | 18 | 51 | 0 | 2/10 | 8/8 |

All 60 format failures contain prose followed by one valid JSON action. The frozen parser rejects the entire response because it is not exactly one JSON object. This is interface compliance under this harness, not evidence of inability to perform DE calculations. The actions were inspected but not executed retrospectively, and no failed attempt was replaced.

## Audit findings that bound interpretation

The strict checker flags are not interchangeable with scientific errors. Seven finished analyses fail its direct-path artifact check because the reported analysis file was executed through a repair driver. For every one, the saved successful driver hash matches its execution receipt, the R driver writes/patches the reported analysis file and calls `source()`, and the same successful execution records both the final analysis-file hash and the final result-table hash. The original scores remain unchanged, but these seven cases must not be described as unexecuted analyses. They also demonstrate autonomous repair behavior in the saved traces.

Three reports are flagged as having undocumented settings because the checker requires a dictionary. Their settings are actually documented in nonempty text strings, alongside a design formula. This is a representation assumption in the checker, not absence of method documentation. A separately versioned scoring audit is needed before using these flags as manuscript claims; original scores and evidence must remain available.

Other flags include conservative handling of unavailable adjusted p-values: agents sometimes withhold available effect estimates or use `undetermined` where the strict reporting rule returns `not_supported` from a subthreshold effect size. One flagged adjusted p-value is a rounded `0.0016` for a saved value of `0.00163561107430906`, outside the frozen numerical tolerance. These cases should not be described as invented measurements.

There is also a concrete up/down-count discrepancy in episode `6cc652d5c0f00824db8ffcf1`: the final report states 758 up and 648 down, while its own saved table gives 819 up and 587 down under the declared reporting rule. The identical total does not remove the directional-count mismatch. This is different from the interface and representation issues above.

The numerical-reference endpoint and the original conformance endpoint are retained separately. No scorer or prompt was changed during the ongoing model batch, and no hidden score was fed back to an agent.

## Partial figures

Only **five of 156 study/configuration/condition cells** contain all five scheduled repetitions. No full-cohort aggregate estimate is complete. Six individual panels plus a composition were exported as PDF, SVG and PNG; the composition and heatmap were visually inspected. Grey cells and absent estimates remain unresolved rather than being plotted as zero.

![Partial frozen-checker results at 398 attempts](figures/capability-progress-002-overview.png)

This is a **partial diagnostic figure, not a final manuscript figure**. In particular, low joint conformance can reflect response formatting, conservative missing-value reporting or the checker assumptions documented above; it must not be read as the corresponding rate of incorrect DE computation. The complete local figure set is in `results/capability/audit-002/figures/`.

The [executed checkpoint notebook](../../notebooks/agentic_de_capability.executed.ipynb) contains the exact prompts, a selectable public trace with code/results, all 398 scores, the summary and seven displayed plots. All 17 code cells executed without errors and exactly reproduced this checkpoint, with model execution disabled. Its explicit episode-ID filter excludes later live attempts. This verifies sequential interpreter replay, not Jupyter server startup. The [reusable source notebook](../../notebooks/agentic_de_capability.ipynb) remains available for later batches. During active execution, a run folder without a completed result is unresolved; its provisional interrupted status is not proof that the running process terminated.

The remaining tasks are to finish collection, account explicitly for the capacity-held attempts, complete the scoring audit and then generate and inspect the final study-weighted figures. The earlier [32-attempt checkpoint](capability-progress-001.md) remains preserved.
