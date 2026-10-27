# ai4de

Agentic AI research using supervised re-analysis of published differential-expression claims to evaluate scientific reasoning, execution, reporting, and the need for expert supervision across diverse biological areas.

The project is in research-design discussion. The [research design proposal](docs/superpowers/specs/2026-10-27-ai4de-research-design.md) records the agreed direction and the proposed experimental protocol. It is not yet approved for implementation.

## Agreed direction

- Use this directory as a separate Git repository for all new plans, scripts, analyses, and project documentation.
- Center the paper on agentic AI capabilities, reliability, and supervision. Biological studies provide diverse evaluation tasks; a disease-specific biological discovery is not the central contribution.
- Seek breadth across biological areas and detailed evaluation within those areas. Do not concentrate the main application on breast cancer or another single disease.
- Keep the analytical task family fixed to bulk RNA-seq differential-expression analysis while sampling diverse biological domains. The user selected this scope on 27 October 2026.
- Study a supervised workflow in which an agent proposes and performs analyses and an expert checks consequential scientific decisions.
- Preserve the agent's initial decisions, human corrections, and final results separately.
- Develop a contribution distinct from ODDA through rigorous evaluation of published-claim assessments and the supervision they require.
- Work computationally with public data. New wet-lab experiments are unavailable.
- An independent analyst can potentially be arranged; the reviewer, review workload, and allocation of responsibilities remain to be agreed.
- The user reports no practical limits on independent analyst time or model/API spending for the initial pilot. Study size should follow the evidence needed, with actual effort and costs measured.

## Source material

[Original research plan draft](docs/references/Research_Plan_Draft.docx) is a byte-for-byte copy of the supplied draft. It records the initial proposal, not an approved protocol.

The earlier `llm-bioinformatics-benchmark` repository supplies exploratory evidence and methodological lessons. It has a separate Git history; its experiments are not new validation results for ai4de.

Related work includes [ODDA](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1014822), [GenoTEX](https://arxiv.org/abs/2406.15341), [BioAgent Bench](https://arxiv.org/abs/2601.21800), and [OmicsBench](https://arxiv.org/abs/2610.21074). ODDA already documents human guidance, provenance, and result discrepancies. The other benchmarks address gene-expression analysis, perturbation robustness, and multi-turn agent evaluation with feedback. Breadth alone does not establish a distinct contribution; a fuller comparison remains part of the research design.

## Decisions still open

The exact domain allocation, organism coverage, sampling frame, expert-review protocol, supervision comparisons, primary outcomes, statistical criteria, model configurations, and target journal are proposed or left open in the design document. Broad biological coverage within differential-expression analysis is agreed; expansion to other analytical task types is outside the current scope.

A focused disease-specific application is outside the agreed direction. Independent cohorts may be used where they serve a defined agent-evaluation question, but biological replication is not the organizing objective of the paper. Controlled comparisons of agent assistance and transfer to held-out biological areas are proposals under discussion, not an approved experimental protocol.
