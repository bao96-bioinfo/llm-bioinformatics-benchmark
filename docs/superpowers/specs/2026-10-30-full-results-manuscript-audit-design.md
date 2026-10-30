# Full results and manuscript comparison audit

The user approved the full 780-run results audit and added a comparison of final agent outputs with the original manuscripts, including investigation of disagreements and retrieval of original DEG code when available. This is an agentic-AI study; the papers provide diverse reanalysis tasks.

## Scope and approach

Use the saved strict and format-assisted selections without new model calls, prompt changes or best-run selection. Inspect numerical results, execution evidence, structured reporting and analytical choices. Preserve all original scores and report this explicitly as a post-run audit.

Compare three distinct objects: the paper's published results, the paper's code/method specification, and each agent's actual saved table and final report. The project's standardized DESeq2 reference is a fourth comparison object; it is neither biological truth nor an exact implementation of every paper's methods.

Prefer a matched comparison of cohort, contrast, feature identifiers and reported quantity. A simple mismatch against the standardized reference cannot locate an error. Exhaustively compare available, correctly matched published result tables; retain the prespecified gene-direction examples separately. Any expanded claim selection is post hoc and explicitly labelled. If only named genes or figures are available, report that limited coverage instead of implying a full-paper reproduction.

Possible explanations are agent implementation/reporting error, benchmark data staging/annotation error, cohort or estimand mismatch, methodological/version/threshold differences, possible original-analysis inconsistency, and unresolved evidence. More than one explanation can apply. Do not assert an original-paper error solely from disagreement. Such an attribution needs a demonstrable internal inconsistency or reproducible failure under matched inputs and methods; otherwise retain a candidate issue or unresolved label.

## Evidence and deliverables

1. A deterministic audit of all 780 identities and selected artifacts, with run-level discrepancy details, descriptive gene-level similarity, original score flags and evidence-backed interpretation categories. Arithmetic/invariant checks and code-evidence observations are distinguished from independent expert judgment.
2. Thirteen source dossiers covering paper/GEO identity, exact comparison, original method/version/filter/design/threshold, code and table availability, retrieved file hashes, searches performed, and unresolved source questions.
3. Comparison tables for all available comparable published results, plus the original prespecified claims, with missing/unassessed cases retained. Agent table values and final-report values remain distinct.
4. A readable report and executed notebook, with individual figure panels and explicit denominators, evidence links and limitations. Correct cumulative timing is descriptive and separate from the historical selected-segment time.

All new work stays in `ai4de`. Frozen `src/ai4de`, prompts, release data, model attempts and original exports are read-only. New audit utilities go under `analysis/` and `scripts/`; outputs use a new `results/capability/audit-003` directory. Preserve the user's open recovery notebook; create a new audit notebook. Public paper/code downloads may be stored locally with source URLs and hashes. Do not contact authors or send messages externally without explicit authorization.

## Source dossier interface

Each `registry/manuscript_audit/GSE*.json` contains `study_id`, `paper` (title/doi/url), `comparison` (numerator/denominator/samples/compatibility), `original_method` (method/version/design/filter/threshold/annotation, with unknown values explicit), `code` (status/url/ref/local_paths/relevance), `result_tables` (local_path/source_url/format/id_column/effect_column/p_column/q_column/direction/comparison_compatibility and mapping notes), `claims` (gene/feature_id/direction/source_location/selection/assay/contrast), `sources` (URL/local path/hash/what it establishes), `search_log`, `discrepancies`, and `limitations`. Unknown and inaccessible are different from absent. Claims and findings cite primary evidence and do not infer misconduct.

The implementation may settle routine parsing, display and file organization choices. It may not silently alter numerical scoring or upgrade uncertain scientific interpretations to established errors.
