# Comprehensive reliability and manuscript reanalysis notebooks

The user requests two final, comprehensive notebooks and explicitly asks to proceed without step-by-step prompting. The existing reliability walkthrough is well received. Extend it with causes for every failed/disagreeing case and scientific assessment of ordinary requests beyond reference matching. Create a second notebook with one section for each of the 13 papers, using original data/code and targeted computations to reach evidence-based conclusions about agreement and disagreement.

## Approach

Use saved agent outputs, primary sources and isolated diagnostic fits. Retain the original scores and add separately labelled analyses. The previous source audit is a starting point, not the end of the investigation. For each paper, inspect its actual count family, sample selection, original statistical procedure and published results; execute retrieved author code when its data/dependencies can be reconstructed, otherwise implement a clearly labelled reconstruction of the reported procedure and test identifiable sources of disagreement. A result-derived gene universe is a conditional reconstruction, not proof of the original upstream filtering.

The chosen route combines full per-run quantitative assessment with per-paper computational investigations. Merely expanding prose leaves the requested causes unresolved; replacing all prior results with corrected reruns would lose the evaluation's provenance. New model calls and silently changing frozen outputs are unnecessary. User input is needed only for genuinely unavailable information or consequential study-scope decisions that computation cannot settle.

## Deliverables

1. Extend `notebooks/agentic_de_format_recovery.executed.ipynb` and its clean source/builder. Preserve its existing explanations, panels and user folding preference. Add a searchable ledger for all 780 cases; diagnose every strict/assisted failure or disagreement; assess ordinary analyses using sample/contrast/design evidence, numerical integrity, effect concordance, DEG overlap and repeatability on explicit shared/union gene universes. Exact-reference agreement is a component, not a universal definition of correctness. Include concrete case walkthroughs and model/effort/study summaries with denominators.
2. Create `notebooks/published_manuscript_reanalysis.ipynb` and `.executed.ipynb`, one substantive section for each paper. Each section states the source question/contrast, source data/code, what the agent did, numerical overlaps/differences, diagnostic fits/checks, and a final case-specific explanation. Tables and figures retain selected-table limitations and nonassessable genes. A compact author-facing synthesis states what the evidence contributes to the agentic-AI manuscript.
3. Save diagnostic scripts, source/code revisions, parameter manifests, execution logs, numerical results and a portable summary. All work remains in ai4de. Investigators own disjoint study folders; root owns shared reliability/notebook integration.

## Constraints and judgments

- Preserve frozen `src/ai4de`, prompts, release, selections, attempts and original scores. New analysis lives outside the frozen package.
- Back up the current recovery notebook before the authorized extension; retain its user-modified source-hidden setting.
- Missing values, unavailable source results and unsupported identifiers are not zeros or agreement. Detect incompatible contrasts explicitly.
- Historical original code, reconstructed published methods, standardized reference and actual agent outputs are distinct comparisons.
- Quantify a cause by changing a specified factor while holding others fixed where feasible. Correlation alone cannot establish cause.
- Do not call a manuscript computation wrong solely because its answer differs. When direct checks establish a mistake, identify it precisely; otherwise give the concrete explanation or remaining missing item rather than a generic disclaimer.
- Public retrieval is authorized; no author contact or external messaging is authorized. If indispensable private material is needed, ask for that exact input while continuing independent work.
- Keep the contribution centered on agentic AI capability across biological tasks.
