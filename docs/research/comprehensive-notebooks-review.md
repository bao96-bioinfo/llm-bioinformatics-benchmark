# Comprehensive notebook release review — 30 October 2026

**Follow-up completed:** the user subsequently supplied GSE96566 Table S2. Its source comparison, controlled reconstructions and updated notebooks have a separate [review and verification record](gse96566-table-s2-review.md). The source-input request at the end of this original review is resolved.

## Original release review, before Table S2 was supplied

Two fresh agent reviewers examined scientific evidence/code and notebook presentation/reproducibility separately. These are computational and code reviews, not independent human-analyst approvals.

The scientific reviewer independently verified the GSE240483 cellwise normalization identity, the GSE200616 36,381-test pooled BH and exact 1,320-gene selection, full published families/missing-value patterns/DEG sets for GSE218522 and GSE322686, and equality between the actual GSE194273 author-block exports and the controlled wrapper. Source, script and execution-input hashes were checked. The reviewer found no material scientific blocker within that scope; conditional family reconstruction, inferred author procedure and unavailable endpoints remain explicitly labeled. Not every diagnostic R fit was independently rerun by the reviewer.

The notebook reviewer replayed the publication notebook in an isolated directory containing only its portable JSON and 14 PNG files: 79 code cells executed with zero errors. The reviewer verified preservation of the original reliability content and six figures; 780 cases; diagnoses on all 293 changed-value/family cases across both cohorts; and the failure, arithmetic, sample, saved-object and reporting counts.

Three findings were resolved before release:

1. New reliability figures were saved but not embedded because the plotting backend was noninteractive. The notebook now explicitly displays saved PNGs. Fresh execution verifies ten embedded figures, including all four additions.
2. A generic GSE96566 research-note command incorrectly suggested a nonexistent DE fit. Its generator now directs readers to the source-coverage audit; the registry commands were already correct.
3. Percentage annotation, compressed numerical prose and dense source-method tables were clarified. Every paper now begins with a plain-language explanation of its comparison and diagnostic question.

Fresh final checks: **199 tests passed**; both notebooks executed without cell errors; all 780 identities, selected outcome hashes and code/result hashes were verified; 1,560 repeat pairs have the expected 156 groups of ten; the frozen release validates; original six PNG outputs are byte-identical; the user's folded control cell is preserved. The formal receipt is [comprehensive-notebooks-verification-001.json](../../registry/comprehensive-notebooks-verification-001.json).

One source input is requested from the user: original GSE96566 Supplemental Table S2. Public downloads from this session are blocked and browser access is unavailable. The completed study section establishes the chromosome-8-only processed-matrix defect; it does not invent the unavailable genome-wide publication comparison. No author contact or new evaluation-model call was made.

Whitespace checking preserves two byte-exact provenance artifacts: the extracted author analytical block and the historical-package compatibility patch. Their upstream whitespace is retained rather than changing the recorded source hashes; other staged files pass the whitespace check.
