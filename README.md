# ai4de

Agentic AI research using supervised re-analysis of published differential-expression claims to evaluate scientific reasoning, execution, reporting, and the need for expert supervision across diverse biological areas.

The current task is a **clean rerun**, as requested by the user on 27 October 2026. The [clean-rerun design](docs/superpowers/specs/2026-10-27-clean-rerun-design.md) defines the selected situations, crossed dataset/test evaluation, six active GPT/Claude model/effort configurations and manuscript panels. Gemini is deferred by the user's latest instruction. The [replay notebook](notebooks/clean_rerun.ipynb) and Python implementation now expose the procedure. The [situation inventory](docs/research/clean-rerun-situation-inventory.md) accounts for all 18 historical families and 127 prompt groups; historical model outputs and scores are not reused as new evidence.

## Start here

- [Full procedure notebook](notebooks/clean_rerun.ipynb): prompts, fresh-data provenance, model access, public-output inspection, scoring, study-level aggregation and one plotting cell per panel. Model calls are disabled by default.
- [Current implementation and scientific readiness](docs/research/implementation-status.md): distinguishes working software, access checks and outstanding experiments.
- [Run instructions](docs/research/running-the-rerun.md), [independent analyst handoff](docs/research/independent-analyst-handoff.md) and [scoring rubric](docs/research/scoring-rubric.md).
- [Six-panel layout preview](docs/figures/planned_panel_layout.png): **contains no experimental results**.
- [Adding models and providers](docs/research/adding-models.md): configuration-driven schedules, summaries and plots, with an adapter registration point for new access routes.

From this directory, use `.venv/bin/python scripts/ai4de.py status` and `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v`. The source package is under `src/ai4de/`; configuration, prompts, scripts, study registry and notebook have separate directories. Raw data and model outputs are manifest-managed and excluded from Git.

**Model-evaluation results are not available yet.** The fresh Wenric reference and starter fits passed computational checks in the pinned container: 44 samples, 22 pairs and 18,955 tested genes. The [review package](docs/research/independent-analyst-handoff.md) is ready for an independent analyst. Sixteen conditions are eligible for this worked example; two testing-family conditions were excluded before model calls. The six active configurations previously responded to terminal access checks; a matching preflight must be refreshed after the revised protocol is frozen. Twelve new studies still need prospective enrollment. The broader expert-supervision experiment is a subsequent phase.

The broader [research design](docs/superpowers/specs/2026-10-27-ai4de-research-design.md) supplies the AI-centered, multi-domain scope and supervised-workflow direction. The earlier [roadmap](docs/superpowers/plans/2026-10-27-ai4de-roadmap.md) and [Phase 1 plan](docs/superpowers/plans/2026-10-27-phase-1-evidence-and-pilot-foundation.md) are retained as planning history; their historical-result reuse step is superseded by the clean-rerun instruction.

## Agreed direction

- Use this directory as a separate Git repository for all new plans, scripts, analyses, and project documentation.
- Center the paper on agentic AI capabilities, reliability, and supervision. Biological studies provide diverse evaluation tasks; a disease-specific biological discovery is not the central contribution.
- Seek breadth across biological areas and detailed evaluation within those areas. Do not concentrate the main application on breast cancer or another single disease.
- Keep the analytical task family fixed to bulk RNA-seq differential-expression analysis while sampling diverse biological domains. The user selected this scope on 27 October 2026.
- Study a supervised workflow in which an agent proposes and performs analyses and an expert checks consequential scientific decisions.
- Preserve the agent's initial decisions, human corrections, and final results separately.
- Generate fresh model outputs for `gpt-6.1-sol` and `claude-opus-5-5`, each at `low`, `medium`, and `xhigh` effort. Defer Gemini for now, retaining its agy adapter and low/medium/high profiles. Allow future model/provider additions through configuration and adapters without reorganizing analyses or the notebook. Use previous explorations to identify situations, not to populate new result tables or figures.
- Provide a Jupyter notebook showing prompts, public model outputs, scoring, summaries, and plotting code for every individual figure panel.
- Develop a contribution distinct from ODDA through rigorous evaluation of published-claim assessments and the supervision they require.
- Work computationally with public data. New wet-lab experiments are unavailable.
- An independent analyst can potentially be arranged; the reviewer, review workload, and allocation of responsibilities remain to be agreed.
- The user reports no practical limits on independent analyst time or model/API spending for the initial pilot. Study size should follow the evidence needed, with actual effort and costs measured.

## Source material

[Original research plan draft](docs/references/Research_Plan_Draft.docx) is a byte-for-byte copy of the supplied draft. It records the initial proposal, not an approved protocol.

The earlier `llm-bioinformatics-benchmark` repository supplies exploratory evidence and methodological lessons. It has a separate Git history; its experiments are not new validation results for ai4de.

Related work includes [ODDA](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1014822), [GenoTEX](https://arxiv.org/abs/2406.15341), [BioAgent Bench](https://arxiv.org/abs/2601.21800), and [OmicsBench](https://arxiv.org/abs/2610.21074). ODDA already documents human guidance, provenance, and result discrepancies. The other benchmarks address gene-expression analysis, perturbation robustness, and multi-turn agent evaluation with feedback. Breadth alone does not establish a distinct contribution; a fuller comparison remains part of the research design.

## Decisions still open

The design supplies the working domain allocation, organism coverage, comparisons, and pilot size. The requested model/effort configurations are specified in the clean-rerun design. New-study accessions, named reviewers, final model-interface verification, the main-study sample size, and the target journal remain to be established at the relevant milestones. The Wenric runtime is pinned and computationally verified. Broad biological coverage within differential-expression analysis is agreed; expansion to other analytical task types is outside the current scope.

A focused disease-specific application is outside the agreed direction. Independent cohorts may be used where they serve a defined agent-evaluation question, but biological replication is not the organizing objective of the paper. The research design guides implementation; its acceptance does not imply that experiments or independent human reviews have already been performed.
