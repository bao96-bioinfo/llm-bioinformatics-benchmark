# AI4DE

**Agentic AI capability in differential-expression analysis, demonstrated through reanalysis of published studies.** We evaluate whether agents can execute reproducible DE workflows, faithfully report their results, and maintain performance across studies, instruction conditions and reasoning efforts. Published-study reanalyses provide the demonstrations for this AI claim.

## Start here

- [Primary procedure notebook](notebooks/agentic_de_capability.ipynb): reference checks, every prompt, saved agent outputs and code, scoring, study summaries and six individual figure panels. Model calls are off by default.
- [Run the capability experiment](docs/research/running-capability-evaluation.md): preparation, one terminal execution command, safe continuation and result replay.
- [Current status](docs/research/implementation-status.md), [protocol](configs/capability.json), [design](docs/superpowers/specs/2026-10-28-agentic-capability-design.md) and [standing project requirements](AGENTS.md).

## Primary experiment

The core comparison is **ordinary analysis requests versus specific analytical instructions**, using identical visible input data. Both conditions require agents to write and execute their own code and save complete result tables and structured reports. The specific condition additionally provides the declared statistical recipe. Neither condition receives reference results, reference scripts or published gene directions.

The planned batch has **780 fresh episodes**: 12 new studies across four domains plus Wenric as a separate worked example, two instruction conditions, six model settings and five repeats. GPT-6.1 Sol and Claude Opus 5.5 each use low, medium and xhigh effort. Gemini through agy is deferred. Provider interfaces and figure metadata remain extensible; see [adding models](docs/research/adding-models.md).

The four domains are oncology, noninfectious inflammation, metabolic/endocrine/cardiovascular biology and aging/senescence. These are diverse evaluation settings, not four biological discovery programs. Domain labels do not imply strict separation: for example, GSE271603 includes a neuroinflammatory context. The prospective [aging amendment](registry/scope-amendment-aging-2026-10-27.json) and original selection records remain available.

We report code/artifact completion, structured-report fidelity and numerical reference agreement separately. Their conjunction is **computational workflow conformance**. Agreement with a scripted reference is not measured human performance or universal scientific validity. An ordinary-arm methodological difference is not automatically an error. Arbitrary prose and causal claims are not automatically adjudicated.

**External analyst recruitment is optional for this primary experiment.** The user-approved 28 October amendment replaced the mandatory human-review gate with explicit computational reference admission for this suite only. Historical review records remain pending and unchanged. The older human-reviewed challenge and supervision workflows remain optional extensions; the [analyst brief](docs/research/analyst-brief.md), [coordinator workflow](docs/research/coordinator-workflow.md) and [older notebook](notebooks/clean_rerun.ipynb) describe those workflows.

**The latest audited checkpoint contains 398 attempted episodes:** 336 finished, 60 response-format failures and two provider-capacity holds. Direct execution resumed the remaining 382 on 29 October. The user subsequently authorized unfinished-job recovery; a [tested completion supervisor](docs/research/capability-completion-review.md) is active, waiting for the healthy runner before recovering interruptions in separate attempt folders. It will export first-attempt and recovery-aware results separately. See the [partial results, figures and scoring audit](docs/research/capability-progress-002.md); these unfinished counts are not final performance estimates, and strict checker flags are not automatically scientific errors. All 13 references pass computational admission. Missing results never become illustrative accuracy bars. Repeats are aggregated within study, studies within domain, and domains equally; Wenric stays separate.

## Run locally

Use the existing Python 3.12 environment, or install `requirements-verified.txt` into a new environment. Author-side data and the immutable runtime image must be prepared locally; large artifacts are excluded from Git. The [run guide](docs/research/running-capability-evaluation.md) explains these prerequisites and the staged source limitations.

```sh
.venv/bin/python scripts/run_capability_evaluation.py prepare --output data/capability/release-001
.venv/bin/python scripts/run_capability_evaluation.py run --batch data/capability/release-001 --output runs/capability/primary-001
```

The second command is a dry run. Add `--execute` in an authenticated terminal to refresh all six access checks, run the frozen batch and export a versioned summary and empirical figures. Existing attempts are never overwritten. The script stops on infrastructure failures; inspect those before continuing.

```sh
PYTHONPATH=src:tests .venv/bin/python -m unittest discover -s tests -v
```

| Directory | Contents |
|---|---|
| `src/ai4de/` | Staging, references, shared agent loop, capability scoring, optional human workflows |
| `configs/`, `prompts/`, `registry/` | Versioned protocols, source specifications, prompts and provenance |
| `scripts/` | Explicit preparation, execution, replay and optional coordinator commands |
| `notebooks/` | Primary capability notebook and earlier supporting workflow |
| `tests/` | Software fixtures; never scientific observations |
| `data/`, `runs/`, `results/`, `figures/` | Local immutable inputs/runs and derived outputs, excluded from Git |

GitHub [main](https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark/tree/main) hosts this project; [archive](https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark/tree/archive) preserves the old explorations; [analyst-request](https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark/tree/analyst-request) retains the optional standalone analyst toolkit. Earlier handoff readiness and publication records apply to their recorded commits, not to this revised capability protocol. Historical model outputs are never reused as fresh evaluation evidence.
