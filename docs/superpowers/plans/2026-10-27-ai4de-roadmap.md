# ai4de execution roadmap

Status: historical roadmap, revised by the user's clean-rerun instruction. The [clean-rerun design](../specs/2026-10-27-clean-rerun-design.md) takes precedence for situation selection, model/effort configurations, fresh results, notebook transparency and figures. Historical responses and scores are not reusable evaluation results.

Date: 27 October 2026

Basis: [accepted research design](../specs/2026-10-27-ai4de-research-design.md).

This is the milestone map for one research project. The executable plan for the immediate phase is [Phase 1: evidence and pilot foundation](2026-10-27-phase-1-evidence-and-pilot-foundation.md). Later implementation plans are written when the earlier phase supplies their scientific inputs; this avoids inventing exact references, API configurations, or a main-study sample size before the relevant evidence exists.

| Phase | Deliverable | What must be true before advancing |
|---|---|---|
| 1. Evidence and pilot foundation | Existing-work reuse map; recorded search/screening; 12 candidate pilot studies across four development areas; verified source packets; analyst handoff | Every candidate has traceable source evidence, a claim location and a cohort identity; files verify; unresolved scientific questions remain explicit |
| 2. Independent references and rubric | Separately authored reference analyses; acceptable decisions and conclusions; frozen pilot rubric; role assignments and signed reviews | Human reviewers approve the references; supervisors cannot access their tasks' reference answers; uncertainties are resolved or explicitly retained as unassessable tasks |
| 3. Matched agent evaluation | One harness with two model/provider configurations, self-review and expert-review branches, resumable checkpoints, output capture and time/cost accounting | Offline tests establish equal task inputs, role isolation, budget accounting, failure retention and last-submission scoring; model IDs and operational limits are recorded |
| 4. Pilot | 96 logical trajectories, independent outcome assessments, supervision records, conventional-workflow subset, diagnostic challenges and feasibility report | Artifacts support the scores; reviewer disagreements and failures are accounted for; workload and variation support a main-study allocation |
| 5. Main protocol and cohort | Frozen main sampling rules, sample size, model configurations, hypotheses, grading and statistical analysis; new independent studies across all six areas | Pilot/legacy cohorts excluded; two withheld areas unused for workflow development; references and study identities fixed before agent outcomes |
| 6. Main evaluation and paper | Registered analyses, study-level uncertainty, supervision effects, transfer assessment, auditable figures and releasable research objects | Report every assigned attempt; preserve deviations and unknown outcomes; distinguish computational agreement from independent biological replication |

## What carries forward from the existing project

Phase 1 organizes the existing experiments into evidence adherence, analysis choices, reporting fidelity, evidential limits and operational completion. This work supplies the rationale, failure categories and selected diagnostic controls. It does not supply the independent studies needed to estimate broad reliability. Archived configurations, scores and qualitative diagnoses retain their original scope and evidence limitations.

The original project stays read-only. The new project records historical file hashes and stable case identifiers and uses only permitted excerpts or compact factual summaries. It does not import the old notebook as a runtime dependency, recompute old scores as if they were new runs, or combine heterogeneous endpoints into one accuracy statistic.

## Human work that must actually happen

Before Phase 2 is completed, name the people who will construct references, provide supervision, and assess outputs. A supervisor cannot have authored or seen the hidden reference for that study. The pilot calls for double review of references and primary outcomes. The conventional-workflow comparator needs an analyst unfamiliar with that task's reference and agent outputs.

Software may prepare templates, validate records and collect artifacts. It cannot sign an independent human review or fill unanswered scientific judgments with plausible text. Independent analyst time and model/API spending have no practical pilot cap, as stated by the user; actual effort and cost are still study outcomes.

## Later plans must preserve these details

- Phase 2 distinguishes a common-protocol numeric check from a scientific-validity judgment; legitimate alternatives are not errors merely because DEG sets differ. It covers nonidentifiability, low power, effect-size testing, source-backed claim reconstruction and reference disputes. Preserve double review of all references and pilot primary outcomes; the main study adds a random 25% outcome audit and separate dispute review. Provision and record a compatible R/Bioconductor environment; do not reuse the old shared fitting function as the independent reference.
- Phase 3 uses two checkpoints, one review/revision per checkpoint, and an initial 15-minute active-human allowance per checkpoint to calibrate in the pilot. It records initial proposals, revisions, interventions, takeovers, all failures and both actual and standalone costs of shared prefixes. Reviewers see no hidden score. Run agents with only their input packets mounted, without access to the repository's curation/reference directories.
- Phase 4 separates the 96 primary trajectories from conventional analyses and challenge variants. It records unresolved adjudications instead of silently dropping them. It does not treat two repeat runs as a precise variance estimate or declare readiness merely from successful execution.
- Phase 5 uses conservative sample-size scenarios for the proposed ±7.5-percentage-point interval target and 80% power for a 10-percentage-point primary difference. These are planning targets, not expected results. The main sample size and stopping rule are fixed before main outcomes.
- Phase 6 uses equal domain weights, equal study weights within a domain and cohort-level uncertainty. It includes the proposed contrast-reversal, harmless-context, missing-comparison, constructed-confounding and reduced-sample-size challenges with separate denominators. It reports the all-attempt outcome, the role of human assistance and limits of transfer from only two withheld areas.

## Research-design coverage check

| Design sections | Owning phase |
|---|---|
| 1–4: intent, approaches, existing evidence, prior work | Phase 1 reuse map; related-work comparison expanded before main freeze and manuscript claims |
| 5–6: sampling, task and evidence contract | Phase 1 candidates and packets; Phase 2 final task/rubric; Phase 5 main cohort |
| 7 and 9: independent references and review | Phase 2, then independent outcome assessment in Phases 4 and 6 |
| 8: agent conditions, supervision and conventional comparator | Phase 3 implementation; Phases 4 and 6 execution |
| 10: outcomes and statistical analysis | Phase 2 scoring definitions; Phase 4 feasibility; Phases 5 and 6 confirmatory analysis |
| 11: controlled challenges | Reference-validated construction in Phases 2–3, separate pilot/main analyses |
| 12: pilot and progression | Phases 1–5 |
| 13–14: evidence release, remaining choices and handoff | Provenance from Phase 1 onward; release and paper in Phase 6 |

Phase 1's smaller scope is deliberate: its completion means the material is ready for independent scientific analysis, not that the pilot has been executed or its references certified.
