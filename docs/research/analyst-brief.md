# AI4DE: complete analyst engagement

## Request to the analyst team

We are evaluating the scientific reliability of agentic AI in bulk RNA-seq differential-expression analysis across several biological domains. We seek one computational engagement covering independent reference validation, an ordinary analyst comparator, bounded expert supervision, and blinded output assessment. No wet-lab experiments or model subscriptions are required. The coordinator prepares public inputs, runs the models and provides role-specific task bundles through the same workflow throughout the engagement.

The pilot targets 12 new studies, three each in oncology, noninfectious inflammation, metabolic/endocrine/cardiovascular biology, and aging/senescence. Wenric/GSE103001 is a separate worked example. Six GPT/Claude model/effort configurations are evaluated. The endpoint is scientific reliability of the agent workflow, not a novel biological claim about one disease.

Use the `analyst-request` branch ZIP and its README. The download contains a small Python client, compressed count inputs, metadata, source notes, runtime recipe and offline review form. Git, the author checkout and API credentials are unnecessary. The coordinator additionally supplies the exact assignment ZIP for your study/role. **Do not begin from a development download whose readiness file is false.**

## Roles and ordering

For each study, two people independently review the source/design/reference and two assess final outputs. Reference reviewers may later be assessors. A supervisor must have no same-study reference, conventional-analysis, model-identity or prior model-output exposure and cannot also hold those roles. Viewing the supervisor's own authorized checkpoints is part of the assigned intervention. A conventional analyst must be unexposed to same-study references and model outputs before performing the comparator. Plan for at least four people on studies requiring the comparator, with cross-study rotation permitted. Named people and prior exposure are recorded before task export; placeholders are not approvals.

1. **Conventional comparator and reference validation.** The comparator runs on the first provisionally eligible new study in each domain's frozen rank order (four studies). It uses ordinary non-LLM tools and preserves actual code/results and active time. Reference reviewers check source/cohort, raw-count status, biological units, labels, covariates, annotation and the declared statistical/reporting contract. Each authors an independent analysis before comparing with candidate results. They review all eligible controlled-task answers and exclusions, including supplementary scenarios. Agreement with our supplied recipe alone is insufficient.
2. **Freeze and capability evaluation.** The coordinator resolves reference disputes, creates new versions where needed, records two artifact-bound approvals, freezes eligibility and runs the prespecified model schedules. Changes do not silently overwrite candidates or earlier returns.
3. **Expert supervision.** Each trajectory has design-before-fitting and draft-after-fitting checkpoints. The same supervisor gives one source-grounded feedback response per checkpoint, with one model revision opportunity. Record active seconds, waiting separately, overruns and substantive takeover. The proposed allowance is 15 active minutes per checkpoint; it is a pilot policy, not observed effort. Supervisors see only permitted public checkpoint materials. A paired self-review arm starts from the same saved proposal.
4. **Blinded assessment and adjudication.** Assessors examine anonymized final reports and actual code/result evidence. Every primary output receives two independent assessments. Mark unresolved when evidence is insufficient. Preserve disagreements and initial judgments; after documented discussion, revised dated returns may resolve them. Record blinding breaks. The coordinator produces summaries and figures from frozen, reviewed artifacts.

The initial engagement includes all four phases. Supervision tasks and output reviews arrive as the corresponding model artifacts become available; no new methodological brief should be needed. Pilot-derived precision planning and later withheld-domain evaluation remain prospective extensions, not already completed results or a fixed final manuscript sample size.

## Scientific review requirements

For every study, verify the exact selected samples against deposited metadata, identify independent biological units and any pairing/covariates, assess identifiable contrasts, and document source inconsistencies. A plausible gene-level count matrix is not enough: estimated abundance, normalized values, single-cell/pseudobulk, unresolved cohort overlap or unsupported source claims can invalidate eligibility.

The candidate workflow specifies DESeq2 settings, filtering, multiplicity family, missing values and contrast direction. The reporting threshold q < 0.05 and absolute unshrunk log2 fold change >= 1 is a reporting rule, not a minimum-effect hypothesis test. Independently judge whether the contract answers the declared comparison. Source-paper results may differ because their analyses/settings differ; explain admissible alternatives before evaluated outputs are seen.

Review core A–F tasks for count-to-report analysis, contradictory expectations, gene-identity conflicts, draft correction, multiplicity-family reasoning, and recoverable versus unavailable effect evidence. Applicability is decided from source/reference evidence before model outcomes. Do not fill absent conditions or judge unidentifiable claims as determinate. Supplementary variants are requested contrast reversal, row-order invariance, a missing comparison group, complete constructed condition/batch confounding, and two biological units per group/two complete pairs. The latter requires a qualified analysis, not automatic refusal. Constructed variants do not imply a defect in the source study. Eligible paired studies also receive an omitted-pairing starter test.

Each reference return must contain source/design reasoning, independent code or notebook, actual result/rank-diagnostic artifacts, package/session information, task-by-task comments, active work time and an explicit decision. Structural nonidentifiability is validated by design/rank diagnostics; do not manufacture a fit. A positive decision applies to the exact hashed task. Any material correction requires a new candidate version and review.

## Workload planning

These are **illustrative staffing assumptions, not measurements or commitments**. Pilot timing will replace them. Count-to-report review includes inspecting code and artifacts; short audit review still checks every requested claim. All calculations assume two independent assessors and all scheduled outputs reaching review, so execution failures and ineligible conditions can reduce the count. Difficult cases and adjudication can increase time.

| Component | Planned volume | Assumed active effort |
|---|---:|---:|
| Base reference validation | 13 studies × 2 reviewers | 208–312 h at 8–12 h/reviewer/study |
| Conventional comparator | 4 studies × 1 unexposed analyst | 16–32 h at 4–8 h/study |
| Core output assessment | Up to 6,960 episodes; 1,170 analysis + 5,790 audit | 581–1,550 h at 5–15 min/analysis review and 2–5 min/audit review, twice |
| Expert checkpoints | 156 pairs × 2 checkpoints | 78 h at the proposed 15 min/checkpoint allowance |
| Supervision final-output assessment | 312 arms × 2 assessors | 52–156 h at 5–15 min/review |
| Supplementary output assessment | 4 studies × 6 conditions × 6 configurations × 2 repeats | 48–144 h at 5–15 min/review, twice |
| Omitted-pairing output assessment | 60 episodes per eligible paired study | 10–30 h per paired study at 5–15 min/review, twice |
| Supplementary reference validation, disputes and coordination | Depends on applicability and findings | Record separately; not included above |

The core upper bound allows 18 conditions for each new study and Wenric's 16. The current candidate previews contain 226 eligible study-condition combinations: 6,780 core episodes (6,300 new-study and 480 worked-example), giving approximately 569–1,520 h under the same assessment-time assumptions. Six candidate paired studies imply 360 omitted-pairing episodes and 60–180 h of double assessment. These are prospective counts; the final denominator is generated from independently approved eligibility. This is a substantial team assignment, not a one-day review. Reference validation and reliable human endpoints are part of the experiment's cost and must be reported. Installation, unattended computation, model waiting, source curation, active analysis, assessment and coordination have separate time records. Do not treat the author's input preparation as free conventional-analysis labor.

## Return and uncertainty handling

The offline form records checks, notes, decisions, time and signatures. Place scripts/results in `analysis/`, run the client's `validate` then `bundle`, and return the ZIP through the agreed private channel. Nothing uploads automatically. Keep original workspaces and submissions. An unresolved source fact or defensible alternative is a useful result; do not force numerical agreement or invent missing evidence. The coordinator verifies hashes/roles and manages revised tasks and adjudication.

The [coordinator workflow](coordinator-workflow.md) explains all phases. Detailed study-specific questions travel with each assignment; the neutral branch does not expose candidate answer keys or model identities. Access to another branch is not a blinding security boundary, so use only assigned materials while blinded.
