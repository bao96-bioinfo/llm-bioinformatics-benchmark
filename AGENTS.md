# Standing project requirements

The user confirmed this priority on 28 October 2026: **this is an agentic AI paper. Its primary contribution is demonstrating and measuring agents' ability to perform high-quality differential-expression analysis. Reanalysis of published studies supplies the empirical demonstrations of that capability.**

- Organize the research question, manuscript and main figures around agent capability: correct analytical decisions, executed and reproducible analyses, faithful reporting, reliability across studies, and the effect of guidance and model effort.
- Use broad biological coverage within bulk RNA-seq differential-expression analysis. The studies are varied evaluation settings; disease-specific discoveries are not the central contribution. Wet-lab experiments are outside the available scope.
- Show actual agent work from inputs and metadata through code execution, results and conclusions. Distinguish complete-analysis performance from component-audit scores.
- Use published-study reanalyses as evidence for the AI claim. Compare agent outputs with checked computational references and separately with published findings. Differences from a paper or a particular reference pipeline are not automatically scientific errors.
- Treat instruction comparisons, controlled challenges and verification interventions as explanations of agent capability and its limits. Human-review administration is supporting infrastructure, not the research objective.
- Let fresh results determine the strength and scope of claims. Do not assume success, select only favorable demonstrations, reuse historical model outputs as new evidence, or label a scripted reference as measured human performance.
- Keep all new plans, scripts, notebooks and artifacts in `ai4de`. Preserve original exploratory work in the archive.
- Keep scientific framing distinct from implementation status. Changes to review gates or experiment arms must be explicitly documented and implemented; do not imply that approvals, agent runs or results exist before they do.
