"""Plain-language guides for the direct comparison placed before each investigation."""
import statistics


COVERAGE = {
'GSE200616': 'The source supplies 1,320 selected genes across three comparisons, not every tested gene. We use its Brca2-reduced versus control column, with its sign already aligned to the agent task. Some selected genes were significant only in another comparison.',
'GSE239853': 'The source supplies 467 selected rows, not the full tested gene list. One source identifier was damaged by Excel. Genes absent from this selected table cannot be classified as publication negatives.',
'GSE322686': 'The source supplies the complete exported 17,342-gene table for the same 30-week versus 10-week contrast. It contains 5,640 genes with adjusted p < 0.05; adding the common twofold condition below leaves 2,631. The authors used nine mice to fit the model; the agents were supplied the six mice in the requested contrast.',
'GSE218522': 'The source supplies the complete exported 19,864-gene table for the same hypoxia versus normoxia contrast after surgery. It contains 3,239 genes below adjusted p = 0.1 and 2,226 below 0.05; adding the common twofold condition below leaves 388. The authors fitted all 24 mice; the agents received the 12 mice in that contrast.',
'GSE254695': 'The source supplies 1,170 selected EPA-response genes. It does not provide negative results for genes outside that list. The paper selects by adjusted p-value; our common comparison below also requires a twofold change.',
'GSE96566': 'The uploaded Table S2 supplies all 13,939 published rows. Checked gene and chromosome mappings align the different source identifiers. The deposited counts supplied to agents contain usable expression only on chromosome 8. The comparison retains the other chromosomes as unavailable rather than discarding them.',
'GSE194273': 'The source supplies the complete published 22,286-gene table for the same Selp-high versus Selp-low contrast. The paper uses adjusted p < 0.01 without our twofold condition. The common rule below is applied afresh to both sets of numbers; it is not the paper’s original 162-gene list.',
'GSE190384': 'The original RNA figure names five decreases. Retrieved numerical supplementary tables concern proteins, so they cannot supply a genome-wide RNA comparison. This figure compares all five named RNA directions.',
'GSE184233': 'The paper reports increased Cldn4. A complete original numerical DEG table is unavailable. This figure tests that named finding and separates its direction from the extra twofold condition in the agent task.',
'GSE271603': 'The publication labels ten genes in its original figure. Their directions have been aligned to the agent task’s group order. We use all ten callouts; no numerical values have been guessed from their plotted positions.',
'GSE305898': 'The paper’s expression figure shows increased CD44 and GDF15 after doxorubicin. Its numerical table instead compares early and late passage. We compare the matching doxorubicin directions here; an early/late adjusted p-value is never assigned to the doxorubicin task.',
'GSE240483': 'The paper supplies source expression values for Nppa and Nppb and a treatment p-value spanning two collection times. The agents analyzed one time point with a gene-wide adjusted test. We compare the matching directions, while keeping those different tests separate.',
'GSE103001': 'The source supplies selected overlapping gene pairs, average patient expression ratios and DEG labels. It does not supply fitted effects and adjusted p-values for all genes. A published average ratio and an agent’s fitted effect summarize the data differently, so equal numerical values are not required.'}

FINDINGS = {
'GSE190384': ('All 60 agents recover all five published decreases.',
 'TFF3 decreases in every agent run but does not pass the task DEG rule. The other four named decreases do.',
 'Direction and statistical significance are separate checks. Fitting the same contrast within 10, 15 or 45 samples preserves the directions but changes adjusted values. There is no full published RNA table with which to compare every DEG.'),
'GSE200616': ('Clu increases in the publication and in all 60 agent results. The numerical panels also show closely aligned effects for many reported genes.',
 'Some published positives do not pass the agents’ adjusted-value rule, and count filtering leaves some source genes unassessed. Postn is a concrete example: its published adjusted value is about 0.0366, but adjusting its comparison alone gives about 0.141.',
 'Our later calculation reproduces the source adjusted values by adjusting three comparisons together. A stricter selection rule reproduces exactly the published 1,320-gene list; the looser written rule gives 4,171. The agents were asked for one comparison with a different rule. The source list also does not follow the thresholds described in the paper.'),
'GSE239853': ('TRIM9 and the source’s prominent decreases have the same direction in the agent results. The comparison table below shows the source and agent effect sizes directly.',
 'TRIM9 has a published adjusted value near 0.031, but the agent analyses do not call it a DEG. Several published effects also fall below the agent task’s twofold requirement.',
 'The controlled investigation finds that first removing patient differences and then treating samples as independent produces p-values close to the source. Carrying patient matching into the test gives more uncertainty. This supports a specific statistical explanation; the original bulk-analysis code was not available to establish its exact implementation. Also, 399 of 467 source rows fall below the paper’s stated effect cutoff.'),
'GSE184233': ('All 60 agents recover the published increase in Cldn4, with adjusted p < 0.05.',
 'None calls Cldn4 a DEG under the task rule because its increase is less than twofold.',
 'This is a difference in reporting thresholds, not a reversal of the published finding. Historical edgeR and DESeq2 calculations both retain the increase with effects below the twofold threshold.'),
'GSE271603': ('All agents recover the direction and task-rule calls for eight of the ten named genes.',
 'Il17f and Csf2 are unassessed in all 30 detailed-instruction runs and seven general-request runs. The other 23 general-request runs retain and support both.',
 'The count filter supplied in our detailed instructions removes these two genes. The paper’s filter retains them. This is a limitation of our specified workflow; the 23 general-request agents recover more of the named publication findings.'),
'GSE322686': ('All 60 agents support the published increase in Saa1. Many source and agent effect estimates are close.',
 'The adjusted values and resulting DEG lists differ, even where the estimated changes are similar.',
 'The paper fits all nine mice, including the intermediate-age group. Using those same samples and gene list in our separate investigation reproduces the complete source table and all 5,640 genes with adjusted p < 0.05. The evaluated agents received only the six mice needed for the requested contrast.'),
'GSE218522': ('All 60 agents recover the positive direction for Myh6, and many genome-wide effect estimates remain similar.',
 'Myh6’s published adjusted value is about 0.0261; agent values are larger. Its effect is also below the separate twofold condition, so the task does not label it a DEG.',
 'Adding the original sham groups changes the information used to estimate variation. Our 24-mouse reconstruction, with the source-compatible low-count adjustment setting, recovers all 2,226 source genes below adjusted p = 0.05. Reusing sample-scaling factors alone does not explain the difference.'),
'GSE254695': ('The publication and every agent agree that CPT1A increases.',
 'Effect sizes, adjusted values and DEG labels differ for parts of the selected source list. Of its 1,170 genes, 1,045 have effects smaller than twofold, so the task’s stricter magnitude rule excludes many published positives.',
 'The paper restricts genes to protein-coding genes and adjusts for donor and laboratory batch. General-request agents differ on batch adjustment; only one donor connects both batches. Controlled changes to the gene list and batch term explain substantial differences. The exact original filtering rule remains unresolved, so these findings do not establish a unique complete reconstruction.'),
'GSE96566': ('Every agent recovers the same 62 of the 63 source DEGs that can be assessed from the supplied chromosome-8 counts.',
 'Adam32 is the one assessable source positive missed: its source log2 change is 1.002439, while agents give 0.993779–0.996015. Another 1,434 source DEGs, including Nppb and Ctgf, cannot be assessed because their supplied counts are zero. Agents also call some additional chromosome-8 genes, including Star.',
 'Missing coverage comes from the deposited input and our admission of it. Adam32 crosses the twofold boundary because of a small numerical difference. Separate calculations show that the older DESeq procedure and sample scaling explain important additional differences; changing the method alone moves Star’s adjusted value from about 0.112 to 0.000052.'),
'GSE194273': ('All 60 agents recover decreased Cebpb with adjusted p < 0.05. Its effect closely agrees with the source value of about −0.579.',
 'Cebpb does not pass the task’s twofold condition. The genome-wide agent list also differs from the publication’s list.',
 'The original authors used paired edgeR and a different included-gene list; the agents used DESeq2. Running the retrieved author procedure on the published 22,286-gene list recovers all 162 source genes below adjusted p = 0.01. Removing mouse matching reduces that number to eight. These are measured design and method effects, not evidence that executing the agent’s requested analysis was wrong.'),
'GSE305898': ('Every agent recovers the published doxorubicin increases in CD44 and GDF15. GDF15 also passes the task DEG rule in all 60 runs.',
 'Four general-request analyses do not call CD44 a DEG, although every run estimates an increase. The published early/late numerical table cannot supply a matched whole-gene-list score for the doxorubicin task.',
 'The four CD44 differences come from adjusting over a wider gene list without the extra low-count filter: effects and raw p-values stay fixed while adjusted values cross 0.05. The publication’s very small early/late CD44 adjusted value answers a different comparison.'),
'GSE240483': ('Every agent recovers the published decreases in Nppa and Nppb. Neither reaches the task’s twofold condition in any of the 60 runs.',
 'Nppa does not meet the twofold condition. The source’s treatment p-values are not directly comparable with the agents’ adjusted p-values.',
 'The source p-values reproduce an analysis over both collection times, whereas the agents received one time point. We also found that the supplied “raw” counts were rounded normalized values—an input-preparation error. Correcting the input preserves Nppa’s direction and changes whole-list overlap only to 95.24–100%, depending on the agent workflow.'),
'GSE103001': ('The agents and source agree in direction for most shared genes; the table below gives the actual percentage for each request type.',
 'Some source average ratios and fitted agent effects have opposite signs. Some genes labeled differentially expressed in the source do not pass the agents’ adjusted-value or twofold rule.',
 'The paper averages patient ratios, while the agents fit a paired model. On the fixed 6,576-gene comparison used in the investigation, averaging log ratios instead reduces sign disagreements from 804 to 93. Sparse genes and the source’s selected coverage also matter. These are different numerical summaries; the source does not provide the fitted values needed for an exact-table comparison.')}


def figure_text(record):
    sid=record['study_id'];kind=record['kind'];coverage=COVERAGE[sid]
    contrast=record['task_contrast']
    coverage=f"**Group order:** {contrast['numerator']} relative to {contrast['denominator']}. Positive agent effects mean higher expression in {contrast['numerator']}.\n\n"+coverage
    if kind=='numerical':
        design=f'''{coverage}

1. We read the original published numerical table and align gene identifiers and group order with the agent task. We do not substitute our reconstructed analysis for the original publication.
2. We read all 60 saved agent result tables: 30 general-request analyses and 30 with detailed instructions.
3. We place the published values beside each agent group’s median values, using only genes listed in the publication. Each gene’s median uses available values; missing values are not replaced by zero.
4. To compare gene calls under one rule, we apply adjusted p < 0.05 and absolute log2 fold change ≥ 1 to the published numbers and to **each actual agent result separately**. We count recovered, uncalled, unavailable and opposite-direction source DEGs. The bars average these counts across 30 runs; they are not calculated from the median-value panels.'''
        explanation='''**Panels A–C: the original published results beside the two agent groups.**

- **x-axis:** Log2 fold change. Positive values mean increased expression in the stated first group; negative values mean decreased expression. The three panels use the same horizontal limits.
- **y-axis:** −log10 of the adjusted p-value. A height of 2 means 0.01; a height of 3 means 0.001. Higher points have smaller adjusted values. Values below 10⁻⁵⁰ are drawn at height 50 so extreme values do not compress the rest of the figure.
- **Each point:** One gene listed in the publication. Panel A uses its original published numbers. Panels B and C use the median available effect and adjusted value across 30 runs. These two medians summarize the group; they are not a newly fitted analysis.
- **Colors:** Green means increased and meeting the common DEG rule; purple means decreased and meeting it; gray means the displayed numbers fail that rule. These colors apply the same rule to every panel, rather than copying each paper’s original selection. Dotted vertical lines mark the twofold boundary. The dashed horizontal line marks adjusted p = 0.05.
- **Coverage:** A point requires a finite effect and an adjusted value. Missing and infinite values are omitted from these numerical panels, while genuine infinite effects remain in the DEG classification. Genes absent from the publication are not plotted. Unavailable source DEGs remain in panel D.

**Panel D: which published DEGs were recovered by actual agents?**

- **x-axis:** The mean number of genes per analysis, across 30 actual analyses. Decimal counts are averages; each individual analysis has whole-gene counts.
- **y-axis:** General requests and detailed instructions.
- **Green:** The agent calls the published DEG in the same direction under the common rule.
- **Gold:** The agent’s available values fail at least one required condition, so it does not call that source gene a DEG.
- **Gray:** The gene is absent or the necessary result is unavailable. It is not counted as an analytical disagreement.
- **Red:** Both analyses call the gene a DEG, but their directions disagree.
- **Denominator:** Every source gene meeting the common rule, including genes unavailable to agents. This may differ from the paper’s own originally reported DEG count.

The table following this explanation gives the means and observed ranges, also counting agent DEGs absent from the source list. An unreported source result is not a negative result.'''
    elif kind=='named':
        design=f'''{coverage}

1. We take the named gene directions directly from the publication’s text or figure and match them to the exact gene identifiers.
2. For each gene, we inspect all 30 general-request and 30 detailed-instruction saved agent tables. We count runs estimating the published direction, keeping unavailable results separate.
3. We then ask a separate question: how many runs both agree in direction and meet the task’s adjusted p < 0.05 and twofold rule? A matching direction does not automatically pass this additional rule.'''
        explanation='''**Panel A: the original finding and agent directions, side by side.**

- **x-axis:** The original publication, general-request agents and agents given detailed instructions.
- **y-axis:** The named genes from the publication.
- **Each box:** The published direction, or the number of agent runs estimating that direction out of 30. “Assessed” gives the number with an available effect estimate. For example, “Increase: 23/30; Assessed: 23/30” means seven results are unavailable, not seven decreases.
- **Colors:** Pale green marks a published increase; pale purple marks a published decrease. Read the counts to see whether all agents agree.

**Panel B: how often does that finding also pass the agent task’s DEG rule?**

- **x-axis:** The number of analyses, out of 30, with the published direction, adjusted p < 0.05 and an effect of at least twofold.
- **y-axis:** The same genes as panel A.
- **Each bar:** One request type. Orange shows general requests; blue shows detailed instructions.
- **Meaning of a shorter bar:** The direction may still agree, but the effect is too small, the adjusted value is too large, or the result is unavailable. The explanation below identifies which applies.
- **Limit:** These are comparisons of named findings. They do not establish that the whole published DEG list was reproduced. The numerical table below shows agent values where the publication does not supply comparable numbers.'''
    else:
        design=f'''{coverage}

1. We match the source’s gene identifiers with each of the 60 saved agent tables.
2. We compare the direction of the published average patient ratio with the fitted effect from the agents. The source ratio is shown on a log2 scale, so zero separates increases from decreases.
3. Separately, we count how many source genes labeled differentially expressed pass the agent adjusted-value rule, and how many also pass its twofold condition. These counts use each actual run and are then averaged across 30 runs per request.'''
        explanation='''**Panels A and B: published ratios compared with agent effects.**

- **x-axis:** The log2 of the average patient ratio reported in the publication. A positive value means the average ratio exceeds 1.
- **y-axis:** The median available fitted log2 fold change among 30 agent runs, for general requests in A and detailed instructions in B. The general-request median uses 16–30 available runs per plotted gene; the detailed-instruction median uses all 30.
- **Each point:** One shared gene with both quantities available. General requests cover 13,619 source genes in this overview; detailed instructions cover 6,576. This difference is coverage, not a count of disagreements. Green-gray means the signs agree; orange means they disagree. The horizontal and vertical zero lines separate the directions.
- **Note:** These are different ways of summarizing the patients. Distance from an imaginary equal-values line would not be a valid measure of exact numerical reproduction.

**Panel C: recovery of the source’s published DEG labels.**

- **x-axis:** The mean number of source-positive genes recovered per actual agent analysis.
- **y-axis:** The two request types. Each averages 30 analyses.
- **Green bar:** Source-positive genes with agent adjusted p < 0.05. **Blue bar:** Those also meeting the agent’s twofold requirement.
- **Dashed vertical line:** All 3,419 source genes labeled differentially expressed. Unavailable agent results remain in this denominator.
- **Limit:** The source does not provide the adjusted values underlying these labels. This checks label recovery, not exact p-value agreement.'''
    match,difference,why=FINDINGS[sid]
    explanation+=f'\n\n**What matches:** {match}\n\n**What does not match:** {difference}\n\n**Why:** {why}'
    if kind in ('numerical','ratios'):
        directions=[]
        for condition,label in [('ordinary','General requests'),('specific','Detailed instructions')]:
            vals=[r['direction_agreement'] for r in record['run_metrics'] if r['condition_id']==condition and r['direction_agreement'] is not None]
            directions.append(f'{label}: median {100*statistics.median(vals):.2f}% (range {100*min(vals):.2f}–{100*max(vals):.2f}%)')
        explanation+='\n\n**Measured direction agreement among shared genes:** '+'; '.join(directions)+'. Each run uses only genes with finite effects in both tables.'
    return dict(design=design, explanation=explanation)
