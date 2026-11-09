# Software review before the covariate robustness extension

Reviewed on 9 November 2026 by separate builder/code-review agents. This is software verification, not the pending independent scientific investigation of the completed experiment.

- The design check found that a top-level prompt file would invalidate the inherited capability seal. The new prompt was placed in `prompts/robustness_covariate/`; both inherited and extension execution seals validate.
- The prelaunch review confirmed byte-matched public inputs, private gene maps, saved history prefixes, 132 disjoint new identities and preservation of the original 83 result hashes. No frozen scientific source was edited.
- Three supervisor defects were reproduced and fixed before sealing the new arm: volatile timestamps in immutable completion receipts, missing custom output roots in orphan checks, and insufficient verification of finalized state/transcript evidence. The reviewer verified the fix pass, including a complete coordinator reentry and derived 32-action turn limits.
- The assessment review confirmed matched controls by instruction/model/repeat, private decoding and direction alignment, coverage/missing/zero handling, and valid-executed-table gating. It found two defects: malformed audit JSON could abort an export, and pending review placeholders could pass the notebook gate. Both were fixed and independently rechecked.
- Final targeted regression run: **55 tests passed**. This includes historical robustness tests, new execution/restart checks, mixed valid/missing/invalid export outcomes, review-file integrity, generated notebook-cell compilation and rendering of all six proposed panels with engineering fixtures. No synthetic fixture is scientific evidence.

The original run resumed using its unchanged executor and qualification. The extension uses the same executor and inherited executed reference/arithmetic/history evidence, plus the new release/scheduler regression checks. Access is checked before each supervisor's scientific work. No duplicate opening histories or engineering model calls were made for this extension.

At software handoff, original evaluations were active; the covariate coordinator was waiting for that schedule to finish. Both numerical assessment and scientific review must still run against the completed 396 outcomes before the final notebook is delivered.
