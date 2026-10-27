# Reference readiness: decisions and verification

This records implementation decisions for the completed preparation milestone, not independent scientific approval. The original project remains unchanged.

## Decision record

- Ruling: reuse the existing requested ai4de feature branch — task continues the approved project — no extra worktree or merge is needed.

- Ruling: use public pinned Bioconductor platform image digests plus the verified DESeq2 source hash — native arm64 image exists — dependency installation may vary on a rebuild, so record final image ID and full package inventory rather than claiming bit-identical rebuilding.

- Ruling: no workaround for denied Docker socket access — user terminal execution is required by session permissions — runtime build and scientific fit stay unverified until actual terminal artifacts arrive.

- Ruling: interpret the deposited 22 pairs as a candidate cohort consistent with 23 enrolled minus one excluded in the paper — exact identity/exclusion reconciliation remains in analyst review — no additional patient is removed by guesswork.

- Ruling: automated reference/starter agreement is a computational check only — both scripts can share scientific assumptions — independent reference approval remains mandatory.

- Ruling: network isolation validation must check active interface flags and non-loopback routes, not count every sysfs entry — the observed container included tunnel entries and bonding_masters — retained --network none, non-root and no capabilities; actual corrected probe still required. Regression RED→GREEN, 44 tests pass.

- Final: minor (deferred): copied candidate runtime manifest retains an absolute probe path; moving to another machine requires separately verified runtime and a new manifest. Existing candidate artifacts are preserved.

- Final: Ruling: independent scientific validity remains unresolved — qualified analyst review is explicitly required — an invalid cohort/design could otherwise become a false benchmark answer.

- Final: Ruling: accept saved user-terminal runtime/R evidence without claiming an in-sandbox rerun — socket access is denied and the reviewed artifacts validate — this cannot certify future daemon/platform behavior.

- Final: Ruling: provider access/control and empirical reliability remain pending — no scientific episodes were run at this stage — package availability does not establish model reliability or matched CLI context.

- Final: Ruling: source-search retrieval establishes a candidate frame only — keyword-conditioned pools and candidate eligibility require manual review — treating this as representative enrollment would bias the study.

- Final: Ruling: pin the resulting image and record installed packages rather than promise bit-identical future rebuilds — upstream dependency resolution can change — future rebuilds require new identity and verification.

- Final: Ruling: a cleanup/launch infrastructure fault is an unresolved batch condition, not a model failure — retain its scheduled denominator and stop inference after preserving diagnostics — aggregate estimates remain unavailable until the protocol handles the fault explicitly.

## Verification and remaining work

The fresh whole-change reviewer found no Critical issues, two Important integration issues and the portability Minor recorded above. Both Important findings were reproduced before correction and then covered by regression checks. The complete suite passed 50 tests; all 33 notebook code cells executed without errors. Preserved runtime and candidate artifacts validate. Independent reference approval, live CLI-interface review, a matching preflight, new-study enrollment and scientific model evaluation remain outstanding.

The source-search frame now contains 80 un-enrolled candidates from the four development areas. It does not establish representative sampling or scientific eligibility. The analyst brief contains explicitly provisional workload estimates and asks for measured time.

Work remains on the existing local feat/clean-rerun branch. No merge, push, external sharing, model experiment or analyst signature is implied by this milestone.
