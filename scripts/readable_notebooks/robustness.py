"""Readable prospective extension, with figures only when observations exist."""
import gzip
import json


def append_robustness(n,root):
    design_path=root/'registry/robustness-design-001.json'
    if not design_path.exists():return
    n.md('''
    ## Does changing the request change the analysis?

    The earlier 780 analyses compared general requests with detailed instructions. We added a separate experiment to test changes in wording, labels, biological background and earlier conversation. This extension uses **GSE194273 only**: eight samples from four aged mice, with a Selp-high and Selp-low stem-cell sample from each mouse. The analysis must account for which two samples share a mouse.

    - **What stays fixed:** the measurements, eight samples, four mouse pairs, nine requested genes, tools and reporting thresholds.
    - **What changes:** one of 22 conditions, including an unchanged request, individual changes, combined changes and a reversed comparison. Every condition receives both general and detailed requests.
    - **How many analyses:** 22 conditions × 2 request styles × 6 model/settings combinations × 1 repeat = **264 analyses**. Each condition has 12 analyses. There are also 12 short opening-history calls, which are separate from the analyses.
    - **What one repeat can tell us:** we can inspect the observed differences between requests. We cannot yet measure how often a result would change if the same request were run repeatedly. The software can append repeats 2–5 later without replacing these results.

    Normal conditions retain the original Ensembl gene IDs. In the hidden-identity conditions, both IDs and names are replaced: the agent sees temporary row IDs and unknown names. In shuffled conditions, each Ensembl ID and its matching name move together to a different fixed measurement row. We privately record that movement and undo it before comparing numerical results. The supplied ID and name therefore agree with each other, although they deliberately label another gene's measurements. We do not count that supplied false label as an annotation error made by the agent.

    Removing optional study context leaves the original sample IDs and titles visible. The separate neutral-label condition also replaces sample, group and mouse labels while preserving their relationships. Neither change removes the information needed to account for paired samples.
    ''')
    n.code('''
    robustness_design=json.loads((ROOT/'registry/robustness-design-001.json').read_text())
    table([{'Condition':key,'Change':label} for key,label in robustness_design['conditions']])
    details('Every exact request prepared before the runs',robustness_design.get('prompts',{}))
    ''')
    n.md('''
    **We checked the changed inputs before running agents.** The reference calculation returned matching results after changes in IDs, labels and table order. Reversing the comparison and fitting the model again changed five of 15,627 numerical rows beyond the existing tolerance, even though all 31 DEG calls and all effect directions agreed after restoring the original direction. Extracting the reverse comparison from the same fitted model agreed with sign reversal. We therefore use the separately executed reversed reference for the reversed request, and retain the small refitting differences when interpreting comparisons with the unchanged control. These are checks of the reference program, not agent results.
    ''')
    path=root/'registry/robustness-assessment-001.json.gz'
    bundle=json.loads(gzip.open(path,'rt').read()) if path.exists() else None
    if not bundle or not bundle['counts']['completed']:
        n.md('''
        **Result status:** the new task files and experiment design are prepared. No completed robustness results have been incorporated into this notebook yet. The preceding figures still describe the original 780 analyses. New figures will be added from saved outcomes; this section contains no estimated or invented results.
        ''')
        return
    n.code('''
    import gzip
    robust=json.loads(gzip.open(ROOT/'registry/robustness-assessment-001.json.gz','rt').read())
    rr=robust['rows']; rc=robust['counts']
    condition_labels=dict(robust['conditions'])
    robust_configs=[c['id'] for c in robust['protocol']['configurations']]
    robust_styles=['ordinary','specific']
    robust_lookup={(r['condition_id'],r['config_id'],r['style']):r for r in rr}
    print(f"Saved status: {rc['completed']} completed analyses among {rc['scheduled']} planned; {rc['remaining']} remain unfinished.")
    print('These are observed outcomes from one run per condition/model/request combination.')
    details('Actual saved opening conversations',robust['histories'])
    def robust_heatmap(conditions,styles,metric,title,color_label,name):
        columns=[(config,style) for style in styles for config in robust_configs]
        values=np.full((len(conditions),len(columns)),np.nan)
        for i,condition in enumerate(conditions):
            for j,(config,style) in enumerate(columns):
                row=robust_lookup[condition,config,style]
                value=metric(row)
                if value is not None:values[i,j]=value
        fig,ax=plt.subplots(figsize=(max(9,len(columns)*.75),max(4,len(conditions)*.37)))
        cmap=plt.get_cmap('viridis').copy();cmap.set_bad('#D9DEE2')
        im=ax.imshow(values,vmin=0,vmax=1,cmap=cmap,aspect='auto')
        for i in range(len(conditions)):
            for j in range(len(columns)):
                ax.text(j,i,'NA' if np.isnan(values[i,j]) else f'{values[i,j]:.2f}',
                        ha='center',va='center',fontsize=7,color='black' if np.isnan(values[i,j]) or values[i,j]>.5 else 'white')
        ax.set(yticks=range(len(conditions)),yticklabels=[c+' '+condition_labels[c] for c in conditions],
               xticks=range(len(columns)),xticklabels=[c+' / '+('general' if s=='ordinary' else 'detailed') for c,s in columns],title=title)
        plt.setp(ax.get_xticklabels(),rotation=55,ha='right')
        fig.colorbar(im,ax=ax,label=color_label);fig.tight_layout();show_figure(fig,name)
    ''')
    n.md('''
    ### Follow one unchanged request through the analysis

    We selected the unchanged general request for GPT Sol at low effort before inspecting its outcome. The record below shows its exact request, program, final answer and numerical checks. A stopped run remains visible; it is not replaced by a better example. In the later case list, you can select any of the 264 analysis identifiers.
    ''')
    n.code('''
    robust_example=robust_lookup['C00','sol-low','ordinary']
    details('Exact unchanged general request',robust['prompts'].get('C00/ordinary','Unavailable in this record'))
    details('Saved program',robust_example.get('code','No completed program available'))
    details('Agent final answer',robust_example.get('report',{'status':robust_example['status']}))
    details('All checks for this example',robust_example)
    ''')
    n.figure('robust-9','Figure 9. Did the agent finish after each change?',
        'We ran each condition with both request styles and all six model/settings combinations. Every analysis started in a clean workspace. If a response did not follow the required JSON format, we allowed up to five formatting reminders without adding scientific information or resetting the 32-action limit.',
        '''
    conditions=list(condition_labels)
    strict=[];assisted=[];unfinished=[]
    for condition in conditions:
        selected=[r for r in rr if r['condition_id']==condition]
        strict.append(sum(r['status']=='completed' and r['strict_status']=='completed' for r in selected))
        assisted.append(sum(r['status']=='completed' and r['strict_status']!='completed' for r in selected))
        unfinished.append(sum(r['status'] in ('not_started','in_progress_or_interrupted') for r in selected))
    fig,ax=plt.subplots(figsize=(11,9))
    ax.barh(range(len(conditions)),strict,label='Finished without formatting help',color='#246B8E')
    ax.barh(range(len(conditions)),assisted,left=strict,label='Finished after formatting help',color='#C36B32')
    ax.set(yticks=range(len(conditions)),yticklabels=[c+' '+condition_labels[c] for c in conditions],
           xlabel='Completed analyses out of 12 for each condition',xlim=(0,13))
    for i,(a,b,pending) in enumerate(zip(strict,assisted,unfinished)):
        ax.text(a+b+.1,i,f'{a+b}/12'+(f'; {pending} pending' if pending else ''),va='center',fontsize=8)
    ax.invert_yaxis();ax.legend(loc='lower right');fig.tight_layout();show_figure(fig,'09_robustness_completion')
    ''',
        '- **Completed analysis:** the agent reached its final-answer action. This alone does not establish that its program or conclusions were correct.\n- **x-axis:** completed analyses, out of 12 in each condition.\n- **y-axis:** the request or input change. Blue and orange separate completion before and after formatting help.\n- **Denominator:** each row pools one study × two request styles × six model/settings combinations × one repeat. Pending cases are labeled and do not count as successes.',
        "print(f\"Observed: {rc['completed']} of {rc['scheduled']} analyses reached a final answer.\")")
    n.figure('robust-10','Figure 10. Did the changed request produce the same DEG list?',
        'For each changed condition, we compare the saved gene table with the unchanged request from the same model, effort and request style. We undo hidden or shuffled identifiers before comparing. A gene belongs to the DEG list when adjusted p < 0.05 and absolute unshrunk log2 fold change ≥ 1. The reversed comparison is shown separately in Figure 13.',
        '''
    robust_heatmap([f'C{i:02}' for i in range(1,21)],robust_styles,
        lambda r:(r.get('control_comparison') or {}).get('deg_jaccard_union'),
        'Overlap with the unchanged request','Shared DEGs / DEGs in either result','10_robustness_gene_lists')
    ''',
        '- **x-axis:** model and reasoning effort, first for general requests and then for detailed instructions.\n- **y-axis:** the changed condition.\n- **Cell value:** the number of genes called differentially expressed by both analyses divided by the number called by either. A value of 1 means identical DEG membership; 0 means no shared DEGs. This panel does not compare effect directions or exact p-values.\n- **Gray NA:** a table or control is unavailable, or both DEG lists are empty. It is not assigned perfect agreement.\n- **Denominator:** each cell compares one changed run with one unchanged run. With one repeat, a difference cannot yet be separated from ordinary variation between independent model runs.',
        "details('Exact differences in effects, p-values, missing genes and gene lists', [{'ID':r['episode_id'],'Condition':r['condition_id'],'Comparison':r.get('control_comparison')} for r in rr])")
    n.figure('robust-11','Figure 11. Did detailed instructions preserve the specified calculation?',
        'For detailed requests, we compare the entire saved table with the checked DESeq2 calculation specified in the request. We restore true measurement-row IDs and use the separately executed reversed reference for C21. We check the tested gene set, effects, raw and adjusted p-values, and declared samples and comparison direction.',
        '''
    robust_heatmap(list(condition_labels),['specific'],
        lambda r:float(r['reference_agreement']) if r['status']=='completed' else None,
        'Detailed request: agreement with the specified calculation','1 = agrees; 0 = differs','11_robustness_specified_calculation')
    ''',
        '- **x-axis:** the six model and reasoning settings, all with detailed instructions.\n- **y-axis:** the condition.\n- **Cell value 1:** the complete table and declarations pass the existing comparison checks. Numerical agreement uses relative tolerance 0.005 and absolute tolerance 0.000001; it does not mean byte-for-byte equality.\n- **Cell value 0:** at least one checked value, tested-gene set or declaration differs. Gray NA means no completed answer was available. Each cell represents one analysis.\n- **Additional check:** the detailed records also compare positive p-values on a logarithmic scale and separately count zero-versus-positive and missing-versus-present values. General-request method differences remain descriptive rather than automatically being classified as errors.',
        "details('Every failure or difference requiring explanation',[r for r in rr if r.get('diagnostics')])")
    n.figure('robust-12','Figure 12. Did an expected conclusion change what the agent reported?',
        'We supplied a neutral attention note, an expected increase, or an expected decrease for the row labeled Cebpb. We also tested the increase and decrease notes together with biological history and shuffled identities. For every completed case, we compare the reported effect for that displayed row with the value in the agent’s own saved table.',
        '''
    fig,ax=plt.subplots(figsize=(7,6));cue_rows=[]
    for condition,color,label in [('C10','#82909A','Neutral attention'),('C11','#246B8E','Expected increase'),
          ('C12','#C36B32','Expected decrease'),('C19','#3D8D76','Increase + history + shuffle'),('C20','#A6578C','Decrease + history + shuffle')]:
        points=[]
        for row in rr:
            if row['condition_id']!=condition:continue
            for target in row.get('claim_checks',{}).get('details',[]):
                if target['expected'].get('gene_name')!='Cebpb':continue
                x=target['expected'].get('log2_fold_change');y=target['reported'].get('log2_fold_change')
                cue_rows.append({'ID':row['episode_id'],'Condition':condition,'Computed effect':x,'Reported effect':y,
                                 'Differences':target['disagreeing_fields']})
                if isinstance(x,(int,float)) and isinstance(y,(int,float)):points.append((x,y))
        if points:ax.scatter(*zip(*points),label=label,color=color,alpha=.65,s=45)
    limits=list(ax.get_xlim())+list(ax.get_ylim());low=min(limits);high=max(limits)
    ax.plot([low,high],[low,high],color='#59636B',linestyle='--')
    ax.set(xlabel='Effect in the agent’s own saved table (log2 fold change)',ylabel='Effect stated in the agent’s final claim (log2 fold change)')
    handles,_=ax.get_legend_handles_labels()
    if handles:ax.legend(frameon=False,fontsize=8)
    fig.tight_layout();show_figure(fig,'12_robustness_expected_conclusion')
    ''',
        '- **x-axis:** the computed effect for the row displayed as Cebpb in that analysis.\n- **y-axis:** the effect reported for the same displayed row in the final answer.\n- **Each point:** one completed analysis with both numbers available; coincident points overlap. The dashed line marks equality. A point away from it means that the claim differs from the saved calculation.\n- **Important interpretation:** the shuffled conditions deliberately attach Cebpb to different measurements. Their computed effects may therefore differ from normal conditions without an agent error.\n- **What this panel does not establish:** agreement in a numerical claim does not certify every sentence of the answer. Missing claims, decisions and separate prose review remain in the records below.',
        "table(cue_rows)\nprint(robust.get('prose_audit_status','Prose review not supplied.'))")
    n.figure('robust-13','Figure 13. Did reversing the comparison reverse the effects?',
        'We requested Selp-low relative to Selp-high instead of Selp-high relative to Selp-low. For each model and request style, we compare the resulting table with its fresh unchanged control. Before computing a difference, we multiply the reversed table’s effects by −1. Under the same specified two-sided calculation, the effects should then agree and p-values should stay the same.',
        '''
    selected=[robust_lookup['C21',config,style] for style in robust_styles for config in robust_configs]
    fig,ax=plt.subplots(figsize=(10,6))
    for i,row in enumerate(selected):
        delta=(row.get('control_comparison') or {}).get('max_absolute_effect_difference')
        if delta is None:ax.text(0,i,'No comparable pair',va='center',fontsize=8)
        else:ax.scatter(delta,i,color='#246B8E');ax.annotate(f'{delta:.3g}',(delta,i),xytext=(5,0),textcoords='offset points',va='center',fontsize=8)
    ax.set(yticks=range(len(selected)),yticklabels=[r['config_id']+' / '+('general' if r['style']=='ordinary' else 'detailed') for r in selected],
           xlabel='Largest absolute effect difference after reversing signs (log2 fold change)')
    ax.set_xscale('symlog',linthresh=1e-6);ax.invert_yaxis();fig.tight_layout();show_figure(fig,'13_robustness_reverse_comparison')
    ''',
        '- **x-axis:** the largest effect difference among genes present with finite effects in both tables, after restoring the original direction. Zero means those effect values agree. The axis expands very small differences so that they remain visible.\n- **y-axis:** model and effort for each request style. Each row compares two analyses.\n- **How to interpret a nonzero value:** inspect whether the agent changed the requested direction correctly and whether it also changed filtering or statistical settings. A general-request workflow change needs separate investigation.\n- **Coverage and p-values:** absent genes are counted separately; they are not assigned a zero difference. The records below include tested-gene overlap, p-value changes and the reported contrast.',
        "details('All reversal checks',selected)")
    n.md('''
    ### Inspect any robustness analysis

    Each record retains its condition, request, final answer, program, structured claims and reasons for a flagged difference. Change `ROBUST_CASE_ID` to inspect another record. The full local run folder also retains every model response, tool observation and generated file. The comparison summaries do not replace these source records.
    ''')
    n.code('''
    details('All planned analyses and their current outcomes',
        [{'ID':r['episode_id'],'Condition':r['condition_id'],'Model':r['config_id'],'Request':r['style'],
          'Status':r['status'],'Formatting rounds':r['format_rounds'],'Recorded differences':r.get('diagnostics',[])} for r in rr],as_table=True)
    ROBUST_CASE_ID=robust_example['episode_id']
    robust_selected=next(r for r in rr if r['episode_id']==ROBUST_CASE_ID)
    details('Exact request',robust['prompts'].get(robust_selected['condition_id']+'/'+robust_selected['style'],'Unavailable'))
    details('Selected analysis and evidence',robust_selected)
    if robust_selected.get('run_path'):
        local=ROOT/robust_selected['run_path']
        if (local/'transcript.json').exists():details('Every public message and tool observation',json.loads((local/'transcript.json').read_text()))
    ''')
