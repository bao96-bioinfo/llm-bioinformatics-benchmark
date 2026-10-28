# Capability release review and verification

The primary capability implementation received one fresh read-only whole-change review of `16a7cb5..dd197c0`, followed by one regression-tested fix pass in `8a76bdd`. The reviewer found three Important issues, no Critical issues and no deferred Minor issues. This was an automated software review, not independent scientific adjudication or human benchmarking.

| Finding | Correction and evidence |
|---|---|
| Updated packet hashes could conceal stale reference inputs/settings | Admission now validates retained pre-execution input/script hashes, original successful reference/starter/check receipts, and the completion-time candidate-packet digest. All 13 real candidates pass against their original records. No historical evidence was regenerated. |
| A valid deterministic rerun could produce identical bytes and lose output lineage | Execution records both content and filesystem write metadata. Identical rewritten results can be associated with the final executed code; untouched pre-existing outputs still cannot qualify. This is filesystem provenance, not semantic certification of the analysis code. |
| Empty or truncated episode initialization could crash the batch summary | With no completion record, the frozen schedule supplies identity and the attempt becomes an explicit interrupted hold. Existing files are preserved. Missing/corrupt identity alongside a completion record still fails validation. |

Each regression failed before its fix and passed afterward. The full suite passed **134 tests**. The exact primary notebook replayed **17 code cells**, and the historical notebook **48 code cells**, sequentially with model/Docker execution disabled. This verifies cell execution in the installed interpreter, not Jupyter server startup. A temporary, clearly labeled software-fixture image was inspected for layout; no fixture plot is a scientific result or manuscript figure. Empirical figure inspection remains pending actual runs.

The frozen local release is `data/capability/release-001`: 13 studies, 26 paired cases and 780 randomized episodes. The case inputs match between instruction arms. There are three new studies in each of four domains; Wenric is separate. Eleven prespecified publication targets are in the fitted reference family. GSE96566 Nppb remains filtered out and unassessed. The [release record](../../registry/capability-release.json) and [verification record](../../registry/verification/capability-2026-10-28.json) retain hashes and scope.

## Decisions and review scope

- The user approved computational-reference evaluation with optional analyst recruitment. Legacy review gates remain intact for their original protocols. The cost is a narrower claim: no independent human baseline or general scientific-validity certification.
- Implementation used the existing `ai4de` feature branch because retained evidence includes absolute local paths. No concurrent implementation writer was used. This preserves provenance paths but provides branch isolation rather than a second filesystem checkout.
- The Nppb target was retained when its six staged counts proved zero. Substituting a favorable gene would change the prospective comparison. Its publication direction remains unassessed and its source/identity warrants investigation before any publication-specific conclusion.
- Notebook tables use the installed standard-library/IPython dependencies. Replay exposed an undeclared pandas import, which was removed. Presentation is simpler; complete records remain available in notebook variables and saved JSON.
- The reviewer did not test live provider/Docker access. The authenticated terminal must perform fresh access checks and the actual revised analysis path. Historical engineering records do not certify this code version; operational failures may still emerge.
- The reviewer could not assess empirical performance or final empirical figure quality because no scientific episodes exist yet. Manuscript conclusions and final figure inspection must await those outputs.
- General scientific validity, arbitrary prose semantics and human superiority were outside the approved automated endpoint. Broader claims require additional evidence.
- Independent source/publication adjudication remains unresolved and optional. Curated claims and source limitations are retained; no publication-error conclusion is supported.
- The self-service analyst implementation was superseded before implementation. The optional historical toolkit retains its previous coordinator workflow; completing that administration is not a prerequisite for the new primary experiment.

There are no deferred code-review findings. Actual execution and inspection of resulting empirical outputs remain the next project step. See the [run guide](running-capability-evaluation.md).
