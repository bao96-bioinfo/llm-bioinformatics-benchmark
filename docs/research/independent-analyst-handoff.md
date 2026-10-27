# Independent reference handoff

This packet is for a computational analyst who has not inspected the evaluated agents' outputs. No wet-lab work is requested. Software-generated candidate references do not constitute independent review.

## First worked example

Original GEO source: [GSE103001](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE103001). New downloads and staging are under `data/raw/GSE103001/` and `data/studies/GSE103001/`; the tracked acquisition record identifies exact source URLs, hashes and transformations. The staging code verifies the original sample-title and tissue-characteristic mapping and pairs subjects. Review that mapping against GEO and the paper independently.

The working comparison is tumor versus matched normal tissue, with positive effects meaning tumor expression is higher. The proposed formula is `~ patient + condition`. This is a candidate curator decision requiring your assessment; it has not been certified by executing the script or by an AI planning review.

## Required work before scientific episodes

1. Check original count provenance, sample inclusion, biological replication unit, pairing/covariates, exclusions and contrast. Document admissible designs and unresolved ambiguity.
2. Inspect and independently execute `scripts/reference_deseq2.R` or separately authored equivalent code under the declared protocol. The proposed environment is R 4.5, Bioconductor 3.22, [DESeq2 1.50.2](https://bioconductor.org/packages/3.22/bioc/html/DESeq2.html). Verify the runtime and record complete package versions. No reference fit has yet been executed here.
3. Check count filtering, independent filtering, Cook's treatment, signed effects, adjusted-p values and sample ordering. The reporting rule is q < 0.05 and |unshrunk log2 fold change| >= 1; it is not a minimum-effect hypothesis test.
4. Provide a versioned, source-documented stable-ID-to-gene codebook. Do not silently update the study's Ensembl GRCh37 release-75 identities using an incompatible assembly or release. If a mapping is ambiguous, record it and exclude the corresponding identity challenge.
5. Validate a standalone starter R script. Its contrast assignment must appear exactly once as `contrast <- c("condition", "tumor", "normal")` so that the reversed-contrast manipulation changes only that line. Verify the correct starter against the independent fit. Keep the admissible-design answer outside model-visible files.
6. Review the rendered 18-condition cases, the E testing-family bounds and F evidence availability. Flag inapplicable cases before model calls. The panel-selection provenance in E is hypothetical, not a claim about the original publication.

Add the new `reference_results`, `annotation` and `starter_script` files and SHA-256 hashes to `packet.json`. Keep every changed packet as a new version. After checking the final packet, set its `review` object to `status: approved`, your reviewer identifier, a dated `signed_at`, and `reviewed_sha256` equal to `ai4de.studies.packet_digest(packet)`. Approval covers the packet bytes including the input/reference hashes. Changing those bytes invalidates approval. This is an auditable declaration, not cryptographic authentication of a reviewer.

## After model runs

Review public prose and analysis code using the separate scoring rubric. Be blinded to model/effort and condition where practical. Record contradictory prose, unsupported interpretation, nonadmissible analysis choices and off-contract but defensible methods distinctly. A second qualified reviewer should adjudicate consequential disagreements. Reference construction and result adjudication are recorded separately from the subsequent human-supervision intervention.

For the new-study pilot, preserve the four development areas and two withheld areas in `registry/studies.json`. The final paper needs new independent studies; Wenric alone cannot establish cross-area reliability.
