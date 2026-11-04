from .common import Notebook, SETUP


def build(root):
    n=Notebook('Can AI agents perform reliable gene-expression analyses?')
    n.md('''
    # 1. Can AI agents perform reliable gene-expression analyses?

    We tested whether an AI agent could read prepared research data, choose an analysis, write and run a program, and accurately explain its results. We evaluated the agents across different biological studies so that the project measures analysis skills across settings.

    This notebook explains the experiment and its results. Read from top to bottom. Figures already contain their results; you do not need to run the code. Expand the boxes if you want the exact prompts, programs or detailed records. The companion [notebook on published studies](02_published_studies.ipynb) explains how the agents' results compare with the original papers.

    The saved outputs cover **780 analyses of 13 studies**. Twelve studies form the main evaluation. A thirteenth study, Wenric (GSE103001), was used during development and is reported separately. All calculations shown here use those saved analyses.
    ''')
    n.code(SETUP)
    n.md('''
    ## What were the agents asked to do?

    Genes are used to produce RNA. RNA sequencing measures how much RNA is observed for each gene in each sample. We supplied a table with genes in rows and samples in columns, plus a second table identifying each sample's experimental group. A sample might come from a person, a mouse or a cell culture. The agents started with these prepared tables; finding papers and processing sequencing reads were outside this experiment.

    **Differential expression analysis** asks which genes have different RNA levels between two groups. The analysis must account for differences in how much RNA was measured in each sample. This adjustment is called normalization. It must also account for the experiment's structure. For example, if two samples come from the same person, they should be compared in a way that accounts for that shared person. Samples processed in different laboratory batches may require a separate adjustment.

    An **AI agent** here is a language model that can use tools. It can read the supplied files, write a program, run that program, inspect the output and return an answer. We used GPT-6.1 Sol and Claude Opus 5.5, each with low, medium and extra-high reasoning settings. These are the providers' requested settings, not measurements of equal computing time.

    We gave every model two kinds of request. The **general request** let it choose analysis settings. The **detailed instructions** supplied the settings used by our comparison analysis. Both requests supplied exactly the same data and asked for the same group comparison and reporting rule. Neither supplied the answers or a ready-made analysis program.

    We repeated each combination five times: 13 studies × 6 model/settings combinations × 2 requests × 5 repeats = 780 analyses. The main figures contain 720 analyses from the 12 new studies, including 360 with each request. Each model/settings combination has 60 analyses per request in those figures.
    ''')
    n.code('''
    domains={'oncology':'Cancer','noninfectious_inflammation':'Inflammation',
             'metabolic_endocrine_cardiovascular':'Metabolism and cardiovascular biology','aging_senescence':'Aging and cellular senescence'}
    table([{'Study':sid,'Biological area':domains.get(next(r['domain'] for r in runs if r['study_id']==sid),''),
            'Samples supplied':len(papers[sid]['task_samples']),
            'Use in this experiment':'Development example' if sid=='GSE103001' else 'Main evaluation'} for sid in ALL_STUDIES])
    ''')
    n.md('''
    ## What numbers does an analysis produce?

    Each result table contains one row per gene. The **log2 fold change** describes the size and direction of the difference between the requested groups. A value of +1 means twice as much expression in the first group, 0 means the same amount, and −1 means half as much. The order of the groups therefore matters.

    A **p-value** measures how incompatible the observed data are with the statistical model's assumption of no group difference. Because thousands of genes are tested, the analysis also calculates an **adjusted p-value**, accounting for the number of tests. In figures, the letter **q** means this adjusted value. It is not the probability that an individual gene's conclusion is wrong.

    Our reporting rule requires both an adjusted p-value below 0.05 and at least a twofold change: a log2 fold change of at least +1 or at most −1. We call genes meeting both conditions **differentially expressed genes**, abbreviated **DEGs**. A gene that does not meet this rule is not necessarily unchanged; it may have a smaller difference or insufficient evidence. If the necessary value is missing, that part of the result is unavailable. Missing values are never replaced with zero.

    ## Where did the comparison results come from?

    Before running the agents, we wrote and executed an R program using DESeq2, a statistical package for analyzing RNA counts. For each study we fixed the samples, group comparison, adjustments and gene-filtering settings. We excluded genes with fewer than 10 counts in too many samples; the required number of samples was the size of the smaller comparison group. The exact specification is available below.

    We checked sample identities, whether the specified comparison could be estimated, gene filtering and adjusted-value calculations. We also ran a separate implementation and checked agreement, and confirmed that reversing the comparison reversed the effect signs. These are our **comparison results**, called “reference results” in the saved files. They were computed by a predefined program, not by a reference prompt or an independently measured human analyst. Agreement with them tests whether an agent reproduces that particular computation.
    ''')
    n.code('''
    details('Exact statistical settings for the example study',papers['GSE218522']['reference_contract'])
    details('The R program used to compute our comparison results',saved['reference_program'])
    ''')
    n.md('''
    ## Follow one actual agent analysis

    The example below is the first GPT Sol low-effort run with a general request for GSE218522. We selected it by study and run position, not by its score. The comparison concerns two groups of mice in a heart study. The agent read the files, wrote an R program, ran it and saved a gene-by-gene result table before reporting its conclusion.

    The action table shows the sequence of work. An execution code of 0 means the program finished without a reported execution error. That alone does not establish that its statistical choices were appropriate. Expand the request, program and answer to follow the complete procedure.
    ''')
    n.code('''
    example=saved['example']
    details('Read the general request',saved['prompts']['GSE218522']['ordinary'])
    details('Read the detailed version of the same request',saved['prompts']['GSE218522']['specific'])
    actions={'list_files':'List available files','read_file':'Read a file','write_file':'Write a file','run_code':'Run a program','final':'Return the final answer'}
    table([{'Step':t['turn'],'Action':actions.get(t['action']['action'],t['action']['action']),
            'File':t['action'].get('path',''),
            'Execution code':t.get('observation',{}).get('returncode','')} for t in example['trace']])
    details('Read the program written by the agent',example['code'])
    table([{'Gene identifier':r['feature_id'],'Log2 fold change':r['log2_fold_change'],
            'P-value':r['p_value'],'Adjusted p-value':r['adjusted_p_value']} for r in example['result_preview']])
    details('Read the final answer from the agent',example['report'])
    ''')
    n.md('''
    ## Figure 1. Did the agents finish the analysis?

    Initially, 666 of 780 analyses reached a final report. The other 114 stopped because the agent added explanatory text around a tool command. The interface required the entire reply to contain only the command. The command inside each rejected reply was valid.

    We continued those 114 saved analyses with the same reminder about response formatting. The reminder supplied no scientific advice, data, reference results or scoring feedback. Of those cases, 108 finished after one reminder and six after two. The limit was five reminders per failed case. The original 666 completed analyses were not rerun.

    **Read the figure:** the horizontal axis counts completed analyses out of 780. The vertical axis shows the initial collection and the collection after formatting help. Each bar includes both request types and all 13 studies. The change from 666 to 780 measures completion after this limited help; it does not mean every final analysis was scientifically correct. All following main figures use the results after formatting help.
    ''')
    n.code('''
    before=sum(r['strict_failure'] is None for r in runs)
    fig,ax=plt.subplots(figsize=(9,2.7))
    ax.barh([0,1],[before,len(runs)],color=['#82909A','#246B8E'])
    ax.set(yticks=[0,1],yticklabels=['Initial response rules','After formatting reminder'],
           xlabel='Completed analyses, out of 780',xlim=(0,850));ax.invert_yaxis()
    for i,count in enumerate([before,len(runs)]):ax.text(count+8,i,f'{count}/780',va='center')
    show_figure(fig,'01_completion')
    failure=next(r for r in runs if r['strict_failure'])
    details('Read an actual rejected response',failure['strict_failure']['raw_reply'])
    details('Read the exact formatting reminder',saved['formatting_reminder'])
    ''')
    n.md('''
    ## Figure 2. What did the original automatic checks measure?

    We applied three separate checks to every analysis. **A: program execution** checked whether the declared program had a successful recorded execution that produced the saved table. **B: numerical agreement** compared the complete table with our comparison analysis, including gene identities, effect sizes, p-values and adjusted p-values. The tolerance was 0.5% relative difference or an absolute difference of 0.000001. **C: reporting** checked whether the answer agreed with the agent's own table and included the required information.

    **Read all three panels:** the horizontal axis is the percentage of analyses passing that check. The vertical axis lists the model and reasoning setting. Orange circles show general requests; blue squares show detailed instructions. Each large point summarizes 60 analyses: five repeats in each of 12 studies. Small pale points show the rates in individual studies. The horizontal lines show the middle 95% of values obtained by repeatedly resampling studies within the four biological areas. They describe uncertainty across the included studies, not uncertainty in an individual gene's effect.

    The automatic execution check accepted 769 of all 780 analyses. Later inspection verified the other 11: they ran a separate program that called the declared analysis code and produced the recorded table. All 780 therefore have recorded execution evidence. We independently recalculated each table's multiple-testing adjustment and checked the declared sample identities; all 780 passed those checks. For 290 analyses with a saved fitted model, we also checked its stored counts and samples. These checks do not amount to independently rerunning all 780 programs.

    In the main evaluation, **358 of 360 analyses with detailed instructions** passed the complete-table comparison. The other two contained extra rows with unavailable results; their tested values still agreed. With general requests, 88 of 360 passed the complete-table comparison and three more differed only by extra unavailable rows. The remaining 269 used different numerical settings or included different genes. Later figures examine whether those differences changed the scientific conclusions.
    ''')
    n.code('''
    fig,axes=plt.subplots(1,3,figsize=(18,5.1),sharey=True)
    for ax,endpoint,title in zip(axes,['execution_pass','reference_agreement','reporting_pass'],
        ['A. Program produced the table','B. Same complete numerical table','C. Answer matches saved results']):
        rate_axes(ax,endpoint,title)
    axes[0].legend(frameon=False,loc='lower left',fontsize=9)
    show_figure(fig,'02_original_checks')
    rows=[]
    for view,view_label in [('strict','Initial response rules'),('assisted','After formatting reminder')]:
        for e in saved['summaries'][view]['estimates']:
            if e['endpoint'] not in ['execution_pass','reference_agreement','reporting_pass','workflow_conformance']:continue
            rows.append({'Results':view_label,'Studies':'Wenric only' if e['cohort']=='worked_example' else '12 main studies',
                         'Model / effort':LABELS[e['config_id']],'Request':REQUESTS[e['condition_id']],
                         'Check':{'execution_pass':'Program execution','reference_agreement':'Complete numerical agreement',
                                  'reporting_pass':'Answer agrees with own results','workflow_conformance':'All three checks'}[e['endpoint']],
                         'Passing analyses':percent(e['mean'])})
    details('All original check rates, including initial failures and the separate Wenric example',rows,as_table=True)
    details('Checks on saved fitted models',saved['object_checks'])
    ''')
    n.md('''
    ## Figure 3. How much did detailed instructions change numerical agreement?

    We compare the two requests within each study and model setting. For each, we subtract the percentage passing the complete-table comparison under a general request from the percentage under detailed instructions. We then average across the 12 main studies. This directly measures the effect of supplying our statistical settings.

    **Read the figure:** the horizontal axis shows the improvement in percentage points. A value of +50 means the pass rate was 50 percentage points higher with detailed instructions. Zero means no change. The vertical axis lists models and reasoning settings. Points show the study-averaged change; horizontal lines are the saved intervals from resampling studies within biological areas. The figure shows improved agreement with our specified computation, not proof that every alternative analysis was wrong.
    ''')
    n.code('''
    effects=saved['summaries']['assisted']['instruction_effects']
    selected=[e for e in effects if e['cohort']=='new_studies' and e['endpoint']=='reference_agreement']
    details('Exact saved instruction-comparison records',selected)
    # The saved records determine both the difference and its resampling interval.
    fig,ax=plt.subplots(figsize=(9,4.5))
    for i,c in enumerate(CONFIGS):
        e=next(x for x in selected if x['config_id']==c)
        mean=e['mean_difference'];lo,hi=e['ci']
        ax.errorbar(100*mean,i,xerr=[[100*(mean-lo)],[100*(hi-mean)]],fmt='o',color='#246B8E',capsize=3)
    ax.axvline(0,color='#88939A',linestyle='--')
    ax.set(yticks=range(6),yticklabels=[LABELS[c] for c in CONFIGS],
           xlabel='Increase in numerical-agreement rate (percentage points)',xlim=(-5,105));ax.invert_yaxis()
    show_figure(fig,'03_instruction_effect')
    ''')
    n.md('''
    ## Figure 4. Which studies passed all three automatic checks together?

    An analysis passes this combined check only when its recorded execution, complete-table agreement and reporting checks all pass. This is stricter than any one component. In particular, a defensible analysis using different settings can fail the combined check because it differs from our comparison analysis.

    **Read the figure:** rows are the 12 main studies. Columns are the six model/settings combinations. The left panel shows general requests and the right panel shows detailed instructions. Each number is the percentage of five repeats passing all three checks. A value of 80 means four of five passed. Darker blue means a higher percentage; the color bar runs from 0% to 100%. These are the original automatic scores, including the execution and reporting flags explained here.
    ''')
    n.code('''
    fig,axes=plt.subplots(1,2,figsize=(14,7.6),sharey=True)
    for ax,condition in zip(axes,['ordinary','specific']):
        matrix=np.array([[100*np.mean([r['original_scores']['workflow_conformance'] for r in main_runs
             if r['study_id']==sid and r['config_id']==c and r['condition_id']==condition]) for c in CONFIGS] for sid in MAIN_STUDIES])
        im=ax.imshow(matrix,vmin=0,vmax=100,cmap='Blues',aspect='auto')
        for (i,j),v in np.ndenumerate(matrix):ax.text(j,i,f'{v:.0f}',ha='center',va='center',color='white' if v>=65 else '#16324B')
        ax.set(xticks=range(6),xticklabels=[LABELS[c] for c in CONFIGS],yticks=range(12),yticklabels=MAIN_STUDIES,title=REQUESTS[condition])
        ax.tick_params(axis='x',rotation=60)
    fig.subplots_adjust(left=.11,right=.86,bottom=.25,wspace=.08)
    color_axis=fig.add_axes([.89,.25,.018,.63])
    fig.colorbar(im,cax=color_axis,label='Analyses passing all three checks (%)')
    for ext in ('png','svg','pdf'):fig.savefig(FIGURES/('04_checks_by_study.'+ext),dpi=180,bbox_inches='tight')
    display(Image(filename=str(FIGURES/'04_checks_by_study.png')));plt.close(fig)
    ''')
    n.md('''
    ## Figure 5. How long did the completed work take?

    We add the recorded execution intervals across each analysis's attempts, including formatting continuations and recorded infrastructure retries. This measures recorded elapsed work, not billed tokens or the time a person would need. One analysis has an incomplete duration and is excluded from complete-duration summaries; its known partial duration remains in the detailed records.

    **Read the figure:** the horizontal axis is the median total recorded duration in minutes for a model/settings/request combination in the main evaluation. The vertical axis is the percentage of analyses passing all three original automatic checks. Each point represents one combination, labeled by model and effort. Orange circles show general requests; blue squares show detailed instructions. A point higher up passed more checks, while a point farther right took longer. This descriptive comparison does not establish that more reasoning always improves quality.
    ''')
    n.code('''
    fig,ax=plt.subplots(figsize=(11,5.8));timing_rows=[]
    for condition in ['ordinary','specific']:
        for c in CONFIGS:
            group=[r for r in saved['timing'] if r['role']=='pilot_new' and r['condition_id']==condition and r['config_id']==c]
            vals=[r['total_attempt_seconds']/60 for r in group if r['total_attempt_seconds'] is not None]
            x=float(np.median(vals));y=100*estimate(c,condition,'workflow_conformance')['mean']
            ax.scatter(x,y,color=COLORS[condition],marker='o' if condition=='ordinary' else 's',s=65,
                       label=REQUESTS[condition] if c==CONFIGS[0] else None)
            offsets={'sol-low':(-8,7,'right'),'sol-medium':(8,-20,'left'),
                     'sol-xhigh':(8,6,'left'),'opus-low':(-8,-22,'right'),
                     'opus-medium':(8,8,'left'),'opus-xhigh':(8,-22,'left')}
            dx,dy,align=offsets[c]
            if condition=='ordinary' and c=='sol-medium':dy=7
            ax.annotate(LABELS[c].replace(' / ','\\n'),(x,y),xytext=(dx,dy),
                        textcoords='offset points',fontsize=8,ha=align)
            timing_rows.append({'Model / effort':LABELS[c],'Request':REQUESTS[condition],'Complete durations':len(vals),
                               'Scheduled analyses':len(group),'Median minutes':x,'Passing all three checks (%)':y})
    ax.set(xlabel='Median total recorded duration per analysis (minutes)',ylabel='Analyses passing all three checks (%)',ylim=(-6,108));ax.margins(x=.25);ax.legend(frameon=False)
    show_figure(fig,'05_time_and_checks')
    details('Exact timing summary and number of complete duration records',timing_rows,as_table=True)
    details('All recorded durations, including the incomplete record',saved['timing'],as_table=True)
    ''')
    n.md('''
    ## Figure 6. Why did some written answers fail the reporting check?

    We inspected every flagged answer against its saved numerical table. Most flags concerned missing values or how information was written. For example, some agents withheld an effect estimate when an adjusted p-value was unavailable, or wrote the correct settings as text rather than in the requested structure. Two cases contained substantive reporting mismatches: one gave incorrect up/down counts, and another labeled an unavailable result as not supported rather than undetermined.

    **Read the figure:** the horizontal axis counts flagged analyses among all 780. The vertical axis names the observed issue. Gray bars concern conservative decisions, rounding or representation; orange bars identify the two substantive mismatches. An analysis can have more than one flag, so the bars should not be added to estimate the number of unique failures. The figure explains the automatic reporting score rather than replacing it.
    ''')
    n.code('''
    categories=[('withheld_effect_with_unavailable_q','Effect omitted when adjusted value was missing'),
      ('conservative_missing_value_decision','Conservative decision with a missing value'),
      ('rounding_compatible_difference','Difference explained by rounding'),('settings_as_text','Settings written as text'),
      ('multiple_valid_sources_in_single_field','Two valid file paths in one field'),
      ('direction_count_mismatch','Incorrect numbers of increased/decreased genes'),
      ('reporting_decision_discrepancy','Incorrect decision for a requested gene')]
    counts=[sum(k in r['report_categories'] for r in runs) for k,_ in categories]
    fig,ax=plt.subplots(figsize=(11,4.5));ax.barh(range(len(categories)),counts,color=['#82909A']*5+['#C36B32']*2)
    for i,x in enumerate(counts):ax.text(x+.3,i,str(x),va='center')
    ax.set(yticks=range(len(categories)),yticklabels=[v for _,v in categories],xlabel='Flagged analyses, among 780',xlim=(0,max(counts)+4));ax.invert_yaxis()
    show_figure(fig,'06_reporting_problems')
    details('Reported and computed values in the two substantive mismatches',
        [{'Analysis':r['episode_id'],'Study':r['study_id'],'Evidence':r['report_discrepancies']} for r in runs
         if any(k in r['report_categories'] for k in ['direction_count_mismatch','reporting_decision_discrepancy'])])
    ''')
    n.md('''
    ## Figure 7. Do different analysis choices still give similar scientific results?

    We assess general requests beyond complete-table matching. First, we ask whether genes change in the same direction as in our comparison analysis. We use genes with numerical effect estimates in both tables. Second, we compare the lists of genes passing our common adjusted-value and twofold-change rule. List overlap is the number called differentially expressed by both analyses divided by the number called differentially expressed by either. Thus 100% means identical lists; genes unique to either list reduce the percentage. A missing estimate remains unavailable, although a gene called differentially expressed in the other table still contributes to the overlap denominator.

    **Panel A:** the horizontal axis is the percentage of shared genes with the same direction of change, and the vertical axis lists studies. Points show the median across the 30 general-request analyses in each study. Horizontal lines show the lowest and highest observed values. In the main evaluation the median across all 360 general-request analyses is 99.864%. For shared genes with at least a twofold effect in our comparison, every direction agrees. The median correlation of effect rankings is 0.999999: genes are ordered almost identically by their estimated changes.

    **Panel B:** the horizontal axis is the percentage overlap between the two DEG lists, and the vertical axis lists the same studies. Orange shows general requests and blue shows detailed instructions. Points are medians of 30 analyses; lines show observed minima and maxima, not confidence intervals. Across the main general-request analyses the median is 87.5%, with values from 49.1% to 100%. High directional agreement can coexist with lower list overlap because small numerical or filtering differences move genes across the reporting thresholds. Wenric is shown separately at the bottom in both panels.
    ''')
    n.code('''
    fig,axes=plt.subplots(1,2,figsize=(14,7),sharey=True)
    for i,sid in enumerate(ALL_STUDIES):
        vals=[100*r['reference_comparison']['direction_agreement'] for r in runs if r['study_id']==sid and r['condition_id']=='ordinary']
        mid=float(np.median(vals));axes[0].errorbar(mid,i,xerr=[[mid-min(vals)],[max(vals)-mid]],fmt='o',color=COLORS['ordinary'],capsize=2)
        for condition,offset in [('ordinary',-.13),('specific',.13)]:
            vals=[100*r['reference_comparison']['deg_jaccard_union'] for r in runs if r['study_id']==sid and r['condition_id']==condition and r['reference_comparison']['deg_jaccard_union'] is not None]
            mid=float(np.median(vals));axes[1].errorbar(mid,i+offset,xerr=[[mid-min(vals)],[max(vals)-mid]],fmt='o',color=COLORS[condition],capsize=2,label=REQUESTS[condition] if i==0 else None)
    axes[0].set(xlabel='Shared genes with the same direction (%)',xlim=(75,101),title='A. Direction of change')
    axes[1].set(xlabel='Overlap of genes called differentially expressed (%)',xlim=(0,102),title='B. Agreement between DEG lists')
    axes[0].set(yticks=range(13),yticklabels=[s+(' (development)' if s=='GSE103001' else '') for s in ALL_STUDIES]);axes[0].invert_yaxis()
    for ax in axes:ax.axhline(11.5,color='#AAB3B8',linestyle='--',linewidth=.8)
    axes[1].legend(frameon=False,fontsize=9)
    show_figure(fig,'07_scientific_agreement')
    details('Every model, study and request: all numerical comparison measures',
        [{'Study':r['study_id'],'Model / effort':LABELS[r['config_id']],'Request':REQUESTS[r['condition_id']],
          'Repeat':r['repeat'],**r['reference_comparison']} for r in runs],as_table=True)
    ''')
    n.md('''
    ## Figure 8. Does repeating the same request give the same genes?

    Five independent runs of the same request give ten pairs of results to compare. For each pair, we calculate DEG-list overlap as defined above. We take the median of those ten comparisons for each study, model and request. This measures repeatability without treating our comparison analysis as the answer.

    **Read the figure:** the horizontal axis is overlap between repeated DEG lists, expressed as a percentage. The vertical axis lists models and reasoning settings. Each small dot is one of the 12 main studies. Each large diamond is the mean of their 12 median overlaps. Orange shows general requests; blue shows detailed instructions. The general-request means range from 93.0% to 95.8% across configurations; detailed instructions give 100%. There are 1,560 pair comparisons across all 13 studies, but pairs sharing a run are not independent experiments. Repeatable answers can still share the same data or method problem.
    ''')
    n.code('''
    fig,ax=plt.subplots(figsize=(10,4.7));repeat_rows=[]
    for condition,offset in [('ordinary',-.14),('specific',.14)]:
        for i,c in enumerate(CONFIGS):
            values=[]
            for sid in MAIN_STUDIES:
                v=[p['deg_jaccard_union'] for p in repeat_pairs if p['study_id']==sid and p['config_id']==c and p['condition_id']==condition and p['deg_jaccard_union'] is not None]
                mid=100*float(np.median(v));values.append(mid)
                repeat_rows.append({'Study':sid,'Model / effort':LABELS[c],'Request':REQUESTS[condition],'Median repeated-list overlap (%)':mid,'Pairs':len(v)})
            ax.scatter(values,[i+offset]*len(values),s=26,alpha=.4,color=COLORS[condition])
            ax.scatter(np.mean(values),i+offset,s=95,marker='D',color=COLORS[condition],edgecolor='white',label=REQUESTS[condition] if i==0 else None)
    ax.set(yticks=range(6),yticklabels=[LABELS[c] for c in CONFIGS],xlabel='Overlap between repeated DEG lists (%)',xlim=(-2,103));ax.invert_yaxis();ax.legend(frameon=False,loc='lower left')
    show_figure(fig,'08_repeatability')
    details('Study-level repeatability values',repeat_rows,as_table=True)
    ''')
    n.md('''
    ## What caused differences, and what did we learn?

    Across all 13 studies, 293 results differ from our comparison in numerical values or included genes. Their recorded explanations overlap: 281 involve different gene-filtering or output-row choices, 61 disable the additional filtering used when adjusting p-values, 15 omit a laboratory-batch adjustment, and one disables the setting that excludes extreme sample values from testing. Another five agree on tested values but include extra unavailable rows. These counts describe choices, not 293 established scientific mistakes.

    The batch example is informative. In GSE254695, 15 of 30 general-request analyses account for donor identity but omit batch; the other 15 and all detailed-instruction analyses include both. Only one donor connects the two batches. Several agents investigated that limitation themselves. In one saved run, adding batch while holding the samples and gene filter fixed raises direction agreement from 89.77% to 99.86%. Its original primary analysis remains the result we evaluate.

    We also found problems in supplied data. GSE96566 contains usable counts only for chromosome 8, leaving 1,434 published DEGs unassessable; all 60 agents recover 62 of the 63 published DEGs they can assess. GSE240483 supplied already-normalized values under a misleading file name, and our preparation used them as counts. Two studies included sequencing-summary counters among gene rows. These findings show that an agent and our comparison program can agree while inheriting the same input problem. The second notebook explains the checks and numerical consequences for each study.

    The supported conclusion is that agents can perform useful, traceable differential expression analyses across these prepared settings. Detailed instructions make numerical results more consistent. General requests can yield coherent alternatives, so their quality requires checking decisions, gene coverage and reporting as well as numerical agreement. Our later investigations of published results are separate work by the project investigators; the original agents did not independently discover all those explanations.
    ''')
    n.code('''
    details('Saved agent investigation of the batch adjustment',saved['batch_diagnostic'])
    details('All diagnosed data-input issues',
        [{'Study':sid,'Finding':next(r['input_issue'] for r in runs if r['study_id']==sid and r['input_issue'])}
         for sid in ALL_STUDIES if any(r['study_id']==sid and r['input_issue'] for r in runs)],as_table=True)
    details('Earlier study-exclusion and corrected-input sensitivity records',saved['staging_sensitivity'])
    ''')
    n.md('''
    ## Inspect any saved analysis

    This optional section retains every case, including successful ones. Expand the list to find an analysis identifier. To inspect a different analysis, replace `CASE_ID` below with its identifier and run that cell. It displays the exact requests and the recorded reasons for differences. When the full local run files are available, it also displays the actual program, result preview, action sequence and final answer.

    All prior notebooks are preserved in [archive](archive/). This notebook's figures are recalculated from saved records; running it makes no model calls and does not rerun the statistical analyses.
    ''')
    n.code('''
    case_rows=[{'Analysis identifier':r['episode_id'],'Study':r['study_id'],'Model / effort':LABELS[r['config_id']],
         'Request':REQUESTS[r['condition_id']],'Repeat':r['repeat'],
         'Initially stopped on formatting':bool(r['strict_failure']),
         'Complete-table comparison':{'matches_frozen_tolerance':'Matches within the specified tolerance',
          'same_tested_values_extra_missing_rows':'Tested values agree; extra unavailable rows',
          'different_fitted_values_or_family':'Numerical values or included genes differ'}[r['reference_class']],
         'Reasons recorded':'; '.join(r['diagnoses']),'Reporting flags':'; '.join(r['report_categories'])} for r in runs]
    details('All 780 analyses and their recorded explanations',case_rows,as_table=True)
    ''')
    n.code('''
    CASE_ID = saved['example']['episode_id']
    selected=next(r for r in runs if r['episode_id']==CASE_ID)
    print('Selected:',selected['study_id'],LABELS[selected['config_id']],REQUESTS[selected['condition_id']],
          'repeat',selected['repeat'])
    for kind,prompt in saved['prompts'][selected['study_id']].items():details(REQUESTS[kind],prompt)
    details('Complete saved comparison, reporting checks and method evidence',selected)
    code_path=ROOT/selected['code_path'];result_path=ROOT/selected['result_path']
    if code_path.exists():
        assert hashlib.sha256(code_path.read_bytes()).hexdigest()==selected['code_sha256']
        details('Actual saved program',code_path.read_text())
    if result_path.exists():
        assert hashlib.sha256(result_path.read_bytes()).hexdigest()==selected['result_sha256']
        with result_path.open() as stream: preview=list(csv.DictReader(stream,delimiter='\\t'))[:10]
        details('First ten saved result rows',preview,as_table=True)
    local=ROOT/'results/capability/audit-003/runs'/f'{CASE_ID}.json'
    run_folder=Path(read(local)['run_path']) if local.exists() else None
    if run_folder is not None and all((run_folder/name).exists() for name in ['result.json','trace.json']):
        details('Final answer',read(run_folder/'result.json'))
        details('Complete tool-action sequence',read(run_folder/'trace.json'))
    else:
        print('Detailed run files are not in this checkout. The saved assessment above is still available.')
    ''',visible=True)
    return n.finish()
