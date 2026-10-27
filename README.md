# ai4de

Agentic AI research using supervised re-analysis of published differential-expression claims to evaluate scientific reasoning, execution, reporting, and the need for expert supervision across diverse biological areas.

The current task is a **clean rerun**, as requested by the user on 27 October 2026. The [clean-rerun design](docs/superpowers/specs/2026-10-27-clean-rerun-design.md) proposes the selected situations, crossed dataset/test evaluation, nine requested model/effort configurations, manuscript panels and an end-to-end notebook. The [situation inventory](docs/research/clean-rerun-situation-inventory.md) accounts for all 18 historical families and 127 prompt groups; historical model outputs and scores will not be reused as new evidence.

The broader [research design](docs/superpowers/specs/2026-10-27-ai4de-research-design.md) supplies the AI-centered, multi-domain scope and supervised-workflow direction. The earlier [roadmap](docs/superpowers/plans/2026-10-27-ai4de-roadmap.md) and [Phase 1 plan](docs/superpowers/plans/2026-10-27-phase-1-evidence-and-pilot-foundation.md) are retained as planning history; their historical-result reuse step is superseded by the clean-rerun instruction.

## Agreed direction

- Use this directory as a separate Git repository for all new plans, scripts, analyses, and project documentation.
- Center the paper on agentic AI capabilities, reliability, and supervision. Biological studies provide diverse evaluation tasks; a disease-specific biological discovery is not the central contribution.
- Seek breadth across biological areas and detailed evaluation within those areas. Do not concentrate the main application on breast cancer or another single disease.
- Keep the analytical task family fixed to bulk RNA-seq differential-expression analysis while sampling diverse biological domains. The user selected this scope on 27 October 2026.
- Study a supervised workflow in which an agent proposes and performs analyses and an expert checks consequential scientific decisions.
- Preserve the agent's initial decisions, human corrections, and final results separately.
- Generate fresh model outputs for `gpt-6.1-sol` and `claude-opus-5-5`, each at `low`, `medium`, and `xhigh` effort, and Gemini 4 Argon at `low`, `medium`, and `high`. Use the `agy` CLI for Gemini, as explicitly requested by the user. Use previous explorations to identify situations, not to populate new result tables or figures.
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

The design supplies the working domain allocation, organism coverage, comparisons, and pilot size. The requested model/effort configurations are specified in the clean-rerun design. Exact accessions, named reviewers, compatible software versions, verified model execution access, the main-study sample size, and the target journal remain to be established at the relevant milestones. Broad biological coverage within differential-expression analysis is agreed; expansion to other analytical task types is outside the current scope.

A focused disease-specific application is outside the agreed direction. Independent cohorts may be used where they serve a defined agent-evaluation question, but biological replication is not the organizing objective of the paper. The research design guides implementation; its acceptance does not imply that experiments or independent human reviews have already been performed.
