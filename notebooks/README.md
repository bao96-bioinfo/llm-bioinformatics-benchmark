# Read the manuscript notebook

Open [02_published_studies.ipynb](02_published_studies.ipynb). This is the main figure-led manuscript narrative (31 figures) and contains three sections:

1. **Instructions, repeatability, and prompt robustness (Figures 1 to 7).** End-to-end agent workflow trace, the 270-analysis comparison of general, specific and specific-plus-covariate instructions, repeatability across 540 repeat pairs, and the 396-analysis test of 22 request/input conditions on GSE194273.
2. **Published-study comparisons split into two groups (Figures 8 to 16).** The 187 saved specific-plus-covariate analyses span 100 distinct publications (3 initial publications × 30 runs + 97 scale-up publications × 1 run = 187). **Part 2A (Group 1, Figures 8 to 14)** selects one matched Opus 5.5 xhigh repeat-1 run per publication ($N = 100$) for a fair equal-weight comparison across all 100 publications. **Part 2B (Group 2, Figures 15 to 16)** zooms into all 90 runs (6 model settings × 5 repeats) on the 3 initial publications to evaluate numerical and operational stability. All 187 analyses remain tabulated in expandable supporting tables.
3. **Thirteen independently supported covariate investigations (Figures 17 to 31).** Two overview figures (13-case summary and 22 highlighted biological genes) followed by one consistent five-panel figure per case (7 repeated biological-unit studies and 6 demographic/handling studies) separating original published results, blind-agent outputs and publication-informed controlled calculations.

Every figure has its experiment design and explicit axis/panel reading guide before the image and a detailed explanation of the observed numbers after the image. The saved outputs can be read without running code. Expand a box to inspect exact prompts, programs or complete tables.

From the `ai4de` directory, start JupyterLab with:

```sh
.venv/bin/jupyter lab notebooks/02_published_studies.ipynb
```

**Run All Cells** reads saved evidence and redraws figures. It makes no model calls and runs no new DESeq2 fits. A local copy of the project's `data/`, `runs/`, `results/`, `analysis/` and `build/` evidence is needed to execute the cells. A copy of the notebook alone can display its saved outputs.

[01_agent_analysis.ipynb](01_agent_analysis.ipynb) is unchanged and retains the full instruction and robustness investigation. The [previous complete 100-publication notebook](archive/02_published_studies.evidence-100-c5c9a8a03339.ipynb) retains every earlier study section, source reconstruction, correction and output. Neither supporting notebook is an additional step required to read the main argument.

To rebuild and execute the manuscript notebook from the saved evidence:

```sh
.venv/bin/python scripts/build_manuscript_notebook.py --execute
```

The notebook builder is `scripts/build_manuscript_notebook.py`. Evidence loading and plots are in `scripts/manuscript_notebook.py`. The reviewed explanations are in `analysis/manuscript/covariate-cases.json`. Figure files are in `figures/manuscript/`. The build receipt is `build/manuscript-notebook-2026-12-02.json`.

The 100-publication scientific completion receipt describes the archived notebook version. The new notebook has a separate presentation receipt; no old scores, model outputs or scientific receipts were changed. Earlier reconstruction commands are retained in [the archived reading guide](archive/README.evidence-100.md).
