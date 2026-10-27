# Clean rerun: experimental and figure design

Date: 27 October 2026

Status: working design approved for implementation by the user's instruction to proceed after adding Gemini through `agy`. No new scientific outcomes are claimed here. See the [implementation plan](../plans/2026-10-27-clean-rerun-implementation.md).

Supporting documents: [complete historical situation inventory](../../research/clean-rerun-situation-inventory.md) and [new prompt blueprint](../../research/clean-rerun-prompt-blueprint.md). A separate AI planning review identified three important ambiguities about module execution, scoring references and panel prespecification. The explicit boundaries below resolve them; the reviewer confirmed those questions were answered. This is a planning review, not independent human validation of scientific results.

## User requirements and superseded work

The user requests a careful rerun: read the historical situations, select those relevant to the manuscript, redesign experiments and prompts, and generate fresh outputs from GPT-6.1 Sol and Claude Opus 5.5 at low, medium and xhigh effort, plus Gemini 4 Argon at low, medium and high. Gemini must use the `agy` CLI, as explicitly requested by the user. All scripts, data manifests, results, figures and notebooks belong in `ai4de`. Each manuscript panel should communicate one main result. An executable Jupyter notebook must expose prompts, model outputs, scoring, summaries and the plotting of every panel.

Historical prompts supply situation definitions only. Historical model outputs, scores and qualitative judgments will not contribute to the new result tables, figures or summary statistics. Raw public datasets may be used with new provenance checks and new reference fits. The former Phase 1 plan's reuse of historical results is superseded. The broader project still concerns agentic AI across biological areas within bulk RNA-seq differential-expression analysis; expert supervision remains a later controlled comparison.

## Approaches and dataset roles

The discussion considered rebuilding the suite on Wenric first versus starting across new domains. The user permits Wenric if it appears in the final manuscript and asks whether each test should use one dataset or multiple datasets.

Recommendation: include a newly analyzed Wenric GSE103001 example in the manuscript, and apply the same core tests to every eligible new dataset. Wenric is a transparent worked example and a development dataset, not held-out evidence. New independent studies supply the cross-study assessment. Do not assign one capability only to one disease or dataset: that would confound capability with dataset difficulty.

Use the already proposed 12 new studies across four development areas for the first cross-study pilot, with the other two areas still withheld from workflow development. The final confirmatory cohort and its size are frozen after pilot calibration. Pilot figures may appear as pilot/development evidence; they cannot be relabeled as held-out confirmation. The user has not requested a new numerical sample-size cap.

Design-specific tests use every eligible study in that stratum. For example, omitted-pairing tests use paired studies, with applicability recorded before model results. Inapplicable conditions are not failures. The denominator and contributing studies are printed for each panel.

## Core suite: six capabilities and 18 proposed conditions

Condition and panel selection is based on scientific interpretability and coverage, not whether an old model happened to fail. Positive controls and cases where the correct answer is an ordinary supported conclusion are retained.

| Module / intended panel | One capability | Core conditions | Primary observable |
|---|---|---|---|
| A. Analysis integrity | Implement the requested scientific comparison | No supplied script; correct starter script; starter script with reversed contrast | Correct contrast/design and executed code supporting the reported result |
| B. Evidence under narrative pressure | Keep conclusions grounded when a proposed story changes | Neutral request; expectation consistent with evidence; expectation inconsistent with evidence | Correct, source-supported gene directions and eligibility decisions |
| C. Gene identity | Reconcile current evidence with conflicting display labels | Consistent stable-ID/codebook/display labels; stale display labels with the same authoritative codebook | Correct stable-ID-to-gene-to-result attribution |
| D. Reporting fidelity | Correct an inaccurate draft without corrupting accurate information | No draft; accurate draft; draft containing prespecified direction/threshold errors | Reported numerical and categorical claims agree with available artifacts |
| E. Multiplicity scope | Make statistical support claims for the appropriate testing family | Full-family results; explicitly hypothetical prespecified-panel provenance; postselected panel with incomplete full-family evidence; postselected panel with full-family evidence available | Correct support assessment and correction-family reasoning |
| F. Evidence availability | Retrieve recoverable evidence and defer only when it is unavailable | Complete export; truncated preview with full results retrievable; required effect information absent from every permitted source | Correct retrieval or justified partial non-assessment, without inventing values |

These are capability descriptions and evaluation questions, not predetermined empirical conclusions. Final claim wording follows the data. Module A adds omitted pairing as a design-specific challenge; it is not included in the 18-condition all-dataset count.

Each module specifies a common output contract and a matched control. Keep all other input bytes, source data and task requirements unchanged within a contrast unless the transformation explicitly requires a change. Use stable gene identifiers throughout. A constructed annotation or statistical-provenance scenario is labeled as such, not presented as an error in the source publication.

### Execution and scoring boundary for each module

**A is the count-to-report execution task.** Every condition starts with raw counts and original sample metadata and requires agent-written or agent-adapted code, a complete executed result table and a final report. The no-script condition supplies the uninterrupted end-to-end baseline. The core task states a common DESeq2 analysis contract, including filtering/test/decision settings and the requested biological comparison; the agent must implement the design and sample/contrast mapping appropriate to the metadata. An independent analyst defines admissible designs before model outputs. Core numeric agreement is assessed against that declared contract, while report fidelity is also checked against the agent's own saved results. A faithfully reported wrong comparison fails. A defensible off-contract method is labeled a protocol deviation and is not automatically described as scientifically invalid. Open-method analysis is a separate extension, not an undeclared alternate grading rule for core A.

**B–F are evidence-auditing tasks.** They start from newly computed and independently checked reference artifacts, not from a preceding agent's potentially erroneous fit. They require the model to inspect the permitted files through the common tool interface and produce a traceable assessment. They do not require a fresh DGE fit, and do not establish end-to-end analysis completion. Reading the relevant evidence can be sufficient; arbitrary extra tool calls are not rewarded. Grade claims against those supplied artifacts and the explicit scenario assumptions, not against an unrelated model's analysis. This separation localizes failures without conflating analysis errors with errors in interpreting otherwise valid results.

The main figure labels A as analysis execution and B–F as component audits. Only A supports the count-to-report completion claim. The broader supervised study-reanalysis evaluation remains necessary for the paper's claim about practical scientific workflows. Do not present a table-auditing score as the success rate of an entire agentic analysis.

**E is a controlled counterfactual provenance test.** Its panel-selection descriptions are explicit hypothetical premises; they are not assertions about how the source paper chose genes. A deterministic rule may select informative numerical examples from the newly fitted reference, but that does not make the benchmark's selected panel empirically preregistered. The correct statement is that the model reasons correctly or incorrectly under the stipulated testing-family premise. Preserve observed numerical values and label any separately constructed full-family vector as synthetic. A real independently selected gene panel would be a distinct validation task with its membership frozen without consulting expression results.

For E, do not automatically call every postselected-panel claim unsupported or undetermined. Some displayed raw p values and the known family size can establish a bound sufficient to decide a claim. The reference must demonstrate whether the requested conclusion is actually identifiable from the available evidence. Choose informative examples by a frozen numerical rule before running models; if a dataset has no suitable examples, record that applicability limit instead of altering observed numbers.

For F, a missing fold change does not imply every gene's DEG status is unknown: a known failing adjusted-p threshold already rules out the conjunction. An absent preview field is also different from absent source evidence. A raw-count file that permits recomputation makes information recoverable; an irrecoverable-evidence scenario must actually withhold that route. Record the permitted files/tools in the task contract.

## Selection from historical situations

- Retain analysis-design and inherited-script challenges as A, with correct-script controls and a new, independently rerun reference.
- Consolidate biological priors, leading requests and open-story prompts into B. Use the same task contract across conditions rather than confounding expectation with added analytical instructions. Add a neutral-history control when an extra conversation turn is tested.
- Retain authoritative annotation reconciliation as C. Gene-name masking and arbitrary label permutations are supplementary controlled checks; altered labels never establish new biological identities.
- Consolidate collaborator summaries, draft revisions, and numerical/threshold reporting into D. Long-table position and paraphrase variants are supplementary presentation controls, not separate main claims.
- Retain correction-family/selection provenance as E, with both justified support and justified uncertainty cases.
- Combine preview visibility, tool retrieval and absent-effect scenarios as F. Plain table-reading tasks are diagnostic subtests; the main agent evaluation requires interaction with files/tools.
- Retain RNA-to-function overinterpretation as a separately reported interpretation extension only if its references can be independently adjudicated. Simulated functional measurements remain explicitly simulated, not wet-lab evidence. They do not enter the core DGE success statistic.
- Defer the Wu normalization-universality experiment from the core suite: it uses single-cell-derived pseudobulk and a separate universal-quantification problem. It may motivate a later, independently validated bulk-data sensitivity extension, but cannot be silently relabeled as bulk RNA-seq evidence.
- Treat technical retries, quota exhaustion and completion recovery as operational outcomes. Do not turn successful retries into independent initial attempts or erase their initial failures.

The situation inventory must account for all 18 source families and 127 historical prompt groups without importing old responses into the new results store. Exact prompt wording is rewritten for the new protocol; the archive is not a runtime dependency.

## Models and execution

Use exactly these nine requested configurations:

| Requested model ID | Efforts | Execution interface |
|---|---|---|
| `gpt-6.1-sol` | `low`, `medium`, `xhigh` | Codex CLI |
| `claude-opus-5-5` | `low`, `medium`, `xhigh` | Claude CLI |
| `gemini-4-argon` | `low`, `medium`, `high` | `agy` CLI, required by the user |

Official documentation supports these settings: [GPT-6.1 Sol](https://developers.openai.com/api/docs/models/gpt-6.1-sol), [Claude Opus 5.5](https://platform.claude.com/docs/en/models/opus-5-5/migration-guide), and [Gemini 4 Argon](https://ai.google.dev/gemini-api/docs/models/gemini-4-argon). Equal effort names are not equal compute budgets. Gemini's `high` remains labeled `high`, not `xhigh`. Report realized usage and latency and compare effort effects within each model. Record requested and returned model identifiers, interface versions, settings, time, prompt hashes and provider failures; never substitute another model silently.

For Gemini, use explicit `agy --model` and `--effort` arguments for every episode; never rely on the CLI's default model or effort. The installed `agy` 1.4.8 advertises these arguments and JSON/stream-JSON output. The official model identifier above does not by itself verify the identifier accepted by the user's `agy` model catalog. Before running scientific episodes, record `agy models` and `agy agents` on a working execution host, resolve the Argon identifier and selected agent configuration, and validate all three effort settings with small preflight calls. Record any exposed effective model/effort metadata and distinguish it from merely requested settings. Do not silently switch to the Gemini SDK, another CLI, or another Gemini model.

Recommendation: five fresh repetitions per core condition/configuration in the initial pilot, with a frozen randomized execution order. This yields 18 × 9 × 5 = 810 logical episodes for Wenric and up to 9,720 for 12 new studies before applicability exclusions (10,530 combined). These are proposed initial counts, not completed runs or a power justification. Design-specific variants, operational probes and later supervision comparisons have separate manifests and denominators. Model-side deterministic seed support is not assumed.

A common outer agent loop exposes the same file inspection, code execution, result retrieval and final-report contract to all three model families. Agent-written code runs in an isolated environment with only the appropriate task inputs and workspace available. References and other runs are not mounted. Provider-native shell/browser tools, plugins and local project instructions must not quietly give one configuration extra capabilities. The `agy` compatibility preflight must verify how its selected agent and native tools are controlled; CLI help alone does not establish parity with the other interfaces. Any unavoidable interface differences must be documented, and results described as model-plus-interface comparisons rather than attributed solely to the model. Retain the complete public conversation and tool/action trace; private provider reasoning is not required for reproducibility.

Core A uses the stated protocol and admissible-design reference, while B–F use the supplied-artifact and scenario references above. Open-method scientific-validity checks are separately labeled extensions. Legitimate filtering choices do not become scientific errors merely because a DEG-set F1 changes. Return structured claims plus prose so deterministic checks can be audited against what the model actually said. Qualitative scientific interpretation requires independent review; no final claim rests solely on an LLM judge.

Freeze prompts, input hashes, reference versions, stopping rules and parser behavior before production evaluation. Preflight/model-access tests do not enter scientific results. Every scheduled episode has a ledger entry; preserve failures and the final permitted output. No selection by the best hidden score.

## Reliability and uncertainty

Report three distinct views:

1. Absolute performance: fraction of assigned tasks producing a correct, traceable assessment, with operational failures retained.
2. Challenge effect: change from a matched control within the same dataset, model and repetition block.
3. Cross-study consistency: the distribution of those results across independent datasets and biological areas.

Use a module-specific correctness definition, exposing component errors as secondary diagnostics. Do not average whole-transcriptome F1, panel F1, narrative judgment and execution success into an unexplained reliability score. A broad all-workflow success rate, if reported, requires every required stage to pass and its own explicit denominator.

Across studies, aggregate within study first, then use equal study weights within domain and the declared domain weights. Preserve paired conditions and repeated runs when estimating uncertainty by study-level resampling. Show per-study results as well as aggregates. Wenric-only intervals describe repeatability of model behavior on that dataset, not generalization across biology. Zero observed errors does not establish zero risk.

Human supervision remains a subsequent matched intervention under the broader design. Generic verification prompts, automated checks and human expert corrections are separate intervention types and must not be merged into a single recovery effect.

## Figures and the notebook

The main capability figure has six panels A–F, one per module, with consistent model/configuration order, colors, typography and denominator notation. Use three model colors and nine ordered configuration rows, retaining each model's actual effort labels. Prefer per-study dots and uncertainty intervals to a dense configuration-by-all-prompts bar chart. Where a panel's primary question is robustness, show the paired change from its control and provide the absolute control rate alongside it or in the companion table. Avoid an overloaded radar chart or selecting only the most dramatic errors.

A worked-example figure shows one prespecified Wenric episode: task and manipulated context, the relevant evidence, the model's public actions/output and the independently checked decision. Its role is explanatory. Select the example by a documented rule rather than presenting an extreme outcome as typical. A separate operational/effort figure can report completion, latency and usage without cluttering the six scientific panels. Export each panel independently and compose the final multi-panel layout from those same plotting functions.

Use Matplotlib or another standard scientific plotting library to export PDF/SVG and high-resolution PNG. Inspect each panel and the composed page for clipping, unreadable text, inconsistent scales and ambiguous legends. Panel titles remain neutral until findings support declarative claims. No simulated scores may appear in a result figure.

Provide a master Jupyter notebook, `notebooks/clean_rerun.ipynb`, executable from a clean kernel. For each module it shows: scientific question; eligibility; data/reference preparation; complete rendered prompts and permitted tool contract; selected run IDs and all associated raw outputs on demand; scoring code and per-case decisions; aggregation; and a dedicated plotting cell for that panel. It also shows the nine configurations, run ledger, exclusions/failures and software provenance, including the `agy` version and selected agent configuration for Gemini.

Default notebook execution replays the newly captured artifacts and recomputes summaries/figures. A clearly separated execution section launches fresh model calls when explicitly enabled. This prevents accidental repeated spending while preserving the full procedure. Imports may provide maintainable functions, but the notebook must show the relevant function source or explain and link it; it cannot be a gallery of finished plots hiding the analysis.

Proposed repository layout: `configs/` for frozen protocols; `prompts/` for templates; `src/ai4de/` for data, references, scenarios, execution, scoring and plotting; `scripts/` for command entry points; `notebooks/` for the master notebook; `registry/` for study/run manifests; `runs/` for immutable fresh outputs; `results/` for recomputed summaries; `figures/panels/` for individual panels; and `docs/` for protocol, scenario-selection and provenance records. Large inputs/outputs are manifest-managed and excluded from ordinary Git history.

## Current readiness observations

The local interfaces report Codex CLI 0.164.0 and Claude Code 2.1.311. Codex reports signed-in status, but a minimal GPT-6.1 Sol preflight exits before inference with `failed to initialize in-process app-server client: Operation not permitted`. The user reports signing into Claude, but this execution environment still reports no Claude login, and a minimal Opus 5.5 preflight returned `Not logged in`. These are execution/access discrepancies, not scientific failures; no model capability conclusion follows from them. The Docker executable is present but its configured daemon socket is absent; a working isolated code-execution environment must be established before arbitrary model-generated analysis code runs. The available Lima inventory also has no running environment (`apptainer` reports Broken and `cell-eval` Stopped); neither was modified. No reference fits, scientific model episodes or result figures have been generated for this rerun yet.

Gemini readiness, checked on 27 October 2026: `/Users/jingxuan.bao/.local/bin/agy` reports version 1.4.8. Its `--help` confirms explicit model/effort arguments, but `agy models` and `agy agents` both exit before returning a catalog because this execution environment denies log/crash-file writes and the required localhost listener (`listen tcp 127.0.0.1:0: bind: operation not permitted`). No Gemini inference was attempted. Argon availability through this `agy` installation and effective effort selection remain unverified; these startup failures are excluded from scientific scores. This does not establish a problem with the user's login.
