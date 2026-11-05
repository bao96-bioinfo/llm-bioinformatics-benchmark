# Review and launch evidence for the robustness extension

The approved first pass has 264 analyses and twelve opening-history calls. The implementation lives outside the original experiment's frozen source inventory. The original 780 outcomes are unchanged.

A separate automated reviewer audited all 44 public cases, their inverse maps and the 264-identity schedule. Counts, requested features and mouse pairing were preserved. Masking removed original gene identities where required, and shuffling moved matching Ensembl ID/name pairs together. The reviewer also verified that all eight earlier Notebook 01 figure images remained byte-identical.

The reviewer identified three important execution issues. All were reproduced and corrected before scientific calls:

1. Finalization now validates existing files and completes missing files after interruption. A saved terminal event is sufficient to resume without another model call. The completion receipt waits for final artifacts, including the separate strict-interface result.
2. Qualification reports and their seal bind the release, runtime, software and supporting artifact hashes. Reports for another release or an earlier relevant code version are rejected.
3. Each schedule has a persistent owner independent of the output path, plus a project-wide supervisor lock. A second output directory cannot launch the same schedule. Worker detection recognizes the new launcher.

The review also identified a readiness counter that reset on restart. We treated this as important because a declared retry ceiling must persist, and added a regression check for that behavior.

After these changes, the full suite passed **252 tests**. A fresh `qualification-002` repeated all eight distinct transformed reference fits, all six model/effort access checks and genuine opening-history plus executed arithmetic checks for GPT and Claude at low effort. Both live arithmetic analyses finished in four accepted actions. The seal binds these fresh records to the exact implementation used for launch.

The reverse-reference investigation is documented in the design specification. Refitting after changing factor levels produces five tolerance differences, with the same 31 DEG calls and all effect directions after alignment. C21 is compared with its separately executed reference; comparisons with the fresh unchanged agent control retain the observed numerical differences. The numerical tolerance was not changed.

This is a software and computational-reference review, not independent human scientific validation. Empirical agent results, every departure investigation and the prose audit remain the subsequent analysis stage. Repeats 2–5 are supported by separate immutable schedules but are not authorized for this first pass.

Evidence:

- `registry/robustness-design-001.json`: all prepared requests and source hashes.
- `registry/robustness-qualification-002.json`: fresh qualification records and seal.
- `data/robustness/qualification-001/`: retained earlier engineering checks and detailed reversal investigation.
- `data/robustness/qualification-002/`: exact launch qualification with all execution receipts.
- `tests/test_robustness_*.py`: transformation, interruption, budget, scoring, notebook and qualification checks.
