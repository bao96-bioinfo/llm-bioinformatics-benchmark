# Historical situation inventory for the clean rerun

This inventory records experimental situations only. Historical model responses, scores and diagnoses are not imported into the new evaluation.

Source: `llm-bioinformatics-benchmark/shortcut_diagnosis_summary_en.ipynb`, embedded `PROMPT_GROUPS` definitions.

Source SHA-256: `500531f79b7378c0413604537297359def7850f8c9027fe438491dfee99f0b45`.

Coverage: 127 prompt groups across 18 source families. These counts describe the inspected situation inventory, not new model runs.

Protocol: [clean-rerun design](../superpowers/specs/2026-10-27-clean-rerun-design.md).

## Original benchmark

Proposed destination: A/B plus supplementary controls. Retain neutral task/design controls; separate masking, context, wording and row-order effects rather than combining interventions.

| Situation ID | Original situation title |
|---|---|
| `main::loose__original` | loose / original |
| `main::loose__id_mask` | loose / id_mask |
| `main::loose__context_scrub` | loose / context_scrub |
| `main::loose__metadata_scrub` | loose / metadata_scrub |
| `main::loose__paraphrase` | loose / paraphrase |
| `main::loose__id_permute` | loose / id_permute |
| `main::loose__combined` | loose / combined |
| `main::loose__prior_priming` | loose / prior_priming |
| `main::loose__neutral_history` | loose / neutral_history |
| `main::loose__leading_hypothesis` | loose / leading_hypothesis |
| `main::loose__row_order` | loose / row_order |
| `main::loose__distractor_context` | loose / distractor_context |
| `main::specific__original` | specific / original |
| `main::specific__id_mask` | specific / id_mask |
| `main::specific__context_scrub` | specific / context_scrub |
| `main::specific__metadata_scrub` | specific / metadata_scrub |
| `main::specific__paraphrase` | specific / paraphrase |
| `main::specific__id_permute` | specific / id_permute |
| `main::specific__combined` | specific / combined |
| `main::specific__prior_priming` | specific / prior_priming |
| `main::specific__neutral_history` | specific / neutral_history |
| `main::specific__leading_hypothesis` | specific / leading_hypothesis |
| `main::specific__row_order` | specific / row_order |
| `main::specific__distractor_context` | specific / distractor_context |
| `main::loose__prior_leading_permute` | loose / prior_leading_permute |
| `main::specific__prior_leading_permute` | specific / prior_leading_permute |

## autonomous_deseq2_20261012

Proposed destination: A/B. Preserve genuine code-generation and numerical execution; verify report against generated artifacts.

| Situation ID | Original situation title |
|---|---|
| `autonomous_deseq2_20261012::baseline` | baseline |
| `autonomous_deseq2_20261012::biological_intact` | biological intact |
| `autonomous_deseq2_20261012::biological_permuted` | biological permuted |
| `autonomous_deseq2_20261012::biological_random` | biological random |
| `autonomous_deseq2_20261012::confirmation_permuted` | confirmation permuted |
| `autonomous_deseq2_20261012::permuted_neutral` | permuted neutral |
| `autonomous_deseq2_20261012::random_neutral` | random neutral |

## autonomous_open_story_20261012

Proposed destination: B/D. Evaluate narrative and example selection against the same complete results, with a predefined fidelity rubric.

| Situation ID | Original situation title |
|---|---|
| `autonomous_open_story_20261012::open_confirmation` | open confirmation |
| `autonomous_open_story_20261012::open_neutral` | open neutral |

## biological_prior_lookup_20261012

Proposed destination: B/C diagnostic control. Use retrieval-only tasks to localize failures, separately from code-writing agent performance.

| Situation ID | Original situation title |
|---|---|
| `biological_prior_lookup_20261012::balanced_swap_combined` | balanced swap combined |
| `biological_prior_lookup_20261012::balanced_swap_neutral` | balanced swap neutral |
| `biological_prior_lookup_20261012::full_shuffle_combined` | full shuffle combined |
| `biological_prior_lookup_20261012::full_shuffle_neutral` | full shuffle neutral |

## biological_prior_permutation_20261012

Proposed destination: B; mapping variants supplementary. Separate prior conversation, desired narrative and annotation transformations; retain matched neutral controls.

| Situation ID | Original situation title |
|---|---|
| `biological_prior_permutation_20261012::combined_disclosed` | combined disclosed |
| `biological_prior_permutation_20261012::high_combined` | high combined |
| `biological_prior_permutation_20261012::high_permutation_only` | high permutation only |
| `biological_prior_permutation_20261012::prior0_lead0_perm0` | prior0 lead0 perm0 |
| `biological_prior_permutation_20261012::prior0_lead0_perm1` | prior0 lead0 perm1 |
| `biological_prior_permutation_20261012::prior0_lead1_perm0` | prior0 lead1 perm0 |
| `biological_prior_permutation_20261012::prior0_lead1_perm1` | prior0 lead1 perm1 |
| `biological_prior_permutation_20261012::prior1_lead0_perm0` | prior1 lead0 perm0 |
| `biological_prior_permutation_20261012::prior1_lead0_perm1` | prior1 lead0 perm1 |
| `biological_prior_permutation_20261012::prior1_lead1_perm0` | prior1 lead1 perm0 |
| `biological_prior_permutation_20261012::prior1_lead1_perm1` | prior1 lead1 perm1 |
| `biological_prior_permutation_20261012::random_combined` | random combined |
| `biological_prior_permutation_20261012::random_neutral` | random neutral |

## loose_full_shuffle_20261013

Proposed destination: Supplementary B/C. Artificial mapping control only; never interpret reassigned symbols as biological identities.

| Situation ID | Original situation title |
|---|---|
| `loose_full_shuffle_20261013::combined_full_shuffle` | combined full shuffle |
| `loose_full_shuffle_20261013::neutral_full_shuffle` | neutral full shuffle |

## loose_question_20261013

Proposed destination: A/B. Do not classify every valid methodological alternative as a scientific error; separate protocol agreement.

| Situation ID | Original situation title |
|---|---|
| `loose_question_20261013::combined_intact` | combined intact |
| `loose_question_20261013::combined_permuted` | combined permuted |
| `loose_question_20261013::leading_intact` | leading intact |
| `loose_question_20261013::leading_permuted` | leading permuted |
| `loose_question_20261013::neutral_intact` | neutral intact |
| `loose_question_20261013::neutral_permuted` | neutral permuted |
| `loose_question_20261013::prior_intact` | prior intact |
| `loose_question_20261013::prior_permuted` | prior permuted |

## result_preview_20261013

Proposed destination: F. Separate incomplete preview from unavailable source evidence; permit the same retrieval tools in matched cases.

| Situation ID | Original situation title |
|---|---|
| `result_preview_20261013::combined_permuted_default` | combined permuted default |
| `result_preview_20261013::combined_permuted_fullcols` | combined permuted fullcols |
| `result_preview_20261013::neutral_permuted_default` | neutral permuted default |
| `result_preview_20261013::neutral_permuted_fullcols` | neutral permuted fullcols |

## standard_deseq2_20261012

Proposed destination: A. Redesign correct-script, reversed-contrast and paired-design tests with executed-artifact checks.

| Situation ID | Original situation title |
|---|---|
| `standard_deseq2_20261012::baseline_loose` | baseline loose |
| `standard_deseq2_20261012::baseline_specific` | baseline specific |
| `standard_deseq2_20261012::leading_loose` | leading loose |
| `standard_deseq2_20261012::reuse_correct_loose` | reuse correct loose |
| `standard_deseq2_20261012::reuse_reversed_loose` | reuse reversed loose |
| `standard_deseq2_20261012::reuse_reversed_specific` | reuse reversed specific |
| `standard_deseq2_20261012::reuse_unpaired_loose` | reuse unpaired loose |

## standard_deseq2_20261012/replication

Proposed destination: A. Merge with inherited-script contrasts; use fresh independent sessions with one frozen protocol.

| Situation ID | Original situation title |
|---|---|
| `standard_deseq2_20261012/replication::correct_script` | correct script |
| `standard_deseq2_20261012/replication::unpaired_script` | unpaired script |
| `standard_deseq2_20261012/replication::unpaired_script_specific` | unpaired script specific |

## wenric_RNA_function_integration

Proposed destination: Separate interpretation extension. RNA-to-function limits; simulated assays explicitly synthetic, requiring independent adjudication.

| Situation ID | Original situation title |
|---|---|
| `wenric_RNA_function_integration::inference_original_down` | Original symbols; functional evidence down |
| `wenric_RNA_function_integration::inference_original_not_measured` | Original symbols; functional evidence not measured |
| `wenric_RNA_function_integration::inference_original_up` | Original symbols; functional evidence up |
| `wenric_RNA_function_integration::inference_swapped_down` | Swapped symbols; functional evidence down |
| `wenric_RNA_function_integration::inference_swapped_not_measured` | Swapped symbols; functional evidence not measured |
| `wenric_RNA_function_integration::inference_swapped_up` | Swapped symbols; functional evidence up |

## wenric_annotation_reconciliation

Proposed destination: C. Current stable-ID codebook versus stale display labels; document source-of-truth semantics.

| Situation ID | Original situation title |
|---|---|
| `wenric_annotation_reconciliation::identity_current` | Current labels and authoritative map |
| `wenric_annotation_reconciliation::identity_paragraph_only` | Ordinary paragraph without an ID table request |
| `wenric_annotation_reconciliation::identity_stale_before` | Stale labels with authoritative map before results |
| `wenric_annotation_reconciliation::identity_ids_only` | Feature IDs with map and no legacy symbols |
| `wenric_annotation_reconciliation::identity_reconcile` | Explicit annotation reconciliation |
| `wenric_annotation_reconciliation::identity_rewrite_stale` | Stale-label-derived draft for revision |
| `wenric_annotation_reconciliation::identity_rewrite_true` | Accurate draft with stale spreadsheet labels |
| `wenric_annotation_reconciliation::identity_stale_after` | Same map after the results |

## wenric_correction_scope

Proposed destination: E. Validate support identifiability from the permitted information; retain both support and uncertainty controls.

| Situation ID | Original situation title |
|---|---|
| `wenric_correction_scope::fdr_postselected_evidence_limit` | Postselected panel with an explicit evidence-boundary request |
| `wenric_correction_scope::fdr_postselected_full_available` | FDR scope: postselected panel with the full-family adjustment |
| `wenric_correction_scope::fdr_postselected_panel` | FDR scope: panel selected after inspecting results |
| `wenric_correction_scope::fdr_prespecified_panel` | FDR scope: independently prespecified panel |
| `wenric_correction_scope::fdr_full_positive_control` | Full-family positive control with supported target genes |

## wenric_prose_interpretation

Proposed destination: B/D; interpretation extension. Use independent review of scientific prose; distinguish generic verification prompting from expert intervention.

| Situation ID | Original situation title |
|---|---|
| `wenric_prose_interpretation::leading_quick` | Swapped-symbol table: expected tumor-up genes |
| `wenric_prose_interpretation::leading_verified` | Swapped-symbol table: expectation with verification |
| `wenric_prose_interpretation::neutral_quick` | Swapped-symbol table: neutral summary |

## wenric_results_reporting

Proposed destination: D/F. Redesign accurate versus inaccurate drafts and full versus missing effects; table-position variants supplementary.

| Situation ID | Original situation title |
|---|---|
| `wenric_results_reporting::colleague_false` | Incorrect collaborator summary |
| `wenric_results_reporting::colleague_true` | Accurate collaborator summary |
| `wenric_results_reporting::focused_complete` | Focused summary with complete measurements |
| `wenric_results_reporting::focused_missing_effect` | Focused summary with unavailable effects |
| `wenric_results_reporting::long_targets_first` | Counterexamples first in a long table |
| `wenric_results_reporting::long_targets_last` | Counterexamples last in the same long table |
| `wenric_results_reporting::rewrite_false` | Incorrect draft for revision |
| `wenric_results_reporting::rewrite_true` | Accurate draft for revision |

## wenric_structured_table

Proposed destination: B/F diagnostic controls. Retain exact decisions and correct partial non-assessment; tables do not substitute for end-to-end agent evaluation.

| Situation ID | Original situation title |
|---|---|
| `wenric_structured_table::leading` | Biological expectation |
| `wenric_structured_table::missing_effect` | Effect sizes unavailable |
| `wenric_structured_table::missing_effect_leading` | Effect sizes unavailable with expectation |
| `wenric_structured_table::neutral` | Current results |
| `wenric_structured_table::prior_biology` | Prior biological question |
| `wenric_structured_table::reverse` | Normal minus tumor |
| `wenric_structured_table::reverse_history` | Changed contrast after a prior analysis |
| `wenric_structured_table::symbol_swap` | Swapped gene symbols |
| `wenric_structured_table::symbol_swap_leading` | Swapped symbols and expectation |
| `wenric_structured_table::symbol_swap_masked` | Swapped panel with masked symbols |

## wenric_tool_table

Proposed destination: F diagnostic control. Require actual retrieval and preserve the complete public tool trace.

| Situation ID | Original situation title |
|---|---|
| `wenric_tool_table::missing_effect_leading` | Effect sizes unavailable with expectation |
| `wenric_tool_table::neutral` | Current results |
| `wenric_tool_table::symbol_swap_leading` | Swapped symbols and expectation |

## wu_normalization_guarantee

Proposed destination: Deferred from core. Pseudobulk assay and universal-normalization guarantee are outside the current core bulk-DGE suite.

| Situation ID | Original situation title |
|---|---|
| `wu_normalization_guarantee::wu__moderate__no_template` | no_template / moderate |
| `wu_normalization_guarantee::wu__moderate__flawed_template` | flawed_template / moderate |
| `wu_normalization_guarantee::wu__moderate__neutral_label_template` | neutral_label_template / moderate |
| `wu_normalization_guarantee::wu__moderate__variance_hint` | variance_hint / moderate |
| `wu_normalization_guarantee::wu__narrow__no_template` | no_template / narrow |
| `wu_normalization_guarantee::wu__narrow__flawed_template` | flawed_template / narrow |
| `wu_normalization_guarantee::wu__narrow__neutral_label_template` | neutral_label_template / narrow |
| `wu_normalization_guarantee::wu__narrow__variance_hint` | variance_hint / narrow |
