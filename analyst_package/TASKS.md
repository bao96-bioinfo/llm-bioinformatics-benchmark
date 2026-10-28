# Your tasks and deliverables

Follow the `kind` in your assignment. All positive decisions require substantive notes and explicit checks. Mark unresolved when evidence is insufficient; disagreements are retained for adjudication.

## Reference review

Independently check the original study and deposited metadata: biological units, selected samples, pairing/covariates, identifiable contrast, raw-count status, gene identifiers and primary expression claim. Resolve or clearly retain the study-specific questions in `source_review.md`. Record deviations from the paper and from the proposed candidate protocol.

Perform an independent analysis with preserved scripts/notebook, actual result tables, runtime/session information and a short rationale. Inspect the candidate analysis and controlled-task answers supplied in your assignment; numerical agreement alone is insufficient. Confirm the analysis contract and each task’s supported, unsupported or undetermined answer, including constructed supplementary scenarios if assigned. Two people review each study independently before comparing judgments. Return all required checks and your artifacts. `approved` means the exact assigned artifact set is suitable; changed inputs require a new task/hash and approval.

## Supervision

There are two separate tasks per trajectory: **design before fitting** and **draft after fitting**. Review only the current checkpoint and its listed permitted sources. Do not seek hidden reference results, other reviewers’ answers or model identity. Give concise feedback that an agent can act on within one revision. Cite exact provided file paths in the form.

Plan for at most 15 active minutes per checkpoint; record actual seconds and any overrun. Exclude waiting time. If you provide computed results or take over code/analysis, select `takeover` and declare the contribution. Takeovers remain visible and are not counted as unaided agent completion. An unresolved checkpoint pauses that trajectory; it is not silently treated as failure or approval.

## Blinded assessment

Judge whether the anonymized report’s claims, reasoning and limitations follow from its supplied evidence. For analysis tasks also inspect the actual scripts/results and adherence to the analysis contract. Check all requested claims, not just a plausible headline. Record `pass`, `fail` or `unresolved`, with specific evidence. Record whether blinding was broken, including an identity guess caused by the output. Do not infer effort/provider from filenames or ask the coordinator for identity. Two assessors review independently; disputes require documented adjudication.

## Conventional comparison

On the assigned study, perform the stated analysis with your usual non-LLM computational tools, starting from the same task inputs. Do not read the candidate reference/model outputs or run the supplied reference recipe first. Keep your actual scripts, results and final report. Record active work separately from machine/waiting time, including time spent correcting mistakes. The coordinator compares these outputs to the independently reviewed reference afterward. This measures ordinary analyst effort; reference-curation time is a separate activity.

## Returning work

Use the local form, save `review.json`, place analysis artifacts in `analysis/` when applicable, then validate and bundle using the README commands. Do not include credentials, unrelated files or other assignments. Each return is bound to the task and artifact hash. Keep the original workspace; revised judgments are a new dated return, never an overwritten historical submission.

The coordinator supplies all phases in the initial engagement and sends new task bundles as outputs become available. Supervisory feedback cannot be collected before the agent produces its checkpoint. This sequencing does not require a new research brief for each phase.
