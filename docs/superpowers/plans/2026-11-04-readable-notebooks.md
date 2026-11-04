# Plain-language notebook rewrite

The user explicitly requests archiving every current notebook inside `notebooks/archive/` and rewriting the current explanation without assumed background, unexplained terminology, analogies, or compressed sentence fragments. This revises the presentation requirements of the previously approved comprehensive-notebooks design; the two scientific subjects and saved evidence stay the same. Execute in the existing ai4de checkout, on a task branch, so the large local evidence and the user's Jupyter environment remain available.

## Deliverables and decisions

Only `01_agent_analysis.ipynb` and `02_published_studies.ipynb` will remain at the top level of `notebooks/`. Both will contain executed outputs. The first explains the task, experiments, checks, failures, ordinary-request agreement and repeatability. The second contains one section per paper and explains what comparisons establish. Each figure is preceded by complete sentences describing its measurements, horizontal and vertical axes, points/bars/colors, denominator, result and limitation. Necessary statistical quantities are introduced before use. Exact prompts, saved code, detailed comparisons and reproduction commands remain accessible in expandable sections. No new model call or statistical refit is needed for this presentation change.

The existing notebooks are archived byte-for-byte with a manifest. Historical builders and verification remain historical tools; current entry points and documentation identify the new builder and notebooks. Preserve the saved data, results, scores, source tables, and publication-comparison registry files. Use deterministic figure calculations from those saved records. Keep the 12-study main evaluation separate from Wenric, completion separate from scientific checks, and the agents' analyses separate from our later investigations.

## Work

- [x] Archive all current top-level notebooks and record original/destination paths and SHA256 values; preserve the existing v1 archive.
- [x] Build the two notebooks with plain-language explanations, readable figures, expandable evidence and clear navigation. Keep all 780 case identities, 13 studies, and detailed evidence accessible.
- [x] Execute both notebooks, verify archive hashes and frozen evidence, check all plots/captions and links, update entry-point documentation, and obtain a fresh review before publication.

Verification focuses on incomplete novice explanations, unexplained axes or statistical terms, hidden changes to denominators, accidental attribution of investigator reconstructions to agents, unavailable values being treated as zeros, loss of detailed evidence, and broken links after archiving. Notebook execution and numerical invariants provide the checks for this presentation change; prose will be reviewed directly rather than tested by matching its wording.
