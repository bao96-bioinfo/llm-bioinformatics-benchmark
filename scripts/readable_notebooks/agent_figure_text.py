"""Experiment designs and explanations surrounding the eight agent figures."""

FIGURES = {
1: dict(title='Figure 1. Did the agents finish the analysis?',
design='''We ask whether each requested analysis reached a final answer.

1. We ran 13 studies with six model/settings combinations, two request types and five repeats: **780 analyses**.
2. We first required every tool reply to contain only the requested command. We recorded whether the agent reached its final report.
3. For analyses stopped by response formatting, we continued the saved work with a formatting reminder. We allowed at most five reminders per failed case. The reminder supplied no scientific advice, new data, comparison results or scoring feedback. Originally completed analyses were kept unchanged.''',
explanation='''**Completed analysis:** the agent reached a final report. This checks whether the process finished; the later figures check the analysis itself.

- **x-axis:** The number of completed analyses, out of 780.
- **y-axis:** The original response rules and the results after formatting help.
- **Each bar:** One collection of all 13 studies, six model/settings combinations, two requests and five repeats. These are counts, so there are no uncertainty lines.
- **Result:** Completion rose from **666 to 780**. The 114 stopped replies each contained a valid command with extra explanatory text around it. Of those cases, 108 finished after one reminder and six after two.
- **Note:** The original 666 completed cases were not rerun. Finishing does not mean every result is correct. The following main figures use the collection after formatting help.'''),
2: dict(title='Figure 2. Can the agents run the analysis, reproduce the specified results and report them correctly?',
design='''We evaluate three parts of the agents' work separately.

1. Before the agent runs, we calculated comparison results with a fixed R/DESeq2 procedure. We checked the sample identities, statistical design, filtering and adjusted p-values. These are computational comparison results, not measured human performance.
2. Each agent received the same input tables under either a general request or detailed analytical instructions. The agent wrote and ran its own program, saved a gene-by-gene result table and returned an answer.
3. We checked the recorded execution, compared its full table with our specified calculation, and compared its written answer with its own table.

This figure uses **12 main studies × 6 model/settings combinations × 2 requests × 5 repeats = 720 analyses**. Wenric is kept separate.''',
explanation='''**A. Program produced the table:** whether the program written by the agent has a successful recorded execution that produced the saved DEG result table. A program finishing successfully is not by itself proof of correct statistics.

**B. Same complete numerical table:** whether the agent's gene rows, effect sizes, p-values and adjusted p-values match our specified calculation. The allowed numerical difference is 0.5% relative to the comparison value or 0.000001 in absolute terms. An alternative valid analysis can fail this exact-computation check.

**C. Answer matches saved results:** whether the agent's report agrees with its own numerical table and includes the required information.

The following axes and marks apply to all three panels:

- **x-axis:** The percentage of analyses passing that panel's check. Farther right means more analyses passed.
- **y-axis:** The models and their requested reasoning settings.
- **Colors and shapes:** Orange circles show general requests. Blue squares show detailed instructions.
- **Each large point:** **12 studies × 5 repeats = 60 analyses for one model/settings combination and one request type.** The two request types are shown separately.
- **Small pale points:** Each shows one study's pass rate among its five repeats. For example, 80% means four of five passed.
- **Horizontal line:** The middle 95% of rates obtained by repeatedly resampling studies within the four biological areas. This shows sensitivity to which studies are included. It is not an additional collection of runs or uncertainty in a gene's effect.

**How one point is calculated:** GPT Sol at low effort with detailed instructions passed the execution check in 57 of 60 analyses. Its blue point in panel A is therefore **57 ÷ 60 × 100 = 95%**. Its corresponding values are 60/60 in panel B and 51/60 in panel C.

**What the results mean:** Detailed instructions closely reproduce our specified computation: 358 of 360 main analyses passed the complete-table check. The other two agreed on tested values but included extra rows with unavailable results. General requests gave 88 complete-table matches, three additional cases differing only by unavailable rows, and 269 cases with different numerical settings or included genes.

**What later inspection clarified:** The original execution check passed 769 of all 780 analyses. The other 11 used a separate program to call the declared code; inspection verified their execution too. All 780 passed our recalculation of adjusted p-values and checks of declared samples. We also checked stored counts and samples in 290 saved fitted models. These checks do not amount to independently rerunning every program. Figure 6 explains why several reporting flags were caused by formatting or missing-value handling.'''),
3: dict(title='Figure 3. How much did detailed instructions change numerical agreement?',
design='''We ask whether giving the statistical settings makes the agent more likely to reproduce our specified result table.

1. Within each study and model/settings combination, we calculate the percentage of five general-request analyses that match the full comparison table.
2. We calculate the corresponding percentage for five analyses with detailed instructions.
3. We subtract the first percentage from the second and average across the 12 main studies. We resample studies within biological areas to show how sensitive this difference is to the included studies.''',
explanation='''**Improvement in numerical agreement:** the pass rate with detailed instructions minus the pass rate with a general request.

- **x-axis:** The improvement in percentage points. A value of +50 means the pass rate increased by 50 percentage points. Zero means no change.
- **y-axis:** The models and reasoning settings.
- **Each point:** One model/settings combination, comparing **60 detailed-instruction analyses with 60 general-request analyses** across the same 12 studies.
- **Horizontal line:** The middle 95% of differences from resampling studies. It summarizes uncertainty across these studies.
- **Result:** Points to the right of zero show that supplying the settings improved agreement with the specified computation.
- **Note:** This measures reproduction of that computation. It does not establish that every different result from a general request was scientifically wrong.'''),
4: dict(title='Figure 4. Which studies passed all three checks together?',
design='''We ask whether an analysis passed the execution, complete-table agreement and reporting checks at the same time.

- We use the same three original checks from Figure 2. A run passes the combined check only when all three pass.
- For each study, model/settings combination and request type, we count passing runs among the five repeats.
- We keep the 12 main studies separate to show where the combined score changes.''',
explanation='''**Passing all three checks:** the program produced its table, the full table matched our specified computation, and the report passed the original reporting check.

- **x-axis:** The six model/settings combinations.
- **y-axis:** The 12 main studies.
- **Left panel:** General requests. **Right panel:** Detailed instructions.
- **Each square:** Five repeated analyses of one study with one model/settings combination and one request type.
- **Number and color:** The percentage of those five runs passing all three checks. A value of 80 means four passed; 100 means all five passed. Darker blue means a larger percentage.
- **Result:** Detailed instructions produce more dark squares, showing more consistent agreement with the requested procedure.
- **Note:** This is a strict combined score. It includes the execution and reporting flags discussed in Figures 2 and 6. A defensible method that differs from our specified calculation can fail it.'''),
5: dict(title='Figure 5. How long did the completed work take?',
design='''We compare recorded analysis time with the combined check from Figure 4.

1. For each analysis, we add its recorded execution intervals across the original attempt, formatting continuations and recorded infrastructure retries.
2. For each model/settings combination and request type, we take the median duration across the 12 main studies and five repeats.
3. We pair that duration with the percentage of its analyses passing all three original checks.''',
explanation='''**Time and combined score:** the figure shows how long the recorded work took alongside how often the three checks passed.

- **x-axis:** The median total recorded duration per analysis, in minutes. Farther right means longer recorded work.
- **y-axis:** The percentage of analyses passing all three checks. Higher means more passed.
- **Each point:** One model/settings combination and one request type, normally summarizing 60 analyses. Its label identifies the model and effort.
- **Colors and shapes:** Orange circles show general requests; blue squares show detailed instructions.
- **Result:** Longer duration does not consistently give a higher combined score. Request type strongly affects this score because the full-table comparison rewards the specified settings.
- **Note:** One analysis has an incomplete duration. It is omitted from the complete-duration median but remains in the quality denominator; its known partial time is retained in the records. Recorded elapsed time is not API cost, token count or the time a person would need. These observations do not establish a general causal benefit of more reasoning.'''),
6: dict(title='Figure 6. Why did some answers fail the reporting check?',
design='''We inspect each answer flagged by the original reporting check and compare it with that agent's saved result table.

- We examine all 780 analyses, including Wenric, and record the reason for each flag.
- We separate incorrect numerical or gene-level conclusions from differences caused by rounding, missing values or how information was written.
- A run can have more than one reason, so the categories can overlap.''',
explanation='''**Reporting problem:** a recorded reason why the automatic check rejected part of an answer.

- **x-axis:** The number of flagged analyses in each category, among all 780.
- **y-axis:** The recorded reasons for the flags.
- **Gray bars:** Cases involving an available effect omitted from a required field, cautious decisions when a value was missing, rounding, or how settings and file paths were written.
- **Orange bars:** One analysis reported incorrect counts of increased and decreased genes. Another used “not supported” where our missing-value rule required “undetermined.”
- **Result:** Most flags concern how missing values or required fields were reported. Two concern substantive mismatches with the saved table.
- **Note:** Each bar counts analyses, not genes. Do not add the bars to count unique failed analyses: one analysis can appear in several categories. This inspection explains the original scores; it does not replace them.

**What each row means, with an actual example**

The examples below come from saved agent answers and their own result tables. Our DEG rule requires **both** an adjusted p-value below 0.05 and an absolute log2 fold change of at least 1. A missing adjusted p-value is written as `NA` in a table or `null` in an answer; it is not zero. Here, “not supported” means the gene does not meet this reporting rule. It does not mean that the gene is proven unchanged.

1. **Effect omitted when adjusted value was missing — 39 analyses.**
   - **Meaning:** The result table contained an estimated effect size, but its adjusted p-value was missing. The agent left the required effect-size field empty as well.
   - **Actual example:** In GSE194273, GPT Sol / low, detailed instructions, repeat 1, the table gives gene `ENSMUSG00000000031.16` a log2 fold change of **−2.264825** and an adjusted p-value of **NA**. The answer puts `null` in both numerical fields, although its written explanation does mention the estimated effect.
   - **Why it was flagged:** The effect-size field does not reproduce the available number. It could contain −2.264825 while the adjusted p-value remains `null` and the decision remains “undetermined.” The flag concerns an omitted field; the saved estimate was not lost or miscalculated.

2. **Conservative decision with a missing value — 30 analyses.**
   - **Meaning:** The agent said “undetermined” because a value was missing, even though another available value already failed a required condition. “Conservative” here means the agent chose to withhold a decision.
   - **Actual example:** In GSE218522, Claude Opus / low, general request, repeat 5, gene `0610039K10Rik` has a log2 fold change of **+0.811570** and no adjusted p-value. The agent reports “undetermined.”
   - **Why it was flagged:** The effect is smaller than the required absolute value of 1. The gene therefore cannot meet our two-condition rule, regardless of its missing adjusted p-value. The checker expects “not supported.” The agent did not falsely call this gene a DEG; it used a more cautious label than the checker expected.

3. **Difference explained by rounding — 2 analyses.**
   - **Meaning:** The agent shortened a number for its answer. The shortened number fell outside the automatic comparison's allowed numerical difference.
   - **Actual example:** In GSE254695, Claude Opus / medium, general request, repeat 3, the saved log2 fold change for `ENSG00000000419` (DPM1) is **0.0041552275…**. The answer gives **0.0042**, the same number rounded to four decimal places.
   - **Why it was flagged:** The difference is about 1.08% of this small value, exceeding the checker's 0.5% relative allowance; it also exceeds the absolute allowance of 0.000001. The DEG decision is unchanged. This is a reporting-precision issue, not evidence of a different calculation.

4. **Settings written as text — 4 analyses.**
   - **Meaning:** The agent described its analysis settings in a sentence, while the checker expected separately named entries that a program could read.
   - **Actual example:** In GSE254695, Claude Opus / low, general request, repeat 3, the settings text describes the DESeq2 test, gene filter, adjusted-value calculation and reporting thresholds. It includes `results alpha=0.05` and `thresholds padj<0.05 & |LFC|>=1`.
   - **Why it was flagged:** The settings are present, but they are one text string rather than a collection of named values. A value such as 0.05 needed its own named entry. This flag concerns the answer's format; it does not establish that the analysis settings were wrong.

5. **Two valid file paths in one field — 1 analysis.**
   - **Meaning:** The answer cited two result files in a field that the checker treated as one file location.
   - **Actual example:** In GSE239853, GPT Sol / extra high, general request, repeat 5, the source for `IGHG1` is `work/requested_feature_results.tsv; work/full_results.tsv`. One file lists requested genes; the other contains the full results. Both files exist and contain the gene.
   - **Why it was flagged:** The checker looked for a single file with the entire combined name, including the semicolon, and could not find it. Later inspection verified both files separately. The evidence was available; the combined citation did not fit the expected field.

6. **Incorrect numbers of increased/decreased genes — 1 analysis.**
   - **Meaning:** The agent's summary counts disagree with the counts obtained from its own saved table using the requested DEG rule.
   - **Actual example:** In GSE271603, Claude Opus / medium, general request, repeat 1, the answer reports **758 increased genes and 648 decreased genes**. Applying the rule to its table gives **819 increased genes and 587 decreased genes**.
   - **Why it was flagged:** Both versions total 1,406 DEGs, but the reported split between increased and decreased genes is wrong. This is a numerical error in the summary, rather than merely a difference in how it was written.

7. **Incorrect decision for a requested gene — 1 analysis.**
   - **Meaning:** The answer used “not supported” when the available values required “undetermined” under our missing-value rule.
   - **Actual example:** In GSE194273, Claude Opus / medium, detailed instructions, repeat 1, gene `ENSMUSG00000000031.16` has a log2 fold change of **−2.264825**, which meets the effect-size threshold, but its adjusted p-value is **NA**. The agent reports “not supported,” referring to the raw, unadjusted p-value of about **0.0804** in its explanation.
   - **Why it was flagged:** Our decision rule uses the adjusted p-value. Here the available effect passes its condition, while the adjusted value is missing, so the checker expects “undetermined.” This differs from row 2, where the available effect already fails its condition. The disagreement concerns the required decision label; it does not show that the estimated effect was wrong.'''),
7: dict(title='Figure 7. Do different methods still give similar scientific results?',
design='''We examine the general-request results even when they fail the complete-table comparison.

1. We compare the direction of each gene's estimated change with our specified calculation, using genes with numerical effects in both tables.
2. We apply the same DEG rule to both tables: adjusted p < 0.05 and at least a twofold change. We then compare the resulting gene lists.
3. We summarize each study across the six model/settings combinations and five repeats. Wenric appears separately below the 12 main studies.''',
explanation='''**Panel A. Direction of change:** whether a shared gene increases or decreases in the same direction in the two analyses.

- **x-axis:** The percentage of shared genes with the same direction. The scale begins at 75% so the differences are visible.
- **y-axis:** The studies, with Wenric separated at the bottom.
- **Each orange point:** The median across **six model/settings combinations × five repeats = 30 general-request analyses** for that study.
- **Horizontal line:** The lowest and highest observed percentages across those 30 analyses. These are observed ranges, not confidence intervals.
- **Result:** Across all 360 main general-request analyses, the median direction agreement is **99.864%**. For shared genes with at least a twofold effect in our comparison, every direction agrees. The median correlation of effect rankings is 0.999999, meaning the genes are also ordered almost identically by their estimated changes.

**Panel B. Agreement between DEG lists:** how much the two lists of genes passing the common rule overlap.

- **x-axis:** The number of genes called DEGs by both analyses divided by the number called DEGs by either, expressed as a percentage. Identical lists give 100%; genes unique to either list reduce it.
- **y-axis:** The same studies as panel A.
- **Each point and line:** The median and observed range across 30 analyses for one study and request type. Orange shows general requests; blue shows detailed instructions.
- **Result:** Main general-request overlap has a median of **87.5%**, ranging from **49.1% to 100%**. High agreement in direction can coexist with lower agreement in the DEG list because small numerical or filtering differences move genes across the reporting thresholds.
- **Note:** A missing estimate remains unavailable. If the other table calls that gene a DEG, it still counts among genes called by either analysis; it is not silently dropped from the list comparison.'''),
8: dict(title='Figure 8. Does repeating the same request give the same genes?',
design='''We measure consistency between repeated agent analyses without using our specified calculation as the answer.

1. Each study, model/settings combination and request type has five runs. These produce ten distinct pairs of runs.
2. For each pair, we calculate the DEG-list overlap defined in Figure 7.
3. We take the median of the ten overlaps for that study. We then summarize the 12 main studies for each model/settings combination and request type.''',
explanation='''**Repeatability:** how similar the DEG lists are when the same model receives the same request and data again.

- **x-axis:** DEG-list overlap between repeated analyses, expressed as a percentage. A value of 100% means the two lists are identical.
- **y-axis:** The models and reasoning settings.
- **Each small dot:** One study's median overlap across its ten pairs of runs.
- **Each large diamond:** The mean of those 12 study medians. It summarizes 12 studies × five runs = 60 analyses, through their within-study pair comparisons.
- **Colors:** Orange shows general requests; blue shows detailed instructions.
- **Result:** The general-request means range from **93.0% to 95.8%** across model/settings combinations. Detailed instructions give **100%**.
- **Note:** The saved records include 1,560 pair comparisons across all 13 studies; this main plot excludes Wenric. Pairs that share a run are not independent experiments. Repeated results can still share the same data or method problem.'''),
}
