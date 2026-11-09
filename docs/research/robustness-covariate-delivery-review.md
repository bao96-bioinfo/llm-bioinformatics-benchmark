# Robustness extension delivery review

The 396 scheduled identities completed on 9 November 2026: 364 strict reports and 32 reports completed with format-only assistance. No terminal format failures, turn limits, interruptions or unfinished cases remain. Thirty cases used one format round and two used two. The original 83 completed reports, 12 saved opening histories, sealed prompts and execution/scoring source were verified unchanged. The sole reporter sent its terminal notice and exited.

## Scientific evidence and interpretation

The immutable automatic assessment is `results/robustness/covariate-assessment-001/assessment.json.gz`. A separate review agent inspected source inputs and recorded initial findings before reading prior interpretations, then reviewed all 396 cases and all 132 covariate audits. Its final evidence is `results/robustness/covariate-independent-review-001/`. Model identities were visible. These are AI review results, not measured human performance or a blinded adjudication.

The automatic execution checker recognized 394 tables. Two successful repair-script entry points also have exact final program/table hashes in their saved execution receipts. Their independently verified execution and downstream numerical comparisons are displayed in separate `reviewed_*` fields. The original 394 execution and 10 report-check passes remain unchanged.

Twelve review-only filtering/orientation fits and four additional order-specific fits, together with the existing qualification fits, exactly reproduce all 396 saved primary tables once the executed choices and input ordering are matched. None replaces an original agent output. Both specific arms preserve the same 31-DEG set; general requests yield 24–38 DEGs. The independent review identifies two localized errors: four omitted supplied annotations in one report and one incorrect secondary-design estimability statement. Both primary numerical fits remain correct. Missing-value decision conventions, omitted structured effects, rounding and source/annotation parser conventions remain separately recorded.

This is one repeat per condition/model/instruction on one paired dataset. The old and new arms have different collection times. The results do not estimate within-condition repeatability, prove prompt-only causality, or establish a universal model ranking or benefit from covariate review.

## Final software and notebook review

A fresh delivery reviewer inspected the code, numerical summaries, evidence bindings and rendered notebook. Three findings were resolved:

1. The final independent-review file uses a `rows` collection; the proposed reader expected `decisions`. A regression reproduced the failure. The reader now accepts exactly one of these explicit schemas and rejects ambiguous, incomplete or duplicate case sets. Finalized review evidence was not rewritten.
2. The proposed reversal explanation claimed that some agents only extracted a reversed contrast. The actual controlled evidence reproduces all 18 C21 outputs with reverse-reference refitting. The narrative now states that result, separates additional general-workflow changes and gives the fixed-workflow maximum effect and adjusted-p differences.
3. Indented multiline Markdown rendered explanatory prose as code blocks. A rendering regression reproduced the defect; the builder now removes incidental string indentation while preserving intended Markdown structure.

All **56 targeted robustness tests passed** after these changes. Final Notebook 01 has 122 cells, including six additional robustness figure cells. Every code cell executed and no cell returned an error. All 88 original source cells remain, apart from the authorized sentence updating the stopped experiment's status. The six final PNGs were visually inspected for complete labels, readable values and legends, and correct colour scales. Notebook 02 retains its earlier exact hash. The delivery reviewer reported no outstanding findings.

## Implementation decisions

- Work continued in the explicitly requested `ai4de` checkout on its isolated feature branch; unrelated pre-existing changes were left untouched.
- The new prompt lives in a subdirectory so the historical top-level prompt seal remains intact. The stopped experiment's original metadata and inputs were preserved rather than replaced with the newer three-study metadata.
- Existing executed qualification was reused for the unchanged executor. New scheduling behavior had its own tests and review; no duplicate model-based engineering checks or opening-history calls were added.
- The final assessment directory is versioned as `covariate-assessment-001`. Review calculations and reviewed interpretations have separate locations and do not alter frozen scoring.
- The reviewed view adds only the two evidence-verified wrapper comparisons and explicit review fields. It does not convert ambiguous reporting conventions into a new blanket pass rate.
- The frozen source-first review contains an incorrect date in its header. Its reviewer recorded an evidence-backed timestamp correction separately, preserving the original file and hash.

The final registry, `registry/robustness-covariate-completion-001.json`, binds all identities, source evidence, review, figures, notebook and original archive. There are no deferred review findings. Earlier registry files retain the historical state of their own releases.
