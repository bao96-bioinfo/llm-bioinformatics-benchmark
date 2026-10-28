# AI4DE

**Agentic AI capability in differential-expression analysis, demonstrated through reanalysis of published studies.** The primary research question is whether agents can perform high-quality, reproducible analyses across varied settings, and how their performance changes with analytical guidance and model effort. Published-study reanalyses provide the empirical evidence for this AI claim.

The manuscript and main figures should lead with agent performance: analytical decisions, executed code, reproducible results, faithful conclusions and reliability across studies. Instruction comparisons, controlled challenges and verification interventions explain that performance and its limits. Biological findings provide context for the demonstrations; disease-specific discovery is not the central contribution. These priorities were confirmed by the user on 28 October 2026 and are recorded in [standing project requirements](AGENTS.md).

This framing update does not itself change the execution gates or create results. The implementation and analyst materials below still describe the previously prepared human-review workflow; its role is being reconsidered in the current design discussion.

## Start here

- [Full procedure notebook](notebooks/clean_rerun.ipynb): prompts, saved public outputs, scoring, summaries and one plotting cell per panel. Model calls are off by default.
- [Complete analyst brief](docs/research/analyst-brief.md): one engagement covering reference review, conventional analysis, supervision and blinded assessment, with workload assumptions.
- [Coordinator workflow](docs/research/coordinator-workflow.md): assignments, returned reviews, approval gates and staged execution.
- [Current status](docs/research/implementation-status.md) and [pilot study registry](registry/pilot_studies.json): evidence and remaining work.
- [Design](docs/superpowers/specs/2026-10-27-complete-analyst-handoff-design.md), [scoring rubric](docs/research/scoring-rubric.md), [run instructions](docs/research/running-the-rerun.md), [provider extensions](docs/research/adding-models.md).

The private GitHub repository now has [main](https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark/tree/main) for this project, [archive](https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark/tree/archive) preserving the original explorations, and [analyst-request](https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark/tree/analyst-request) for the standalone analyst toolkit. [Author-side readiness](registry/readiness.json) passes; [publication verification](registry/publication.json) records the inspected commits and download checks. Named independent reviews still precede scientific model evaluation.

## Scope

The pilot targets **12 new studies across four domains plus Wenric as a separate worked example**. Domains are oncology, noninfectious inflammation, metabolic/endocrine/cardiovascular biology, and aging/senescence. The user-approved [prospective amendment](registry/scope-amendment-aging-2026-10-27.json) replaces infection with aging/senescence before model outcomes. Neuroscience and developmental biology remain withheld from workflow development.

Six active configurations: GPT-6.1 Sol and Claude Opus 5.5, each low/medium/xhigh effort. Gemini through agy is deferred; provider adapters, schedules, summaries and notebook views remain extensible. Core capability tests use five repeats; paired expert versus self-review uses two repeats. Additional controlled transformations and omitted-pairing tests have separate denominators.

**No scientific model results are available yet.** All 13 candidate study references, four domains' supplementary candidates and six paired-study checks have passed author-side computational validation. The complete neutral analyst download is about 19 MB and passes isolated Python and input-hash checks. All independent scientific approvals remain pending. Automated numerical agreement does not establish scientific correctness. Historical model outputs are not reused as fresh evidence.

## Working layout

| Directory | Contents |
|---|---|
| `src/ai4de/` | Staging, references, agent loops, scoring, human review and exports |
| `configs/`, `prompts/`, `registry/` | Versioned protocols, source specifications, prompts and provenance |
| `scripts/` | Explicit preparation, execution and coordinator commands |
| `analyst_package/` | Source templates for the standalone analyst branch |
| `notebooks/` | Procedure and figure replay |
| `tests/` | Software fixtures; never scientific observations |
| `data/`, `cases/`, `runs/`, `results/` | Local immutable artifacts, excluded from Git |

From a fresh author checkout, create a Python environment and install `requirements-verified.txt`; this records the tested Python 3.12 environment, not a universal platform lock. Run:

```sh
python scripts/ai4de.py status
PYTHONPATH=src python -m unittest discover -s tests -v
python scripts/check_readiness.py --output build/readiness.json
```

Readiness deliberately exits nonzero when required evidence is missing. The author checkout alone does not include large local reference/model artifacts. The generated analyst branch bundles compact count inputs and provenance; individual role bundles carry the additional material needed for the assigned work. Analysts need neither the author's environment nor model credentials.

The [research plan draft](docs/references/Research_Plan_Draft.docx), [original broader design](docs/superpowers/specs/2026-10-27-ai4de-research-design.md) and earlier plans are retained as history. Current clean-rerun and full-handoff specifications supersede earlier instructions to reuse exploratory outcomes or request Wenric-only review.
