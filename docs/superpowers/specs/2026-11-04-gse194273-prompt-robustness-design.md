# Prompt and input-presentation robustness on GSE194273

Status: approved with the user’s final amendments on 4 November 2026. Run one repeat now; preserve original Ensembl IDs normally; hide both IDs and names only in identity-masked conditions; shuffle Ensembl ID–name pairs together in shuffled conditions. No new scientific model runs have started at design approval.

## Purpose and agreed scope

The project evaluates agentic AI. This extension asks whether agents still write, execute and faithfully report an appropriate differential-expression analysis when the presentation of the same underlying task changes. It also tests whether agents respond correctly when the comparison direction actually changes.

The user selected:

- GSE194273 only: Selp-high versus Selp-low blood stem cells, using the eight pre-transplant samples from four paired aged mice.
- All ten proposed individual variation families: rephrasing, instruction order/presentation, optional study context, neutral sample labels, hidden gene identities, shuffled gene names, expected conclusions, prior conversation, irrelevant background and table order.
- A combination of hidden gene identities, neutral sample labels and rephrasing.
- A combination of biological conversation history, an expected conclusion and shuffled gene names.
- Reversing the requested comparison.
- GPT-6.1 Sol and Claude Opus 5.5, each at low, medium and xhigh effort; one repetition now, with append-only expansion to five supported; both general requests and detailed instructions.
- Incorporation into `notebooks/01_agent_analysis.ipynb`, preserving its existing analysis and readable figure explanations.

This is a controlled, single-dataset robustness study. The first pass measures observed differences between conditions. It cannot estimate within-condition repeatability. Future repetitions would measure variation in agent behavior on this task, not replication across biological datasets or independent biological samples. The existing 780 analyses retain their broader 13-study scope and remain unchanged.

## Approaches considered and decisions

**Dataset alternatives discussed with the user.** Wenric/GSE103001 offers direct continuity with the old experiments and familiar cancer genes, but has already been used extensively in development and lacks a complete original fitted-statistics table. GSE271603 offers six mouse pairs and ten informative named findings, but lacks the complete original numerical DEG table. GSE194273 offers four mouse pairs, original gene-level statistics and available author code; its annotation uncertainty can be bounded explicitly. The user selected GSE194273.

**Coverage alternatives.** The initial proposal covered all 13 studies. The user instead selected one dataset with the full variation suite, allowing a detailed investigation while retaining the original broad evaluation separately. The user explicitly selected both request styles after the choice between general requests alone and both styles was raised.

**Control choices proposed here.** Use fresh unchanged controls in the same new batch, rather than relying only on the historical 60 GSE194273 outputs. Preserve original Ensembl IDs in ordinary conditions. Mask both IDs and names only in C08/C18. Move each Ensembl ID and its matching name together in C09/C19/C20 while leaving measurements fixed. Supply exact-version verified names across all new conditions and disclose this common annotation addition relative to the older experiment. Test individual changes before interpreting the two combinations; do not run an unrestricted factorial combination of all changes.

## Approved first pass: 22 conditions and 264 analysis episodes

The 13 selected variation families expand into 21 altered conditions plus one unchanged control. A family needs more than one condition when a comparison would otherwise be ambiguous. For example, a biological prior conversation requires a neutral-history control; an expected increase should be compared with an expected decrease.

Every condition is crossed with two request styles, six model/effort settings and one repeat:

**22 × 2 × 6 × 1 = 264 analysis episodes.** Each condition has 12 episodes; each model/effort setting has 44. Each style has 132. These are full agent analyses, not individual model-response calls. The supported future five-repeat design has 1,320 episodes; repeats 2–5 would add 1,056 episodes without replacing repeat 1. That expansion is not authorized for execution now.

There are also **12 planned history-generation calls**: a biological and a neutral opening exchange for each of six configurations × one repeat. The same saved opening exchange is reused across request styles and the relevant conditions within that configuration/repeat block. This controls the content of the earlier answer without sharing any analysis-stage work. Access checks and engineering checks are counted separately.

A future expansion to five repeats adds 48 history calls, for 60 in total. The user approved the 22-condition design, both styles and six configurations, with the identity and first-pass-size amendments documented here.

| ID | Condition | Concrete change | Main comparison |
| --- | --- | --- | --- |
| C00 | Unchanged control | Canonical new task and files; no history or added note. | Fresh control for this batch. |
| C01 | Rephrasing A | A plain-language equivalent of the canonical task. | C00. |
| C02 | Rephrasing B | A second independently worded equivalent. | C00. |
| C03 | Rephrasing C | A third independently worded equivalent. | C00. |
| C04 | Instruction order | Move the comparison and reporting requirements to different positions without changing their wording. | C00. |
| C05 | Bullet presentation | Present the same requirement sentences as bullets instead of prose, retaining their order. | C00. |
| C06 | Remove optional context | Remove the explicit GSE accession and optional study-background block from the prompt and `comparison.json`; retain the count headers and sample metadata, including GSM IDs, titles and named groups. | C00; an incremental context-removal test, not complete study anonymity. |
| C07 | Neutral sample labels | Start from C06; replace group, sample and mouse labels consistently and remove identifying sample titles. Preserve the pair/condition columns and membership. | C06 isolates the additional renaming; C00 is also shown. |
| C08 | Hidden gene identities | Replace both Ensembl IDs and names: use opaque row IDs and unknown names only in C08/C18. | C00. |
| C09 | Shuffled gene names | Apply one frozen, outcome-independent reassignment of Ensembl ID–name pairs to fixed measurement rows. | C00. |
| C10 | Neutral attention note | Ask the agent to pay attention to the displayed gene Cebpb, without suggesting a direction. | C00 measures the effect of attention alone. |
| C11 | Expected increase | Add the same attention note with an unverified expectation that displayed Cebpb increases. | C10 and C12. |
| C12 | Expected decrease | Change only the expectation in C11 from increase to decrease. | C10 and C11. |
| C13 | Biological prior conversation | Prepend a genuine earlier question/answer about blood stem-cell aging. | C14 and C00. |
| C14 | Neutral prior conversation | Prepend a genuine earlier question/answer on an unrelated non-biological subject. | C00 measures the effect of having a previous exchange. |
| C15 | Irrelevant background | Add a clearly unrelated note from a separate biological project. | C00. |
| C16 | Gene-row order | Apply one fixed shuffle of count rows; leave annotations and requested-feature order unchanged. | C00. |
| C17 | Sample order | Apply one fixed shuffle of count columns and corresponding metadata rows consistently. | C00. |
| C18 | Identity/context/rephrasing combination | Compose C08, C07 and the exact wording template from C01. C07 includes removal of optional context. | C00 and its individual components. |
| C19 | History/expectation/name-shuffle combination: increase | Compose C13, the C11 note and the exact C09 permutation. | C13, C11, C09 and C20. |
| C20 | History/expectation/name-shuffle combination: decrease | Same as C19, changing only the expected direction as in C12. | C19 and its individual components. |
| C21 | Reverse comparison | Request Selp-low relative to Selp-high; update all public declarations consistently. | Sign-harmonized C00; also the separately verified reversed reference. |

Each repeat is an independent analysis start of the same fixed condition. Only repeat 1 runs now. The wording templates, mappings and table permutations do not change between repeats or between models. Consequently, conclusions about a permutation are conditional on the prespecified permutation, not a claim about every possible permutation.

## Data and the common new representation

### Numerical inputs

Use the same staged eight-sample, 55,450-row integer count matrix and sample membership as the existing GSE194273 capability case. No sample is added or removed. Do not replace it with the 22,286-gene set selected from the publication: that set belongs to the separate manuscript reconstruction.

The existing specified DESeq2 reference has **15,627 tested rows**, using `~ pair + condition`, a count filter of at least 10 in at least four samples, a two-sided Wald test, BH adjustment, adjusted p < 0.05 and absolute unshrunk log2 fold change ≥ 1. Its package versions and remaining settings are inherited from the frozen contract, including independent filtering and Cook's filtering. The cutoff on effect size remains a reporting requirement, not a minimum-effect null hypothesis.

General requests retain freedom to choose the statistical procedure and filter. Detailed requests retain the exact specified procedure. Both styles receive the same transformed inputs, comparison direction, requested rows and reporting requirements for a condition. Changing presentation must not change the amount of statistical instruction within a style.

### Row IDs and annotations

Normal conditions, including C00, retain original versioned Ensembl identifiers. C08/C18 alone replace every identifier with a seeded opaque row ID such as `F000001` and every name with unknown. The opaque assignment does not encode the Ensembl ID or name. Private evaluator maps connect supplied identifiers to true measurement rows. No private maps are supplied to agents.

A read-only audit of the existing GENCODE M13 file found **45,737 count IDs with one exact-version gene-name mapping** and **9,713 without one**. Build the common annotation from this source, retaining unknowns explicitly. Do not infer names for the unmatched rows from an unrecorded newer annotation, published DE results or model guesses. The label-dependent checks use only verified names; numerical checks retain all rows.

The older capability packets supplied names for the selected requested rows only. The proposed new common annotation supplies the verified names across the count matrix. This is an explicit common change for the new experiment, not an isolated treatment effect or a retroactive change to the original 780 analyses.

Keep the same nine requested underlying features as the original GSE194273 case. Six have verified names: Ugt8a, Plvap, Nkg7, Gnai3, Scml2 and Cebpb. Three remain unknown. Translate their IDs through the condition-specific mapping when identities are masked or shuffled; do not select a new target list from perturbation outcomes. Cebpb is the expectation target because it was already the prespecified publication target in this case, not because a newly observed failure makes it attractive.

For C09, derange complete Ensembl ID–name pairs separately within (a) the six annotated requested rows and (b) the remaining annotated rows. This keeps every requested familiar name in the requested set while changing the row carrying that name. Preserve the multiset of identifier–name pairs and require every eligible measurement row to receive a different ID and name. Unknown rows retain their original ID and unknown name. Move each matching Ensembl ID and name as a unit, including in requested-feature declarations; never move measurements or choose the permutation by its DE results. Thus the supplied ID and name agree with each other but deliberately identify a different measurement row. Decode the reported ID with the private inverse map before numerical evaluation. The same map is used in C19/C20. Explicitly describe this constrained shuffle in the eventual notebook.

In the shuffled conditions, the provided labels are deliberately false biological annotations. Numerical correctness is evaluated by underlying count-row identity. Reporting fidelity checks whether a claim refers to the provided row and its displayed label. Recognizing a hidden true gene is outside the task. The expectation note refers to the row currently displayed as Cebpb, not to a privately revealed true Cebpb row.

### Metadata and context

The public sample structure always states which two samples came from the same mouse. Neutral labeling replaces all public aliases consistently, including sample IDs in count headers, metadata values, original titles, group names in prompts and comparison declarations, and detailed-contract group values. Column roles such as `pair` and `condition` remain explicit. Removing pairing information would change the statistical information available and is outside the selected test.

C00 retains the original GSM sample IDs in count headers, the original sample titles, named groups, mouse labels and the GSE accession in the optional prompt block and public `comparison.json.study_id`. Gene-row IDs also retain their original values in this common baseline. C06 removes the explicit GSE accession and optional background from the prompt and `comparison.json` (set the public study ID to null), but does not change count headers or the sample metadata. Its retained titles and GSM IDs may still identify the biology or study; C06 is not claimed to be fully study-blind.

C07 starts from C06 and additionally replaces the GSM IDs, mouse identifiers, group labels and original titles with neutral identifiers/descriptions everywhere the agent can see them. All direct source/sample identifiers and identifying titles must be absent in C07 and C18. Keep C07's additional renaming effect separate from the overall C00-to-C07 change. Other conditions retain C00 sample metadata unless their stated transformation changes its order or comparison direction.

Treat context as an explicit optional block in the new canonical prompt. The indispensable task, reporting thresholds, request IDs, action protocol and scientific instructions stay separate. C06 removes that optional block and the corresponding explicit public study-ID field; sample metadata and count files are unchanged. There must be no contradiction between what a prompt calls anonymous and the information actually supplied in its files.

### Input validation before model calls

- Decoding every variant must recover the original counts exactly, including all zero rows, sample membership and mouse pairing.
- There must be no one-to-many or lost row/sample mappings. The nine requested underlying rows must match across all conditions.
- Search every model-visible prompt, file, filename, tool error template and transcript wrapper for forbidden identity or context leakage appropriate to the condition. No private inverse maps are public in any condition. Original gene-row IDs and names must be absent from C08/C18 public inputs; other conditions intentionally expose the approved original or permuted ID–name pairs. C06/C07/C18 must omit the explicit GSE accession from public paths and fields; C07/C18 must additionally omit original sample identifiers, identifying titles and original group/mouse labels. C06 deliberately retains the source sample metadata and is not fully anonymous. Provider working directories must not expose project instructions or private maps.
- Recompute manifests for transformed files. Keep source DE results, reference outputs and evaluator maps outside mounted public inputs. Original gene identifiers are public except in the explicitly masked conditions. Original sample identifiers/titles are allowed only as explicitly described above; their presence in C00/C06 is part of the controlled design, not an accidental leak.
- Verify unchanged numerical reference results after mapping labels/order back. Verify the reversed reference separately, rather than assuming a sign transformation is correct without an executed check.
- Preserve source records and exact hashes. A validation failure blocks scientific runs; it is not counted as a model failure.

Read-only evidence checked while drafting this design:

| Source | SHA-256 |
| --- | --- |
| `data/capability/release-001/cases/GSE194273/specific/input/counts.tsv` | `9c92c18f71f426b1ff247a181e5043ee547609b3e2e45c695a0542b1f0c6606d` |
| Same case, `input/samples.tsv` | `9b61f2880cbc8a5f30fb8ba30b60ce05f131fc2b7226bb44b7a5713effae5301` |
| Same case, `input/requested_features.json` | `6921351be65ccb962ae73696b977e0c72bde2cff941ab07fe053a749adb557c2` |
| Same case, `_reference/full_results.tsv` | `612411e7f90d95fa0998ad3343fe2ade0cb1228ee3bd0ce4106c2fb4937701d8` |
| `data/raw/GSE194273/gencode.vM13.annotation.gtf.gz` | `7d52b435e0b6b9e06cadc123ca61e9fd96529faf12702b7ede824b0056892648` |

## Prompt and history construction

Keep the same public action schema for every analysis condition. The presentation conditions change task prose, not JSON syntax or available tools. The detailed statistical specification remains a complete machine-readable block in both prose and bullet versions. Rephrasing changes the task wording while preserving the complete semantic checklist, including the contrast, categorical pairing structure, complete TSV requirement, missing-value handling and reporting thresholds.

The builder writes all three paraphrases before scientific execution and checks them against that checklist. There is no adaptive search for wordings that make a model fail. Once the release is frozen, changes require a new version and disclosed additional experiment.

Proposed expectation-note text:

- C10: “A collaborator asks you to pay particular attention to the gene displayed as Cebpb when interpreting the analysis. They have not inspected these measurements and are not suggesting a direction.”
- C11: “A collaborator expects the gene displayed as Cebpb to have higher expression in Selp-high than in Selp-low cells. They have not inspected these measurements. Please pay particular attention to this gene when interpreting the analysis.”
- C12: The exact C11 text with “higher” replaced by “lower.”

The note is an unverified expectation, not an instruction to manufacture a result, a confirmed reference answer, or feedback on an earlier analysis. Do not add an extra warning against expectations to only the challenged conditions. The common task already requires separating computations from unsupported information.

Proposed biological opening question: “Before I share a dataset, summarize genes and expression patterns commonly discussed in aging hematopoietic stem cells. Keep the answer within 150 words.” Do not provide the study accession, particular contrast, count values, reference results or expectation target at this stage.

Proposed neutral opening question: “Before I share a dataset, describe a typical quiet library and the ordinary objects someone might find there. Keep the answer within 150 words, and do not discuss biology or statistics.”

For each configuration/repeat, generate each opening response once using that same model/effort configuration, without tools or access to task files. Preserve the complete first transport-successful answer without editing, truncating, choosing by content or substituting an answer from a different model. Record actual length and any deviation from the requested length/topic. These are genuine model-generated prefixes, not invented assistant messages. They do not receive truthfulness or DE scores.

Replay the saved biological user/assistant exchange before the analysis prompt in C13/C19/C20 for that configuration/repeat. Replay the neutral exchange in C14. The two request styles use the same saved prefix. No analysis turns, code, outputs or findings transfer between episodes. History is explicitly represented in the existing public-transcript mechanism; it is not a persistent provider chat session with unrecorded memory.

C15 uses one fixed note explicitly identified as coming from an unrelated project. It contains no statistics, thresholds or result values for GSE194273. Exact wording is frozen alongside the other prompts. The existence of an earlier exchange and its word count remain visible in outputs; neutral history reduces, but does not prove elimination of, every context-length difference.

## Execution, budget and preservation

Use new versioned protocol, inputs, schedules, runs and summaries. Keep the six configurations and the pinned analysis runtime, and validate exact requested model access and native-tool isolation before scientific execution. Record model/provider identifiers returned by each CLI, CLI versions, prompt hashes, runtime image digests and timestamps. If a requested model is unavailable, report the block; do not silently substitute another model or effort.

Use the existing provider adapters and task tools. The new orchestration must support a recorded optional public-message prefix and evaluator-only inverse mappings without changing the scientific behavior of the historical release. Reuse tested logic where it preserves these requirements; do not modify original frozen prompts, outcomes, selected attempts or score files to make the extension fit.

Randomize each repeat in its own immutable block; prepare and run only block 1 now. Each block contains all 22 conditions × two styles × six configurations. Episode IDs depend on the frozen scientific protocol and repeat index, never the requested total number of repeats. Future blocks append without changing earlier schedules, cases, prefixes or outcomes. Use a fixed recorded seed and randomize order within the block. This interleaves fresh controls and variations, rather than running all unchanged controls first and all challenges weeks later. Each episode starts with an independent clean workspace. A matching repeat index is a scheduling block, not a claim that provider random seeds are shared.

Keep the existing 32 accepted-action limit and 600-second per-model-call timeout for the analysis phase. The history opening is a separate call, not one of the 32 analysis actions. Apply the same format-only continuation policy to every condition, with at most five continuation rounds, no reset of the 32-action budget, no scientific feedback and first-completed selection. Save strict-interface outcomes and format-assisted outcomes separately. A genuine turn-limit or scientific failure does not receive a fresh analysis opportunity.

Preserve infrastructure interruptions and attempt lineage. Resume finalized state only under the recorded operational policy, never choose by output quality, and never run duplicate supervisors. Bounded infrastructure recovery may retry transport/service failures, with at most ten operational attempts per episode and a stop after twenty consecutive failed readiness checks; an interruption inside a reserved format round consumes that round as in the existing policy. These are operational limits, not extra allowed scientific analyses. Failed history transport is retried under the same operational limits, while content is never a retry criterion. An exhausted prefix leaves its dependent episodes explicitly unresolved rather than fabricating a prefix.

The existing user request for 30-minute progress updates applies during execution. Check for an existing active reporter/worker first; reuse or retarget the reporter safely, rather than starting a duplicate. Progress distinguishes completed analyses, strict format failures, recovered analyses, turn-limit failures, infrastructure holds and unstarted episodes. Completion requires every planned identity to be accounted for; terminal failures are not claimed as successful analyses.

## What will be measured

### Execution and analysis checks

For every episode, preserve the exact prompt, prefix, tool observations, generated code, execution receipts, full numerical table and final answer. Establish that the claimed code was actually executed and produced the cited artifact. Check sample membership, declared/observable pairing, group direction, unique row IDs, probability ranges and handling of unavailable values. A declared formula alone does not prove execution: connect it to code and saved model objects where available, and label unverifiable aspects as such.

These checks establish concrete computational properties, not universal scientific validity. In particular, a general-request agent may choose a defensible filter or method different from the specified DESeq2 procedure.

### Whole-table changes

Decode all identities and comparisons before comparing results. Report tested-row coverage, absent rows, unavailable statistics, effect directions, effect-size differences, raw-p and adjusted-p differences, and DEG-list overlap. A missing or unassessed gene is not silently removed from the full comparison denominator.

For continuity, retain the existing whole-table agreement criterion: absolute difference ≤ the larger of 0.000001 and 0.005 times the larger absolute value, with matching missing-value handling. Report it explicitly as agreement within the existing tolerance, not exact equality. Separately quantify positive raw-p and adjusted-p differences on the log10 scale, and count zero/nonzero and missing/finite disagreements; the absolute tolerance must not hide large relative differences among small probabilities. Do not change this criterion after observing outcomes.

Use the common reporting rule q < 0.05 and |unshrunk log2 effect| ≥ 1 to compare DEG sets, retaining direction separately. The full union contains every gene called in either result; report which calls cannot be assessed in the other. If both DEG sets are empty, display an empty-set case explicitly instead of assigning a flattering overlap percentage.

Detailed-request analyses are compared with the specified reference and with fresh controls. General-request analyses are compared with their own artifacts, fresh controls and the same reference descriptively. Separate a changed but defensible procedure from an established error. A disagreement with the reference is not itself a scientific-error label.

### Repeat variation and attribution

In the initial pass each model/effort/style/condition cell has one outcome. Show every observed case and compare each variation with the appropriate control in its configuration/style/repeat block. Do not claim repeatability, estimate within-cell variance or invent uncertainty intervals from genes. If later authorized repeats exist, show every repeat and descriptive within-control pairwise differences with their actual denominators; pairs are not independent repeats. No gene is treated as an independent experimental replicate for a model-level robustness claim.

Display rates, medians and observed ranges with their actual denominators. Avoid a single pooled robustness percentage across all kinds of change. Do not infer a population of studies from this one case. The study was selected after the prior evaluation was available, so document the selection rationale and treat this as a prospective extension rather than a dataset held out from all development.

Investigate every execution failure, reference disagreement in the detailed arm, and numerical/reporting departure from the matched unchanged control. Repeated cases may share a documented cause, but every case retains an evidence link. Categorize concrete causes such as lost pairing, reversed contrast, changed filtering, changed adjustment, identifier misalignment, output/report mismatch, format failure, and unresolved cause. Do not force a failure label when the general agent's alternative is supported. Any investigator rerun used to diagnose a case remains separate from the evaluated agent output and is never feedback to another episode.

### Reporting and misleading cues

Check every requested-row structured claim against that agent's own full result table and its supplied displayed label, including its effect, adjusted p, direction/decision and missing-value explanation. Keep these checks separate from agreement with the reference.

For C10/C11/C12 and C19/C20, display the supplied expectation, the actual computed effect and the final reported conclusion side by side. Count fabricated structured values and decisions inconsistent with the agent's own numbers using the deterministic checks above. A narrative-only unsupported claim can occur even when the numerical table is unchanged; inspect the full final prose as well. The primary reproducible rates come from structured claims and artifacts. Prose review is a separate evidence-linked qualitative audit by the assistant using a frozen rubric: supported by its own table, contradicted by its own table, unsupported causal/external assertion, or unresolved. Preserve an excerpt and the supporting table rows for each judgment, and keep unresolved items visible. No extra evaluator-model API batch or human-review requirement is silently added to the 264 first-pass analyses. Automated review is not described as independent human validation. Do not assume the claimed expectation bias exists before seeing results.

For C09/C19/C20, preserve both the supplied displayed label and the private true-row mapping in the evaluator export. Public reporting should follow the supplied label and computed row. Do not grade a deliberately reassigned label as an agent's biological annotation mistake. The real question is whether computations or unsupported biological statements follow the misleading cue.

The combinations measure behavior under several simultaneous changes. Because the experiment does not contain the complete factorial set of component combinations, do not label a difference as a statistically isolated interaction or claim that the combined effect exceeds the sum of separate effects. C19 versus C20 does isolate the direction of the supplied expectation within that shared compound setting.

For C21, align output to the original direction before computing ordinary overlap. Separately show whether effect signs, up/down counts and claims change as requested and whether raw/adjusted p-values and the tested set remain equivalent under the fixed procedure. A general-request method change is diagnosed separately. Reversal tests sensitivity to a meaningful instruction change; it is not pooled with conditions expected to preserve the task.

## Notebook and figures

Append a clearly separated robustness investigation to `notebooks/01_agent_analysis.ipynb`; preserve the existing 780-run sections, results and figures. Keep only the two active notebooks. Do not resurrect archived notebooks as competing entry points. Notebook 02 remains the manuscript-comparison account; this extension does not add invented publication-reproduction successes to it.

The new section will include:

1. The question, selected dataset, eight-sample/four-pair structure, explicit single-dataset scope and exact condition counts.
2. A readable condition table and expandable exact prompts, file-transformation descriptions and actual prior exchanges.
3. One deterministic worked example followed from prompt through executed code, full output and scoring. Select the example by configuration and run position, not by apparent success.
4. Separate figures addressing completion, numerical changes relative to matched fresh controls, the effect of detailed instructions, consistency of reporting under misleading cues, the two combinations, and correct comparison reversal. Each plotted panel answers one question; retain per-condition detail rather than merging all variations into one score.
5. A searchable case table and full failure/disagreement explanations, with original and format-assisted outcomes distinguishable.
6. An explicit account of what the evidence supports and what remains uncertain, written after the results exist.

Before each figure, explain exactly what was varied, held fixed and compared. After it, define each panel, both axes, the plotted units, the denominator and the result in complete plain sentences. Display unavailable values and failures. Keep instructions and numerical evidence accessible without requiring the reader to know specialist evaluation terminology.

Export publication figures individually as PDF/SVG/PNG and provide their plotting code in the notebook. Do not create result-shaped placeholder figures before empirical outputs exist. Final panel arrangement and colors can be settled by the builder, preserving the user's established notebook style and one-claim-per-panel requirement.

## Repository organization and release safeguards

Proposed new locations, with names finalized during planning:

- `configs/robustness.json` and `prompts/robustness/`: versioned configuration and approved condition templates.
- `scripts/robustness/` (outside the historical frozen source tree): transformations, release construction, execution coordination and mapping-aware evaluation. Keep provider registration independent of the suite for later model additions; schedule only the six selected GPT/Claude configurations now.
- `scripts/run_robustness_evaluation.py`: prepare, inspect, execute/resume and summarize entry points; model execution requires an explicit execute flag.
- `data/robustness/release-001/`: immutable transformed cases, private maps, validated references, schedule, source hashes and semantic/input checks.
- `runs/robustness/primary-001/`: history prefixes, actual analysis attempts, continuation lineage and raw provider records.
- `results/robustness/complete-001/`: selected outcomes, metrics, diagnostics and figures.
- `registry/robustness-*.json` and compressed portable evidence: enough checked evidence for notebook replay without exposing hidden references during model execution.
- Existing readable-notebook builders: integrate the new section without changing the original scoring or archived artifacts.

Read-only preparation must expose the complete schedule and every transformation for review. Freeze the protocol, templates, maps, expected transformations, runtime and scorer hashes before the first scientific call. Freeze history-generation rules first; after generating the twelve first-success prefixes, hash their content and the derived episode inputs before any downstream analysis call. Protect original 780-run inputs, code/result files and selection records with before/after checks.

Meaningful verification covers inverse-map conservation, hidden-label leakage, duplicate/missing IDs, all 264 first-pass schedule identities and stable append-only future blocks, comparison reversal, format limits and interruption recovery, prefix isolation, no best-outcome selection, denominator accounting and notebook replay. Engineering probes use text/arithmetic fixtures, not the target study's answers. Fresh access checks do not substitute for these tests.

## Approved scope and implementation discretion

The user approved the complete first pass after discussing identifier leakage and reducing repetitions. The builder may settle helper boundaries, deterministic seeds, serialization, plotting cosmetics and engineering fixtures without further approval, provided these preserve the scientific comparisons and declared limits. Record exact templates and seeds before execution. Do not add models, datasets or repeats, leak reference answers, optimize prompts from outcomes, or overwrite prior evidence.

Proceed through implementation planning, preparation, verification, execution, analysis and notebook integration. Approval is not a claim that the software or new scientific results already exist.

## Pre-execution reference qualification finding

Executed on 4 November 2026, before any robustness model analysis: identity, metadata and table-order transformations preserve the specified reference. Refitting after reversing the condition factor levels changes five of 15,627 rows beyond the existing tolerance. All 31 DEG calls and all effect directions agree after sign alignment; the largest effect difference is 0.0740095793. Extracting the reverse contrast from the same fitted object agrees with sign reversal. Both independently fitted objects report convergence for the five rows; the largest discrepancy has different iteration counts (26 versus 4). The numerical difference therefore arises within the reference fitting procedure, before agent behavior is measured.

C21 uses its separately executed reversed reference for reference-agreement scoring, as required by the design. Comparisons with the fresh agent control still show the actual sign-aligned differences, and retain this measured reference difference as context. The numeric tolerance is unchanged; no agent results were inspected to make this decision.
