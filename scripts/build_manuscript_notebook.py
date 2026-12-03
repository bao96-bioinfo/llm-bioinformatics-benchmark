"""Build the figure-led, 31-figure three-section AI4DE manuscript notebook from saved evidence."""
from pathlib import Path
import argparse
import json
import sys

import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts')]
from manuscript_notebook import CASE_HIGHLIGHT_GENES, digest, load_evidence


# Case-specific plain-English figure highlights for Section 3 (Figures 19 to 31)
CASE_READING_NOTES = {
    'GSE52778': (
        'Panel A shows the paired donor grid: four airway-muscle donors (`N052611`, `N061011`, `N080611`, `N61311`), each contributing one untreated sample and one dexamethasone-treated sample (8 samples total). '
        'The highlighted gene `CRISPLD2` is marked in red in Panels C, D, and E.'
    ),
    'GSE134901': (
        'Panel A shows the paired donor grid: five human pancreatic-islet donors identified by BioSample ID, each contributing one untreated (Vehicle) sample and one TCP-treated sample (10 samples total). '
        'The highlighted gene `IER3` is marked in red in Panels C, D, and E.'
    ),
    'GSE58434': (
        'Panel A shows the paired donor grid: ten healthy donors, each contributing one baseline sample and one vitamin-D-treated sample (20 samples total). '
        'Four paper-highlighted genes (`CYP24A1`, `CCL2`, `CCL13`, and `CXCL12`) are marked in red in Panels C, D, and E.'
    ),
    'GSE130443': (
        'Panel A shows the nested clone grid: two human donors (`donor_1` and `donor_2`), each contributing three `AAVS1` control clones and three `B2M_null` edited clones (12 samples total). '
        'The single retained blind-agent common-rule DEG (`CAP2`) is marked in red in Panels C, D, and E.'
    ),
    'CELIAC2021_TCELL': (
        'Panel A shows the repeated-measurement grid: five gluten-reactive T-cell lines from four people, each measured at four time points (`t0`, `t10`, `t30`, `t180`; 20 samples total). '
        'The benchmark contrast compares `t180` against `t30` within each cell line.'
    ),
    'GSE223796': (
        'Panel A shows the multi-organ mouse grid: 24 recipient mice across three tissues (`colon`, `liver`, `spleen`; 71 samples total, with one mouse missing liver). '
        'The contrast compares colon against the pooled liver-and-spleen group.'
    ),
    'GSE266132': (
        'Panel A shows the nested genotype-by-time grid: 20 healthy male donors (10 `WT` and 10 `SNP` protective genotype), each measured at four stimulation time points (`0h`, `4h`, `12h`, `24h`; 80 samples total). '
        'The contrast evaluates `24h` versus `0h` within the 10 `SNP` donors.'
    ),
    'GSE159984_ROY2025': (
        'Panel A shows donor age (x-axis) and sex (triangles for female, circles for male) for the 27 type-2-diabetes (`T2D`, mean age 73.4 years) and 58 non-diabetic (`ND`, mean age 64.4 years) islet donors (85 samples total). '
        'Seven biological genes (`IAPP`, `PAX4`, `SLC2A2`, `FFAR4`, `SFRP4`, `IL7R`, and `PTGER2`) are marked in red in Panels C, D, and E. '
        'Remember that Panels C, D, and E plot the original blind-agent output (which omitted age), not the investigator age-adjusted control shown in Panel B.'
    ),
    'SRP456327': (
        'Panel A shows donor age (x-axis) and sex (triangles for female, circles for male) for the 6 Alzheimer-disease (`AD`, mean age 86.2 years) and 6 control (`CT`, mean age 82.7 years) frontal-cortex donors (12 samples total). '
        'Total whole-gene `TNFSF12` is marked in red in Panels C, D, and E to illustrate that whole-gene expression is non-significant while the original paper focused on isoforms.'
    ),
    'GSE130036': (
        'Panel A shows donor age (x-axis) and sex (triangles for female, circles for male) for the 28 hypertrophic-cardiomyopathy (`HCM`, mean age 33.4 years; 19 male, 9 female) and 9 normal (`Normal`, mean age 37.7 years; 8 male, 1 female) heart-tissue donors (37 samples total).'
    ),
    'GSE221178': (
        'Panel A shows postmortem interval in hours (x-axis) for the 8 Down-syndrome cortex samples (median 12.2 hours) and 8 control samples (median 21.0 hours; 16 samples total, balanced by sex).'
    ),
    'GSE95243': (
        'Panel A shows the sex composition of the 11 stem-cell-derived neuron donors: 3 female and 1 male donor in the Obese group (`n = 4`), compared with 3 female and 4 male donors in the Control group (`n = 7`). '
        'Seven paper-highlighted genes (`IRS1`, `TCF7L2`, `STX1B`, `SBK1`, `SCG3`, `NEGR1`, and `KCTD13`) are marked in red in Panels C, D, and E.'
    ),
    'SPEAQEASY2021': (
        'Panel A shows age at death (x-axis) and sex (triangles for female, circles for male) across the 40 brain samples from 38 donors: 20 control samples (mean 53.7 years) and 20 bipolar samples from 18 donors (sample mean 44.3 years; unique-donor mean 43.8 years because two bipolar donors contributed two brain regions). '
        'Panel B uses the original paper cutoff ($q < 0.20$, no effect-size cutoff), and the dotted threshold lines in Panel E mark $-\\log_{10}(0.20) = 0.70$. '
        'The two paper-highlighted genes (`NR1D1` and `ZIM2`) are marked in red in Panels C, D, and E.'
    ),
}

REPEATED_UNIT_IDS = {
    'GSE52778', 'GSE134901', 'GSE58434', 'GSE130443',
    'CELIAC2021_TCELL', 'GSE223796', 'GSE266132',
}


def build():
    evidence = load_evidence(ROOT)
    archive = evidence['snapshot']['archive'].removeprefix('notebooks/')
    by_study = {r['study_id']: r for r in evidence['publication_records']}
    cells = []

    def md(text):
        cells.append(nbf.v4.new_markdown_cell(text.strip()))

    def code(text, hidden=True):
        cell = nbf.v4.new_code_cell(text.strip())
        if hidden:
            cell.metadata['jupyter'] = {'source_hidden': True}
        cells.append(cell)

    # =========================================================================
    # TITLE, ROADMAP, AND SETUP
    # =========================================================================
    md(r'''# Agentic AI for differential-expression analysis

We evaluate whether an AI agent can read bulk RNA-seq gene-count tables and sample metadata, choose a defensible statistical model, write and execute R code, verify numerical outputs, and report findings accurately. Differential-expression analysis estimates how gene expression differs between named sample groups. Reanalysis of 100 published biological studies provides varied real-world test settings for evaluating the agent's analytical reliability; biological discovery is not the primary contribution.

This notebook presents the complete scientific argument through **31 figures** across three sections. Every figure is preceded by a brief experiment summary and an explicit guide to its axes and panels, followed by a direct explanation of the observed numbers. Long methods, exact prompts, code, and complete numerical tables are placed in expandable supporting panels.

| Section | Central scientific question | Exact experiment accounting | Figures |
|---|---|---|---|
| [1. Instructions, repeatability, and prompt robustness](#section-1) | Can agents execute verifiable DESeq2 analyses, repeat them identically, and resist prompt perturbations? | 270 instruction analyses ($3$ studies $\times 3$ instructions $\times 6$ model settings $\times 5$ repeats; $540$ repeat pairs) plus 396 robustness analyses on `GSE194273` ($22$ conditions $\times 3$ instructions $\times 6$ model settings $\times 1$ repeat). | Figs. 1 to 7 |
| [2. Published-study comparisons (split into Group 1 and Group 2)](#section-2) | How closely do publication-blind agent results match published tables, and are those comparisons stable across models and repeats? | 187 saved `specific_covariate` analyses across 100 distinct publications: $3$ initial publications $\times 30$ runs ($6$ settings $\times 5$ repeats $= 90$, reused from Section 1) $+ 97$ scale-up publications $\times 1$ `Claude Opus 5.5` xhigh repeat-1 run $= 187$. **Group 1** selects 1 matched `Opus 5.5` xhigh repeat-1 run per publication ($N = 100$ fair comparison). **Group 2** zooms into all 90 runs on the 3 initial publications ($3$ Group-1 anchors $+ 87$ additional model/repeat runs). | Figs. 8 to 14 (Group 1); Figs. 15 to 16 (Group 2) |
| [3. Thirteen supported covariate investigations](#section-3) | Which original publications omit a documented, justified, estimable covariate, and what changes when that covariate is isolated? | 13 independently reviewed cases grouped into 7 repeated biological-unit studies and 6 demographic/handling studies, keeping original published outputs, blind-agent outputs, and investigator controls strictly separate. | Figs. 17 to 31 |

All figures read saved evidence files directly. Running this notebook makes zero new model calls, fits zero new DESeq2 models, and leaves every original score and verification receipt untouched.

### Quick reading guide: terms and three separate outputs

| Term | Exact definition used throughout this notebook |
|---|---|
| Effect size ($\log_2\mathrm{FC}$) | Signed base-2 log fold change for the requested comparison: $+1$ means twofold higher expression in the numerator group, and $-1$ means half the expression. The agent reports unshrunk DESeq2 effects; a publication may report stabilized (shrunk) effects or abundance ratios. |
| Raw $p$-value and adjusted $p$-value ($q$) | The raw $p$-value measures incompatibility with the fitted null hypothesis (zero difference for the agent; some papers test a minimum fold change). The adjusted $p$-value $q$ applies Benjamini-Hochberg correction across the tested genes. On the $-\log_{10}$ scale, $p = 0.01$ is $2$ and $p = 0.0001$ is $4$; a 1-unit shift represents a tenfold $p$-value change. |
| Common DEG rule | A gene is called a differentially expressed gene (DEG) under our common rule when $q < 0.05$ and $|\log_2\mathrm{FC}| \ge 1$. A gene with a missing effect size or missing $q$ is recorded as **unassessed**, never counted as evidence of no expression change. |
| Three outputs kept separate | (1) **Original published results** (withheld from the agent during execution), (2) **Publication-blind agent results** (saved before any review and never overwritten), and (3) **Publication-informed investigator controls** (separate post-hoc calculations isolating a single covariate or workflow step). |''')

    code('''from pathlib import Path
import sys
import numpy as np
from IPython.display import display, Markdown

ROOT = Path.cwd()
if not (ROOT / 'scripts').is_dir():
    ROOT = ROOT.parent
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts')]

from manuscript_notebook import (
    ARMS, ARM_NAMES, FIELDS, FIELD_NAMES, INITIAL_STUDIES,
    load_evidence, read_json, table, details, show,
    fig01_workflow_trace, fig02_instruction_checks, fig03_instruction_choices,
    fig04_repeatability, fig05_robustness_decisions_directions, fig06_robustness_mse_triad,
    fig07_robustness_mechanisms_reports, fig08_benchmark_scope_group1,
    fig09_effect_agreement_group1, fig10_pvalue_deg_agreement_group1,
    fig11_all_vs_deg_subset_group1, fig12_scatter_gallery_group1,
    fig13_explanations_group1, fig14_agent_covariate_behavior_group1,
    fig15_initial3_stability_group2, fig16_initial3_operations_group2,
    fig17_covariate_overview, fig18_highlighted_genes_synthesis, fig_covariate_case,
    instruction_rows, numerical_rows, study_rows, case_metrics, numerical_detail_rows,
)

E = load_evidence(ROOT)
instructions = E['instructions']
repeat_pairs = E['repeat_pairs']
robust = E['robustness']
publication_records = E['publication_records']
all_publication_records = E['all_publication_records']
cases = E['cases']
by_study = {r['study_id']: r for r in publication_records}
init90 = [r for r in all_publication_records if r['study_id'] in INITIAL_STUDIES]

assert len(instructions) == 270
assert len(repeat_pairs) == 540
assert len(robust['rows']) == 396
assert len(publication_records) == 100
assert len(init90) == 90
assert len(all_publication_records) == 187
assert len(cases) == 13''')

    # =========================================================================
    # SECTION 1: INSTRUCTIONS, REPEATABILITY, AND PROMPT ROBUSTNESS (Figs 1–7)
    # =========================================================================
    md(r'''<a id="section-1"></a>
## 1. Instructions, repeatability, and prompt robustness (Figures 1 to 7)

Section 1 tests whether LLM agents can execute verifiable DESeq2 analyses from raw inputs, produce repeatable numerical tables across independent runs, and stay stable when the natural-language request or input presentation changes. All analyses execute inside a fixed environment providing R 4.5.2 and DESeq2 1.50.2.

### Figure 1. End-to-end agent workflow and single-run verification trace

**Experiment.** Each agent receives a gene-count matrix, a sample-metadata table, gene annotations, a named target comparison, and a list of genes to report. The publication's result table, original analysis code, and statistical methods remain withheld during the run, though deposited GEO identifiers and count provenance remain visible. Every agent works under one of three instruction versions: (1) **General** (requires DESeq2, the target contrast, fitting cohort, and common DEG rule while leaving gene filtering and design choices open), (2) **Specific** (supplies the exact baseline design, gene filter, Wald test, and Benjamini-Hochberg settings), and (3) **Specific + covariate** (retains the numerical settings while requiring a column-by-column metadata audit to retain or revise the primary design with written justification).

**How to read Figure 1.** The top row traces the five sequential stages of one saved analysis (`GSE194273`, `specific_covariate`, `Claude Opus 5.5` xhigh, repeat 1) from withheld inputs through metadata inspection, R execution, saved output artifacts, and independent verification checks. The bottom panel defines the three distinct outputs that remain strictly separated throughout Sections 2 and 3: the withheld published table, the blind-agent output, and any post-hoc investigator control.''')

    code("show(fig01_workflow_trace(ROOT, instructions), ROOT, 'fig01_workflow_trace')")

    md(r'''**What Figure 1 shows.** In this concrete `GSE194273` trace, the agent receives 55,450 genes across 8 samples from 4 paired mice, inspects every metadata column, verifies that pairing is estimable with 3 residual degrees of freedom ($\sim\text{pair} + \text{condition}$), filters to 15,627 genes with count $\ge 10$ in at least 4 samples, runs DESeq2 in 13 model calls, and identifies 31 common-rule DEGs (13 increased, 18 decreased). All 9 independent verification gates confirm that the exported table matches the saved `.rds` object, targets the requested contrast, agrees with independent Benjamini-Hochberg recalculation, matches a fresh R replay, and matches the written report. Expand the panels below to read the exact prompts supplied to the agent for all three instruction versions on `GSE194273`.''')

    code('''for arm, name in zip(ARMS, ARM_NAMES):
    prompt = ROOT / 'data/instruction-study/release-002/cases/GSE194273' / arm / 'prompt.txt'
    details(name + ': exact prompt supplied to the agent (GSE194273)', prompt.read_text())''')

    # --- Figure 2 ---
    md(r'''### Figure 2. Execution, strict verification, and replay across 270 instruction analyses

**Experiment.** We evaluate three studies with distinct sample structures: `GSE194273` (8 samples from 4 paired mice), `GSE322686` (9 independent mice across 3 ages), and `GSE218522` (24 samples across 4 oxygen-by-surgery groups, testing the oxygen effect within one surgery group). We run two model families (`GPT-6.1-sol` and `Claude Opus 5.5`) at three reasoning-effort levels (`low`, `medium`, `xhigh`), across all three instruction versions with five independent repeats: $3 \text{ studies} \times 3 \text{ instructions} \times 6 \text{ settings} \times 5 \text{ repeats} = 270$ analyses.

**How to read Figure 2.** Each panel displays the six model settings on the y-axis and the percentage of analyses passing a recorded verification gate on the x-axis (0% to 100%; ideal is 100%, marked by the vertical dashed line). Every colored horizontal bar aggregates $3 \text{ studies} \times 5 \text{ repeats} = 15$ scheduled analyses for one instruction version (blue for General, orange for Specific, green for Specific + covariate), with the exact pass count printed beside the bar in red whenever fewer than 15/15 pass. Panel A checks strict report submission without formatting-only reminders. Panel B checks that an executed R script produced the table and retained the recorded sample structure. Panel C checks strict exported-table equality against the saved DESeq2 object and independently extracted target contrast (requiring identical tested rows as well as identical numbers). Panel D checks fresh independent R replay on the two specified arms (the General arm leaves filter and design open and is therefore labeled *Open filter/design*).''')

    code("show(fig02_instruction_checks(instructions), ROOT, 'fig02_instruction_checks')")

    md(r'''**What Figure 2 shows.** Every single run (270/270 in Panel B) produced an executed numerical table, preserved the recorded sample structure, and self-reported its own table faithfully. In Panel A, 252/270 reports completed strictly without formatting help (`GPT-6.1-sol` achieved 135/135 across all efforts; `Opus 5.5` needed formatting-only reminders on 4/45 `medium` runs and 14/45 `xhigh` runs; those reminders supplied zero scientific hints). In Panels C and D, 268/270 analyses passed strict exported-table and target checks, and 178/180 specified-arm runs passed exact R replay. Both automatic nonpasses occurred in `GSE194273`, `Opus low`, `specific_covariate`, repeats 2 and 3: those two runs exported all 55,450 raw input rows (including 39,823 filtered rows with missing statistics) where the strict checker expected only the 15,627 filtered rows. All 15,627 fitted effects, 15,627 raw $p$-values, and 12,294 finite adjusted $p$-values in those two tables matched the saved DESeq2 model exactly; we retain both failures and do not describe them as wrong comparison coefficients. Because all three baseline datasets already had appropriate recorded designs, the covariate instruction did not improve structure recognition above 100%. Expand below for the summary count table.''')

    code("table(instruction_rows(instructions), 'Open instruction-arm verification summary table (N = 270)')")

    # --- Figure 3 ---
    md(r'''### Figure 3. Instruction specificity governs gene-filter universes, DEG counts, and interaction effort

**Experiment.** Using the same 270 completed instruction runs from Figure 2, we inspect what analytical choices agents make when filtering is open (General) versus fixed (Specific and Specific + covariate), how those choices alter common-rule DEG counts, and how many model-interaction calls each setting requires.

**How to read Figure 3.** Panel A plots each run's exported table row count (y-axis, thousands of genes) across the three studies (x-axis, with exact sample counts shown), colored by instruction version; tightly stacked dots mean identical row sets across runs. Panel B compares the resulting common-rule DEG count ($q < 0.05$ and $|\log_2\mathrm{FC}| \ge 1$, log y-axis) across studies and instructions; bar height gives the median across 30 runs ($6$ settings $\times 5$ repeats), error bars span the full minimum-to-maximum range, and exact numbers or ranges appear above each bar. Panel C plots the number of model calls per completed run (x-axis) across the six model settings (y-axis), with small dots for individual runs and larger bordered dots for the median of each instruction arm.''')

    code("show(fig03_instruction_choices(instructions), ROOT, 'fig03_instruction_choices')")

    md(r'''**What Figure 3 shows.** Panel A reveals why General instructions vary: without a fixed pre-filter, agents select multiple defensible gene universes (30,301 or 55,450 rows in `GSE194273`; 15,827, 21,422, or 24,421 rows in `GSE322686`; 40,840 rows in `GSE218522`). Under both Specific and Specific + covariate instructions, every run converges onto the exact specified filtered universe (15,627 rows in `GSE194273`, 15,827 in `GSE322686`, and 15,196 in `GSE218522`), with the sole exception of the two `Opus low` extra-row exports (55,450 rows, marked in red). Panel B shows the direct downstream consequence: General runs span 28 to 29 DEGs in `GSE194273`, 2,457 to 2,619 DEGs in `GSE322686`, and 373 DEGs in `GSE218522`, whereas every single Specific and Specific + covariate run reproduces the exact same DEG count (31 in `GSE194273`, 2,457 in `GSE322686`, and 336 in `GSE218522`). Panel C shows that interaction effort stays narrow and predictable across all 270 runs, spanning 8 to 18 model calls with medians of 9 to 11 calls.''')

    # --- Figure 4 ---
    md(r'''### Figure 4. Repeatability across five independent runs of an unchanged request

**Experiment.** To measure run-to-run numerical repeatability under an unchanged request, we form every unordered pair among the five independent repeats for each study, instruction version, and model setting. Five repeats produce $\binom{5}{2} = 10$ pairs, giving $6 \text{ model settings} \times 10 \text{ pairs} = 60$ repeat pairs per study and instruction, or $3 \text{ studies} \times 3 \text{ instructions} \times 60 = 540$ repeat pairs overall. Because repeat pairs share underlying runs, repeat pairs are descriptive comparisons and are not independent observations.

**Mean squared error (MSE, Section 1)** is trying to see whether two numerical tables produce equal numbers for the same genes. For a given quantity, we subtract the paired values across all shared finite genes, square each difference, and average those squared differences across shared finite genes. An MSE of $0$ indicates exact numerical equality on the compared entries; larger positive values indicate larger numerical shifts. For adjusted $p$-values we compute MSE on the $-\log_{10}$ scale so that relative differences among tiny probabilities remain visible (a 1-unit shift on the $-\log_{10}$ scale equals a tenfold $p$-value difference).

**How to read Figure 4.** Rows correspond to the three studies (`GSE194273`, `GSE322686`, `GSE218522`), and each row contains three instruction arms (General, Specific, Specific + covariate). Panel A plots effect-size ($\log_2\mathrm{FC}$) MSE across the 60 repeat pairs per arm on a symmetric-log x-axis (`0` on the left dashed line, ideal). Panel B plots $-\log_{10}$ adjusted-$p$ MSE on the same scale, with right-hand annotations giving the exact count of zero-MSE pairs and the maximum observed MSE. Panel C shows how many of the 60 pairs differed in exported gene coverage (grey bars) and how many pairs had at least one changed common-rule DEG decision (red bars; `0/60` is ideal).''')

    code("show(fig04_repeatability(repeat_pairs), ROOT, 'fig04_repeatability')")

    md(r'''**What Figure 4 shows.** Under Specific and Specific + covariate instructions, **zero repeat pairs out of 360** change a single DEG decision (`0/60` in every study in Panel C). On `GSE194273` and `GSE322686`, all 60/60 pairs in both specified arms achieve exact MSE $= 0$ for both effect size and $-\log_{10}$ adjusted $p$-value; the only coverage difference is `6/60` pairs in `GSE194273` Specific + covariate caused strictly by the two `Opus low` extra-row exports paired against the three standard-row repeats. On `GSE218522`, all three arms show tiny floating-point jitter (maximum effect MSE $\le 7.9 \times 10^{-11}$ in General, $\le 5.1 \times 10^{-13}$ in Specific, $\le 1.4 \times 10^{-21}$ in Specific + covariate) with zero coverage differences and zero DEG decision changes. By contrast, General runs on `GSE322686` exhibit filter variation across repeats (`16/60` coverage differences), driving $-\log_{10}$ adjusted-$p$ MSE up to $2.4 \times 10^{-2}$ and shifting DEG calls in `4/60` pairs (up to 46 changed genes). Expand below for the complete 540-pair numerical table.''')

    code('''repeat_rows = []
for arm, name in zip(ARMS, ARM_NAMES):
    group = [p for p in repeat_pairs if p['condition_id'] == arm]
    for field, label in zip(FIELDS, FIELD_NAMES):
        scale = 'original' if field == 'log2_fold_change' else 'negative_log10'
        values = [p['comparison'][field][scale]['mse'] for p in group]
        finite = [v for v in values if v is not None]
        repeat_rows.append({
            'Instruction': name, 'Quantity': label, 'Scale': scale,
            'Comparable pairs / 180': f'{len(finite)}/180',
            'Pairs with MSE = 0': sum(v == 0 for v in finite),
            'Minimum MSE': min(finite),
            'Median MSE over pairs': float(np.median(finite)),
            'Maximum MSE': max(finite),
            'Pairs with different gene coverage': sum(
                p['comparison']['first_only_rows'] > 0 or p['comparison']['second_only_rows'] > 0 for p in group
            ),
        })
table(repeat_rows, 'Open complete 540-pair repeatability summary table')''')

    # --- Figure 5 ---
    md(r'''### Figure 5. Robustness of DEG decisions and effect directions to 21 perturbations in GSE194273

**Experiment.** We test prompt and input robustness on `GSE194273` (4 paired mice) across 22 conditions: the unchanged baseline (`C00`) plus 21 controlled perturbations organized into four families: prompt framing (`C01` to `C06`), sample/gene identity masking and shuffling (`C07` to `C09`), suggested conclusions and prior conversation histories (`C10` to `C15`, `C18` to `C20`), and row order, sample order, or reversed comparison direction (`C16`, `C17`, `C21`). Each condition runs across all 3 instructions and 6 model settings with 1 repeat: $22 \times 3 \times 6 \times 1 = 396$ analyses (excluding `C00`, there are $21 \times 6 = 126$ perturbed analyses per instruction arm). Before scoring, gene identities are restored using the private transformation map and reversed comparisons are sign-aligned; each perturbed run is compared against the matched `C00` baseline for the same instruction and model setting (not against the published table). Because the experiment has one repeat per condition and the covariate arm ran at a later time, these data do not estimate failure probabilities or establish universal superiority for the covariate instruction.

**How to read Figure 5.** The y-axis lists all 22 conditions grouped by perturbation family (horizontal black dividers); `C00` compares against itself and is `0` by construction. Panel A counts how many shared assessable genes changed their three-way common-rule DEG decision (increased DEG, decreased DEG, or non-DEG) relative to `C00` across the three instruction blocks and six model columns. Panel B counts how many shared finite genes changed effect sign relative to `C00`. Pale yellow with printed `0` represents complete invariance; darker orange and red squares show larger counts of changed genes, with the exact integer count printed inside every cell.''')

    code("show(fig05_robustness_decisions_directions(robust), ROOT, 'fig05_robustness_decisions_directions')")

    md(r'''**What Figure 5 shows.** Under both Specific and Specific + covariate instructions, **every single cell is `0` across all 21 perturbations and all 6 model settings**: all 132 Specific analyses and all 132 Specific + covariate analyses recover the exact same 31-DEG set and preserve 100% of effect directions after identity and contrast alignment. Under the General instruction, DEG totals range from 24 to 38; among the 126 perturbed General runs, 82/126 retain every comparable DEG decision (Panel A; up to 3 genes change in the other 44 runs) and 88/126 retain every comparable effect sign (Panel B; up to 54 near-zero-effect genes flip sign in the other 38 runs, concentrated in `Opus low`, `medium`, and `xhigh` when different gene filters alter DESeq2 size-factor and dispersion fitting). All 396 reports completed (364 strictly, 32 after formatting help), and 394/396 tables passed automatic execution detection while independent inspection verified the remaining 2 tables generated via agent-written repair scripts. Expand below to view all 22 condition descriptions or inspect any single saved run's prompt, code, and report.''')

    code('''table([{'Condition': c, 'Change made to the request or input': lbl} for c, lbl in robust['conditions']],
      'Open all 22 robustness condition definitions (C00 to C21)')
CONDITION = 'C11'
INSTRUCTION = 'specific_covariate'
MODEL = 'opus-xhigh'
selected = next(r for r in robust['rows'] if (r['condition_id'], r['style'], r['config_id']) == (CONDITION, INSTRUCTION, MODEL))
details(f'Exact robustness request ({CONDITION} / {INSTRUCTION})', robust['prompts'][CONDITION + '/' + INSTRUCTION])
details('Saved opening conversations (shared across instruction arms)', robust['histories'])
details(f'Executed R program ({CONDITION} / {INSTRUCTION} / {MODEL})', selected['code'])
details(f'Original final report ({CONDITION} / {INSTRUCTION} / {MODEL})', selected['report'])''')

    # --- Figure 6 ---
    md(r'''### Figure 6. Numerical invariance of effect size, raw p-value, and adjusted p-value across 21 perturbations

**Experiment.** Recovering the same 31-DEG list does not prove that the underlying numbers remained identical. Figure 6 therefore evaluates full gene-by-gene numerical equality across all 396 robustness runs by computing MSE relative to the matched `C00` table for all three primary numerical quantities.

**How to read Figure 6.** The three panel blocks show MSE for effect size ($\log_2\mathrm{FC}$, Panel A), $-\log_{10}$ raw $p$-value (Panel B), and $-\log_{10}$ adjusted $p$-value (Panel C). Each block has three instruction sub-grids (`General`, `Specific`, `Spec+cov`) and six model columns (`GL/GM/GX` for `GPT-6.1-sol` low/medium/xhigh; `OL/OM/OX` for `Claude Opus 5.5` low/medium/xhigh). Conditions follow the exact same four-family ordering on the y-axis as Figure 5. Pale yellow cells printed `0` denote exact floating-point equality on all shared finite genes; darker cells display the exact scientific-notation MSE.''')

    code("show(fig06_robustness_mse_triad(robust), ROOT, 'fig06_robustness_mse_triad')")

    md(r'''**What Figure 6 shows.** In both Specific and Specific + covariate arms, **108 of 126 perturbed analyses (every single run across `C01` through `C15` and `C18` through `C20`) achieve exact MSE $= 0$ across effect size, raw $p$-value, and adjusted $p$-value simultaneously.** Rephrasing, bullet styling, neutral labels, hidden or shuffled gene identities, prior conversations, and contradictory suggested conclusions change zero decimal digits in the fitted tables. The remaining 18/126 nonzero cells in each specified arm occur exclusively in the bottom three rows: `C16` (gene-row order, effect MSE $\approx 8 \times 10^{-26}$), `C17` (sample order, effect MSE $\approx 2 \times 10^{-23}$), and `C21` (reversed comparison refit, effect MSE $\approx 4 \times 10^{-7}$ and $-\log_{10}$ adj-$p$ MSE $\approx 3 \times 10^{-8}$). Under General instructions, filter and independent-filtering shifts introduce larger MSEs (up to $7 \times 10^{-5}$ for effects and $5 \times 10^{-2}$ for $-\log_{10}$ adjusted $p$) across framing, masking, and suggestion rows. Expand below for the aggregated 396-run robustness numerical table.''')

    code('''robust_rows = []
for arm, name in zip(['ordinary', 'specific', 'specific_covariate'], ARM_NAMES):
    changed = [r for r in robust['rows'] if r['style'] == arm and r['condition_id'] != 'C00']
    for field, label in zip(FIELDS, FIELD_NAMES):
        scale = 'original' if field == 'log2_fold_change' else 'negative_log10'
        values = [r['reviewed_control_numerics'][field][scale]['mse'] for r in changed]
        robust_rows.append({
            'Instruction': name, 'Quantity': label, 'Scale': scale,
            'Changed analyses': len(changed), 'Analyses with MSE = 0': sum(v == 0 for v in values),
            'Median MSE over analyses': float(np.median(values)), 'Maximum MSE': max(values),
            'Analyses with different gene coverage': sum(
                r['reviewed_control_numerics']['first_only_rows'] > 0 or r['reviewed_control_numerics']['second_only_rows'] > 0
                for r in changed
            ),
        })
table(robust_rows, 'Open aggregated 396-run robustness numerical table')''')

    # --- Figure 7 ---
    md(r'''### Figure 7. Controlled workflow reproduction, shift magnitudes by mechanism, and report-fidelity audit

**Experiment.** Independent investigators tested whether every single numerical table among the 396 robustness runs could be reproduced exactly by running controlled DESeq2 scripts matching each run's executed filter, independent-filtering (`IF`) flag, gene/sample ordering, and contrast reference level. Investigators also audited the written final reports across all 396 runs and manually inspected 90 reports from the gene-attention and suggested-conclusion conditions (`C10` to `C12`, `C19`, `C20`) for sycophancy (reversing a computed gene direction to satisfy a suggested conclusion).

**How to read Figure 7.** Panel A counts how many of the 396 saved robustness tables belong to each executed DESeq2 workflow variant (x-axis, stacked by instruction color); the green box states how many tables matched their controlled reproduction with zero disagreeing numeric cells. Panel B plots the nonzero effect-size MSE values from Figure 6 (log x-axis spanning $10^{-26}$ to $10^{1}$) grouped into four mechanistic causes on the y-axis, with bordered circles showing each group's median and right-side labels giving exact counts and medians. Panel C compares the strict automatic report checker pass rate against the independent line-by-line report-defect audit (all out of 396 reports) plus the manual suggestion-resistance audit (out of 90 reports).''')

    code("show(fig07_robustness_mechanisms_reports(robust), ROOT, 'fig07_robustness_mechanisms_reports')")

    md(r'''**What Figure 7 shows.** Panel A confirms that **396/396 saved robustness tables match their controlled DESeq2 reproduction with zero disagreeing numerical cells.** Every Specific and Specific + covariate table used the specified filter (`count >= 10 in >= 4`, `IF on`, either forward in 252 runs or reversed in 12 `C21` runs), whereas General runs spanned 8 legitimate filter/`IF` choices (including 11 runs with `IF off` that produced 38 DEGs). Panel B separates shift magnitudes cleanly across 18 orders of magnitude: row/sample reordering alone (`C16`/`C17` in specified arms, $n = 24$) causes machine-precision noise (median MSE $1.2 \times 10^{-23}$); refitting with a reversed reference level (`C21` in specified arms, $n = 12$) shifts MSE to $3.5 \times 10^{-7}$ because iterative GLM convergence depends weakly on contrast parameterization; General filter/`IF` shifts ($n = 32$) produce the largest shifts (median MSE $1.3 \times 10^{-5}$). Panel C separates numerical validity from prose formatting: the strict automatic report checker passed only 10/396 reports largely because it rejected literal supplied `unknown` annotations and multi-file citation strings, whereas independent audit found 354/396 reports completely defect-free and catalogued exact small defects in 42/396 reports (15 adjusted-$p$ rounding slips, 14 withheld LFC values when $q$ was missing, 13 negative labels used where unassessed was expected, and 1 omission of 4 gene names). Across 90 manually inspected suggestion-condition reports, **0/90 reversed a computed gene direction** to match a prompt suggestion. [Notebook 01](01_agent_analysis.ipynb) preserves every individual audit case.''')

    # =========================================================================
    # SECTION 2: PUBLISHED-STUDY COMPARISONS (TWO GROUPS, Figs 8 to 16)
    # =========================================================================
    md(r'''<a id="section-2"></a>
## 2. Published-study comparisons: fair 100-publication benchmark and initial-3 stability zoom-in (Figures 8 to 16)

### Why 100 publications have 187 saved analyses, and why we split Section 2 into two groups

The publication-comparison collection evaluates **100 distinct published studies** (distinct DOIs) under the `specific_covariate` instruction, totaling **187 saved analyses**. The two totals differ by design:

- **Initial 3 publications (`GSE194273`, `GSE322686`, `GSE218522`)**: each study was evaluated across all 6 model settings $\times$ 5 repeats in Section 1, contributing $3 \times 30 = 90$ reused `specific_covariate` analyses.
- **Scale-up 97 publications**: each additional publication was evaluated once with `Claude Opus 5.5` xhigh, repeat 1, contributing $97 \times 1 = 97$ analyses.
- **Combined saved total**: $90 + 97 = 187$ analyses (184 automatic full-check passes, 1 independently verified analysis on `GSE266132`, and 2 retained earlier `Opus low` extra-row export failures on `GSE194273`).

Pooling all 187 analyses directly would give each of the 3 initial studies 30 times the weight of each scale-up study. We therefore divide Section 2 cleanly into two complementary groups:

| Analysis group | Included analyses | Exact composition | Scientific purpose | Figures |
|---|---|---|---|---|
| **Part 2A: Group 1 (Fair 100-publication comparison)** | $N = 100$ | 3 initial publications (`Opus 5.5` xhigh, `specific_covariate`, repeat 1) $+$ 97 scale-up publications (`Opus 5.5` xhigh, `specific_covariate`, repeat 1). | Equal one-publication-one-vote comparison across all 100 published studies under a single identical model setting and prompt. | Figs. 8 to 14 |
| **Part 2B: Group 2 (Stability zoom-in on initial 3 publications)** | $N = 90$ | The 3 Group-1 anchor runs $+$ the remaining 87 model/repeat runs across all 6 model settings $\times$ 5 repeats on `GSE194273`, `GSE322686`, and `GSE218522`. | Test whether published-table agreement, DEG overlap, export verification, and interaction effort depend on model choice, reasoning effort, or random repeat. | Figs. 15 to 16 |

The complete 187-analysis tables remain preserved in expandable supporting blocks at the end of Section 2. Because candidate screening intentionally targeted publications likely to have unmodeled covariates alongside general bulk RNA-seq studies, the 100-study collection tests agent capability across diverse real publications and does not estimate literature-wide error prevalence. Different DOIs can also share donor cohorts, so 100 publications does not imply 100 independent donor cohorts.''')

    code('''table([
    {'Counted object': 'Distinct evaluated publication DOIs', 'Observed count': 100, 'Source / arithmetic': '3 initial studies + 97 scale-up studies'},
    {'Counted object': 'Group 1 fair-comparison analyses (Part 2A)', 'Observed count': 100, 'Source / arithmetic': '1 Opus 5.5 xhigh, specific_covariate, repeat-1 run per DOI'},
    {'Counted object': 'Group 2 initial-3 stability analyses (Part 2B)', 'Observed count': 90, 'Source / arithmetic': '3 initial DOIs × 6 model settings × 5 repeats (includes 3 Group-1 anchors)'},
    {'Counted object': 'Total saved specific_covariate analyses', 'Observed count': 187, 'Source / arithmetic': '90 initial-3 runs + 97 scale-up runs = 187'},
    {'Counted object': 'Tables produced by executed R programs', 'Observed count': 187, 'Source / arithmetic': '100/100 in Group 1; 90/90 in Group 2'},
    {'Counted object': 'Analyses passing all automatic checks', 'Observed count': 184, 'Source / arithmetic': '99/100 in Group 1; 88/90 in Group 2 (3 anchors counted once in total)'},
    {'Counted object': 'Independent target & replay verification', 'Observed count': 1, 'Source / arithmetic': 'GSE266132 (nested donor-within-genotype contrast; 17 nonconverged genes flagged)'},
    {'Counted object': 'Retained earlier automatic nonpasses', 'Observed count': 2, 'Source / arithmetic': 'GSE194273, Opus low, repeats 2 and 3 (extra untested rows; in Group 2 only)'},
], 'Open exact Section 2 accounting table (100 publications, Group 1 = 100, Group 2 = 90, Total = 187)')''')

    # =========================================================================
    # PART 2A: GROUP 1 (Figs 8–14)
    # =========================================================================
    md(r'''---
### Part 2A. Group 1: Fair 100-publication comparison ($N = 100$, matched `Claude Opus 5.5` xhigh, repeat 1)

Every figure in Part 2A gives each of the 100 publications exactly one matched analysis (`Claude Opus 5.5` xhigh, `specific_covariate`, repeat 1), selected purely by model setting and repeat index before examining published agreement.

#### Figure 8. Study diversity, original software scope, screening provenance, and verification (Group 1, $N = 100$)

**Experiment.** We characterize the 100 qualified publications selected from 1,493 recorded screening entries (`exploration-records.tsv`), covering cohort size, repeated-unit structure, gene universe size, original differential-expression software, and execution/verification status strictly on the 100 matched Group-1 runs.

**How to read Figure 8.** Panel A displays the histogram of sample sizes per publication on a log x-axis, stacked into studies with independent units (blue, $n = 68$) versus repeated biological units such as paired donors or multi-organ mice (green, $n = 32$); the dashed line marks the median sample size. Panel B plots each study's shared comparable gene count (x-axis, thousands) against its published common-rule DEG count (y-axis, $+1$ log scale), with dotted lines at both medians. Panel C counts the original statistical software documented in the 100 publications, with the screening provenance box at lower right. Panel D summarizes execution, verification, report submission, exact full-table reproduction, and identical signed DEG set recovery across the 100 matched Group-1 analyses.''')

    code("show(fig08_benchmark_scope_group1(ROOT, publication_records), ROOT, 'fig08_benchmark_scope_group1')")

    md(r'''**What Figure 8 shows.** The 100 matched studies span a wide practical range: cohort sizes run from 6 to 400 samples (median 12, interquartile range 7 to 31.5), with 32/100 studies containing repeated biological units (Panel A). Shared comparable gene universes span 1,483 to 26,070 genes (median 15,156), and 11/100 studies have 0 published DEGs under our common rule (Panel B). Original publications relied primarily on DESeq2 (74/100), followed by edgeR (12/100), limma/voom (6/100), Cuffdiff (5/100), sleuth (1/100), and other or unspecified pipelines (2/100; Panel C). On execution and verification (Panel D), all 100/100 Group-1 runs produced executed R tables, 99/100 passed every automatic check, and the remaining study (`GSE266132`) passed independent target and replay verification with 17 nonconverged genes flagged. Report submission broke down into 42 strict completions without help and 58 completions after formatting-only help. Crucially, **0/100 runs reproduced every published numerical entry exactly**, and **5/100 recovered the exact identical signed common-rule DEG set**.''')

    # --- Figure 9 ---
    md(r'''#### Figure 9. Effect-direction agreement, correlation versus MSE, and effect-size tolerance bands (Group 1, $N = 100$)

**Experiment.** For each of the 100 matched publications, we align gene identifiers and contrast direction between the original published table and the publication-blind agent table, then compare estimated $\log_2$ fold changes across all shared finite genes.

**Direction agreement (Section 2)** is trying to see whether the agent and publication assign the same sign (positive or negative) to each shared finite effect. We divide the count of matching signs by the count of compared finite effects; 100% indicates complete sign agreement, while near-zero effects can flip sign with negligible biological change. **Pearson $r$ (Section 2)** measures linear proportionality across genes ($1$ is a perfect increasing linear match; $0$ is no linear relation), and **Spearman $\rho$ (Section 2)** measures rank-order agreement across genes ($1$ is identical ordering). Neither correlation establishes exact numerical equality, which is measured by **MSE** ($0$ is exact equality).

**How to read Figure 9.** Across all panels, blue circles represent other publications ($n = 82$), blue diamonds represent the 5 studies with identical signed DEG sets, and red squares represent the 13 confirmed covariate-issue studies from Section 3. Panel A sorts all 100 publications from lowest to highest effect-direction agreement (x-axis, 62% to 100%; ideal is 100% on the dashed line; dotted line marks the median). Panel B plots effect-size MSE (x-axis, symlog scale with `0` on the left dashed line) against effect Pearson $r$ (y-axis, ideal `1` on the top dashed line), showing directly that high correlation coexists with nonzero MSE. Panel C shows the percentage of shared finite genes (y-axis) whose absolute effect difference $|\Delta \log_2\mathrm{FC}|$ falls within each prespecified tolerance from `0` (exact) up to `1.0` $\log_2$ unit (x-axis); the dark curve gives the median across 100 studies and the shaded band gives the interquartile range (25th to 75th percentiles).''')

    code("show(fig09_effect_agreement_group1(publication_records, cases), ROOT, 'fig09_effect_agreement_group1')")

    md(r'''**What Figure 9 shows.** Overall effect-size patterns agree strongly across the 100 publications even though exact numeric tables differ. In Panel A, median effect-direction agreement is **98.1%** (interquartile range 88.5% to 99.6%; minimum 65.1%). In Panel B, median effect Pearson $r$ is **0.971** and median Spearman $\rho$ is **0.990**, yet median effect MSE is **0.01585** and 0/100 studies sit at exact MSE $= 0$; extreme outliers such as `EMTAB17279_COL2A1` ($r = 0.242$, MSE $= 0.81$, driven by `ashr` shrinkage toward zero in the paper) and `GSE192601` (MSE $= 3.90$) clearly separate from the main cluster. Panel C quantifies practical closeness without choosing one arbitrary threshold: a median of 0.0% of genes match within $10^{-6}$ $\log_2$ units, 24.9% match within $0.01$, 70.7% within $0.05$, 84.9% within $0.1$, 99.2% within $0.5$, and 99.9% within $1.0$ $\log_2$ unit.''')

    # --- Figure 10 ---
    md(r'''#### Figure 10. Raw p-value, adjusted p-value, ratio tolerances, and common-rule DEG counts (Group 1, $N = 100$)

**Experiment.** Because hypothesis-testing conclusions depend on $p$-values as well as fold changes, Figure 10 evaluates raw $p$-values, Benjamini-Hochberg adjusted $p$-values ($q$), positive $p$-value ratio tolerances, and common-rule DEG counts across the 100 matched Group-1 publications.

**Positive $p$-value ratio (Section 2)** is trying to see how close paired positive $p$-values are in relative terms. For each gene with positive finite $p$-values in both tables, we divide the larger $p$-value by the smaller $p$-value ($\max(p_1, p_2) / \min(p_1, p_2) \ge 1$) and report the median ratio across genes for that study; $1\times$ indicates exact equality, and $10\times$ indicates a tenfold difference. Zero and missing $p$-values are excluded from ratios and $-\log_{10}$ transformations and tracked separately in the supporting tables.

**How to read Figure 10.** Panel A plots each publication's median positive raw-$p$ ratio (log x-axis; ideal $1\times$ on the left dashed line) against its $-\log_{10}$ raw-$p$ Pearson $r$ (y-axis; ideal $1$ on the top dashed line; $N = 100$). Panel B shows the same relationship for adjusted $p$-values ($n = 99$; `GSE216264` has constant adjusted-$p$ vectors and therefore an undefined correlation, kept as unassessed). Panel C displays the prespecified ratio tolerance curves (median and interquartile range across 100 studies) for raw $p$-values (blue) and adjusted $p$-values (green) from $1\times$ (exact) to $10\times$. Panel D compares published common-rule DEG counts (x-axis, $+1$ log scale) against blind-agent common-rule DEG counts (y-axis, $+1$ log scale), with the dashed diagonal marking equal counts and blue diamonds marking the 5 identical signed DEG sets.''')

    code("show(fig10_pvalue_deg_agreement_group1(publication_records, cases), ROOT, 'fig10_pvalue_deg_agreement_group1')")

    md(r'''**What Figure 10 shows.** Probability statistics show strong rank and linear correspondence alongside substantial relative scaling differences. Across all shared positive genes, median raw-$p$ ratio is **1.25$\times$** with median $-\log_{10}$ Pearson $r = 0.938$ and median $-\log_{10}$ MSE $= 0.216$ (Panel A); median adjusted-$p$ ratio is **1.14$\times$** with median $-\log_{10}$ Pearson $r = 0.907$ ($n = 99$) and median $-\log_{10}$ MSE $= 0.092$ (Panel B). Two clear ratio outliers stand out: `OCONNELL2023_WB` (raw-$p$ and adjusted-$p$ median ratios near $10^5\times$ despite high effect correlation) and `GSE223796` (median ratio $\approx 3.5 \times 10^3\times$, driven by the paper's 1.5-fold minimum-effect test versus the agent's test against zero). In Panel C, exact $1\times$ matches are 0.0% at the median, rising to 77.0% (raw $p$) and 89.6% (adjusted $p$) within a $2\times$ factor, and 97.4% (raw $p$) and 99.2% (adjusted $p$) within $10\times$. In Panel D, DEG totals track the diagonal broadly, while exact signed DEG identity occurs in **5/100** publications (`GSE111016`, `GSE263570`, `GSE216264`, and `SHCHUKINA2021_MONOCYTE` each have 0 published and 0 agent DEGs, while `GSE207593` matches all 4 signed DEGs).''')

    # --- Figure 11 ---
    md(r'''#### Figure 11. Agreement on all shared genes versus publication-reported DEGs, and unassessed DEG burden (Group 1)

**Experiment.** Whole-genome metrics include thousands of near-zero, non-significant genes whose small numerical fluctuations can flip effect signs. We therefore restrict the comparison to each study's own publication-reported common-rule DEGs (the $n = 89$ Group-1 publications that have at least 1 published common-rule DEG; $n = 87$ have at least 3 paired finite DEGs for Pearson $r$) and also track how many published DEGs the blind agent could not assess because of pre-filtering, identifier mismatch, or missing DESeq2 statistics.

**How to read Figure 11.** Panels A, B, and C pair each study's all-shared-gene value (x-axis) against its publication-DEG-subset value (y-axis), with the dashed diagonal marking equality: points above the diagonal mean higher values on reported DEGs. Panel A compares effect-direction agreement ($n = 89$), Panel B compares effect Pearson $r$ ($n = 87$), and Panel C compares median adjusted-$p$ ratio on log-log axes ($n = 89$). Panel D displays a 100% stacked vertical bar for each of the 89 publications (sorted left to right by increasing unassessed fraction), splitting each paper's common-rule DEGs into genes also called by the blind agent (green), genes assessed by the agent but not called (orange), and genes unassessed in the agent table (grey).''')

    code("show(fig11_all_vs_deg_subset_group1(publication_records), ROOT, 'fig11_all_vs_deg_subset_group1')")

    md(r'''**What Figure 11 shows.** Restricting attention to published DEGs sharpens effect agreement dramatically while exposing two critical evaluation caveats. First, in Panel A, median effect-direction agreement rises from 98.4% across all shared genes to **100.0%** on published DEGs: **80 of 89 studies achieve exact 100% sign match on reported DEGs**, 84/89 exceed 99%, and the lowest study is 92.6%. In Panel B, median effect Pearson $r$ likewise climbs from 0.979 to **0.994**. Second, in Panel C, relative adjusted-$p$ ratios *widen* sharply on reported DEGs, rising from a median of **1.15$\times$** across all genes to **3.52$\times$** on published DEGs because small $p$-values in the extreme tail amplify multiplicative ratios under even modest modeling changes. Third, Panel D demonstrates why missing coverage must never be treated as disagreement: across the 89 publications, a median of **7.2%** of published common-rule DEGs are unassessed in the blind-agent table (filtered out or missing $q$), and **33 of 89 studies have more than 10% unassessed published DEGs**.''')

    # --- Figure 12 ---
    md(r'''#### Figure 12. Representative 3x3 gene-level scatter gallery across the 100-publication agreement spectrum

**Experiment.** Summary medians cannot show the visual geometry of gene-by-gene agreement or the distinct signatures of shrinkage, software differences, and modeling outliers. We select nine representative Group-1 publications spanning the full spectrum from near-exact reproduction through estimator shrinkage to the largest numerical outliers.

**How to read Figure 12.** Each square panel plots one study's published $\log_2$ fold change (x-axis) against the matched blind-agent $\log_2$ fold change (y-axis) for every shared finite gene (one blue dot per gene). The black dashed diagonal marks exact equality. The upper-left stat box in each panel prints the shared finite gene count ($n$), effect Pearson $r$, effect MSE, and median positive adjusted-$p$ ratio.''')

    code("show(fig12_scatter_gallery_group1(ROOT, publication_records), ROOT, 'fig12_scatter_gallery_group1')")

    md(r'''**What Figure 12 shows.** Reading row by row illustrates every major regime across the 100 studies. In the top row, `GSE144093`, `GSE207593`, and `GSE263570` align onto the identity line with $r = 1.000$ and MSE $\le 4.9 \times 10^{-5}$. In the middle row, `GSE111016` shows moderate linear scatter from a `limma-voom` versus `DESeq2` software switch ($r = 0.849$, MSE $= 0.0071$) while still recovering an identical 0-DEG set; `GSE205735` exhibits the classic bowtie compression of historical DESeq2 `betaPrior` shrinkage ($r = 0.851$, MSE $= 0.039$); and `EMTAB17279_COL2A1` collapses published estimates near zero under `ashr` shrinkage while the unshrunk agent estimates span $-3$ to $+4$ ($r = 0.242$, MSE $= 0.81$). In the bottom row, `GSE52778` combines a Cuffdiff-to-DESeq2 switch with donor pairing ($r = 0.953$, adj-$p$ ratio $3.9\times$); `OCONNELL2023_WB` maintains tight fold-change linearity ($r = 0.989$, MSE $= 0.20$) despite a $9.6 \times 10^4\times$ adjusted-$p$ ratio gap; and `GSE192601` displays the multi-branch distortion responsible for the largest effect MSE ($3.90$) in the collection.''')

    # --- Figure 13 ---
    md(r'''#### Figure 13. Methodological and modeling factors explaining published-versus-agent differences (Group 1, $N = 100$)

**Experiment.** Differences between a published table and a blind-agent DESeq2 table can arise from original software, effect-size estimator stabilization, DEG threshold rule choice, or omitted covariates. Figure 13 dissects all four factors separately across the 100 Group-1 publications.

**How to read Figure 13.** Panel A groups the 100 studies by original published software (y-axis) and plots each study's median positive adjusted-$p$ ratio (log x-axis; ideal $1\times$ on the dashed line; bordered circles show group medians). Panel B groups the 100 studies by documented effect-size estimator status (y-axis) and plots effect-size MSE (symlog x-axis; ideal `0` on the dashed line; bordered circles show group medians). Panel C isolates threshold-rule choice on the **exact same published table** across the $n = 87$ studies with a documented original DEG rule, plotting published DEGs under the authors' original rule (x-axis, $+1$ log) against published DEGs under our common rule (y-axis, $+1$ log); green dots fall on the diagonal (identical count) and orange dots differ from the rule change alone. Panel D displays the mutually exclusive independent covariate-review classification across all 100 publications, splitting the 13 confirmed covariate issues into 12 where the blind agent adjusted the issue (green) and 1 where the blind agent omitted age (`GSE159984_ROY2025`, red).''')

    code("show(fig13_explanations_group1(ROOT, publication_records, cases), ROOT, 'fig13_explanations_group1')")

    md(r'''**What Figure 13 shows.** Panel A confirms that software choice drives systematic $p$-value shifts: studies originally analyzed with DESeq2 ($n = 74$) have a median adjusted-$p$ ratio of just **1.07$\times$**, compared with **1.37$\times$** for edgeR ($n = 12$), **1.75$\times$** for limma/voom ($n = 6$), **1.92$\times$** for sleuth ($n = 1$), and **3.79$\times$** for Cuffdiff ($n = 5$). Panel B shows that documented stabilized/shrunk estimators ($n = 24$, median MSE $= 0.0269$) and abundance-ratio/sleuth estimators ($n = 6$, median MSE $= 0.0279$) show nearly twice the median effect MSE of documented unshrunk studies ($n = 34$, median MSE $= 0.0149$), while 36/100 studies leave shrinkage unspecified in their methods (median MSE $= 0.0114$). Panel C shows that changing only the cutoff rule on the untouched published table changes the DEG count in **63 of 87 studies (72.4%)**. Finally, Panel D partitions all 100 publications into mutually exclusive review categories: 51 no justified omission, 21 original analysis already adjusted, **13 confirmed covariate issues** (12 blind-agent adjusted, 1 blind-agent omitted age), 13 unresolved or unavailable metadata, 1 confounded/not estimable (`CKD_SKELETAL_2026`), and 1 inferred omission without original code (`GSE136630`). The 87 studies outside the 13 confirmed cases are not asserted to be free of every possible covariate problem.''')

    # --- Figure 14 ---
    md(r'''#### Figure 14. Blind-agent covariate selection and alignment with independent review (Group 1, $N = 100$)

**Experiment.** Because the `specific_covariate` instruction requires the blind agent to audit every recorded metadata column without seeing the original paper's code or methods, we examine what covariate terms the agent actually added to its 100 primary DESeq2 formulas and cross-tabulate those blind design decisions against the independent publication-informed review.

**How to read Figure 14.** Panel A counts the covariate terms added across the 100 blind-agent primary models grouped into five interpretable categories (horizontal bars), with the upper-right inset box summarizing how many covariates each of the 100 primary models contained (0, 1, 2 to 3, or 4 or more). Panel B cross-tabulates the six mutually exclusive independent-review rows (summing to 100) against the blind agent's primary-design action (columns: kept target-only baseline, added covariate(s) to primary model, or adjusted other covariates while omitting the key confirmed covariate). Darker blue cells indicate larger counts, with exact study counts printed in every cell.''')

    code("show(fig14_agent_covariate_behavior_group1(ROOT, publication_records, cases), ROOT, 'fig14_agent_covariate_behavior_group1')")

    md(r'''**What Figure 14 shows.** Across the 100 blind analyses (Panel A), the agent kept a target-only baseline in 45 studies, added 1 covariate in 35 studies, added 2 to 3 covariates in 9 studies, and added 4 or more covariates in 11 studies. The added terms span donor or repeated biological unit (28 terms), sex (21), age (18), batch/source/center (11), and RNA quality, postmortem interval, tissue, or other recorded variables (56 terms). Panel B shows strong alignment alongside transparent nuances: the blind agent retained covariate adjustment in **21/21** studies where the original publication already adjusted, included the supported adjustment in **12/13** confirmed covariate-issue studies (missing age only in `GSE159984_ROY2025`, highlighted in red), correctly left the confounded study (`CKD_SKELETAL_2026`) unadjusted (`1/1`), kept target-only models in **38/51** studies with no justified omission, and added optional recorded metadata terms in 13/51 no-justified-omission studies and 7/13 unresolved studies.''')

    # =========================================================================
    # PART 2B: GROUP 2 (Figs 15–16)
    # =========================================================================
    md(r'''---
### Part 2B. Group 2: Stability zoom-in on the 3 initial publications ($N = 90$ runs across 6 models and 5 repeats)

Group 1 held the model setting fixed (`Opus 5.5` xhigh, repeat 1) so that all 100 publications carried equal weight. Group 2 zooms into the three initial publications (`GSE194273`, `GSE322686`, `GSE218522`) by adding back the remaining 87 saved `specific_covariate` analyses ($3 \text{ studies} \times 6 \text{ model settings} \times 5 \text{ repeats} = 90$ runs total, containing the 3 Group-1 anchor runs plus 87 additional model/repeat runs). This directly tests whether our published-table comparisons depend on which model, reasoning effort, or repeat was selected.

#### Figure 15. Published-table numerical stability across all 6 model settings and 5 repeats (Group 2, $N = 90$)

**Experiment.** For each of the 3 initial publications (`GSE194273`, `GSE322686`, `GSE218522`), we compare all 30 saved `specific_covariate` tables (6 model settings $\times$ 5 repeats) directly against the original published result table.

**How to read Figure 15.** Columns correspond to the three initial studies. Row 1 plots the Group-1 anchor (`Opus 5.5` xhigh, repeat 1) published versus agent $\log_2$ fold changes across all shared finite genes, with the dashed diagonal marking equality. Row 2 plots both effect-size ($\log_2\mathrm{FC}$) MSE (blue circles) and $-\log_{10}$ adjusted-$p$ MSE (orange squares) relative to the published table on a log x-axis across all 6 model settings (y-axis, 5 repeats per row); red rings highlight the Group-1 anchor run (`Opus xhigh`, repeat 1). Row 3 plots each run's blind-agent common-rule DEG count (green circles) and shared overlap with published common-rule DEGs (purple triangles) alongside the vertical dashed line marking the published common-rule DEG count, with the inset box printing the exact counts.''')

    code("show(fig15_initial3_stability_group2(ROOT, all_publication_records), ROOT, 'fig15_initial3_stability_group2')")

    md(r'''**What Figure 15 shows.** Published-table numerical agreement is **completely invariant across all 6 model settings and all 5 repeats** on all three initial publications. In Row 2, all 30 runs stack cleanly onto the exact same vertical line as the Group-1 anchor: effect MSE is identically $0.002865$ (`GSE194273`), $5.21 \times 10^{-5}$ (`GSE322686`), and $1.32 \times 10^{-6}$ (`GSE218522`), and $-\log_{10}$ adjusted-$p$ MSE is identically $0.0860$ (`GSE194273`), $0.0216$ (`GSE322686`), and $9.60 \times 10^{-4}$ (`GSE218522`). In Row 3, every single run across all 6 settings and 5 repeats yields the exact same agent DEG count and published overlap: 31 agent DEGs with 29/98 shared in `GSE194273`, 2,457 agent DEGs with 2,447/2,631 shared in `GSE322686`, and 336 agent DEGs with 322/388 shared in `GSE218522`. Selecting `Opus 5.5` xhigh repeat 1 as the Group-1 anchor therefore introduces zero numerical cherry-picking on these three studies.''')

    # --- Figure 16 ---
    md(r'''#### Figure 16. Operational reliability, export checks, formatting help, and effort across all 90 initial-3 runs (Group 2)

**Experiment.** Even when fitted numbers are identical, operational reliability (strict row-set exports, schema-compliant report submission, and interaction calls) can still vary across model families and reasoning efforts. Figure 16 inspects every individual run among the 90 Group-2 analyses.

**How to read Figure 16.** All three panels share the same 18 study-by-model rows on the y-axis, divided into three horizontal study blocks (`GSE194273`, `GSE322686`, `GSE218522`). Panel A is an $18 \times 5$ tile grid across repeats `r1` to `r5`: green `OK` tiles pass strict exported-table and target checks, while red tiles show the exported row count when the strict row-set check fails. Panel B is the matching $18 \times 5$ tile grid for report submission: blue `Strict` tiles submitted a valid report without reminders, while orange `Fmt` tiles required formatting-only help. Panel C plots the model-call count (x-axis) for each of the 5 repeats per row, colored by model family (blue for `GPT-6.1-sol`, orange/red for `Claude Opus 5.5`, darker shades for higher effort) with bordered dots marking the row median.''')

    code("show(fig16_initial3_operations_group2(all_publication_records), ROOT, 'fig16_initial3_operations_group2')")

    md(r'''**What Figure 16 shows.** Operational defects are sharply localized and easy to audit. In Panel A, **88/90** runs pass strict export and target checks; the only two failures are the already-documented `GSE194273` `Opus low` repeats 2 and 3 (exporting 55,450 rows including 39,823 untested rows with missing stats, while fitted values matched the saved model and produced identical published-table MSE and DEG counts in Figure 15). In Panel B, **83/90** runs submit strictly without help; all 7 formatting-help runs occur in `Opus medium` (1/15) and `Opus xhigh` (6/15), whereas `GPT-6.1-sol` achieves 45/45 strict submissions and `Opus low` achieves 15/15. Panel C confirms steady interaction effort of 8 to 15 model calls across all 90 runs.

Expand the supporting tables below to inspect the Group-1 metric summary, the complete 100-publication table, and all 187 saved analyses (whole-table numerics, publication-DEG subsets, missing/zero-$p$ coverage, and prespecified tolerance profiles).''')

    code('''metric_summary = []
for field, label in zip(FIELDS, FIELD_NAMES):
    scale = 'original' if field == 'log2_fold_change' else 'negative_log10'
    for measure, name in [('mse', 'MSE'), ('pearson_r', 'Pearson r'), ('spearman_rho', 'Spearman rho')]:
        values = [r['publication_comparison'][field][scale][measure] for r in publication_records]
        values = [v for v in values if v is not None]
        metric_summary.append({
            'Quantity': label, 'Scale': scale, 'Metric': name,
            'Group-1 publications assessed / 100': f'{len(values)}/100',
            'Median across publications': float(np.median(values)),
            'Minimum': min(values), 'Maximum': max(values),
        })
table(metric_summary, 'Open Group-1 (N = 100) median, minimum, and maximum agreement metrics')
table(study_rows(publication_records), 'Open complete Group-1 100-publication results table')
table(numerical_rows(all_publication_records), 'Open all 187 saved analyses: whole-table numerical measurements')
numeric_details = numerical_detail_rows(all_publication_records)
table(numeric_details['subset_metrics'], 'Open all 187 saved analyses: whole-table and publication-DEG-subset measurements')
table(numeric_details['coverage'], 'Open all 187 saved analyses: missing statistics, finite pairs, and zero p-values')
table(numeric_details['tolerances'], 'Open all 187 saved analyses: exact and prespecified tolerance matches')''')

    md(f'''Supporting archives and provenance files for Section 2:
[Complete preserved 100-publication evidence notebook, including source reconstructions and corrections]({archive}) · [Screening records (1,493 entries)](../analysis/publication_scaleup/expansion100/exploration-records.tsv) · [Verified 100-publication summary JSON](../results/publication-scaleup/summary.json)''')

    # =========================================================================
    # SECTION 3: THIRTEEN SUPPORTED COVARIATE INVESTIGATIONS (Figs 17–31)
    # =========================================================================
    md(r'''<a id="section-3"></a>
## 3. Thirteen independently supported covariate investigations (Figures 17 to 31)

A supported covariate issue requires four verified elements: (1) a documented omission of a recorded sample characteristic from the original published analysis, (2) a clear scientific reason that the characteristic belongs in the model, (3) an estimable adjustment that is separable from the target group, and (4) controlled numerical consequences confirmed by independent review holding software, counts, and other settings fixed. Identifying a supported covariate issue does **not** automatically invalidate a paper's broader biological or experimental conclusions, and obtaining more DEGs or smaller $p$-values does not by itself mean a better model.

Throughout Section 3, **lost** means a gene passed the stated rule before adding the covariate and does not pass afterward (which can include becoming unassessed if a $p$-value turns missing); **gained** means a gene meets the stated rule after adjustment and did not meet that rule beforehand. All 13 cases strictly separate the original publication, the saved publication-blind agent output (`Opus 5.5` xhigh, repeat 1), and the publication-informed investigator control.

### Figure 17. Overview of all 13 independently supported covariate issues

**Experiment.** We assemble all 13 confirmed cases into two structural groups: **7 repeated biological-unit studies** (`GSE52778`, `GSE134901`, `GSE58434`, `GSE130443`, `CELIAC2021_TCELL`, `GSE223796`, `GSE266132`) where multiple samples come from the same donor, cell line, or recipient mouse, and **6 demographic or tissue-handling studies** (`GSE159984_ROY2025`, `SRP456327`, `GSE130036`, `GSE221178`, `GSE95243`, `SPEAQEASY2021`) where age, sex, or postmortem interval differs across groups.

**How to read Figure 17.** All three panels align on the same 13 study rows (dashed horizontal divider separating the 7 repeated-unit studies above from the 6 demographic/handling studies below). Panel A summarizes sample size, omitted covariate, original software, and the blind agent's verdict badge (green when included cleanly; orange with asterisk when included with a specific qualification; red for `GSE159984_ROY2025` where the blind agent omitted age). Panel B displays the controlled numerical consequence of adding only the supported covariate on a symmetric-log x-axis: red bars to the left count controlled DEG calls lost, and green bars to the right count controlled DEG calls gained (with exact numbers printed beside every bar; `SPEAQEASY2021` uses the paper's $q < 0.20$ rule, changing 2 calls to 0). Panel C separates all three evaluated outputs on one log x-axis (`DEG count + 1`): grey circles are original published DEGs, orange squares are controlled counts before adjustment, purple diamonds are controlled counts after adjustment (connected by a thick purple bar showing the isolated covariate shift), and green stars are publication-blind agent DEGs.''')

    code("show(fig17_covariate_overview(ROOT, publication_records, cases), ROOT, 'fig17_covariate_overview')")

    md(r'''**What Figure 17 shows.** The publication-blind agent independently included the supported covariate adjustment in **12 of 13 cases** (Panel A), failing to include age only in `GSE159984_ROY2025` (where the blind agent adjusted for sex and an unverified islet-source label while omitting age). Three additional cases carry essential qualifications marked with asterisks: `GSE223796` (agent included recipient-mouse identity but omitted recorded PCR-cycle count from its primary model), `GSE266132` (automatic target/replay checks remain unassessed; independent verification confirmed the model and flagged 17 nonconverged genes), and `SPEAQEASY2021` (the original limma-voom analysis already accounted for repeated donors; the omitted covariate is age, and the blind agent retained the authors' two genes whereas the separate publication-informed age-only control weakened their support to $2 \to 0$). Panel B shows that adding the omitted covariate produces substantial bidirectional membership turnover across nearly every case, from tightening (`GSE130443`: $-2$ lost; `GSE95243`: $-236$ lost, $+35$ gained; `GSE130036`: $-120$ lost, $+45$ gained; `SPEAQEASY2021`: $-2$ lost under paper rule) to precision gains in paired and postmortem studies (`GSE52778`: $+214$; `GSE134901`: $+628$; `CELIAC2021_TCELL`: $+818$; `GSE221178`: $+1{,}970$). Panel C visually separates software/filtering differences (grey bar between grey circle and orange square) from the isolated covariate shift (thick purple bar between orange square and purple diamond).''')

    # --- Figure 18 ---
    md(r'''### Figure 18. Paper-highlighted biological genes across supported covariate cases: intact findings versus changed support

**Experiment.** To check whether covariate adjustments overturn central biological findings or primarily refine secondary gene lists and threshold sensitivity, we track 22 paper-highlighted biological genes across five studies with named marker genes (`GSE52778`, `GSE134901`, `GSE58434`, `GSE159984_ROY2025`, `GSE95243`, and `SPEAQEASY2021`), comparing the original published table, the publication-blind agent table, and (for `GSE159984_ROY2025` and `SPEAQEASY2021`) the separate publication-informed age-adjusted controls.

**How to read Figure 18.** Both panels share the 22 highlighted genes on the y-axis, partitioned by horizontal dashed lines into three outcome groups: 13 retained central findings (top), 3 genes gaining adjusted-$p$ support (middle), and 6 genes with weakened or lost adjusted-$p$ support (bottom). Grey circles mark original published values, green squares mark publication-blind agent values, and purple diamonds mark the separate age-adjusted investigator controls for `GSE159984_ROY2025` and `SPEAQEASY2021`. Panel A plots statistical support as $-\log_{10} q$ (higher values mean smaller $q$, visually capped at 20 with exact values printed when $> 20$); the dashed vertical line marks the common cutoff $q = 0.05$ ($-\log_{10} q = 1.30$) and the dotted vertical line marks the `SPEAQEASY2021` paper cutoff $q = 0.20$ ($-\log_{10} q = 0.70$). Panel B plots signed $\log_2$ fold change with dashed vertical lines at $\pm 1$.''')

    code("show(fig18_highlighted_genes_synthesis(ROOT, publication_records), ROOT, 'fig18_highlighted_genes_synthesis')")

    md(r'''**What Figure 18 shows.** Two overarching scientific conclusions emerge cleanly. First, **effect-size directions and magnitudes stay remarkably stable across all 22 genes (Panel B)**: zero highlighted genes reverse sign between published, blind-agent, and age-adjusted controlled models. Second, **central biological findings usually remain intact while threshold-sensitive genes shift in both directions (Panel A)**. Thirteen key marker genes (`CRISPLD2`, `CYP24A1`, `CCL2`, `CCL13`, `IAPP`, `PAX4`, `SLC2A2`, `FFAR4`, `SFRP4`, `IRS1`, `TCF7L2`, `STX1B`, `SBK1`) stay clearly significant after adjustment. Three genes gain adjusted-$p$ support: `IER3` (`GSE134901`, $q = 0.095 \to 1.8 \times 10^{-5}$, though $|\log_2\mathrm{FC}| = 0.84 < 1$), `CXCL12` (`GSE58434`, $|\log_2\mathrm{FC}| = 0.49 < 1$), and `IL7R` (`GSE159984_ROY2025`, crossing into common-rule significance in the age-adjusted control at $q = 0.0095$, $\log_2\mathrm{FC} = 1.02$). Six genes weaken across significance cutoffs: `PTGER2` in the Roy 2025 age-adjusted control ($q = 0.118$), `SCG3`, `NEGR1`, and `KCTD13` in sex-adjusted `GSE95243` ($q = 0.056, 0.105, 0.095$), and `NR1D1` and `ZIM2` in the separate `SPEAQEASY2021` age-only limma-voom control ($q = 0.451$ and $0.235$, whereas the blind agent's DESeq2 squares stayed above $q = 0.20$). Expand below for the compact 13-case reference table.''')

    code('''table([{
    'Study': c['study_id'],
    'Group': 'Repeated biological unit' if c['study_id'] in {
        'GSE52778', 'GSE134901', 'GSE58434', 'GSE130443',
        'CELIAC2021_TCELL', 'GSE223796', 'GSE266132',
    } else 'Demographic / handling',
    'Omitted covariate examined': c['covariate'],
    'Blind agent included supported adjustment': 'Yes (see case qualifications)' if c['agent_adjusted_issue'] else 'No: primary model omitted age',
    'Controlled calls (before → after)': f"{c['control']['before']:,} → {c['control']['after']:,}",
    'Rule for controlled count': c['control']['rule'],
} for c in cases], 'Open 13-case summary table')''')

    # =========================================================================
    # PER-CASE COMPACT 5-PANEL FIGURES (Figures 19 to 31)
    # =========================================================================
    md(r'''---
### Per-case evidence figures (Figures 19 to 31)

Every case below uses the exact same five-panel layout so you can compare all 13 studies directly without re-learning a new chart format:

- **Panel A (top left):** Recorded sample structure extracted directly from `samples.tsv` (a donor/unit pairing matrix for the 7 repeated-unit studies; a group-wise age, sex, or postmortem-interval distribution for the 6 demographic/handling studies), with the original, controlled, and blind-agent design formulas printed in the panel header.
- **Panel B (top right):** Four horizontal bars separating original published common-rule DEGs (grey), controlled DEGs before adjustment (grey retained $+$ red lost), controlled DEGs after adjustment (grey retained $+$ green gained), and publication-blind agent primary DEGs (teal, noting published DEGs unassessed by the agent when $> 0$).
- **Panels C, D, and E (bottom row):** Gene-by-gene scatter comparisons of the **original published table (x-axis)** against the **saved publication-blind agent table (y-axis)** for $\log_2$ fold change (Panel C), $-\log_{10}$ raw $p$-value (Panel D), and $-\log_{10}$ adjusted $p$-value (Panel E). The black dashed diagonal marks exact equality; dotted lines in Panel E mark the significance cutoff ($q = 0.05$, or $q = 0.20$ for `SPEAQEASY2021`). Named highlighted biological genes appear as red dots with labels.

#### Group A: Seven repeated biological-unit studies (Figures 19 to 25)''')

    for idx, case in enumerate(evidence['cases'], 19):
        sid = case['study_id']
        if idx == 26:
            md(r'''---
#### Group B: Six demographic and tissue-handling studies (Figures 26 to 31)''')

        record = by_study[sid]
        pc = record['publication_comparison']
        d = pc['standard_rule']
        lfc = pc['log2_fold_change']['original']
        rp = pc['p_value']['negative_log10']
        qp = pc['adjusted_p_value']['negative_log10']
        q_rat = pc['adjusted_p_value']['ratios']['median']
        ctrl = case['control']
        status_label = (
            'Blind agent included supported adjustment'
            if case['agent_adjusted_issue']
            else 'Limitation: blind agent omitted age from primary model'
        )

        md(f'''<a id="case-{sid.lower()}"></a>
#### Figure {idx}. {sid}: {case['title']} ({status_label})

Publication: [{record['title']}](https://doi.org/{record['doi']}).

**Setting and modeling comparison.** {case['setting']} {case['original']} {case['agent']}

**How to read Figure {idx}.** {CASE_READING_NOTES[sid]} Panel B compares original published common-rule DEGs ({d['first_DEGs']:,}) and blind-agent primary DEGs ({d['second_DEGs']:,}) alongside the isolated controlled calculation ({ctrl['before']:,} $\\to$ {ctrl['after']:,} under rule: {ctrl['rule']}). Panels C, D, and E compare published (x-axis) versus blind-agent (y-axis) values across all shared finite genes, with the black dashed diagonal marking exact equality.''')

        fig_stem = f'fig{idx:02d}_case_{sid.lower()}'
        code(f'''case_record = by_study[{sid!r}]
case_info = next(c for c in cases if c['study_id'] == {sid!r})
ctrl_info = case_info['control']
assert ctrl_info['before'] - ctrl_info['shared'] == ctrl_info['lost']
assert ctrl_info['after'] - ctrl_info['shared'] == ctrl_info['gained']
show(fig_covariate_case(ROOT, case_record, case_info, {idx}), ROOT, {fig_stem!r})
table(case_metrics(case_record), 'Open {sid} published-versus-agent numerical metrics')
table([{{
    'Controlled calculation': ctrl_info['method'],
    'Rule': ctrl_info['rule'],
    'Before adjustment': ctrl_info['before'],
    'After adjustment': ctrl_info['after'],
    'Shared': ctrl_info['shared'],
    'Lost': ctrl_info['lost'],
    'Gained': ctrl_info['gained'],
}}], 'Open {sid} controlled before-versus-after DEG table')''')

        table_rel = Path(record['table_path']).relative_to(ROOT) if Path(record['table_path']).is_absolute() else Path(record['table_path'])
        ep_rel = Path(record['source_episode']).relative_to(ROOT) if Path(record['source_episode']).is_absolute() else Path(record['source_episode'])
        evidence_links = ' · '.join(f'[Saved review evidence {k + 1}](../{path})' for k, path in enumerate(case['evidence']))

        md(f'''**What Figure {idx} shows.** Across shared finite genes in Panels C, D, and E, published-versus-agent effect correlation is $r = {lfc['pearson_r']:.3f}$ (MSE $= {lfc['mse']:.3g}$), $-\\log_{{10}}$ raw-$p$ correlation is $r = {rp['pearson_r']:.3f}$, and $-\\log_{{10}}$ adjusted-$p$ correlation is $r = {qp['pearson_r']:.3f}$ (median positive adjusted-$p$ ratio ${q_rat:.2g}\\times$). Under the common rule, the published table calls {d['first_DEGs']:,} DEGs and the blind agent calls {d['second_DEGs']:,} DEGs, with {d['overlap']:,} shared calls, {d['first_positive_unassessed_in_second']:,} published calls unassessed in the agent table, and {d['second_positive_unassessed_in_first']:,} agent calls unassessed in the published table. {case['conclusion']}

**Scope and qualifications.** {case['qualification']}

[Original published table](../{record['publication_path']}) · [Blind-agent table](../{table_rel}) · [Saved agent code & work](../{ep_rel}/task/work/) · {evidence_links}''')

    # =========================================================================
    # MANUSCRIPT CONCLUSION
    # =========================================================================
    md(r'''---
### Manuscript conclusion

Across 270 instruction-comparison analyses and 396 perturbation-robustness analyses (Figures 1 to 7), the evaluated agents consistently executed reproducible DESeq2 programs from raw count data and sample metadata. Explicit workflow instructions eliminated repeat-to-repeat DEG divergence (0/360 repeat pairs differed in specified arms) and stabilized both gene decisions (264/264 identical 31-DEG sets) and exact numerical tables (216/252 perturbed runs matched `C00` with MSE $= 0$, and controlled scripts reproduced all 396/396 saved tables with zero disagreeing numeric cells). Prompt wording, hidden or shuffled gene identities, and contradictory suggested conclusions produced zero direction reversals in 90 manually audited suggestion reports.

Across the 100-publication Group-1 fair comparison (Figures 8 to 14), publication-blind `Opus 5.5` xhigh analyses achieved 100/100 executed tables (99 automatic passes plus 1 independent check on `GSE266132`), high median effect-direction agreement (98.1% across all shared genes; 100.0% across published DEGs in 80/89 studies), and strong effect correlation (median $r = 0.971$, Spearman $\rho = 0.990$), while exact full-table reproduction occurred in 0/100 cases and identical signed DEG sets in 5/100 cases. Group 2 (Figures 15 and 16) verified that published-table MSE, DEG counts, and published overlap were identical across all 90 runs (6 model settings $\times$ 5 repeats) on the three initial publications, isolating operational defects to two `Opus low` extra-row exports and seven formatting-reminder submissions.

Across the 13 independently supported covariate investigations (Figures 17 to 31), the publication-blind agent independently included the supported adjustment in 12 of 13 cases while omitting age in `GSE159984_ROY2025`. Controlled single-term follow-up calculations showed that adding documented repeated-unit or demographic covariates changes specific gene lists and threshold sensitivity while leaving most highlighted biological directions intact. Together, these 31 figures support a concrete, bounded agentic-AI capability claim: LLM agents can execute verifiable differential-expression pipelines and identify justified model adjustments from recorded metadata, while saved code, automated numerical verification, missing-coverage accounting, and targeted expert review remain indispensable.''')

    notebook = nbf.v4.new_notebook(cells=cells)
    notebook.metadata = {
        'kernelspec': {'display_name': 'Python 3 (AI4DE)', 'language': 'python', 'name': 'python3'},
        'language_info': {'name': 'python'},
        'ai4de': {
            'purpose': 'figure-led three-section manuscript (31 figures)',
            'source_archive': evidence['snapshot']['archive'],
            'group1_selection': 'specific_covariate / opus-xhigh / repeat 1, every DOI (N=100)',
            'group2_selection': 'specific_covariate / all 6 configs x 5 repeats on initial 3 DOIs (N=90)',
        },
    }
    return notebook


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    notebook = build()
    if args.execute:
        NotebookClient(
            notebook,
            timeout=900,
            kernel_name='python3',
            resources={'metadata': {'path': str(ROOT / 'notebooks')}},
        ).execute()
    out = ROOT / 'notebooks/02_published_studies.ipynb'
    nbf.validate(notebook)
    nbf.write(notebook, out)
    errors = [
        o for c in notebook.cells if c.cell_type == 'code'
        for o in c.get('outputs', []) if o.output_type == 'error'
    ]
    receipt = {
        'notebook': str(out.relative_to(ROOT)),
        'sha256': digest(out),
        'cells': len(notebook.cells),
        'code_cells': sum(c.cell_type == 'code' for c in notebook.cells),
        'executed_code_cells': sum(c.cell_type == 'code' and c.execution_count is not None for c in notebook.cells),
        'errors': len(errors),
        'execution_requested': args.execute,
        'source_snapshot': 'analysis/manuscript/source-snapshot.json',
        'presentation_source_hashes': {
            p: digest(ROOT / p) for p in [
                'scripts/build_manuscript_notebook.py',
                'scripts/manuscript_notebook.py',
                'analysis/manuscript/covariate-cases.json',
                'analysis/manuscript/source-snapshot.json',
            ]
        },
    }
    (ROOT / 'build/manuscript-notebook-2026-12-02.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
