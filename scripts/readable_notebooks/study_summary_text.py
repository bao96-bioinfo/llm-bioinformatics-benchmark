"""Opening accounts of saved agent results and separate investigator follow-ups.

Numerical audit: registry/study-opening-evidence-001.json.gz. Each section keeps
the original comparison rule and denominator when describing before and after.
"""

SUMMARIES = {
    'GSE103001': '''
- **Published comparison:** The Wenric table labels 3,419 genes as differentially expressed. It supplies average expression ratios, but not the original fitted effects or complete p-values.
- **Initial agent results:** At adjusted p < 0.05, general-request runs recovered **2,908–3,252 of the 3,419 labels**; every detailed-instruction run recovered **2,908**. These counts do not impose our additional twofold cutoff. In each detailed run, 469 published positive genes were absent from the result table and 42 were tested but did not pass 0.05.
- **What we did afterward:** We separately fitted all 63,677 input genes while accounting for patient pairing. We checked the published normalization and compared fits with and without DESeq2's beta prior, which reduces uncertain effect estimates toward zero. Recovery was **3,250/3,419 without it and 3,282/3,419 with it**.
- **Outcome:** Recovery remained partial: **137 published labels were still not recovered** in the latter fit. We did reproduce the published average expression ratios. On the same 6,576 shared genes, comparing fitted effects with average log ratios instead of arithmetic average ratios reduced opposite signs from **804 to 93**. That changes the quantity compared, not the saved agent estimates. It explains many direction differences without establishing identical original DE statistics.
''',
    'GSE200616': '''
- **Published comparison:** The source lists 1,320 selected genes across three comparisons. In the agent's requested comparison, **191 of those genes have adjusted p < 0.05**. This count does not require a twofold change.
- **Initial agent results:** General-request runs recovered **132–137/191**; every detailed-instruction run recovered **135/191**. In the detailed runs, 12 published positive genes were absent and 44 were tested but did not pass 0.05.
- **What we did afterward:** We reconstructed all three comparisons, included the two published growth-medium controls, and adjusted their **36,381 p-values together** rather than separately. This recovered **191/191** target positives, with no extra positives inside the selected source table. For Postn, the saved agents' adjusted values were **0.135–0.189**; the pooled calculation gave **0.036602**, beside the published **0.036609**.
- **Outcome:** Selecting genes with adjusted p < 0.05, absolute log2 effect > 1.5 and mean normalized expression > 5 in any comparison reproduced the **exact 1,320-gene selected list, with zero missing or extra genes**. The looser thresholds written in the paper gave 4,171 genes. We inferred the matching selection from the source; it was not given to the agents. Numerical values are close rather than identical. The source is a selected list, so it cannot establish agreement for the entire target-comparison DEG table.
''',
    'GSE239853': '''
- **Published comparison:** The source contains **467 selected genes with adjusted p < 0.05**. We compare that rule without adding our twofold cutoff.
- **Initial agent results:** General-request runs recovered **4–6/467**; every detailed-instruction run recovered **4/467**. All evaluable shared effect directions agreed. The detailed runs contained 353 of the 467 source genes, leaving 114 absent.
- **What we did afterward:** We reconstructed the paper's log-transformed expression and its 55,765-gene testing set. We compared a model that accounts for paired patient samples with a two-step calculation that removes patient effects and then fits an unpaired model. The two-step calculation recovered **460/467**, with **seven missing and four additional positive genes**. The paired calculation recovered **0/467** at the same threshold. For TRIM9, adjusted p was **0.140–0.347 in the agents, 0.030209 in the paper, 0.030793 in the two-step calculation, and 0.983008 in paired limma**.
- **Outcome:** The source-like handling of variation explains much of the disagreement, but does not reproduce the table exactly. Removing pairing is a diagnostic test of the source calculation, not a recommended correction to the agents. The bulk-analysis script was unavailable, so the exact author procedure remains inferred. Also, **399/467** source rows fall below the paper's stated absolute log2-effect cutoff of 0.5.
''',
    'GSE190384': '''
- **Published comparison:** The available RNA result highlights decreases in **five genes: TFF1, TFF3, PGR, PDZK1 and GREB1**. The retrieved numerical supplements contain protein results, not a complete RNA DEG table for this comparison.
- **Initial agent results:** Every general and detailed run estimated all **5/5 decreases**. Four genes passed our adjusted-p and twofold rule in every run. TFF3 was lower, but its adjusted p-values were **0.180–0.261**, so it never passed 0.05.
- **What we did afterward:** We separately compared fits using the **10 target libraries, all 15 parental-cell libraries, and all 45 deposited libraries**. All three calculations retained **5/5 directions**. TFF3's adjusted value became **0.188, 0.129 and 0.0978**, respectively; none passed 0.05.
- **Outcome:** The initial agents already agreed with the five named directions. Enlarging the fitting set changed the uncertainty, but did not make TFF3 a DEG under our rule. Without an original RNA effects-and-p-values table, this is agreement on the named findings, not an exact whole-table reproduction.
''',
    'GSE184233': '''
- **Published comparison:** The paper highlights increased **Cldn4**. A complete original numerical DEG table for the requested comparison was not located.
- **Initial agent results:** All **30 general and 30 detailed runs** estimated increased Cldn4 with adjusted p < 0.05. Its log2 effect was approximately **0.761**, below the task's twofold threshold of 1. Thus **60/60** agreed with the direction, while **0/60** called it a DEG under our stricter rule.
- **What we did afterward:** We reconstructed the reported older edgeR procedure and compared it with DESeq2 on the same **16,762 genes**, accounting for collection time. For Cldn4, edgeR gave effect **0.7553**, adjusted p **1.28 × 10⁻⁶**; DESeq2 gave **0.7613** and **1.92 × 10⁻⁹**. Under our twofold rule, these investigator calculations called **157 and 167 genes**, with **156 shared**.
- **Outcome:** Both procedures support the named increase, and neither makes Cldn4 twofold. The apparent conflict with the task's final label comes from the added effect-size threshold. The whole-list numbers compare our two reconstructions; they are not a comparison against an available original publication table.
''',
    'GSE271603': '''
- **Published comparison:** The paper labels **ten genes** in its B-cell comparison. Its four supplementary PDFs and microscopy video contain no complete numerical DEG table.
- **Initial agent results:** Every run supported **eight of the ten genes**. The remaining two, Il17f and Csf2, were retained and supported in **23/30 general runs**, but were unassessed in seven general runs and **all 30 detailed runs**. Six of those general runs omitted the rows; one retained them with unavailable statistics. Thus 23 general runs supported **10/10**, while the remaining 37 runs supported **8/10** and left two unassessed.
- **What we did afterward:** We reconstructed paired limma analysis and applied the paper's expression filter, retaining **14,000 genes**. That filter kept Il17f and Csf2, whereas our predefined 14,556-gene set excluded them. The reconstruction supported **10/10 published directions** with adjusted p < 0.05; Il17f and Csf2 had adjusted values **0.00121 and 0.00255**.
- **Outcome:** Using the paper's filtering rule restored the two omitted named findings. This exposes a limitation of our predefined filter, not a failure of the detailed agents to follow their instructions. We recovered all ten highlighted findings, but cannot claim identical original effect sizes or p-values without the publication's full numerical table.
''',
    'GSE322686': '''
- **Published comparison:** The original 17,342-gene table contains **5,640 genes with adjusted p < 0.05**. Adding a twofold cutoff leaves 2,631.
- **Initial agent results:** Agents fitted the **six mice at 10 and 30 weeks**. General-request runs recovered **4,966–5,133/5,640**; every detailed run recovered **5,092/5,640**. Each detailed run also called 363 additional genes. Of the 548 unrecovered published positives, 334 were tested but did not pass and 214 were unavailable.
- **What we did afterward:** We added the **three 20-week mice**, keeping the 30-versus-10-week comparison. We fitted all nine mice together and retained genes with total counts above 20 across those mice. This reproduced the paper's **17,342-gene testing set**.
- **Outcome:** The later calculation reproduced the **exact 5,640-gene list**, and the **exact 2,631-gene list with the twofold cutoff**, with zero missing or extra genes. All available effects, raw p-values and adjusted values in the 17,342-row table matched within our recorded numerical tolerance; missing values also matched. The largest absolute adjusted-value difference was **7.51 × 10⁻⁷**. This is a successful numerical reconstruction by our follow-up script; the original agents' six-mouse results remain unchanged.
''',
    'GSE218522': '''
- **Published comparison:** The paper's 19,864-gene table contains **2,226 genes with adjusted p < 0.05**, or **3,239 below 0.1**.
- **Initial agent results:** Agents fitted the **12 mice with cardiac pressure overload**. At adjusted p < 0.05, general runs recovered **230–454/2,226** and every detailed run recovered **454/2,226**. Every detailed run called three additional genes. All agents estimated increased Myh6, but its adjusted values were **0.217–0.385**, beside the published **0.02615**.
- **What we did afterward:** We added the **12 sham-control mice**, fitted all four groups together, and used the 19,864 genes with total counts above 20 across all 24 mice. We also used the paper-compatible DESeq2 filtering setting of 0.1; this affects which low-count genes receive adjusted values.
- **Outcome:** The later calculation reproduced both published lists exactly: **2,226/2,226 at 0.05 and 3,239/3,239 at 0.1**, with zero extra genes. Myh6's adjusted value became **0.026148294621**, beside **0.026148294630** in the source. Effects matched within tolerance, but one raw p-value and five adjusted values exceeded that tolerance; the largest adjusted-value difference was **1.70 × 10⁻⁶**. The DEG lists match exactly, while the complete numerical table is very close rather than identical.
''',
    'GSE254695': '''
- **Published comparison:** The source reports **1,170 selected genes with adjusted p < 0.05**. Only 125 also meet our twofold cutoff; the recovery counts here use the paper's adjusted-p rule.
- **Initial agent results:** General runs recovered **831–1,147/1,170**; every detailed run recovered **1,130/1,170**. The detailed runs also called 268 genes absent from the selected source. Those additional calls cannot be declared wrong from a table that omits unselected genes.
- **What we did afterward:** We restricted analysis to protein-coding genes and tested filtering and donor/batch adjustments. Fitting all **19,988 available coding genes** reduced the median absolute log2-effect difference from **0.00763 to 0.000261**. For CPT1A, the effect became **2.715730**, beside the paper's rounded **2.716**. This direct fit recovered **1,159/1,170**; eleven lacked adjusted values, and 57 additional calls were absent from the selected source.
- **Outcome:** A separate conditional calculation using the paper's stated **12,938-gene adjustment set size** recovered **1,168/1,170**. It depends on source information and is not the same as the direct fit. The two remaining genes were just above 0.05. Effects are closely reconstructed, but the full original filtering list and adjustment procedure remain unresolved; no exact full DEG-table match was obtained.
''',
    'GSE96566': '''
- **Published comparison:** The JQ1-versus-vehicle source contains **1,497 genes** meeting adjusted p < 0.05 and the twofold cutoff. Only **63** are assessable from the deposited counts. The other **1,434** lie outside chromosome 8, where the supplied matrix has no nonzero counts; two of these also have unresolved identifiers.
- **Initial agent results:** Every general and detailed run recovered **62/63 assessable positives**. The one missed gene, Adam32, had agent log2 effects **0.993779–0.996015**, just below 1, versus the published **1.002439**. General runs called 77–84 genes in total; detailed runs called 77, so matching 62 source positives did not mean their full lists were identical.
- **What we did afterward:** We checked identifiers, compared older DESeq with DESeq2, and inferred sample-scaling factors from published group means. A conditional reconstruction using **nine mice, older DESeq and 754 published chromosome-8 genes** reproduced all 754 effects within tolerance and the **exact 63-gene combined-rule list**, with zero missing or extra genes.
- **Outcome:** The assessable subset matched under the combined rule, but adjusted values still differed by as much as **0.0582**. Without the twofold cutoff, the reconstruction called **311 genes versus 296** in the source. The 1,434 unassessable positives remain unavailable. Because the sample factors were inferred from the publication, this is a conditional explanation of the subset, not an independent full-genome replication or a new agent result.
''',
    'GSE194273': '''
- **Published comparison:** The complete 22,286-gene source table contains **162 genes with adjusted p < 0.01**, without a twofold requirement.
- **Initial agent results:** General runs recovered **102–117/162** under that same rule. Every detailed run recovered **116/162** and called **101 additional genes**. Of the 46 published positives it did not recover, 29 were unavailable. All 60 agents already agreed with the named Cebpb decrease, but its effect was smaller than twofold.
- **What we did afterward:** We retrieved the authors' analysis procedure, reconstructed its required input, and ran the paired edgeR calculation on the published **22,286-gene set**. The reconstruction recovered **162/162**, with **zero missing or extra genes**. Removing the mouse-pairing term in a separate control left only **eight** genes below 0.01.
- **Outcome:** The original DEG list was reproduced exactly, but not every numerical entry. The median absolute log2-effect difference was **5.61 × 10⁻⁸**, while the largest was **0.1452**; the largest raw-p and adjusted-p differences were **0.00982 and 0.0649**. The retrieved procedure ran in our recorded computing environment. This is evidence for the importance of matching the original statistical procedure, rather than proof that a different valid agent procedure was wrong.
''',
    'GSE305898': '''
- **Published comparison:** The agent task compares drug-treated with early-passage cells. The available 10,629-row numerical source instead compares **early- with late-passage cells**. We keep these two questions separate.
- **Initial agent results:** All 60 runs estimated increased CD44 for the drug task. It passed our DEG rule in **26/30 general and 30/30 detailed runs**; GDF15 passed in **60/60**. General-request CD44 adjusted values ranged **0.0417–0.0836**. Holding the fitted effects fixed showed that the set of genes included in adjustment explained the four failures to pass 0.05.
- **What we did afterward:** For the separate early-versus-late source, we fitted **all 15 samples across four conditions**. We compared a pairwise test with a test for any difference across those conditions, combined with a method that reduces uncertain effect estimates toward zero. At **adjusted p < 0.05 without a twofold cutoff**, recovery of the **1,646 source positives** improved from **803 to 1,569**; the latter calculation called 1,595 positives in total.
- **Outcome:** The auxiliary comparison retained **77 unrecovered source positives and 26 additional positives**, giving **93.84% DEG-list overlap: 1,569 shared genes out of 1,672 called by either calculation**. Its median absolute effect difference was **0.00663**. The agents already supported the drug-task directions, while the separate numerical reconstruction explains much of the early-versus-late table. It does not establish an exact table match or repair the agents' different drug comparison.
''',
    'GSE240483': '''
- **Published comparison:** Figure source data report Nppa and Nppb expression and treatment p-values across **two collection times**. The agent task uses **six samples at one time**; no complete original DEG table for that exact comparison was located.
- **Initial agent results:** General runs called **19–24 DEGs** under our adjusted-p and twofold rule; every detailed run called **24**. All 60 estimated lower Nppa and Nppb, with neither reaching a twofold decrease.
- **What we did afterward:** We found that all **373,752 values** in the file labeled “Raw_count” equal rounded normalized values calculated from “Norm_count.” Our preparation had therefore supplied already-normalized counts as raw. We repeated the four numerical workflows found among the 60 agents using the corrected input. The detailed workflow changed from **24 to 25 DEGs**; across all workflows, the original and corrected lists overlapped by **95.24–100%**. Nppa remained lower and below twofold in every comparison.
- **Outcome:** We separately reconstructed the publication's two-time marker test: Nppa p = **0.02309675** and Nppb p = **0.04451346**, matching the published **0.0231 and 0.0445** after rounding. The author response confirms the two-time scope. The marker tests are reproduced and the input-preparation error is quantified; this does not supply a missing full numerical table for the agents' one-time question.
''',
}


def opening_summary(study_id):
    return (
        '### Initial results, follow-up, and outcome\n\n'
        + SUMMARIES[study_id].strip()
        + '\n\n'
        + f'[Detailed investigation and source records](../registry/manuscript_reanalysis/{study_id}.json). '
        + '[Numerical audit behind these summaries](../registry/study-opening-evidence-001.json.gz).'
    )
