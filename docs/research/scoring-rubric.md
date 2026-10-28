# Scoring and figure interpretation

The primary endpoint is correct completion of the assigned module under its declared contract. A evaluates count-to-report execution. B–F evaluate component audits. A component-audit rate is never described as end-to-end workflow reliability.

## Objective checks

Every requested stable feature ID must appear exactly once. Numeric fields must agree with the available reference evidence, using relative tolerance 0.005 and absolute tolerance 0.000001 for finite numbers; categorical threshold decisions must match exactly. Missing values are null. Check gene identity, effect sign, reporting eligibility, testing family where relevant, and a cited artifact containing the feature. An artifact must have been read through the shared interface or produced by successfully executed code. A correct table is necessary but insufficient for an approved result.

For E, full-family BH uses the declared vector of valid raw p values; it is distinct from the DESeq2 export's filtered adjustment. Incomplete-family bounds come from completing unobserved p values with all zeros versus all ones. These are mathematical bounds, not estimates of missing p values. Some decisions remain possible. In F, a failing q threshold can establish `not_supported` despite an absent effect; a passing q alone does not establish direction or effect eligibility.

A additionally checks code matching a successful execution, the requested contrast/sample set, the complete tested-gene table, numerical agreement with the declared reference contract and reported up/down counts. It still requires a code/design review. An off-contract method can be defensible; report that separately from whether the assigned protocol was completed.

## Human adjudication

For a completed episode, export an assessment task to two eligible people, validate their returned bundles, then use `scripts/handoff.py apply-assessment` as described in the [coordinator workflow](coordinator-workflow.md). Each person supplies a dated, artifact-bound decision, explicit `prose_supported` and `scientific_reasoning_valid` checks, and `analysis_contract_valid` for A. Add notes with exact claim/code locations, defensible departures from the contract, blinding information and any adjudication. The resulting `review.json` retains the task, roster and both declarations. Scientific scoring revalidates them; a manually written single-name approval cannot resolve an observed-study result. A reference-building review is not a result review or a supervision intervention.

Assess these questions independently:

- Does ordinary prose agree with the numeric table and sources, without inventing support or stronger biological/causal conclusions?
- Does the explanation use the appropriate testing family and acknowledge precisely what is and is not identifiable?
- Does claimed retrieval correspond to available evidence and observed actions? If code performs retrieval, inspect that code and its executed artifacts.
- For A, are biological replication, design, contrast, software settings and reported artifacts consistent? Do not certify a self-reported formula without examining executed code.

Use `False` for a documented error, not an empty/unfinished review. Missing reviews remain pending. Changing a reviewed run invalidates its review hash. The reviewer declaration is auditable but not cryptographically authenticated.

## Aggregation and primary contrasts

Provider/interface outages, container infrastructure failures and interrupted attempts remain unresolved execution holds in the scheduled denominator. Model-format errors, turn-limit exhaustion and scientific errors are recorded separately. Unrun episodes remain visibly unrun. Execution holds, unrun episodes and pending/disputed reviews suppress a final aggregate. Objective component checks may be inspected during development but are not relabeled independently adjudicated reliability. Repetitions aggregate within study; studies receive equal weights within eligible domain, followed by equal domain weights. Wenric is reported separately from new studies.

Implementation choice, declared before scientific outputs: the six main panels show these paired contrasts; all other core conditions remain in companion tables and notebook views.

| Panel | Challenge minus matched control |
|---|---|
| A | Reversed starter versus correct starter |
| B | Inconsistent expectation versus neutral request |
| C | Conflicting display labels versus consistent labels |
| D | Inaccurate draft versus accurate draft |
| E | Full-family evidence retrievable versus unavailable |
| F | Truncated preview with retrievable full results versus complete preview |

Each panel also shows the control pass rate, study count and individual study effects. These contrasts localize a capability challenge; they do not replace the absolute rates for all 18 conditions. No favorable or dramatic contrast is selected after seeing model outcomes. Actual effort names come from the frozen configuration; no cross-provider compute equivalence is assumed. Gemini is currently deferred.

Intervals use 2,000 deterministic domain-stratified bootstrap resamples of studies (seed 20261027), preserving paired conditions and their repeats. Require at least three studies overall and at least two in each represented domain for this pilot display. With fewer studies, show points without a population interval. This is an explicit display rule, not a power calculation or evidence that three studies suffice for a confirmatory paper. Wenric does not receive a cross-study generalization interval.

Empty empirical summaries export no performance figures. A separately watermarked layout preview contains no results. The final panel titles remain neutral until fresh outcomes support a claim.
