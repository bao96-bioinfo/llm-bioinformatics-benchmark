# AI4DE

**Agentic AI capability in differential-expression analysis, demonstrated through reanalysis of published studies.** We evaluate whether agents can execute reproducible DE workflows, faithfully report their results, and maintain performance across studies, instruction conditions and reasoning efforts. Published-study reanalyses provide the demonstrations for this AI claim.

## Start here

- [Stability and reliability of agent DE analysis](notebooks/agentic_de_format_recovery.executed.ipynb): the original explained evaluation plus every failure/disagreement diagnosis, checks on the agent's own results, ordinary-request gene/effect agreement and repeatability. It follows prompts, code, outputs, summaries and each figure; no model calls are made.
- [Comprehensive published-manuscript reanalysis](notebooks/published_manuscript_reanalysis.executed.ipynb): one section for each of 13 papers, with original data/code inspection, all 60 agent outputs per study, executed controlled reconstructions, figures and concrete explanations of agreement/disagreement. The [manuscript results narrative](docs/research/comprehensive-results.md) develops the agentic-AI claims from this evidence.
- [Replay the paper notebook](notebooks/published_manuscript_reanalysis.ipynb): portable saved evidence and figures are included; no raw-data download, Docker execution or model call is needed to read/replay it. Each paper separately lists full computational reproduction commands.
- [Earlier source audit](notebooks/agentic_de_audit.executed.ipynb): historical audit-003 snapshot; the comprehensive reanalysis above supersedes its unresolved cohort/normalization explanations.
- [Plain-language evaluation guide](docs/research/evaluation-walkthrough.md): the same explanations without notebook outputs or code. References are computationally checked DESeq2 results, without completed independent human approval.
- [Replay the results walkthrough](notebooks/agentic_de_format_recovery.ipynb): the same notebook with outputs cleared, ready to run against the saved local results. It makes no model calls.
- [Earlier primary procedure notebook](notebooks/agentic_de_capability.ipynb): reference checks, every prompt, saved agent outputs and code, scoring and primary-run summaries before the format-assisted follow-up. Model calls are off by default.
- [Run the capability experiment](docs/research/running-capability-evaluation.md): preparation, one terminal execution command, safe continuation and result replay.
- [Current status](docs/research/implementation-status.md), [protocol](configs/capability.json), [design](docs/superpowers/specs/2026-10-28-agentic-capability-design.md) and [standing project requirements](AGENTS.md).

## Primary experiment

The core comparison is **ordinary analysis requests versus specific analytical instructions**, using identical visible input data. Both conditions require agents to write and execute their own code and save complete result tables and structured reports. The specific condition additionally provides the declared statistical recipe. Neither condition receives reference results, reference scripts or published gene directions.

The completed batch contains **780 fresh episodes**: 12 new studies across four domains plus Wenric as a separate worked example, two instruction conditions, six model settings and five repeats. GPT-6.1 Sol and Claude Opus 5.5 each use low, medium and xhigh effort. Gemini through agy is deferred. Provider interfaces and figure metadata remain extensible; see [adding models](docs/research/adding-models.md).

The four domains are oncology, noninfectious inflammation, metabolic/endocrine/cardiovascular biology and aging/senescence. These are diverse evaluation settings, not four biological discovery programs. Domain labels do not imply strict separation: for example, GSE271603 includes a neuroinflammatory context. The prospective [aging amendment](registry/scope-amendment-aging-2026-10-27.json) and original selection records remain available.

We report code/artifact completion, structured-report fidelity and numerical reference agreement separately. Their conjunction is **computational workflow conformance**. Agreement with a scripted reference is not measured human performance or universal scientific validity. An ordinary-arm methodological difference is not automatically an error. Arbitrary prose and causal claims are not automatically adjudicated.

**External analyst recruitment is optional for this primary experiment.** The user-approved 28 October amendment replaced the mandatory human-review gate with explicit computational reference admission for this suite only. Historical review records remain pending and unchanged. The older human-reviewed challenge and supervision workflows remain optional extensions; the [analyst brief](docs/research/analyst-brief.md), [coordinator workflow](docs/research/coordinator-workflow.md) and [older notebook](notebooks/clean_rerun.ipynb) describe those workflows.

**The original strict-format collection has 780 verified terminal outcomes: 666 completed analyses and 114 response-format failures**, with no unresolved infrastructure interruptions after four separately preserved infrastructure recoveries. All 114 format failures contained prose followed by one otherwise valid JSON action. The user authorized a [format-only follow-up](docs/research/format-only-recovery.md) with at most five continuation rounds per failed case; original completed cases and strict-interface outcomes remain unchanged. The follow-up has a separate [implementation review](docs/research/format-recovery-review.md), notebook and strict/assisted exports. Completion means a final agent report, not established analytical correctness. The [full post-run audit](docs/research/full-results-audit-003.md) now covers all 780 final analyses and the original publications; the [398-case audit](docs/research/capability-progress-002.md) is historical. All 13 references passed the original computational admission, but the new source audit identifies chromosome-restricted deposited counts in GSE96566 and HTSeq counters in two inputs. The deeper reanalysis also identifies reversed raw/normalized deposit naming and a staging error in GSE240483. Controlled correction and source-specific limitations are documented in the [comprehensive results](docs/research/comprehensive-results.md); frozen outcomes remain intact. Repeats are aggregated within study, studies within domain, and domains equally; Wenric stays separate.

**The format-assisted follow-up is complete: 780/780 final agent reports.** All 114 format failures recovered: 108 in round 1 and six in round 2 (120 rounds total). No format failures, turn-limit failures or unresolved interruptions remain in the assisted selection. The original 666 completed cases were not rerun. The [completion record](registry/format-recovery-completion-001.json) binds the verified selection, preserved baseline and [original executed notebook](notebooks/archive/agentic_de_format_recovery.executed.v1.ipynb). The [walkthrough verification](registry/notebook-walkthrough-001.json) records the later explanatory revision and checks that the scientific results are unchanged. These completion counts do not replace the separate quality endpoints or constitute a claim that every analysis is scientifically correct.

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
| `analysis/`, `scripts/` | Separate post-run audit utilities; preparation, execution, replay and optional coordinator commands |
| `notebooks/` | Two comprehensive reliability/publication notebooks, replay versions and historical workflows |
| `tests/` | Software fixtures; never scientific observations |
| `data/`, `runs/`, `results/`, `figures/` | Local immutable inputs/runs and derived outputs, excluded from Git |

GitHub [main](https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark/tree/main) hosts this project; [archive](https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark/tree/archive) preserves the old explorations; [analyst-request](https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark/tree/analyst-request) retains the optional standalone analyst toolkit. Earlier handoff readiness and publication records apply to their recorded commits, not to this revised capability protocol. Historical model outputs are never reused as fresh evaluation evidence.
