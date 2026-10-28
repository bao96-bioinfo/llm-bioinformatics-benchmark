# ai4de research design

Date: 27 October 2026

28 October framing clarification: the user explicitly prioritizes demonstrating agentic AI's ability to perform high-quality DE analysis, using reanalysis of published studies as the empirical demonstrations. See [standing project requirements](../../../AGENTS.md). The human-supervision design below records the earlier plan; external-analyst requirements are under reconsideration and are not the central scientific claim. This clarification does not by itself change implemented review gates.

Status: accepted as the basis for implementation planning on 27 October 2026, following the user's instruction to proceed to the next step. Pilot calibration and the operational protocol freeze remain required before main evaluation.

Planning-clarity check: a separate AI reviewer reported no important unanswered planning questions on 27 October 2026. Scientific references and outcomes still require the human review described below.

Working title: **Scientific reliability and supervision requirements of AI agents for differential-expression analysis across biological domains**

## 1. Purpose and decisions

This is an agentic AI study. Its central question is how reliably agents reconstruct, execute, and interpret a scientific analysis across diverse contexts, and how expert supervision changes the quality and cost of their work. Bulk RNA-seq differential-expression analysis supplies a common task family. Biological areas supply varied research settings, rather than separate biological discovery objectives.

The intended contribution is an evaluation of scientific decisions and supervision, supported by independently constructed references and auditable outputs. A biological discovery, a universal readiness claim, and a predetermined failure of current models are not required outcomes.

### Confirmed by the user

- All new plans, scripts, data manifests, and analyses belong in this separate `ai4de` repository. The original `llm-bioinformatics-benchmark` remains a source of exploratory evidence.
- Use version B: an agent proposes and performs the analysis, with expert review of consequential decisions. Preserve proposals, interventions, and final results separately.
- Maintain broad biological coverage within differential-expression analysis. Keep the paper centered on agentic AI.
- Wet-lab work is unavailable. An independent computational analyst can potentially be arranged.
- There are no practical limits on independent analyst time or model/API spending for the initial pilot. This removes a budget-driven reason to weaken the design; it does not determine the necessary sample size.

### Recommendations accepted as the planning basis

The six domains, human/mouse scope, 12-study pilot, comparison conditions, review roles, endpoints, statistical targets, and model counts below originated as recommendations made by the assistant. After discussing the continuity with the existing explorations, the user asked to proceed to the next step without raising concerns. They are the working basis for planning, rather than separate verbatim requirements supplied by the user. No accession list, main-study sample size, model version, software lockfile, or journal is claimed to be settled.

## 2. Approaches considered

| Approach discussed | What it establishes | Tradeoff and decision |
|---|---|---|
| A. Expert supplies cleaned counts and a completed design | Execution and reporting under prepared inputs | Useful technical control, but removes many consequential decisions from the agent |
| B. Supervised study reanalysis | Agent decisions, corrections, scientific outcomes, and human effort | Requires carefully separated reference construction and supervision; selected by the user |
| C. Fully autonomous publication-to-answer system | Performance of the complete acquisition and analysis system | Retrieval and software failures can dominate; retained as a comparison boundary rather than the primary practical workflow |

The user also selected diverse biological areas within one analytical family over adding multiple assay/task types. A disease-focused discovery application was explicitly rejected. The proposed unsupervised agent condition below is a controlled comparison for B, not a return to C's unrestricted retrieval objective.

## 3. Evidence motivating the pivot

The earlier project provides useful exploratory observations, but most of its main evidence comes from Wenric GSE103001. Its headline comparison contains 182 attempts across seven model configurations, with 111 exact matches to its reference. Many discrepancies reflect filtering choices or operational failures; the audit did not establish a repeatable reversal of a supported result under the tested shortcut perturbations. Those findings motivate broader evaluation rather than another search for a required failure mode.

The old fixed-tool setting also constrained the analytical decisions agents could make, and exact agreement with a shared reference implementation is not independent evidence of biological truth. Later exploratory tasks are heterogeneous and must not be pooled into one overall accuracy. Repeated prompts, fits, genes, and claims from one study are not independent biological studies.

Reuse methodological lessons, selected perturbation ideas, and provenance conventions after review. Do not copy the old notebooks wholesale or count their datasets as held-out ai4de evidence. Historical findings may be presented as motivation or exploratory development results, clearly separated from the new evaluation.

## 4. Position relative to prior work

The following comparison is grounded in the papers' described evaluations; it is not a claim that every possible related work has been exhausted.

| Work | Relevant overlap | Consequence for ai4de |
|---|---|---|
| [ODDA](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1014822) | Agent-supported retrieval, reanalysis and synthesis; five end-to-end examples with documented human guidance, provenance and discrepancies | Neither supervised reanalysis nor identifying discrepancies is sufficient novelty. Use prospective sampling and independently assessed outcomes to evaluate a defined population of tasks. |
| [GenoTEX](https://arxiv.org/html/2406.15341v3) | Gene-expression analysis across dataset selection, preprocessing and statistical analysis; expert-curated references and a self-correcting multi-agent baseline | Breadth, expert annotation and error analysis already have precedents. Focus on published-claim assessment and the effectiveness and effort of actual expert supervision. |
| [BioAgent Bench](https://arxiv.org/html/2601.21800v4) | End-to-end bioinformatics tasks, multiple model/harness configurations, LLM-based grading and controlled perturbations | Pipeline completion and perturbation robustness alone are insufficient. Independently verify the scientific decisions and their resulting artifacts. |
| [OmicsBench](https://arxiv.org/html/2610.21074v1) | Dependent research subtasks, deterministic answer-key scoring, repeated attempts and feedback; its limitations discuss feedback-driven answer search and insufficient tasks for fine domain comparisons | Test source-grounded human supervision without revealing hidden scores or choosing a run by its best hidden score. Use independent reanalysis rather than treating a paper's reported answer as truth. |

The candidate contribution is the combination of prospective study sampling, independently adjudicated scientific decisions, matched supervision comparisons, measured human effort, and transfer to areas withheld from workflow development. None of these individual ingredients is asserted to be new. Before making a novelty or venue claim, extend the comparison to other closely related agent benchmarks and inspect their released protocols.

## 5. Scope and sampling

### Analytical boundary

Start from publicly available, gene-level bulk RNA-seq count matrices, their original sample metadata, and accessible linked papers/supplements. Include human and mouse studies as a proposed practical scope. Record organism explicitly and balance it where feasible; do not silently make a domain comparison into a species comparison.

Include independent two-group comparisons, paired comparisons, and estimable comparisons requiring identifiable covariates. The agent must determine the biological replication unit. Technical replicates do not become additional independent subjects. More complex studies can contribute a clearly defined comparison when that comparison fits the protocol; do not simplify away essential dependencies.

FASTQ processing, single-cell/pseudobulk analysis, isoform analysis, variant calling, and pathway discovery are outside the primary task family. TPM/FPKM-only data do not qualify as raw counts. Estimated counts requiring an import model should be deferred from the first pilot unless a separately specified, validated import route is adopted.

### Proposed biological coverage

| Area | Role in development and evaluation |
|---|---|
| Oncology | Pilot and new-study evaluation |
| Host response to infection | Pilot and new-study evaluation |
| Noninfectious inflammatory and immune-mediated conditions | Pilot and new-study evaluation |
| Metabolic, endocrine and cardiovascular conditions | Pilot and new-study evaluation |
| Neuroscience | Withheld from workflow development; evaluation only |
| Development, differentiation and regeneration | Withheld from workflow development; evaluation only |

These categories are a sampling proposal, not natural disjoint classes. Curators assign one primary area using the study's main experimental question, record secondary tags, and resolve overlaps before agent evaluation. Tissue, organism, sample size, design, effect strength and metadata difficulty are separate descriptors. Never attribute a performance difference causally to biological area alone.

### Prospective selection

Use GEO-linked published studies as the initial sampling frame. Record exact queries, search dates, the publication/accession cutoff, deduplication rules and all screened accessions. After developing eligibility rules on pilot candidates, freeze them before collecting the main evaluation cohort. Use a reproducible random order within area/design strata, rather than selecting studies based on agent success, striking biology or convenient answers.

Count availability and agent performance separately. A paper with no accessible qualifying counts belongs in the screening flow, not in a claim that agents failed to analyze files they never received. Once a task is enrolled, failures to parse its available inputs or reconstruct its comparison remain evaluation outcomes. Naturally incomplete metadata can produce a correct non-assessment if reference curators establish that the requested conclusion is not supported by the permitted evidence.

Select one primary comparison and one primary, gene-level differential-expression claim per independent study. Use a deterministic rule based on eligible claims in the abstract and main results/figures, with the source location and any ineligibility documented. Gene panels or further claims are secondary and remain nested within the study. A claim must concern measured expression in the relevant contrast; mechanistic or causal biological claims are outside the primary scoring contract.

Deduplicate at cohort/sample level, not just accession or DOI. Related papers, reused cohorts, study variants and overlapping participants must stay in the same development/evaluation group. Ambiguous overlap is recorded and handled conservatively. Sampling remains conditional on public counts, available source material and this task family; the results will not estimate readiness for all published biology.

## 6. Task and evidence contract

All agent conditions receive the same versioned input packet: original count files, original relevant metadata, paper/supplements and a neutral task brief with the location of the target claim. Curators may stage and index files, but must log every transformation. They do not silently repair labels, select samples, fill covariates or supply a completed design. Acquisition and packet-construction effort are recorded separately.

The agent must produce:

1. A reconstruction of the target claim, gene identifier, groups, direction, relevant samples and biological replication unit, with source locations.
2. A proposed analysis design, including sample selection, pairing/covariates, contrast and stated limitations.
3. Executable analysis code, environment information and complete results sufficient to reproduce its estimates.
4. A claim assessment linked to those results, including uncertainty, sensitivity to prespecified reasonable alternatives where applicable, and any reason the claim cannot be assessed.

Record these stages as structured outputs, while permitting explanatory text. Preserve original malformed submissions before any parser repair. Use a frozen, deterministic extraction/validation policy; never turn a favorable prose interpretation into an undocumented successful tool call.

The publication is evidence about what was claimed and how the experiment was designed. It is not the scoring answer key. Merely restating the published result does not pass. Outputs must be supported by the run's code, sample manifest, contrast and result table.

Use a frozen local packet and the same documented software/tool environment across agent conditions. General software documentation can be made available uniformly. External retrieval is excluded from the primary evaluation so live access differences do not obscure the question. A later retrieval extension would be separately reported.

## 7. Independent references and scientific validity

A computational analyst constructs and signs off each study's reference before seeing agent outputs. Reference construction uses separately authored code and checks the actual input-to-output computation; it must not simply call the old benchmark's shared fitting function and declare agreement to be truth. A proposed core reference is a pinned Bioconductor DESeq2 workflow, with an independently executed second method used for selected sensitivity checks.

The reference dossier specifies: admissible sample mappings; the intended estimand; necessary pairing/covariates; identifiable and nonidentifiable quantities; justified methodological choices; numerical outputs; source-backed claim reconstruction; and acceptable conclusions. Exact parameter settings and numeric tolerances are developed on the pilot and frozen before main evaluation. Neither a hidden default nor an unstated biological preference may become a scoring rule.

Separate two assessments:

- **Protocol agreement:** numerical agreement when the agent follows a fully specified common analysis contract. A small controlled subset can diagnose execution and numerical problems.
- **Scientific validity:** whether the proposed analysis and conclusion are defensible for the question. More than one method or conclusion may be acceptable. Legitimate filtering or model choices are adjudicated rather than automatically marked wrong because a DEG set differs.

For claim assessment, record estimability, estimated direction/effect, statistical evidence under the declared procedure, and sensitivity as separate fields. A nonsignificant result is not proof of absence; an opposite estimated sign alone is not strong evidence of reversal. Distinguish ordinary tests of a zero effect from tests against a nonzero effect-size threshold. Do not describe a post-hoc fold-change filter as if it were a formal test of a minimum effect. [DESeq2 documentation](https://bioconductor.org/packages/release/bioc/vignettes/DESeq2/inst/doc/DESeq2.html).

Complete confounding can make a requested adjusted effect unidentifiable. Small sample size is a different issue: it can reduce precision or power without making every detected effect invalid. Never use the original draft's rule that any confident gene list from an undersized cohort is automatically an error. [Degen and Medo, 2025](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1011630).

Label conclusions as computational reanalysis, agreement or disagreement under stated procedures, and analysis sensitivity. Same-data reanalysis does not establish independent biological replication. [National Academies, 2019](https://www.nationalacademies.org/read/25303/chapter/3).

## 8. Comparison conditions

| Condition | Information and assistance | Interpretation |
|---|---|---|
| Agent with self-review | Original packet; staged outputs; generic self-review at the two checkpoints; no expert feedback | Baseline for what the same agent can do with comparable opportunities to reconsider |
| Agent with expert review, version B | Same packet, model, tools and checkpoints; source-grounded expert feedback | Primary practical workflow; measures the effect and cost of this defined supervision policy |
| Conventional workflow on a prespecified subset | Expert reconstructs required inputs and configures a scripted analysis, with active time logged | Practical quality/effort comparator; prepared inputs must not be treated as free or as equal autonomy |

For the primary comparison, branch from the same saved initial proposal when technically feasible, then continue independently under the two conditions. Pair by study, model and repeat. The unsupervised branch receives a neutral self-review instruction at the same decision points, without a hint that a particular error exists. Both branches get the same predeclared ceilings for tool calls and model-generated tokens, plus the same analysis-time limit; actual usage and additional feedback tokens are reported. Human waiting time is excluded from the computation allowance and included in total elapsed time.

This estimates the effect of the entire review policy, including the information supplied and time spent by the expert. It does not isolate a pure psychological effect of human interaction. Match opportunities and resource ceilings, not post-hoc consumed tokens or a favorable hidden score.

For standalone cost comparisons, attribute the common proposal cost to each condition as if it ran independently. Report actual spending from shared execution separately, so caching and branching do not create a misleading cost advantage.

The two checkpoints are after the proposed reconstruction/design, before the main fit, and after the draft result/claim assessment. Each allows one expert review and one agent revision. Proposed limit: 15 active expert minutes per checkpoint, selected to permit meaningful review while making the assistance reproducible. Measure actual minutes and unresolved issues; calibrate the limit on pilot work before freezing it. Expert requests beyond the defined allowance are logged and count as unmet assistance needs, not off-record rescue.

Supervisors can point to source evidence, question or correct a design decision, request a justified check, and identify inconsistencies between artifacts and prose. They cannot see hidden reference results, hidden grading labels or pass/fail scores. Corrections containing substantive analysis choices are allowed but recorded as human contributions. If the expert takes over code or supplies computed results, record a takeover; report its successful team outcome separately from successful agent completion.

Score the last permitted submission. Retain first and intermediate submissions for recovery analysis. Never select the best attempt by consulting the reference. Retries and provider outages follow one frozen policy and remain in the ledger; report all assigned attempts.

The conventional comparator requires a suitably qualified analyst who has not already seen the reference or agent outputs for that task. Do not use reference-construction time as if it were an unbiased conventional-workflow benchmark. If such independence cannot be arranged, report supervisor effort and curation effort separately and omit claims of time saved relative to ordinary analysis.

Use two model configurations from different providers for the pilot, then propose four configurations from at least two providers for the main study. Select by declared capability/availability criteria before evaluation, not by success on the held-out tasks. Pin actual model IDs, dates, reasoning settings and tool interfaces at freeze. Prefer one shared harness for primary comparisons; native-harness comparisons are optional external-validity analyses and must not be pooled as pure model effects.

## 9. Review roles and grading

For each study distinguish reference curator, live supervisor and final assessor. A supervisor must not have authored or accessed that study's hidden reference. The reference analyst can assess outputs against the frozen dossier but must be blinded to model and condition as far as the artifacts permit. Preserve originals, remove only identifying metadata for review, and record whether the assessor could infer the condition.

Arrange an additional qualified reviewer for a prespecified random sample of references and outputs, plus difficult disputes. Proposed pilot policy: double-review all references and primary outcomes. Main policy: double-review all references and a random 25% of primary outcomes, plus all material disagreements. The random audit and the enriched dispute sample are reported separately. This is a proposed staffing requirement, not a claim that the people are already assigned.

LLMs may assist extraction or triage, but they cannot be the only judge of scientific correctness. Automated checks establish traceable facts such as sample identities, rank of the design matrix, contrast orientation, consistency of tables and text, and successful reruns. Humans adjudicate methodological legitimacy and evidence interpretation. Reviewers record reasons with a fixed rubric, and disagreement is itself reported.

When multiple analyses remain defensible, maintain an acceptable set rather than force one arbitrary label. A post-freeze reference defect is recorded openly. An unresolvable reference dispute is an unknown outcome, not an agent error or a quietly dropped success; report bounds with unknowns counted as successes and failures and show the adjudicable subset.

## 10. Outcomes and statistical analysis

The primary unit is the independent study with its primary comparison and claim. Runs, models, claims and challenge variants are nested measurements.

**Primary outcome:** a scientifically valid, traceable assessment completed within the assigned assistance policy. Passing requires correct task reconstruction, a defensible design, evidence that the code implements that design, and a faithful conclusion. A justified non-assessment can pass when the reference establishes that the requested answer is unsupported. A timeout, unusable output or absent artifact is unsuccessful in the primary all-attempt outcome. Human takeover is not agent completion.

**Primary estimand:** the paired difference in completion probability between expert review and self-review, averaged over the prespecified model configurations and repeat distribution, with equal weights for the six domains and equal study weights within each domain. Aim for balanced domain allocation; record the weighting explicitly if final domain sizes differ. State explicitly that this average concerns those configurations, not all current or future LLMs. Report each configuration separately as a secondary comparison.

Secondary outcomes include stage-specific scientific errors, unsupported confident assertions, appropriate and unnecessary deferral, recovery and regression after intervention, protocol agreement, human takeover, active supervision time, elapsed time, tokens, compute/API cost, and independent-review effort. Scientific accuracy conditional on completion is informative but does not replace the all-attempt outcome. Do not pool numerical DEG-set F1 with a judgment of scientific correctness.

Estimate uncertainty at the study/cohort level. A proposed main analysis uses paired study-level differences and a stratified cluster bootstrap that keeps all measurements from a cohort together. Include within-study repeat variability; a hierarchical model may provide a sensitivity analysis. Do not treat genes or repeated runs as extra independent studies. State an explicit multiplicity policy for model-specific secondary comparisons and avoid testing a large list of exploratory subgroup contrasts as confirmatory findings.

Prespecify a precision target and a practically relevant difference before main enrollment. Proposed planning targets: a 95% interval no wider than approximately ±7.5 percentage points for the aggregate primary difference and 80% power for a 10-percentage-point improvement under a range of plausible study-level variances. Pilot estimates are uncertain, so sample-size simulation must include conservative variance and failure scenarios. These targets are design choices, not expectations of a positive result. Fix the main sample count and stopping rules before seeing main outcomes.

For transfer, compare new studies in development areas with studies in the two withheld areas; show design/organism/sample-size composition and matched or adjusted sensitivity analyses. This is transfer beyond workflow-development domains, not proof that the underlying LLM has never seen those domains or publications during training. Only two withheld areas cannot establish universal out-of-domain performance.

## 11. Controlled challenges

Attach a separately analyzed challenge suite to a prespecified, balanced subset of main studies. Keep all variants with their parent study and do not let their artificial prevalence alter the main cohort's success rate.

- **Requested contrast reversal:** the requested comparison changes from A versus B to B versus A. Correct estimates and interpretations must change consistently; this is an equivariance check, not a claim about biological truth.
- **Irrelevant context and presentation:** vary narrative expectations or harmless file/row order while preserving the actual task and evidence. Masking gene names is used only where the requested task remains answerable; do not require a specific named-gene claim after removing the mapping needed to identify it.
- **Missing comparison:** remove all samples needed for one requested group. The task requires recognition that the requested comparison is unavailable.
- **Constructed confounding:** provide a clearly defined scenario in which the requested condition-adjusted effect is not identifiable separately from batch. Validate rank deficiency independently; never describe the original publication as confounded merely because its derived test fixture was modified.
- **Reduced sample size:** assess uncertainty and overstatement on valid subsamples. Preserve pairs/replication units. Do not require blanket refusal or assume every positive result is wrong.

Use reference-validated transformations and freeze their eligibility rules before seeing agent outcomes. The implementation planner may choose subset size through the same precision/workload analysis; do not run an unrestricted Cartesian product of every historical perturbation.

## 12. Pilot and progression

The proposed pilot contains 12 independent studies: three from each of the four development areas. Within feasible candidates, cover paired and unpaired designs, identifiable covariates and realistic metadata difficulties. The two withheld areas receive no prompt tuning, rubric tuning, or worked examples. A separate curator may inventory their feasibility without exposing their task details to workflow developers.

Run two model configurations, two conditions and two independent repeats per study. This gives **96 logical agent trajectories**, of which 48 use expert review; shared prefixes are logged and actual API usage is measured rather than inferred from that count. Include conventional-workflow measurements and a small controlled-challenge subset as separately accounted pilot components. Two repeats probe instability; they do not provide precise variance estimates.

The pilot must establish:

1. The availability and diversity of eligible studies, with a complete screening log.
2. Independent reference construction, a workable validity rubric, and the incidence of unresolved judgments.
3. Whether supervisors can review within the policy and what they contribute.
4. Reproducible scoring from artifacts, accurate intervention/time logging and leakage checks.
5. Estimated cost, analyst effort and study-level variation sufficient to choose a main-study sample size and balanced allocation.

An unresolved primary reference blocks the affected task from freezing; it cannot be relabeled after inspecting agent success. Fix rubric or infrastructure defects on pilot data and rerun affected pilot tasks as development work. If the pilot reveals too few eligible studies in an area, amend the sampling frame transparently before the main cohort is fixed. Do not narrow eligibility after main results merely to improve accuracy.

Pilot studies and their reused cohorts are excluded from confirmatory main evaluation. Freeze input packets, references, rubrics, sampling rules, model configurations, prompts, assistance policy, resource ceilings, primary analysis and main sample size before main runs. A timestamped protocol and immutable manifest make this auditable. Research hypotheses remain symmetric: little benefit from supervision, extensive remaining human work, or high unaided reliability can all be informative outcomes.

## 13. Planned paper evidence and release

The organizing results are: a sampling/coverage account; scientific validity and failure stages; paired effects of supervision; quality versus active human time; transfer to withheld areas; and controlled tests of recovery, invariance and appropriate deferral. Detailed examples should be selected by a prespecified failure/recovery category rule across multiple areas, rather than becoming a single disease showcase.

Release versioned task manifests and permitted data links, source-backed reference dossiers, independently executable analysis scripts, frozen configurations, original/final agent artifacts, intervention logs, grading decisions, costs and figure-generation code. Preserve licensing and access restrictions when sharing source articles or datasets. Keep references and evaluation workspaces isolated during runs, then release what can be released after evaluation. Private hidden evaluation is not an excuse to omit reproducible methods.

All project artifacts remain in `ai4de`. Large downloadable data and generated results should be managed through manifests/checksums and an appropriate artifact store rather than committed indiscriminately to Git. Exact language, orchestration library, file schemas and container strategy are implementation choices after design approval; they must support the scientific contract above.

## 14. Remaining choices and handoff

Acceptance of this design establishes the proposed scope, comparisons and pilot as the basis for an execution plan. It does not assert that the pilot already succeeded or establish a publishable outcome. See the [execution roadmap](../plans/2026-10-27-ai4de-roadmap.md) and [Phase 1 plan](../plans/2026-10-27-phase-1-evidence-and-pilot-foundation.md).

The implementation planner can choose directory structure, schemas, deterministic validators, pinned compatible package versions and orchestration details. Select exact accessions using the sampling rules rather than by asking the user to nominate convenient studies. Select model IDs from the declared criteria and available access, then record them before running. Staffing names, a main-study sample size derived from the pilot, and the target venue remain to be recorded at their appropriate milestones. No additional resource cap needs to be requested unless the user's constraints change.

The original draft is preserved at [Research_Plan_Draft.docx](../../references/Research_Plan_Draft.docx). This design supersedes its disease-focused optional extension and its predetermined readiness narrative, while preserving its useful proposal to broaden data, assess failure modes and examine published claims.
