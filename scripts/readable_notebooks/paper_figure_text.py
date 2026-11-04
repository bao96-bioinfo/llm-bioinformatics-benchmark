"""Design-before / explanation-after text for the published-study figures."""


def panel(name, meaning, x, y, marks, finding, note=''):
    text = f'**{name}:** {meaning}\n\n'
    text += f'- **x-axis:** {x}\n- **y-axis:** {y}\n'
    text += f'- **Points, bars and colors:** {marks}\n- **Result:** {finding}'
    if note:
        text += f'\n- **Note:** {note}'
    return text


FIGURES = {
'GSE103001': dict(
design='''We ask why an agent's estimated tumor-versus-normal change can disagree with the effect reported by the paper.

1. We use tumor and normal samples from the same 22 patients and keep 6,576 genes shared by the compared results.
2. We reproduce the paper's average of patient-level expression ratios. We compare it with a statistical model that accounts for patient identity.
3. Keeping the samples and genes fixed, we replace the average ratio with the average of the log2 ratios. We also compare the paper's positive labels with two reporting rules: adjusted p < 0.05 alone, or that rule plus a twofold change.

These panels show our later calculations. The saved agents' results are summarized below them. Wenric is the separate development study.''',
explanation='\n\n'.join([
panel('Left panel — average patient ratios', 'The paper and the statistical model summarize the same measurements in different ways.',
      'The paper-style average tumor/normal ratio, converted to log2.',
      'The log2 effect estimated by our model that accounts for patient identity.',
      'Each point is one of 6,576 shared genes. Orange marks genes with opposite signs on the two axes. The diagonal marks equal effects.',
      '804 genes have opposite signs. A positive value means higher expression in tumor tissue.'),
panel('Middle panel — average log2 ratios', 'We change how patient-level ratios are averaged and keep the model estimate unchanged.',
      'The average of each patient’s log2 tumor/normal ratio.',
      'The same model-estimated log2 effect used in the left panel.',
      'The same 6,576 genes are shown. Orange again marks opposite directions.',
      'Only 93 genes now have opposite signs. The definition of the reported effect explains much of the original disagreement.'),
panel('Right panel — recovered published positives', 'We count how many genes labeled positive by the paper also pass our reconstructed rules.',
      'The published labels, the adjusted-p-value-only rule, and the rule that also requires a twofold change.',
      'The number of published positive labels recovered among the 6,576 shared genes.',
      'The gray bar contains 2,950 published positives. The blue and green bars show how many of those positives pass each rule.',
      'The adjusted-value-only rule recovers 2,908; adding the twofold requirement recovers 1,114.',
      'These are overlaps with the published positive list, not counts of every gene passing our rules or every gene in the genome.')]),
),
'GSE190384': dict(
design='''We ask whether the paper's named gene decreases persist when different sets of samples are used to estimate the analysis.

- The requested comparison is elacestrant versus fulvestrant in breast-cancer cells grown with estrogen. The agents received the ten samples for that comparison.
- We inspected all 45 deposited RNA samples. In separate later calculations, we estimated the same drug comparison using 10, 15 or 45 samples, adding related experimental groups.
- We examine the five genes named by the paper and show ESR1 as additional context. We compare both the size of each change and its adjusted p-value. These panels show our reconstructions from deposited counts.''',
explanation='\n\n'.join([
panel('Left panel — direction and size', 'We check whether the named genes decrease under elacestrant.',
      'The five named genes and the additional ESR1 gene.',
      'The estimated log2 fold change for elacestrant relative to fulvestrant. Negative means lower expression with elacestrant.',
      'Each bar is one gene under one calculation. Colors identify analyses using 10, 15 or 45 samples.',
      'The five named directions remain decreases as the sample set changes.'),
panel('Right panel — evidence for the changes', 'We check whether the adjusted p-values pass 0.05.',
      'The same genes as in the left panel.',
      '−log10 of the adjusted p-value. Values of 1, 2 and 3 mean adjusted values of 0.1, 0.01 and 0.001; higher means a smaller adjusted value.',
      'Colors again distinguish the sample sets. The dashed line marks adjusted p = 0.05.',
      'TFF3 stays below the dashed line even though its estimated direction is a decrease.',
      'These are recalculated values. The retrieved supplements do not provide a full published RNA result table for a genome-wide numerical comparison.')]),
),
'GSE200616': dict(
design='''We ask which statistical adjustment and selection rule explains the published gene table.

1. We reconstruct the paper's three comparisons involving pancreatic stellate cells exposed to material from cancer cells. The agent task uses six samples for the comparison involving reduced Brca2 activity versus control.
2. We keep the estimated effects and raw p-values fixed and compare adjustment within each comparison with adjustment across all three comparisons together.
3. We apply the written gene-selection rule and a rule supported by the numerical table, then compare the selected genes with the publication.

These are our later investigations. The source-derived selection rule was not supplied to the evaluated agents.''',
explanation='\n\n'.join([
panel('Left panel — effect agreement', 'We compare the magnitude and direction of the published and recalculated changes.',
      'The published log2 fold change, expressed in the requested group order.',
      'Our recalculated log2 fold change.',
      'Each point is one of 1,317 genes with usable numerical effects. The diagonal marks equal effects.',
      'The points closely follow the diagonal, so the estimated changes agree.'),
panel('Middle panel — adjustment across comparisons', 'We test which collection of p-values was adjusted together.',
      '−log10 of the published adjusted p-value.',
      '−log10 of the recalculated adjusted p-value. Higher on either axis means a smaller adjusted value.',
      'Each point represents a gene. Orange adjusts the target comparison separately; blue adjusts all three comparisons together. The diagonal marks equality.',
      'The blue values agree more closely with the paper. For example, Postn is about 0.0366 in the source but about 0.141 when its comparison is adjusted separately.'),
panel('Right panel — selection rule', 'We count genes selected in any of the three comparisons.',
      'The published list, the written selection rule, and the rule that matches the supplied table.',
      'The number of selected genes.',
      'Each bar uses one selection rule on the reconstructed results.',
      'The written rule gives 4,171 genes. Adjusted p < 0.05, an absolute log2 effect greater than 1.5 and mean normalized expression above 5 recover exactly the published 1,320 genes.',
      'The supplied list and the written thresholds are inconsistent. This is a finding from our investigation, not a new agent run.')]),
),
'GSE239853': dict(
design='''We ask whether treatment of patient matching explains the published p-values.

- We use two tumor regions from each of 13 patients: tissue inside nodules and tissue between nodules. The comparison is inside relative to between, so positive effects mean higher expression inside nodules.
- We reconstruct the paper's expression scale using gene length and sequencing totals.
- On the same expression data, we compare a model that includes patient identity with a procedure that first removes patient differences and then treats the corrected samples as independent groups. We examine full effects, raw p-values and the named gene TRIM9. These are our later calculations.''',
explanation='\n\n'.join([
panel('Left panel — effect agreement', 'We check whether the reconstructed expression values give the same regional differences.',
      'The published log2 effect.',
      'The recalculated effect on the paper’s expression scale.',
      'Each point is a gene. The diagonal marks equality. SNORA70 and SNORD41 are labeled because ambiguous names or very sparse counts prevent the same agreement.',
      'Effects agree closely for the identifiable genes, so effect size is not the main source of disagreement.'),
panel('Middle panel — patient matching', 'We compare uncertainty from the two procedures.',
      '−log10 of the published raw p-value.',
      '−log10 of our recalculated raw p-value.',
      'Each point is a gene. Blue includes patient identity in the model; orange removes patient differences before an independent-group test. The diagonal marks equal p-values.',
      'The orange procedure follows the published values more closely. Accounting for patient matching in the test gives larger uncertainty for some genes.',
      'Without the original bulk-analysis script, this identifies a numerical explanation rather than every internal step used by the authors.'),
panel('Right panel — TRIM9', 'We show how that difference changes one named gene’s adjusted p-value.',
      'The published result and the two alternative procedures.',
      '−log10 of the adjusted p-value; a taller bar means a smaller value.',
      'The dashed line marks adjusted p = 0.05. Each bar represents one calculation of TRIM9.',
      'The published and patient-removal values are about 0.031, while the model retaining patient matching gives about 0.983. The paired bar falls below the threshold despite the same direction of change.')]),
),
'GSE184233': dict(
design='''We ask why the agents report increased Cldn4 but do not give it a positive DEG label under the task rule.

- The task compares arthritis-induced and untreated mice, with collection time recorded for the 60 supplied samples.
- We repeat the calculation with DESeq2 and the paper-era edgeR package, both with and without adjustment for collection time.
- All four calculations use the same 16,762 genes. We compare Cldn4's estimated change and the number of genes with adjusted p < 0.05. These panels show our later calculations.''',
explanation='\n\n'.join([
panel('Left panel — Cldn4', 'We distinguish an increase from an increase large enough to pass the task’s twofold rule.',
      'The log2 fold change for arthritis relative to untreated mice.',
      'The four software and collection-time adjustment choices.',
      'Each point is one fitted Cldn4 effect. The dashed line at 1 means a twofold increase. Printed q values are adjusted p-values.',
      'Every estimate is positive and has adjusted p < 0.05, but every estimate is below the twofold line. The added size requirement explains the task label.'),
panel('Right panel — gene counts', 'We check how software and collection-time adjustment change the number of detected genes.',
      'The number of genes with adjusted p < 0.05.',
      'The same four analysis choices.',
      'Each bar counts passing genes among the same 16,762 tested genes.',
      'The number changes with the procedure even though the Cldn4 direction stays the same.',
      'These bars use adjusted p alone. They do not also require a twofold change. Collection-time groups contain different mice; this is not repeated sampling of one mouse.')]),
),
'GSE271603': dict(
design='''We ask whether exact use of our predefined filter can exclude genes highlighted by the paper.

1. We compare LYVE-1-negative and LYVE-1-positive B-cell populations from the same mice, using the 12 supplied samples.
2. We reconstruct the paper's method with limma and retain matching between samples from the same mouse. We compare its ten highlighted genes with our predefined DESeq2 calculation.
3. In separate controls, we change the gene filter or remove mouse matching and count the resulting DEGs. These panels show our later calculations; the agent outcomes are summarized below.''',
explanation='\n\n'.join([
panel('Left panel — the paper’s ten genes', 'We compare the direction and size of the named changes.',
      'The log2 fold change for LYVE-1-negative relative to LYVE-1-positive cells. Positive means higher expression in the negative population.',
      'The ten genes highlighted by the paper.',
      'Blue points use our reconstruction of the paper’s matched-sample method. Orange points use our predefined DESeq2 calculation.',
      'The paper’s directions are recovered. Il17f and Csf2 are absent from our predefined result because its count filter removes them.',
      'An orange “not tested” label means unavailable under that filter; it does not mean a zero effect.'),
panel('Right panel — filtering and matching', 'We change those choices separately to see how they affect the DEG list.',
      'The number of genes passing adjusted p < 0.05 and the twofold-change rule.',
      'The gene filter and whether samples from the same mouse are matched in the model.',
      'Each bar represents one complete calculation with the displayed settings.',
      'Both filtering and matching change the gene list. In the saved agents, 23 of 30 general-request runs retain and support both Il17f and Csf2, while all 30 detailed-instruction runs follow the filter that excludes them.',
      'The genome-wide bars compare our reconstructed procedures because the full original numerical table was unavailable.')]),
),
'GSE322686': dict(
design='''We ask whether including the paper's intermediate-age mice explains the published numerical results.

- The agent task compares 30-week-old and 10-week-old mice using six samples. The paper also includes an intermediate-age group.
- We keep the older-versus-younger comparison fixed and compare models estimated from six or all nine mice. We separately test the included gene list and remove sequencing-summary rows that are not genes.
- We inspect Saa1 and compare the full published table with these later calculations. The original agent runs remain unchanged.''',
explanation='\n\n'.join([
panel('Left panel — Saa1', 'We check whether adding the intermediate group changes the estimated effect or mainly its uncertainty.',
      'The log2 fold change for older relative to younger mice.',
      'The six- and nine-mouse calculations and their gene-list choices.',
      'Each point is one Saa1 estimate. Horizontal lines are fitted 95% intervals. Printed q values are adjusted p-values.',
      'The large positive effect stays similar while its uncertainty and adjusted p-value change.'),
panel('Right panel — all comparable genes', 'We compare the published raw p-values with the two sample-set calculations.',
      '−log10 of the published raw p-value.',
      '−log10 of our recalculated raw p-value.',
      'Each point is a gene. Orange uses the six compared mice; blue uses all nine mice. The diagonal marks equal p-values.',
      'The blue points follow the diagonal. Including all nine mice explains the published p-values across the table.',
      'Adjusted values were checked separately: the nine-mouse reconstruction recovers all 5,640 genes with adjusted p < 0.05. These panels show our investigation, not extra autonomous agent results.')]),
),
'GSE218522': dict(
design='''We ask why a valid analysis of the supplied samples gives different uncertainty from the published analysis.

1. The agent task compares low-oxygen with normal-oxygen treatment after pressure-overload surgery, using 12 mice.
2. We add the paper's sham-operated groups to estimate the same treatment comparison using all 24 mice.
3. We separately change the gene list and reuse scaling factors from all 24 mice without adding their counts to the fitted model. This tests whether sample normalization alone explains the difference.

These panels show our later calculations for Myh6 and for the full published table.''',
explanation='\n\n'.join([
panel('Left panel — Myh6', 'We separate the estimated change from the uncertainty around that change.',
      'The log2 fold change for low oxygen relative to normal oxygen.',
      'The 12- and 24-mouse calculations. The third row uses 12 mice but normalization estimated from all 24.',
      'Each point is one Myh6 estimate. Horizontal lines show fitted 95% intervals; printed q values are adjusted p-values. The dashed line at 1 is the twofold-change cutoff.',
      'The effect remains a modest increase. Including all 24 mice restores adjusted p near 0.0261; changing only normalization does not.',
      'Passing adjusted p < 0.05 still does not make this a twofold increase. Those are separate requirements.'),
panel('Right panel — the published table', 'We check whether the sample-set explanation extends beyond Myh6.',
      '−log10 of the published raw p-value.',
      '−log10 of the recalculated raw p-value.',
      'Each point represents a gene. Orange uses the 12 selected mice; blue uses all 24. The diagonal marks equal p-values.',
      'Blue follows the diagonal across the published table. The larger sample set explains the difference in uncertainty.',
      'The separate adjusted-value check also uses the paper-compatible low-count filtering setting and recovers 2,226 genes below 0.05 and 3,239 below 0.1.')]),
),
'GSE254695': dict(
design='''We ask which gene-selection and laboratory-batch choices explain the differences from the paper.

- The task compares EPA treatment with ethanol control in 16 T-cell samples from matched donors. Only one donor connects the two laboratory batches.
- We separately vary the restriction to protein-coding genes, the count filter, batch adjustment and inclusion of the donor connecting batches.
- We inspect CPT1A and compare recalculated effects with the paper's 1,170 selected genes. These panels show our later controls, rather than new agent runs.''',
explanation='\n\n'.join([
panel('Left panel — CPT1A', 'We check whether the gene’s effect changes with the analysis choices.',
      'The log2 fold change for EPA relative to ethanol.',
      'The gene-list and donor/batch adjustment choices.',
      'Each point is a fitted effect, with a fitted 95% interval where shown. “Protein-coding” restricts the included genes; removing donor 52 excludes the donor connecting batches.',
      'CPT1A remains increased. Omitting batch changes its estimated size, while removing the connecting donor brings it closer to the batch-adjusted result.'),
panel('Right panel — agreement with published effects', 'We measure the typical size of the numerical discrepancy.',
      'The median absolute difference between recalculated and published log2 effects. Smaller means closer agreement.',
      'The displayed gene-list and adjustment choices.',
      'Each bar summarizes matched genes from the published selected list. The logarithmic scale means equal distances represent multiplication, not equal additive changes.',
      'Restricting to protein-coding genes improves effect agreement.',
      'This checks the published selected genes, not every gene. The exact original filtering and adjustment gene list remain unresolved.')]),
),
'GSE96566': dict(
design='''We ask how much of the published DEG list the agents could assess from the supplied counts, and why some assessed genes differ.

1. We match the uploaded Table S2 to deposited gene identifiers, checking chromosome positions and spreadsheet representations.
2. We apply the common adjusted-p-value and twofold rule to the published JQ1-versus-vehicle comparison and check whether each positive gene has usable supplied counts.
3. We compare all 60 saved agent analyses with the assessable source results. For Adam32 we inspect the reporting boundary; for Star we separately test the older DESeq and newer DESeq2 procedures.

Panels A–C combine the source with saved agent evidence. Panel D shows our later diagnostic calculations.''',
explanation='\n\n'.join([
panel('Panel A — input coverage', 'We count published positives that can and cannot be assessed from the supplied count matrix.',
      'The number of published JQ1/vehicle DEGs under the common rule.',
      'Genes on chromosome 8 and genes elsewhere.',
      'The blue bar contains the 63 published DEGs with usable counts. The gray bar contains 1,434 outside chromosome 8 with only zero supplied counts.',
      'Most published positives cannot be assessed from this supplied matrix.',
      'The gray bar measures missing input coverage, not 1,434 agent calculation errors.'),
panel('Panel B — shared effects', 'We compare one saved agent’s effects with the publication.',
      'The published log2 fold change for JQ1 relative to vehicle.',
      'The effect from GPT Sol at low effort, detailed instructions, repeat 1.',
      'Each point is one of 753 genes with usable effects in both tables. The diagonal marks equality.',
      'Effects agree closely. The displayed rank-order correlation of 0.99993 also means genes are ordered similarly by effect.'),
panel('Panel C — Adam32 at the cutoff', 'We inspect the only assessable published positive missed by all 60 agents.',
      'Adam32 log2 fold change.',
      'The published value, 30 general-request runs and 30 detailed-instruction runs.',
      'The gray point is the published value. Orange and blue points are medians of 30 runs for their request type; spans show the observed minimum and maximum. The dashed line at 1 marks a twofold increase. These spans are not confidence intervals.',
      'The paper reports 1.002439; the agents give 0.993779–0.996015. They sit on opposite sides of the cutoff. All 60 agents recover the other 62 assessable published DEGs.'),
panel('Panel D — Star and statistical method', 'We test whether the software method explains Star’s adjusted p-value.',
      'Star’s adjusted p-value on a logarithmic scale; each labeled tick step changes tenfold.',
      'The published value and our alternative calculations.',
      'Each point is one result. The dashed line marks 0.05. The two six-sample calculations hold the 789-gene list fixed.',
      'Changing DESeq to DESeq2 changes the adjusted value from about 0.112 to 0.000052.',
      'The nine-sample calculation also changes samples, genes and source-derived normalization. It does not isolate the software change.')]),
),
'GSE96566_additional': dict(
design='''We ask whether the published group means and chromosome-8 results can be explained by a specific historical calculation.

1. Using half the chromosome-8 genes, we infer the factors that scale each sample's counts. We then use those factors to predict the group means for the other half of the genes.
2. We use the inferred factors, all nine samples and the older DESeq procedure to reconstruct the published chromosome-8 effects and adjusted p-values.
3. We compare both the numerical values and the genes passing the common DEG rule.

These are our source-informed follow-up calculations. Published group means are used to infer scaling; they are never treated as independent biological samples.''',
explanation='\n\n'.join([
panel('Panel E — predicted group means', 'We check the inferred normalization using genes that were not used to estimate it.',
      'The published group mean.',
      'The group mean calculated from the counts and inferred scaling factors.',
      'Each point is a held-out gene in a group. Colors identify sham, vehicle and JQ1. Both axes are logarithmic: one labeled tick step means a tenfold change. The diagonal marks equality.',
      'The values agree closely. The means behave as normalized count means despite the source heading suggesting additional gene-length scaling.'),
panel('Panel F — reconstructed effects', 'We check all published chromosome-8 effects against the historical reconstruction.',
      'The published log2 fold change.',
      'The log2 effect from our source-informed reconstruction.',
      'Each point is one of 754 effects. The diagonal marks equality.',
      'All 754 effects agree to numerical precision; the maximum absolute difference is below 2.1 × 10⁻¹⁴.'),
panel('Panel G — reconstructed adjusted values', 'We distinguish matching DEG labels from matching every numerical statistic.',
      'The published adjusted p-value.',
      'The reconstructed adjusted p-value.',
      'Each point is a gene. Points away from the diagonal have different adjusted values.',
      'The calculation recovers exactly the 63-gene DEG set, but the adjusted values are not identical: the maximum absolute difference is 0.0582.',
      'This is an investigator reconstruction using source information. It is not additional performance credited to the evaluated agents.')]),
),
'GSE194273': dict(
design='''We ask whether retrieved author code reproduces the published DEG results and which decisions matter.

1. The task compares high- and low-P-selectin groups in eight stem-cell samples, accounting for samples from matched mice.
2. We reconstruct the author program's unavailable preannotated input from deposited counts, restricted to the 22,286 genes listed by the paper, and run the retrieved differential-expression code.
3. We separately change the edgeR version, included genes or mouse matching. We compare the complete effects, the number of genes passing the paper's rule and the named gene Cebpb.

These panels show our later author-code investigation. Using the published gene list does not independently recover the original upstream filtering rule.''',
explanation='\n\n'.join([
panel('Left panel — published effects', 'We compare the author-procedure reconstruction with the published values.',
      'The published log2 effect.',
      'The recalculated effect using the retrieved author procedure and the published gene list.',
      'Each point is a gene. The diagonal marks equality.',
      'Most effects closely agree, and all 162 published genes passing adjusted p < 0.01 are recovered.'),
panel('Middle panel — controlled changes', 'We count how many genes pass when one analysis choice changes.',
      'The software-version, matching and gene-list alternatives.',
      'The number of genes with adjusted p < 0.01; no twofold requirement is applied here.',
      'Each bar is a calculation. The dashed line marks the paper’s 162 genes. Omitting mouse matching treats the groups as independent; “all nonzero genes” permits every gene with observed counts.',
      'Removing mouse matching reduces the count to eight. The design choice matters substantially.'),
panel('Right panel — Cebpb', 'We distinguish a reproduced decrease from a decrease large enough for the agent task’s rule.',
      'The Cebpb log2 fold change for the high group relative to the low group.',
      'The displayed analysis procedures.',
      'Each bar is negative. The dashed line at −1 marks a twofold decrease.',
      'Every decrease is smaller than twofold. The agent task’s added magnitude requirement therefore changes the final label without reversing the biological direction.')]),
),
'GSE305898': dict(
design='''We keep two comparisons distinct: the paper compares late with early culture, while the agent task compares doxorubicin-treated cells with early controls.

- For the publication reconstruction, we use all 15 relevant samples: five early, two middle, five late and three drug-treated. The original agent task uses the six selected samples for its drug comparison.
- We summarize variation across genes, inspect normalized CD44 expression and compare a test of a two-group difference with a test for any difference across all four groups.
- For the agent task, we keep fitted effects and raw p-values fixed while changing which genes enter the adjusted-p-value calculation. The panels show our later investigations of these saved data and workflows.''',
explanation='\n\n'.join([
panel('Upper-left panel — differences among samples', 'We summarize the largest patterns of gene-expression variation.',
      'The first principal component, the direction that summarizes the most variation across genes.',
      'The second principal component, the next independent direction of variation.',
      'Each point is one of 15 RNA samples. Colors distinguish early, middle, late and drug-treated cells. Nearer points have more similar values on these two summaries.',
      'The axes explain 31.23% and 11.55% of the transformed variation, agreeing with the paper’s rounded 31% and 12% labels.',
      'These axes summarize many genes. They are not measurements of CD44 or another individual gene.'),
panel('Upper-right panel — CD44 expression', 'We show which groups have higher measured CD44 levels.',
      'Early, middle, late and doxorubicin-treated cells.',
      'Normalized CD44 expression.',
      'Each point is one sample; each black horizontal line is that group’s mean.',
      'Both late culture and drug treatment have higher expression than early controls.',
      'Late-versus-early and drug-versus-early remain different comparisons; their numerical results are not interchangeable.'),
panel('Lower-left panel — which statistical question was tested', 'We compare two types of test with the published p-values.',
      'A test of one two-group difference and a test for any difference across the four conditions.',
      'The median absolute difference between log10 recalculated and log10 published p-values. Smaller means closer agreement.',
      'Each bar summarizes the same samples and comparable genes under one test.',
      'The four-condition test explains the published values more closely.',
      'A result for any group difference cannot be relabeled as evidence for one particular two-group difference. The original cultured-cell code was unavailable, so this remains a numerically supported reconstruction.'),
panel('Lower-right panel — the four changed CD44 decisions', 'We isolate how the adjustment step changes the task’s gene label.',
      'The three displayed gene-filtering choices.',
      'CD44’s adjusted p-value.',
      'Blue bars allow low-count genes to be excluded during adjustment; orange bars adjust all genes with numerical p-values. The dashed line marks 0.05.',
      'Changing only the adjustment moves CD44 across 0.05 in the four affected general-request runs. The estimated effect and raw p-value stay fixed.')]),
),
'GSE305898_additional': dict(
design='''We reconstruct the expression display for the 28 genes visibly labeled in the paper's figure.

1. We use normalized counts for the same 15 samples and keep them in a fixed condition order.
2. Within each gene, we log-transform counts, subtract that gene's mean and divide by its standard deviation, which measures variation among samples.
3. We display these relative values as colors. We do not infer the missing full original matrix or its gene ordering.''',
explanation=panel('Expression matrix', 'We compare samples within each gene, rather than comparing the absolute abundance of different genes.',
      'The 15 individual samples, arranged by early, middle, late and drug-treated conditions.',
      'The 28 genes visibly labeled in the paper’s figure.',
      'Each square is one gene in one sample. Red means above that gene’s mean; blue means below it; zero is the mean. A value of +1 means one standard deviation above the mean. The color scale is limited to −2 through +2.',
      'The reconstruction displays the condition-related expression patterns of the named genes.',
      'Colors describe relative expression within a gene. They are not p-values, DEG labels or absolute comparisons between genes.'),
),
'GSE240483': dict(
design='''We ask whether the supplied input was already normalized and whether using unnormalized counts changes the results.

1. We compare every value in the deposited files named “Raw_count” and “Norm_count,” and estimate the normalization factors for each file.
2. We inspect the published treatment-versus-water means for Nppa and Nppb at both collection times. The original agent task uses six samples at one time.
3. We repeat the four distinct numerical workflows observed across the 60 saved agents using the corrected input, keeping each workflow's other settings fixed.

These are our later input checks and recalculations. The original agent outcomes are preserved.''',
explanation='\n\n'.join([
panel('Left panel — treatment and collection time', 'We check whether the named treatment effects have the same size at both times.',
      'The two collection times, 10 and 22 hours after the reference point in the daily light cycle.',
      'The log2 ratio of published group means for nicotinamide riboside treatment relative to water.',
      'The two lines identify Nppa and Nppb. Each point is one gene at one collection time.',
      'Both genes decrease with treatment, but the size of the decrease depends on time.'),
panel('Middle panel — input normalization', 'We check how much additional sample scaling each deposited file needs.',
      'The scaling divisor estimated from the file named “Norm_count.”',
      'The divisor estimated from the file named “Raw_count.”',
      'Each point is a sample. A divisor near 1 means little additional scaling is required.',
      'The vertical values are near 1 because “Raw_count” was already normalized. The decisive check is that all 373,752 table values equal the rounded normalized values calculated from “Norm_count.”',
      'The file names reverse their numerical relationship. Our original preparation used the already-normalized file as raw input.'),
panel('Right panel — effect of correcting the input', 'We count DEGs before and after the input correction while holding the workflow fixed.',
      'The four numerical workflows found among all 60 agent runs.',
      'The number of genes passing adjusted p < 0.05 and the twofold-change rule.',
      'Gray bars use the original input; blue bars use the corrected input. Each pair of bars is one distinct workflow, not one model or 60 independent reruns of that workflow.',
      'DEG counts change modestly. The separately measured overlap between original and corrected gene lists ranges from 95.2% to 100%. Nppa stays decreased and below twofold in every original and corresponding corrected analysis.')]),
),
}


ADDITIONAL_FINDINGS = {
'GSE103001': '''- Some genes have zero counts in several patients. The paper's positive-ratio average leaves those patient pairs out, while the statistical model uses all samples. The 6,576-gene comparison therefore does not settle every sparse-gene discrepancy.
- The source contains selected gene pairs and status labels, rather than a complete fitted-effect and p-value table. Its negative label does not distinguish an unavailable result from a tested negative result. The complete original software settings were not recovered.''',
'GSE190384': '''- All 60 saved agent analyses recover the five published directions. A decrease remains different from passing the adjusted-p-value threshold.
- The published figure and data record disagree on drug doses. The deposited counts establish the numerical comparison, but cannot determine which dose description is correct. The retrieved spreadsheets concern proteins and protein interactions, rather than a complete RNA result table.''',
'GSE200616': '''- The joint adjustment uses 36,381 p-values across the three comparisons. This explains why adjusted values can differ while estimated effects and raw p-values remain fixed.
- The agents were asked to use a predefined, comparison-specific reporting rule. The source-compatible pooled adjustment and selection rule were identified afterward by the investigators.''',
'GSE239853': '''- Of 467 selected published rows, 399 have absolute effects below the paper's stated 0.5 cutoff. This is a separate inconsistency between its written selection rule and its supplied table.
- Testing two limma versions did not explain the p-value discrepancy. Two ambiguous symbols and an Excel-damaged identifier remain explicit in the source checks.''',
'GSE184233': '''- Every saved agent estimates increased Cldn4, with an effect smaller than twofold. For comparison, our time-adjusted historical edgeR effect is 0.7553 and the DESeq2 effect is 0.7613.
- Collection-time adjustment changes more genome-wide calls than the tested edgeR version change. The exact author formula and complete original numerical table were unavailable, so the broader counts compare our reconstructed procedures.''',
'GSE271603': '''- Historical and current implementations agree closely when filtering and sample matching are held fixed.
- All ten named findings pass the adjusted-value threshold. Ambiguity about whether the original figure displayed raw or adjusted values therefore does not change those named findings.''',
'GSE322686': '''- The nine-mouse reconstruction uses 17,342 genes with more than 20 total counts and matches the complete published table within tolerance. The maximum adjusted-value difference is about 0.000000751. The gene rule was inferred from published identifiers and checked numerically, rather than recovered from author code.
- A separate control shows normalization alone does not explain the uncertainty change. Removing incorrectly included sequencing-summary rows changes one gene near the reporting boundary.
- All 60 original agents support increased Saa1. The comparison combines age and disease stage; it cannot isolate a disease-only effect.''',
'GSE218522': '''- The reconstruction uses 19,864 genes with more than 20 total counts across all 24 mice and reproduces effects, mean expression and uncertainty estimates.
- The paper-compatible 0.1 setting controls which low-count genes enter adjusted-p-value calculations. It is not merely a different printed reporting threshold. This explains why a valid analysis of the smaller supplied sample set can have different uncertainty.''',
'GSE254695': '''- The paper supplies 1,170 selected genes; 1,045 have effects smaller than twofold. The agent task's added size requirement therefore explains many different DEG labels.
- One nearly matching filter was rejected because it omitted two published positives. Close numerical agreement alone was not accepted as complete reconstruction of the author's method.''',
'GSE96566': '''- Identifier checks map 13,937 of 13,939 published rows, including every chromosome-8 row. Two ambiguous rows remain explicit.
- Six spreadsheet cells represent negative infinity, supported by their group means. Interpreting them correctly recovers the paper's 725 increased and 401 decreased stress-response genes. Those counts concern the paper's stress-response comparison, rather than the JQ1/vehicle list in panel A.
- We ran 12 separate diagnostic calculations. Their results explain particular differences; they are kept separate from the 60 original agent analyses.''',
'GSE194273': '''- Every saved agent estimates decreased Cebpb with adjusted p < 0.05, but none reaches a twofold decrease.
- A few numerical differences remain despite close overall agreement. The historical statistical package ran in a recorded modern R environment; this reproduces the tested procedure without recreating every part of the author's original computing environment.''',
'GSE305898': '''- All 60 agents estimate increased CD44 for the drug task. All 30 detailed-instruction runs and 26 of 30 general-request runs pass its DEG rule; the other four are explained by the adjustment difference.
- The publication is more closely explained by the four-condition test together with a method that reduces uncertain effect estimates toward zero. Some source identifiers and positive results cannot be matched to the deposited data; those rows remain unavailable.''',
'GSE240483': '''- The published marker-test p-values for Nppa and Nppb are reproduced at the published rounding when both collection times are included. The author response confirms this two-time scope.
- Those two-time marker tests answer a different question from the agent task's one-time, genome-wide adjusted test. The corrected-input calculations quantify our preparation error without replacing the original agent outcomes.''',
}
