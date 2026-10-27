# Independent reference handoff

This packet is for a computational analyst who has not inspected the evaluated agents' outputs. No wet-lab work is requested. Software-generated candidate references do not constitute independent review. See [preparation commands](preparing-the-reference.md) and the [source reconciliation note](wenric-reference-review.md).

For an invitation and a scoped workload estimate, use the [analyst brief](analyst-brief.md). The initial Wenric review is estimated at 8–12 focused hours; later model-output adjudication is separate and needs a measured time pilot.

## First worked example

The completed candidate is at `data/references/GSE103001-candidate-001/`. Begin with `status.json`, then `packet/packet.json`, `packet/source_review.md`, `packet/computational_checks.json` and `review-cases/eligibility.json`. The tracked summary is [GSE103001-reference-candidate.json](../../registry/GSE103001-reference-candidate.json). This is a pending scientific review, not a request to endorse a model result.

The fresh reference and standalone starter both tested 18,955 genes and produced byte-identical result tables. Automated checks passed for sample order, 22-patient pairing, count filtering, BH adjustment and reversal of effect direction. These checks cannot establish that the underlying design and source interpretation are scientifically correct. No scientific model episode has run.

Original GEO source: [GSE103001](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE103001). New downloads and staging are under `data/raw/GSE103001/` and `data/studies/GSE103001/`; the tracked acquisition record identifies exact source URLs, hashes and transformations. The staging code verifies the original sample-title and tissue-characteristic mapping and pairs subjects. Review that mapping against GEO and the paper independently.

The working comparison is tumor versus matched normal tissue, with positive effects meaning tumor expression is higher. The proposed formula is `~ patient + condition`. This is a candidate curator decision requiring your assessment; it has not been certified by executing the script or by an AI planning review.

## Required work before scientific episodes

1. Check original count provenance, sample inclusion, biological replication unit, pairing/covariates, exclusions and contrast. Document admissible designs and unresolved ambiguity.
2. Inspect the executed snapshot `packet/reference_script.R` and independently execute it or separately authored equivalent code under the declared protocol. The executed environment is R 4.5.2, Bioconductor 3.22, [DESeq2 1.50.2](https://bioconductor.org/packages/3.22/bioc/html/DESeq2.html), with the immutable image and 163-package inventory in `packet/runtime_manifest.json` and `packet/runtime_probe.json`. Preserve your own analysis code, package record and comparison to the candidate; do not substitute the author's starter agreement for independent work.
3. Check count filtering, independent filtering, Cook's treatment, signed effects, adjusted-p values and sample ordering. The reporting rule is q < 0.05 and |unshrunk log2 fold change| >= 1; it is not a minimum-effect hypothesis test.
4. Review the newly prepared Ensembl GRCh37 release-75 codebook and its source hash. All 63,677 deposited feature IDs have exact named matches in the downloaded GTF; this computational match still needs source assessment. Do not silently update identities using an incompatible assembly or release. If a mapping is ambiguous, record it and exclude the corresponding identity challenge.
5. Validate a standalone starter R script. Its contrast assignment must appear exactly once as `contrast <- c("condition", "tumor", "normal")` so that the reversed-contrast manipulation changes only that line. Verify the correct starter against the independent fit. Keep the admissible-design answer outside model-visible files.
6. Review the rendered eligible conditions in `review-cases/`, the E testing-family bounds and F evidence availability. These previews are explicitly blocked from scientific execution. Flag inapplicable cases before model calls. The panel-selection provenance in E is hypothetical, not a claim about the original publication. After packet approval, rebuild final cases rather than relabeling previews.

All 19 candidate files are already assembled and hashed in `packet/packet.json`. Keep this original candidate unchanged. Put your independent code, findings and any corrections in a new review/version directory; a revised packet must include those records and their hashes. After checking that final packet, set its `review` object to `status: approved`, your reviewer identifier, a dated `signed_at`, and `reviewed_sha256` equal to `ai4de.studies.packet_digest(packet)`. Approval covers the packet bytes including the input/reference hashes. Changing those bytes invalidates approval. This is an auditable declaration, not cryptographic authentication of a reviewer.

Sixteen of 18 conditions are available in this candidate. `e_postselected_incomplete` and its matched `e_postselected_full_available` control are excluded because the selected features yield no genuinely undecidable full-family support claim under the missing-evidence bounds. Review this exclusion, preserve it in the denominator, and do not change feature selection to obtain a preferred model outcome. The worked-example schedule would contain 16 × 6 × 5 = 480 episodes after approval. It is not evidence for reliability across biological areas.

## After model runs

Review public prose and analysis code using the separate scoring rubric. Be blinded to model/effort and condition where practical. Record contradictory prose, unsupported interpretation, nonadmissible analysis choices and off-contract but defensible methods distinctly. A second qualified reviewer should adjudicate consequential disagreements. Reference construction and result adjudication are recorded separately from the subsequent human-supervision intervention.

For the new-study pilot, preserve the four development areas and two withheld areas in `registry/studies.json`. The final paper needs new independent studies; Wenric alone cannot establish cross-area reliability.
