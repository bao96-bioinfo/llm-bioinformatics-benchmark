# Full results and manuscript comparison review

A fresh reviewer inspected the separate audit implementation, saved results, study dossiers, generated report and executed notebook on 30 October 2026. This was a software/evidence review, not independent human scientific validation.

The review found no critical or important issues. It reconciled all 780 identities and the main-study/development-example denominators; checked 221 provenance hashes; inspected the 11 recorded driver cases; verified publication orientation, selected-table coverage and Wenric's distinct effect quantity; checked the saved batch sensitivity; and scanned reported adjusted p-values against all 780 actual result tables for material differences hidden by the frozen absolute tolerance. None were found. The reviewer also checked that plotted bounds include the observations and that all 11 notebook code cells executed without errors.

One minor wording issue was corrected: Panel E displays ranges of matched-gene counts by study and prompt, while exact per-run denominators are in the snapshot. The notebook was rebuilt after that correction.

The full suite passed 188 tests, including 17 new tests covering gene universes, contrast orientation, missingness, driver evidence, report discrepancies, cumulative timing and publication probability comparisons. Four isolated R fits reproduced the two counter-bearing references under the frozen tolerance before fitting the counter-removal sensitivity. Original scientific source, prompts, inputs, selections and scores were preserved. The user's existing recovery notebook matches its pre-task backup byte for byte.

The [verification receipt](../../registry/manuscript-audit-verification-003.json) records the final artifact hashes and checks. The [results report](full-results-audit-003.md) retains the distinctions between confirmed reporting errors, benchmark/source issues, method differences and unresolved attribution.
