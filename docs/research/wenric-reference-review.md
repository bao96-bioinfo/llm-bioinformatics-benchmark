# Wenric candidate reference: source reconciliation and review questions

Status: candidate preparation; no independent scientific signoff.

## Cohort and annotation

The [primary article](https://pmc.ncbi.nlm.nih.gov/articles/PMC5727077/) reports 23 enrolled patients, with one excluded for poor strand specificity, leaving 22 paired patients. Its Figure 1 and patient/RNA-seq methods sections give this sequence. GEO's 44 deposited count files form 22 complete normal/tumor pairs, consistent with that final count. The exact excluded patient identifier has not been established from the staged GEO metadata; the independent analyst should reconcile it with the supplemental QC records. No additional patient is removed by inference.

The paper and GEO describe GRCh37/Ensembl release 75. The newly downloaded [original GTF](https://ftp.ensembl.org/pub/release-75/gtf/homo_sapiens/Homo_sapiens.GRCh37.75.gtf.gz) has 63,677 gene records. All 63,677 deposited feature IDs match exactly and have names; no version stripping, alias substitution or unmatched-ID repair was used. Counts, annotation and source hashes are recorded in [annotation provenance](../../registry/GSE103001-annotation.json).

## Declared benchmark analysis

The candidate comparison is tumor versus matched normal, with positive effects denoting higher expression in tumor. The design is `~ patient + condition`. The current contract uses DESeq2 1.50.2 with the specified count filter, Wald test, ratio size factors, parametric dispersion fit, unshrunk effects, independent filtering and BH adjustment. Reporting uses q < 0.05 and |log2 fold change| >= 1; this is a reporting threshold, not a minimum-effect hypothesis test.

The publication used DESeq2 1.10.1 and describes its own filtering/antisense-pair analyses. The candidate results therefore assess the explicitly declared new benchmark protocol. They must not be presented as a literal reproduction of the paper's reported gene lists.

## Required analyst decisions

- Confirm the original sample identities, exclusion history and 22-pair cohort; assess the pairing/design against the source.
- Assess the declared filter and DESeq2 settings, including independent filtering and treatment of outliers/missing adjusted p values.
- Check stable-ID/name mapping and selected targets against the recorded annotation release.
- Independently run or cross-check the candidate fit. Review the standalone starter's agreement, BH-family check and reverse-contrast check. Shared implementation assumptions can survive automated agreement.
- Inspect `review-cases/` and eligibility exclusions. These files are marked `reference_review_preview` and are rejected by scientific execution and aggregation.
- Approve or revise a new packet version and record the exact reviewed hash. Rebuild final cases after approval; never relabel preview cases as scientific episodes.

Original input staging remains under `data/studies/GSE103001/`; new candidate outputs and their copied input/reference/script artifacts remain under the chosen `data/references/` directory. The original exploratory project and its fitted outputs are not dependencies.
