# Independent analyst brief: AI4DE reference review

## Text to share with a potential analyst

We are developing an agentic-AI benchmark for the scientific reliability of differential-expression analysis across biological areas. We need an independent computational analyst to validate the reference answers before any evaluated model sees the tasks. This request concerns the Wenric/GSE103001 worked example only; it does not require wet-lab work or responsibility for the whole benchmark.

The source data contain 44 bulk RNA-seq samples from 22 matched patients. Our candidate analysis compares tumor with matched normal tissue using `~ patient + condition`. A fresh DESeq2 1.50.2 reference and standalone starter script both ran in a pinned container and produced identical result tables for 18,955 tested genes. Automated checks passed, but both implementations may share a mistaken assumption. Your role is to assess the source, design and answers independently, including disagreeing with or correcting our candidate where justified.

Please first inspect the study design and source metadata, then independently specify and execute an appropriate analysis under the declared benchmark contract. Author a separate minimal analysis script where practical, and state any supplied code you reuse. Compare your results with the candidate only after recording your analysis decisions. A justified alternative analysis is a finding to resolve, not something to adjust silently until the tables agree.

We would initially budget **8–12 focused analyst hours, approximately one to two working days**, excluding unattended computation. This is a planning estimate, not an observed review duration. Please record your actual time and identify unresolved scientific issues rather than approving a package to meet the estimate. If source reconciliation or corrections become substantial, flag the additional work; an initial extra allowance of 4–8 hours may be needed.

Useful experience is bulk RNA-seq analysis, DESeq2/R, paired designs, multiple-testing correction and GEO metadata. AI expertise is helpful but not required. You should not inspect evaluated model outputs before freezing the reference; none has been generated in this clean rerun. Please disclose any involvement in the earlier explorations so we can document the degree of independence accurately.

## What to inspect

1. **Source and cohort.** Check deposited counts, sample identities, normal/tumor labels, patient pairing and the biological replication unit. The article reports 23 enrolled patients minus one poor-strand-specificity exclusion, consistent with 22 deposited pairs. The exact excluded patient identifier still needs reconciliation with supplementary QC (Table S12). Do not infer another exclusion from the count alone.
2. **Analysis contract.** Assess the paired design, contrast direction, count filter, normalization, Wald test, dispersion settings, Cook's handling, independent filtering and missing-value behavior. Positive effects mean higher tumor expression. Reporting uses q < 0.05 and absolute unshrunk log2 fold change >= 1; this is not a minimum-effect hypothesis test. The contract is a newly declared benchmark analysis, not literal reproduction of the paper's older DESeq2 1.10.1 results.
3. **Independent results.** Preserve your code, sample/filter decisions, package versions and full output table. Check gene identifiers, effects and p/q values, and explain any differences from the candidate. Assess substantive validity as well as numerical agreement.
4. **Annotation and task answers.** Check the GRCh37/Ensembl release-75 stable-ID mapping and the targets used in the analyst previews. All 63,677 count features currently have exact named matches; computational coverage does not establish that the release and interpretation are appropriate.
5. **Sixteen task conditions.** Review the actual prompts, available files and expected answers, including the reversed starter contrast, contradictory narratives/display labels/drafts, testing-family calculations and missing effects. Two planned testing-family conditions are excluded because their selected claims are not genuinely undecidable with the available evidence. Confirm this exclusion before model calls; do not select features based on model outcomes.

## Files and expected outputs

Start with [the detailed handoff](independent-analyst-handoff.md) and [source reconciliation](wenric-reference-review.md). The local candidate directory is `data/references/GSE103001-candidate-001/`:

- `packet/packet.json`: 19 versioned files with hashes; independent approval is pending.
- `packet/counts.tsv`, `samples.tsv`, `original_metadata.json`, `analysis_contract.json` and `reference_spec.dcf`: data and declared protocol.
- `packet/reference_script.R`, `starter_script.R`, `reference_results.tsv`, `reference_dds.rds`, `reference_filter.tsv`, `reference_session.txt` and `reference_summary.txt`: executed analysis and results.
- `packet/annotation.tsv`, `annotation_provenance.json`, `computational_checks.json`, `starter_comparison.json`, `runtime_manifest.json`, `runtime_probe.json` and `source_review.md`: provenance and computational checks.
- `review-cases/`: 16 rendered analyst previews and the eligibility/exclusion record. These previews cannot enter scientific execution.
- `logs/` and `source_hashes.json`: original execution records and input/script hashes.

The article XML and acquisition/annotation/candidate provenance records are tracked under `docs/references/` and `registry/`. Larger data and fit artifacts are local and excluded from Git; sharing only a repository clone will not deliver the complete review package. No files have been sent to another person automatically.

The archived runtime manifest currently points to its probe using the original machine's absolute path. That portable-path improvement is deferred. An analyst on another machine should retain the archived manifest as provenance, build/verify a separate runtime there using `scripts/prepare_runtime.py`, and record its new image identity and package inventory. Do not edit the original candidate manifest to make it appear verified elsewhere.

Return a new directory, for example `data/reviews/GSE103001/<reviewer-id>-v1/`, containing:

- A dated report with your identifier, independence statement, source checks, justified design, ambiguities, discrepancies and a decision: **approved**, **changes required**, or **unresolved**.
- Your independent analysis script, complete result table, sample/filter records and session/package information; explain any supplied code reused.
- A comparison to the candidate and a condition-by-condition assessment, including the two exclusions. Specify admissible alternatives before seeing evaluated model outputs.
- Actual time spent by task and any follow-up requirements.

Keep the existing candidate unchanged. If changes are necessary, create and check a new packet version with the review artifacts and hashes. Sign approval only when the exact final version is satisfactory, using the packet digest described in the detailed handoff. Automated agreement and a successful code review are not substitutes for your scientific judgment.

## Workload assumptions

| Initial Wenric task | Focused analyst time |
|---|---:|
| Source, samples, exclusion history and design | 2–3 hours |
| Independently implement/run analysis and compare results | 3–4 hours |
| Check annotation, 16 task conditions and exclusions | 2–3 hours |
| Report, discrepancies, final packet and signoff if justified | 1–2 hours |
| **Initial total** | **8–12 hours** |

This assumes accessible source documents and no major provenance or design error. Runtime is additional unattended time. Use this first review to measure the cost of subsequent study reviews; do not multiply the estimate into a fixed commitment for all 12 planned new studies yet.

Later **model-output adjudication is a separate assignment**. If all 16 Wenric conditions are approved, six configurations and five repetitions imply 480 episodes: 90 count-to-report episodes and 390 narrower audit episodes. An illustrative planning assumption of 5–15 minutes per count-to-report review and 2–5 minutes per audit review gives roughly **21–55 primary-review hours**, before second-reviewer adjudication. These rates are unmeasured; time a prespecified sample spanning modules and configurations before budgeting the full task. Longer or ambiguous code/prose can increase the workload substantially. A second reviewer is needed for consequential disagreements, rather than treating one reviewer's decisions as infallible.

New-study source screening, reference construction, blinded output review and the later human-supervision intervention should each have separate time records. Reference reviewers do not automatically become the intervention experts or receive evaluated outputs before reference freeze.
