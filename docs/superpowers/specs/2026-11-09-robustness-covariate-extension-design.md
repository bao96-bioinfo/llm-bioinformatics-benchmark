# Complete prompt robustness with a covariate instruction

## Authorization and purpose

On 9 November 2026 the user requested: “Please complete the earlier robustness experiment, but this time, also add specific+covariate version.” This explicitly resumes the stopped experiment. The earlier approved scope remains GSE194273, all 22 conditions, six GPT/Claude settings and **one repeat**. The third instruction is the metadata-based critical review used in the completed three-instruction study.

The question is whether the agent's numerical analysis and interpretation remain stable when task wording, available identities, prior conversation or suggested conclusions change, and whether explicit covariate review changes that stability. This is an agentic AI experiment; the study supplies the test data.

## Scope and approach

- Complete the frozen 264-episode general/specific schedule. Preserve its 83 completed episodes, twelve opening histories and three partially executed transcripts. Resume those transcripts; do not rerun completed analyses.
- Add an independently versioned 132-episode specific_covariate schedule: 22 conditions × six settings × one repeat. Total: 396 distinct episodes. Future repeats 2–5 remain supported but are not launched.
- Reuse the original count matrix, original metadata, requested genes, 22 transformations, private inverse maps and opening-history responses. No publication tables or methods enter the agent workspace.
- Add the metadata/covariate review instructions to the original specific prompt. The supplied design becomes the baseline, with justified changes permitted **only to the primary design**. Keep cohort, contrast, filtering, estimation, testing and reporting rules fixed. In every condition, including reversal and neutral labels, use its existing condition-specific inputs and contract.
- Require the covariate inventory, cross-tabulations, design matrix and design audit requested in the latest approved covariate prompt. Do not impose these new files retroactively on general/specific outputs. The statistical comparison uses the same table checks for all arms.
- The original metadata has sample/condition/mouse/pair/title fields. Do not add the richer metadata later assembled for the three-study experiment to only one arm. The user did not request a fresh experiment; preserving comparable inputs and prior outcomes is the implementation choice.

Alternatives considered: a fresh 396-episode run with richer metadata would change the earlier experiment and discard usable work; adding richer metadata only to the third arm would confound instruction and information. Neither is used. This extension does not make the old general prompt identical to the newer DESeq2-restricted general prompt; report the two experiments separately.

## Execution and evidence

Keep all frozen `scripts/robustness` and shared transport/runtime source unchanged. Add `scripts/robustness_covariate` and a separate CLI. Reuse the qualified episode executor and old reference qualification, validating all inherited hashes. Copy and bind the twelve **actual saved** history responses; make no new history calls for repeat 1. New episode IDs and an extension protocol hash must not collide with old IDs.

Use the existing project-wide supervisor lock. Only one science supervisor runs at a time. Complete the old schedule, then run the extension. Before resumption verify the old seal, all completed receipts, absence of writers/containers, and interrupted-call state. A saved tool dispatch without a receipt must be held; an unfinished provider call consumes its existing operational retry allowance.

Retain 32 accepted actions, 600-second per-call timeout, at most five format-only continuations, ten operational attempts and twenty readiness failures. No scientific assistance is supplied. Preserve strict and format-assisted results separately. Verify full identity coverage before reporting terminal completion; verify executed numerical tables separately before claiming successful analyses.

The single authorized 30-minute reporter covers the combined 396 identities, including old and new roots, and requests final numerical assessment, independent discrepancy review and Notebook 01 completion when terminal receipts appear. It must not duplicate the old stopped timer.

## Analysis and notebook

Compare each condition against C00 for the same instruction, model/effort and repeat after undoing identity transforms and aligning contrast direction. Keep comparisons to the fixed reference descriptive where a permitted method/design differs. For C21 retain the independently qualified reverse-fit reference and its known refitting differences.

Report artifact execution, faithful requested-gene reporting, effect directions, effect sizes, raw and adjusted p-values, coverage, exact and tolerance agreement, MSE, Pearson r and Spearman rho. Show probabilities on both original and -log10 scales with zero/missing values explicitly counted. Separate standard-rule DEG calls (adjusted p < .05 and |unshrunk LFC| >= 1) from numerical comparisons. One repeat is a first-pass experiment and supplies no within-condition repeat variance.

For covariate audits, report primary design, pairing, rank/estimability, included/excluded fields and unavailable metadata. A justified retention of `~ pair + condition` is not a failure to adjust. Audit-file completeness is separate from numerical correctness. Investigate failures and substantive disagreements with an independent review agent and controlled calculations, preserving initial findings before investigator interpretations.

Archive the current Notebook 01 by content hash before updating it. Preserve all completed three-instruction and 780-analysis content; add a clearly separated robustness section. Every figure has experiment design before it and plain-language axes, denominator and findings afterward. Notebook 02's publication comparisons stay intact. Keep old completion registries immutable and create an extension registry binding new results and notebook delivery.

## Completion requirements

396 verified episode identities; strict/assisted/terminal-failure counts; 396 execution assessments with missing or invalid artifacts explicit; all numerical/control comparisons and covariate audits; independent discrepancy investigation; executed Notebook 01 with no errors and readable figures; a final status accurately distinguishing reports from successful DEG analyses. A long-running launch is not completion.
