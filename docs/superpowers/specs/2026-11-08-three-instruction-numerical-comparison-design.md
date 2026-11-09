<!-- Approved by the user on 2026-11-08; implementation requested through completed notebooks. -->
# Three instructions for agentic DE analysis and blind numerical comparison with publications

Status: design draft for user review; no implementation or evaluation is authorized by this document alone. The methodological approach below was chosen by the user on 8 November 2026. The proposed scheduling and implementation decisions remain subject to review of this complete design.

## Intent and agreed decisions

The project is an agentic AI study. Its main question is whether agents execute and report reliable differential-expression analyses, and how instructions affect their analytical decisions. Published studies supply the data and independently available numerical comparisons.

The user specified two connected parts:

1. Compare general, specific, and specific-plus-covariate instructions. In the third condition the agent critically examines the study and actually controls justified covariates in its primary analysis.
2. Use the finalized specific-plus-covariate condition to compare agent-generated effect sizes, raw p-values and adjusted p-values with original full publication result tables. Numerical comparisons take priority over DEG-list overlap.

The user restricted the publication cohort to studies with full DEG result tables and chose the existing DESeq2 workflow. Agents must not receive the publication's DE methods, analysis code or results. The user previously requested independent-agent investigation of numerical disagreements.

Reliability and numerical similarity are separate outcomes. Closer publication agreement is not used to select covariates, select an agent run or declare scientific correctness. The design does not assume that the extra instructions improve results, that additional covariates are always appropriate, or that a publication contains an error.

## Approaches considered

**Existing DESeq2 workflow, selected by the user:** keep the numerical recipe fixed between specific and specific-plus-covariate conditions. The new condition can revise covariate adjustment using the visible metadata. This isolates that instruction package from switching statistical engines. Differences from publication numbers can remain because the publication used another estimator, filtering rule or other analysis choice.

**Publication-specific numerical workflows, not selected:** prescribe each author's software/settings in the specific conditions. This could improve numerical reproduction, but would expose publication methods and change the question. It is not the main experiment.

Post-run reviewers may inspect author methods and perform diagnostic reconstructions. Those are explanatory controls, not outputs of the blind evaluation agent.

## Cohort and data eligibility

The proposed common cohort for both new parts consists of the three eligible studies already identified. The user's restriction directly resolved publication-comparison eligibility; using the same three studies for the new instruction comparison is the coordinator's proposal for a coherent matched experiment.

| Study | Target contrast | Proposed fitting cohort | Original full table |
|---|---|---|---|
| GSE194273 | Selp-high minus Selp-low | Eight libraries from four paired mice | 22,286 rows, effect/raw-p/adjusted-p columns |
| GSE322686 | 30-week minus 10-week kidney | Nine independent mice across 10, 20 and 30 weeks | 17,342 rows; two missing raw/adjusted p-values |
| GSE218522 | Hypoxia_TAC minus Normoxia_TAC | 24 independent mice across the four oxygen/surgery groups | 19,864 rows; raw and adjusted p-value missingness retained |

Full table means the complete exported tested-gene family, including nonsignificant genes. It does not mean that every statistic is finite or that every raw-input feature was tested. Retain absent statistics and distinguish untested, filtered, missing and unmappable genes.

The larger fitting cohorts are a transparent investigator preparation decision based on the complete available experiments and the already audited cohort differences. Every arm receives identical counts and metadata. The experiment does not measure autonomous literature discovery or autonomous selection of the fitting cohort. Cohort choices are not described to agents as the authors' chosen analysis.

GSE96566 has a broad effect/adjusted-p table but no raw p-values and unusable deposited non-chromosome-8 signal for the intended genome-wide refit. The coordinator recommends excluding it from this primary cohort. The other current studies have selected-gene tables or no matched full table. Their previous outputs remain historical evidence, not newly eligible full-table comparisons. No new study search is included in this design.

A new source audit must validate count values, raw-count provenance, unique feature/sample mapping, the full fitting cohorts, biological-unit labels and annotation coverage. Remove documented non-gene assignment counters before staging, recording every removal. Do not select genes using publication membership, p-values, conclusions, or filters inferred by matching publication results. Preserve original stable feature IDs.

The original 780 analyses and the stopped robustness experiment remain unchanged. Their smaller cohorts and narrower metadata packages are not interchangeable with this new release. The completed November 5 pilot used general-plus-covariate instructions and is exploratory evidence, not a completed third arm of this design.

## What the evaluation agent can see

Allowed, identical in all three conditions:

- Raw gene counts for the full selected fitting cohort, with sample identifiers and original feature identifiers.
- Curated sample metadata and definitions drawn from deposited sample records: group, biological unit, genuine pairing, measured age/sex/strain/time/batch and other observed fields when available. Include constant and redundant fields so the agent must distinguish them from usable nuisance adjustments.
- Original annotations where supported, the requested contrast and reporting rule, and a data dictionary with source-grounded meanings and unknowns. Do not tell the general condition which covariate adjustments to choose.
- A common DESeq2-capable pinned runtime and bounded action interface. No reference result or analysis script is mounted.

Excluded from the evaluation agent's packet and accessible workspace:

- Article text, author DE methods/code, original result tables, publication-derived gene lists and named directional claims.
- Whole GEO records or workbooks that mix sample information with DE methods/results. Extract permitted sample metadata into an allowlisted packet; retain original source provenance evaluator-side.
- Existing source-review prose, previous agent/reviewer histories, investigator reconstructions and diagnostic conclusions.

Generate public manifests from an allowlist; do not copy whole study configurations containing `source_claim`, `source_notes`, author-code links or expected findings. If the shared reporting interface retains a requested-feature panel, select it deterministically from the raw-input feature universe without publication membership, reference statistics or named paper claims. Freeze the selection rule and IDs for all arms; the builder may choose a small count-based/seeded panel. Full-table numerical comparison remains the main output regardless of that reporting panel.

Investigators have already inspected these publications. Blinding describes the new evaluation agent's accessible information, not investigator ignorance or absence of model training memory. Retain study accessions and real biological labels; no identity-masking experiment is added. Run in a fresh provider context with native tools disabled and a network-disabled analysis container. Validate actual exposed files and the provider transport before launch. Publication methods cannot be fetched during an episode.

## The three instruction conditions

All three conditions must write and execute code, save the full tested-feature table and report the requested contrast with limitations. All use DESeq2. For the new general condition, make that common engine constraint explicit; it does not supply detailed settings or a design formula. This is a documented change from the old unrestricted ordinary wording and is one reason for fresh baselines.

| Condition | Fixed instructions | Agent choices |
|---|---|---|
| General | DESeq2, full cohort, target contrast, common reporting rule, shared outputs and tools | Choose design, filtering and other DESeq2 settings; record the choices |
| Specific | Existing detailed DESeq2 numerical recipe and the declared baseline design | Implement the recipe and report limitations; any voluntary alternative stays separately labeled |
| Specific + covariate | Same numerical recipe, cohort, contrast and reporting rule; explicit critical metadata audit | Retain or revise the primary covariate design with evidence, while preserving the requested comparison and genuine dependence |

The specific-plus-covariate condition must not be restricted to commenting on problems or placing every justified correction in a secondary analysis. Its chosen defensible covariate model is the primary output. The old draft suggesting that all covariate changes remain sensitivity-only is superseded by the user's clarified intent.

### Numerical recipe preserved in the two specific conditions

- DESeq2 1.50.2 in the existing pinned R 4.5-series/Bioconductor 3.22 runtime, subject to fresh runtime verification.
- Ratio size-factor normalization, parametric dispersion trend, two-sided Wald test against zero, `betaPrior = FALSE`, no effect-size shrinkage.
- Existing feature rule: count at least 10 in at least the smaller target group's sample count. Count qualifying libraries across the entire supplied fitting cohort; the required number is 4, 3 or 6 for GSE194273, GSE322686 or GSE218522 respectively. Additional cohort groups do not change which two groups define that required number.
- `results(alpha = 0.05)`, independent filtering enabled, default Cook filtering enabled, automatic replacement threshold 7, BH adjustment.
- Reporting rule: adjusted p < 0.05 and absolute unshrunk log2 fold change >= 1. This is a zero-effect test plus a reporting cutoff, not a formal test against an effect-size threshold.

The baseline designs remain `~ pair + condition` for GSE194273 and `~ condition` for GSE322686/GSE218522, with condition containing every supplied fitting group. Independent terminal mice are not declared paired. The user-selected common numerical recipe is not tuned to recover published values.

### Added critical audit

Adapt the already saved `prompts/covariate_pilot/critical_metadata_audit.txt` without importing findings from the post-run publication investigation. Require:

1. Inventory every metadata field, missingness, variation and relationship to condition. Distinguish unit IDs, repeated samples, target factors, candidate confounders, constants, redundant encodings and arbitrary labels.
2. Justify each inclusion/exclusion using observed metadata and the target comparison. Do not invent batch/age/purity values, infer them from gene names, add an expression-derived covariate to improve results, or use library normalization as a substitute for covariate adjustment.
3. Save cross-tabulations and check full design rank, residual degrees of freedom, independent biological-unit count and whether condition can be separated from candidate factors. Do not adjust away the factor defining the requested comparison or silently represent confounded variation as a causal condition effect.
4. Choose the primary model before using DEG yield as a decision criterion. Retaining the baseline design is a valid outcome when no justified additional adjustment is possible. Preserve genuine pairing and the requested contrast.
5. Where informative, compare the chosen primary model with the supplied baseline design and a simpler condition-only diagnostic. Deduplicate identical models. Hold samples, feature filtering, the numerical recipe and reporting rule fixed. Record achieved filtering/BH families and missingness, since they can change as a consequence of a different design even with the same settings. A model ignoring pairing is explicitly diagnostic, not an equally valid primary model.
6. Save `covariate_audit.tsv`, `design_audit.json`, the design matrix, primary and diagnostic result tables, executed code and software versions. Describe unsupported conclusions and unavailable covariates explicitly. The primary full table and up/down counts refer to the chosen primary model.

If the intended adjustment is not identifiable, report the limitation and an accurately labeled estimable association if defensible. If no defensible requested analysis can be produced, return a substantive abstention with its evidence; distinguish this from execution failure. Do not silently drop samples, change the comparison, switch engines or alter fixed numerical settings to obtain a result. Any unsolicited deviation remains in the recorded output and is assessed as such; it is not repaired with scientific feedback during the episode.

The additional condition is a package of audit, covariate-choice and sensitivity instructions. We will not attribute any benefit to one sentence or assume equal computational work between instruction packages.

## Proposed schedule and preservation

Coordinator proposal: use the six existing model/effort settings (GPT-6.1 Sol low/medium/xhigh; Claude Opus 5.5 low/medium/xhigh) and five independent repeats, yielding **3 studies × 3 conditions × 6 settings × 5 repeats = 270 fresh primary episodes**. This repeats the previous core benchmark's model/repeat structure; the user's one-repeat choice applied to the separate stopped robustness experiment. The user approved this complete design and instructed execution on 8 November 2026; the 270-episode schedule is authorized.

The 90 specific-plus-covariate primary outputs are also the publication-comparison outputs. Do not run a second duplicate batch or select the closest-to-publication repeat. Part 2 adds evaluation and investigation after outputs are frozen.

All conditions receive the same input bytes, interface, execution limits and format-only recovery policy. Preserve strict and assisted outcomes. Use the existing 32-action limit, 600-second per-call timeout and at most five format-only continuation rounds, with existing cumulative-budget checks. Operational recovery must preserve interruption records and cannot select by scientific score. Fresh engineering checks and script-controlled fixtures are not scientific observations. Record provider/CLI versions, usage and elapsed time; effort labels are not equal-compute budgets.

Freeze public packets, all three complete prompt texts, numerical contracts, schedule, source provenance and scoring definitions before any new scientific model calls. Avoid duplicate launchers/timers. No scheduled reports are started as part of design preparation. Preserve the previous robustness stop and all existing results.

## Part 1: assessing agent reliability

Keep these outcomes separate rather than reporting one opaque success score:

1. **Executable analysis:** valid gene table tied to successful execution, correct cohort/contrast and a saved reproducible program. Track protocol failures, substantive abstentions and infrastructure interruptions separately.
2. **Numerical and reporting consistency:** check table values against a replay of the agent's declared model/settings where verifiable, BH calculations against their actual testing family, and report directions/counts/claims against the agent's own table. A defensible changed design is not failed solely because it differs from the fixed-design reference.
3. **Design decisions:** use a metadata-grounded evaluation ledger for all three arms, built before model runs. It records known dependence, duplicate and constant fields, estimability, the permitted target comparison and unavailable information. Report each requirement and a reason for applicability; do not manufacture a single optimal biological model from absent metadata. Additional audit-file completion is a third-arm instruction-adherence outcome, not an artifact requirement imposed retrospectively on the other arms.
4. **Repeatability:** within study/model/condition, compare feature coverage, directions, effects, p-values, chosen covariates and DEG calls across five repeats. Summarize per study and display all three studies. Repeated genes/runs/pairs are not independent biological studies.

Numerical reference matching remains useful for the fixed specific condition. For adaptive designs, independently replay the declared primary calculation and review its assumptions; do not score every departure as an error. A separate review agent inspects design decisions and substantive numerical disagreements with source-linked evidence. Supply outputs without model/effort labels where feasible; do not claim complete reviewer blinding when code/report content can reveal the instruction condition. The reviewed facts and code comparisons, not an unsupported AI vote, form the evidence.

The three studies contain limited independent information about nuisance covariates, and their baseline designs already account for known pairing/group structure. The added instructions may improve justification or expose limitations while leaving numerical values unchanged. We will not add artificial confounders, deliberately damage a baseline, or introduce new studies/challenges to force an improvement without a separately discussed extension. Claims concern these three observed settings; the historical 13-study evidence is separately labeled and does not turn this new experiment into a broad 13-study covariate evaluation.

## Part 2: numerical comparison with original full tables

Only after a primary result is frozen, map its original stable IDs to the publication with verified one-to-one mappings and orient both effects to the requested contrast. Retain unresolved mappings and original printed values. Do not substitute reconstructed results for an unavailable publication number.

For each study/model/effort/repeat, report:

- Gene-table coverage and missing values for each statistic, including publication-only and agent-only rows.
- Effect-direction agreement; signed log2 fold-change MSE, Pearson r, Spearman rho, absolute-error distribution and the existing tolerance ranges.
- Raw and adjusted p-values separately: MSE/Pearson/Spearman on the original scale and on -log10; direct multiplicative differences and predeclared descriptive tolerance ranges. Treat zeros, censored/rounded values and missing values explicitly; never assign an arbitrary epsilon to produce equality.
- All shared comparable genes as the primary numerical scope, and the publication's reported DEG subset separately with its selection acknowledged. For each paired control delta use a fixed gene set, report coverage changes, and do not improve apparent agreement by silently dropping hard genes.
- One scatter panel for effects, one for raw p-values, one for adjusted p-values, and diagnostic panels for demonstrated causes. The identity line indicates numerical equality; correlations do not establish equality.

Aggregate repeat metrics within study/model/instruction, retaining the individual tables. Do not average p-values into a new fitted DEG table or choose a repeat by closeness. Display each of the three studies; any cross-study summary gives studies equal weight and is descriptive, not a claim based on thousands of independent genes/studies.

DEG conclusions remain secondary: apply the common reporting cutoffs to each table's reported numbers, then separately compare the agent's calls with the paper's original rule. Label stabilized versus unshrunk effects. A publication-only selected row or missing statistic is not a negative finding.

An independent reviewer can examine original author methods/code, source tables and saved agent code after output freezing. Require a source-first hypothesis record before earlier investigator interpretations, followed by controlled tests that distinguish cohort, covariates, feature selection, normalization, variance estimation, tests, coefficient conventions and multiple-testing families. Record source URLs/hashes, executions, interactions between changes and unresolved metadata. Existing reconstructions may be reused only as labeled secondary evidence; they are not fresh blind-agent successes. No reviewer result, author setting or numerical target is fed back to the evaluated episode.

## Repository and notebook delivery

Implement this as a new versioned experiment beside the immutable capability and robustness releases. Leave existing root prompt/configuration files and prior scores unchanged. The builder may choose concrete new directory names, but separate public cases, evaluator-only references/publication tables, raw episodes and derived reports. Preserve model-provider extensibility without scheduling deferred models.

Keep two main notebooks:

- `notebooks/01_agent_analysis.ipynb`: explain the new three-instruction experiment, exact prompts, allowed inputs, executed outputs, per-check reliability, covariate decisions and repeatability. Clearly separate historical 780-run findings and the stopped robustness work.
- `notebooks/02_published_studies.ipynb`: one main section per eligible study, with original full table versus actual specific-plus-covariate outputs, effect/raw-p/adjusted-p panels and independently investigated discrepancies. Archive previous versions first without overwriting existing user edits or historical evidence.

Use full plain sentences, indentation and bullets. Before every figure, explain the experiment; after it, explain each axis, mark, denominator, numerical result and limitation. Keep complete prompts/code/output inspection accessible. No empty panel is filled with invented data. Retain standalone PNG/PDF figures and per-run/gene tables with source paths.

## Acceptance and next phase

Before launch, check the public/evaluator separation, metadata provenance, true count/cohort integrity, matched input hashes, numerical settings, meaningful scorer fixtures, resumability/exclusivity and the six selected provider interfaces. Test that every completed run can be traced from prompt through execution to table/report; test representative missing, duplicate and changed-design cases. No scientific model call is made to tune the prompts to publication agreement.

The design review should resolve the proposed common three-study cohort, full-cohort staging and 270-episode schedule. After the user approves the complete design, write an implementation plan before changing the experiment. Budget and access checks then precede launch. A final report must verify all scheduled identities and distinguish completion from analytical correctness.

## Evidence inspected while drafting

- `docs/research/original-publication-results.md`: original full/selected/missing table inventory.
- `docs/research/comprehensive-results.md`: original 780-run outcomes and source/staging limitations.
- `docs/research/manuscript-reanalysis/GSE218522.md`, `GSE322686.md`, `GSE194273.md`, `GSE96566.md`: full-cohort and numerical-source evidence.
- `configs/capability.json`, original GSE194273 ordinary/specific prompts, and `prompts/covariate_pilot/critical_metadata_audit.txt`: existing experiment and exploratory covariate wording.
- `results/independent_review/GSE194273-001/review.md`: post-run numerical-gap investigation, excluded from all new public prompts.

This is a prospective design for a new extension after inspection of earlier results, not a preregistration made before the earlier studies or their numerical discrepancies were known.
