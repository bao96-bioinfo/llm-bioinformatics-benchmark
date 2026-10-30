# Intuitive notebook walkthrough plan

> **For agentic workers:** Use superpowers:executing-plans for this authorized presentation rewrite. Do not change frozen scientific code, prompts, attempts, scores or figure values.

**Goal:** Rewrite the notebook the user opened (`agentic_de_format_recovery.executed.ipynb`) so a reader can understand the experiment, reference, criteria, examples, denominators and axes without reading implementation code.

**Spec:** The user's request: use connected, step-by-step prose like “we perform… we compare… if… we calculate… the x-axis… the y-axis…” for every panel and the full notebook. Correct the illustrative premise: references came from scripted DESeq2 computation and computational checks, without completed independent human approval or an LLM-generated reference answer.

**Architecture:** Rewrite the notebook builder and regenerate its replay and executed notebooks. Put explanatory text before evidence/plots, expose readable tables derived from existing scores, retain exact raw prompts/transcripts in expandable sections, and preserve old notebook snapshots. The six plotted panels and their source summaries remain unchanged.

## Constraints and review focus

- One episode is a full study × prompt × configuration × repeat analysis; rates are not fractions of genes.
- Panel B uses specific instructions only and full-table numerical agreement, identical tested IDs, declared samples and contrast; tolerance is `math.isclose(rel_tol=.005, abs_tol=1e-6)` plus exact missingness/decision rules.
- Panel C compares structured claims against the agent's own results; summary/justification presence is checked, not unrestricted prose truth.
- E/F combine execution, reporting and reference agreement; E is specific only. D measures percentage-point differences in reference agreement, paired by repeat.
- Explain study/domain weighting and bootstrap intervals. Main 12-study panel cells have 60 runs per configuration/prompt; Wenric is separate.
- F uses selected-segment elapsed time after recovery; do not imply total cost or a controlled effort-to-speed comparison.
- Preserve the user's current notebook metadata and archive the previous committed executed snapshot. Only notebook metadata differs in the current working file; cell sources and outputs match the committed version.

### Task 1: Evidence and preservation

- [x] Read scorer, plotter, aggregation, decision/tolerance rules and reference admission code; inspect actual reference and prompt records.
- [x] Back up the current user-opened notebook; archive the committed v1 snapshot without changing original score artifacts.

### Task 2: Rewrite the complete walkthrough

- [x] Explain research question, inputs, reference workflow/checks, prompt arms, format-assistance distinction and 780-run design.
- [x] Show a real case from inputs and exact prompts through execution to gene-level reference/report comparisons; label illustrative examples explicitly.
- [x] Add plain-language definitions and examples for all checks, then a detailed A–F narrative with scoring rule, numerator/denominator, axes/symbols, actual-value table and interpretation limits beside each unchanged plot.
- [x] Keep advanced provenance and raw JSON at the end or in expandable sections; make the selected case and strict/assisted controls easy to find.

### Task 3: Verify and publish

- [x] Regenerate and replay the entire notebook without model calls, Docker execution or rescoring; preserve the user's kernel metadata.
- [x] Verify output tables agree with saved aggregates, rendered PNGs match immutable originals, and release/score hashes remain unchanged. Check visual notebook rendering or representative layout artifacts.
- [x] Obtain one fresh read-only review of explanatory accuracy against the actual checker/plotter; resolve material issues and replay as needed.
- [x] Prepare updated notebooks and a versioned verification record for publication with this revision; link the notebook and briefly explain what changed to the user.

Prose and display-only changes receive notebook replay and real-data assertions rather than unit tests that mirror the wording. No new scientific endpoint or statistical algorithm is introduced.

Verification: all four strict/assisted × main/Wenric views executed 18 code cells without errors; all 24 displayed PNGs match their original exports byte-for-byte. Frozen release, software, prompts, recovery policy, selections, scores and summaries passed their existing hash checks. The separate review found no material issue; its minor request to clarify extra feature claims and numerical tolerance in panel C was implemented before final replay. See `registry/notebook-walkthrough-001.json` for the versioned record and the distinction between cell replay and full Jupyter GUI testing.
