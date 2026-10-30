"""Additional, explicitly post hoc sections for the original reliability walkthrough."""
import textwrap
import nbformat as nbf

def addendum_cells():
    cells=[]
    def md(s):cells.append(nbf.v4.new_markdown_cell(textwrap.dedent(s).strip()))
    def code(s):cells.append(nbf.v4.new_code_cell(textwrap.dedent(s).strip(),metadata={'jupyter':{'source_hidden':True}}))
    md('''
    ## Going beyond the original scores: what actually went wrong?

    The six panels above retain the original evaluation. We now inspect the saved evidence behind every failure and disagreement, then ask a broader scientific question: **when the ordinary prompt lets an agent choose its workflow, does it produce coherent, stable DE results?**

    We do not call a different filter an error merely because it differs from our reference. We check the agent's own arithmetic, its treatment of samples and pairing, its final report, the genes it calls DE, and whether five repetitions produce similar conclusions. We also inspect the original studies for input problems that both an agent and our reference could inherit. The published-paper notebook follows those input and method differences through controlled reconstructions.

    These additional analyses are explicitly post hoc and use the final format-assisted tables. The PLOT_VIEW and COHORT controls above apply to the original six panels; the audit below always shows the stated main/development groups and retains strict failures as separate history. The 780 saved outcomes, original pass/fail scores, prompts and recovery history remain unchanged. The primary cohort remains the 12 new studies; Wenric is displayed separately as a development example.
    ''')
    code('''
    import numpy as np
    import matplotlib.pyplot as plt
    sys.path.insert(0,str(ROOT))
    audit = read(ROOT/'registry/reliability-assessment-001.json')
    audit_runs = audit['runs']
    audit_by_id = {r['episode_id']:r for r in audit_runs}
    repeat_pairs = audit['repeat_pairs']
    assert len(audit_runs)==len(audit_by_id)==780 and set(audit_by_id)==set(episodes)
    assert len(repeat_pairs)==1560
    main_audit = [r for r in audit_runs if r['role']=='pilot_new']
    assert len(main_audit)==720
    STUDIES = sorted({r['study_id'] for r in main_audit})+['GSE103001']
    CONFIGS = ['sol-low','sol-medium','sol-xhigh','opus-low','opus-medium','opus-xhigh']
    PALETTE = {'ordinary':'#C9753A','specific':'#1F718B','other':'#8793A2'}
    NEW_FIGURES=ROOT/'figures/capability/reliability-002'
    NEW_FIGURES.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,
                         'figure.facecolor':'white','savefig.facecolor':'white'})
    def save_audit_panel(fig,name):
        fig.tight_layout()
        for ext in ('png','pdf','svg'):fig.savefig(NEW_FIGURES/(name+'.'+ext),dpi=220,bbox_inches='tight')
        display(Image(filename=str(NEW_FIGURES/(name+'.png'))))
        plt.close(fig)
    print('Fresh audit: 780 cases and 1,560 within-cell pairs of repeats. No model calls.')
    ''')
    md('''
    ### Response-format failures: 114 interface interruptions, all subsequently recovered

    We read the actual rejected response in every strict-interface failure. All 114 contained a single valid action object surrounded by ordinary prose. For example, the agent wrote “Next, read the requested features file.” and then supplied a valid `read_file` JSON action. The strict interface expected the entire response to be one JSON object, so that extra sentence stopped the run before the next action.

    This is a real interface failure, but it does not establish that the DE calculation was wrong. The formatting reminder supplied no new data, statistical choices or gene-level answers. It recovered 108 cases on the first continuation and the remaining six on the second. The strict completion rate remains 666/780; the format-assisted completion rate is 780/780. The table below and the complete ledger preserve both histories.
    ''')
    code('''
    failures=[r for r in audit_runs if r['strict_failure']]
    table([{'Observed response problem':k,'Cases':v} for k,v in Counter(r['strict_failure']['category'] for r in failures).items()])
    example_failure=next(r for r in failures if r['episode_id']=='352e21dfee25d68fcd1b61a2')
    details('Exact rejected response — no reconstructed or invented example',example_failure['strict_failure']['raw_reply'])
    details('Parser diagnosis and original evidence hash',example_failure['strict_failure'])
    table([{'Recovery rounds':rounds,'Recovered cases':sum(r['format_rounds']==rounds for r in failures)} for rounds in sorted({r['format_rounds'] for r in failures})])
    ''')
    md('''
    ### Execution and arithmetic: check the result the agent actually produced

    We first link each reported output table to a successful recorded execution and its file hash. The original checker accepted 769 directly executed scripts. The other 11 used a driver script that generated or sourced the declared analysis script; the recorded execution produced the same saved output hash. Thus all 780 have execution evidence.

    Next, we independently recalculate Benjamini–Hochberg adjusted p-values from **each agent's own p-values**, using its reported adjusted-p-value family. This does not require matching our reference. It verifies the correction arithmetic while allowing different legitimate testing families. We check identifiers, probability ranges and declared sample IDs separately. Missing adjusted p-values remain unassessed, not negative findings.

    Where a saved fitted DESeq2 object exists, we also read its count matrix and sample names directly, without trusting the final prose. This independently checks a subset of runs; absence of an optional saved R object is not scored as an error. Execution evidence and arithmetic consistency are necessary components of a good analysis, but do not by themselves validate a sampling design or the public input data.
    ''')
    code('''
    rds=read(ROOT/'registry/reliability-rds-001.json')
    table([
        {'Independent check':'Saved table linked to successful recorded execution','Passed / checked':f"{sum(r['execution_evidence']['successful_execution_produced_current_result'] for r in audit_runs)}/780"},
        {'Independent check':'Direct declared script / verified driver','Passed / checked':'769 / 11'},
        {'Independent check':'BH arithmetic on own reported family (absolute error < 1e-10)','Passed / checked':f"{sum(r['own_result_checks']['bh_consistent'] for r in audit_runs)}/780"},
        {'Independent check':'Declared sample set equals supplied comparison','Passed / checked':f"{sum(r['sample_ids_declared_match'] for r in audit_runs)}/780"},
        {'Independent check':'Saved DESeqDataSet uses supplied samples and count values','Passed / checked':f"{rds['n_matching_fitted_objects']}/{rds['n_fitted_objects']} saved fitted objects ({rds['n_runs_with_fitted_object']} runs)"}])
    details('Saved-object audit: exact scope, hashes and object-level results',rds)
    ''')
    md('''
    ### Which reporting failures changed the meaning of the answer?

    We compare the final report with that same agent's saved table. Most flags concern the representation of incomplete evidence: an effect was withheld because its adjusted p-value was unavailable, the answer used “undetermined” conservatively, or a settings field was text instead of a structured dictionary. Those differ from numerical or decision errors.

    Two cases contain clear substantive reporting mismatches. One GSE271603 report gives **758 up and 648 down**, while its own table gives **819 up and 587 down**; the total is correct but the direction split is wrong. One GSE194273 report calls an unavailable requested result “not supported” instead of “undetermined.” The table and case inspector identify these runs and show reported versus computed values.

    **Panel G:** the x-axis counts analyses with each kind of reporting discrepancy; the y-axis names that discrepancy. Categories overlap, so do not add the bars. The purpose is to distinguish strict formatting requirements, incomplete reporting and changed scientific statements.
    ''')
    code('''
    categories=[('withheld_effect_with_unavailable_q','Available effect withheld when q is missing'),
                ('conservative_missing_value_decision','Conservative missing-value decision'),
                ('settings_as_text','Settings supplied as prose'),
                ('rounding_compatible_difference','Numbers compatible with rounding'),
                ('multiple_valid_sources_in_single_field','Two valid source paths in one field'),
                ('direction_count_mismatch','Incorrect up/down counts'),
                ('reporting_decision_discrepancy','Incorrect requested-gene decision')]
    counts=[sum(k in r['report_categories'] for r in audit_runs) for k,_ in categories]
    fig,ax=plt.subplots(figsize=(10,4.3));y=np.arange(len(categories))
    ax.barh(y,counts,color=[PALETTE['other']]*5+[PALETTE['ordinary']]*2)
    for i,n in enumerate(counts):ax.text(n+.35,i,str(n),va='center')
    ax.set(yticks=y,yticklabels=[v for k,v in categories],xlabel='Flagged analyses (of all 780; categories overlap)',xlim=(0,max(counts)+5),title='G | Reporting flags have different consequences');ax.invert_yaxis()
    save_audit_panel(fig,'G_reporting_diagnoses')
    for eid in ['6cc652d5c0f00824db8ffcf1','1ab22a64e8f75c7a4f492075']:
        details(eid+' — reported versus saved-table values',audit_by_id[eid]['report_discrepancies'])
    ''')
    md('''
    ### Reference disagreements: separate blank rows, alternative methods and changed values

    We compare the full table, retaining the original numerical tolerance: 0.5% relative or 0.000001 absolute. “Agreement” here does not mean bitwise identity. A table can also have every reference-tested value correct but include extra rows whose effect, p and q are all missing. We identify that representation difference separately.

    For every remaining disagreement we inspect the code, the supplied count matrix and the fitted/reporting gene family. We match the observed gene IDs against explicit count-filter rules. Equivalent covariate names count as equivalent only when sample groupings or a literal code assignment verify the relationship—for example `biological_unit` and `pair`. A renamed variable is not a missing pairing term.

    Among ordinary-request runs, the main sources of numerical variation are feature filtering, independent filtering for adjusted p-values, and whether GSE254695's batch term is included. A changed feature filter changes the dispersion and multiple-testing calculation; it can preserve most biological conclusions while failing whole-table matching. The complete ledger supplies the actual rule, code lines and numerical impact for each case.
    ''')
    code('''
    table([{'Prompt':condition,'Main-cohort analyses':len(rs),'Whole table within frozen tolerance':sum(r['reference_class']=='matches_frozen_tolerance' for r in rs),
        'Tested values agree; extra unassessed rows':sum(r['reference_class']=='same_tested_values_extra_missing_rows' for r in rs),
        'Different fitted values or family':sum(r['reference_class']=='different_fitted_values_or_family' for r in rs)}
        for condition in ['ordinary','specific'] for rs in [[r for r in main_audit if r['condition_id']==condition]]])
    table([{'Verified main-workflow covariate omission':k,'Cases':v} for k,v in Counter(x for r in audit_runs for x in r['diagnoses'] if x.startswith('omitted_design_terms')).items()])
    print('Code may also contain sensitivity analyses; a setting mentioned in auxiliary code is not automatically the primary setting. The ledger retains declared settings and exact code evidence.')
    ''')
    md('''
    ### Ordinary requests: do the estimated effect directions agree?

    We now let numerical differences be numerical differences, rather than making the entire analysis fail because one row changes. For each ordinary-request run we compare the sign of its fitted log2 fold change with the reference on genes for which both effects are available. Positive means higher expression in the requested numerator; negative means lower. A value of 0.99 means 99% of these genes have the same estimated direction.

    **Panel H:** rows are studies; columns are model/effort configurations. Each cell is the median direction agreement across the five repetitions of that study/configuration, printed as a percentage. Wenric is labeled as the development example. This measures directional agreement, not significance or biological correctness. Weak effects near zero can change sign without a consequential change, so the accompanying table separately checks genes with reference |log2FC| ≥ 1.
    ''')
    code('''
    matrix=np.array([[np.median([r['reference_comparison']['direction_agreement'] for r in audit_runs if r['study_id']==sid and r['config_id']==config and r['condition_id']=='ordinary']) for config in CONFIGS] for sid in STUDIES])
    fig,ax=plt.subplots(figsize=(9,7.2));im=ax.imshow(matrix,vmin=.85,vmax=1,cmap='YlGnBu',aspect='auto')
    for (i,j),v in np.ndenumerate(matrix):ax.text(j,i,f'{100*v:.1f}',ha='center',va='center',color='white' if v>.965 else '#142B38',fontsize=9)
    ax.set(xticks=range(6),xticklabels=CONFIGS,yticks=range(len(STUDIES)),yticklabels=[s+(' · development' if s=='GSE103001' else '') for s in STUDIES],title='H | Ordinary-request effect directions versus the reference')
    ax.tick_params(axis='x',rotation=25);fig.colorbar(im,ax=ax,label='Median fraction of shared finite effects with the same sign')
    save_audit_panel(fig,'H_effect_direction')
    table([{'Study':sid,'Ordinary runs':30,'Median direction agreement (all shared effects)':pct(np.median([r['reference_comparison']['direction_agreement'] for r in audit_runs if r['study_id']==sid and r['condition_id']=='ordinary'])),
            'Median agreement (reference |LFC|≥1)':pct(np.median([r['reference_comparison']['direction_agreement_strong_b'] for r in audit_runs if r['study_id']==sid and r['condition_id']=='ordinary']))} for sid in STUDIES])
    ''')
    md('''
    ### Ordinary requests: do they identify the same DE genes?

    We apply the same reporting rule to each table: adjusted p < 0.05 and |unshrunk log2FC| ≥ 1. We then compare the two DEG sets. **Jaccard overlap is the number of genes called DE by both divided by the number called DE by either.** If the agent calls A and B, and the reference calls A and C, overlap is 1/3. Genes missing from one table remain in the union when the other calls them DE; we do not quietly restrict the comparison to the easiest shared rows. Missing q-values are recorded as unassessed, not evidence of no effect.

    **Panel I:** the x-axis is DEG-set overlap, and the y-axis lists studies. Points show the median across all 30 runs per prompt for that study; horizontal lines show their minimum–maximum range, not confidence intervals. Orange is the ordinary request; blue is the specified workflow. Direction agreement can be high while this overlap is lower because filters and q-value thresholds change which genes pass.
    ''')
    code('''
    fig,ax=plt.subplots(figsize=(9,6.8));y=np.arange(len(STUDIES))
    for cond,offset in [('ordinary',-.13),('specific',.13)]:
        for i,sid in enumerate(STUDIES):
            vals=[r['reference_comparison']['deg_jaccard_union'] for r in audit_runs if r['study_id']==sid and r['condition_id']==cond]
            vals=[v for v in vals if v is not None]
            if vals:ax.errorbar(np.median(vals),i+offset,xerr=[[np.median(vals)-min(vals)],[max(vals)-np.median(vals)]],fmt='o',color=PALETTE[cond],capsize=2,label=cond if i==0 else None)
    ax.set(yticks=y,yticklabels=[s+(' · development' if s=='GSE103001' else '') for s in STUDIES],xlim=(-.02,1.03),xlabel='DEG Jaccard overlap across the full observed union',title='I | Similar effect directions need not give identical DEG lists');ax.invert_yaxis();ax.legend(frameon=False)
    save_audit_panel(fig,'I_deg_set_overlap')
    ''')
    md('''
    ### Stability: if we repeat the same request, do we get the same genes?

    Each study/configuration/prompt has five independent saved runs. We compare all ten pairs of those five DEG sets, then take the median for that study. This measures repeatability without using our reference as the answer. There are 1,560 pair comparisons across all 13 studies; they share runs and are **not 1,560 independent experiments**.

    **Panel J:** the x-axis is within-study median DEG Jaccard overlap; rows are model/effort configurations. Small dots are the 12 main studies, with ordinary and specified prompts offset vertically. The larger marker is the mean of the 12 study medians. The four main domains have three studies each, so this mean weights domains equally. No confidence interval or gene-level significance test is inferred from these repeated comparisons. A consistently wrong workflow could still be repeatable; interpret this panel together with the method and input audits.
    ''')
    code('''
    fig,ax=plt.subplots(figsize=(9,4.8));main_studies=STUDIES[:-1]
    for cond,off in [('ordinary',-.14),('specific',.14)]:
        for i,config in enumerate(CONFIGS):
            vals=[]
            for sid in main_studies:
                v=[p['deg_jaccard_union'] for p in repeat_pairs if p['study_id']==sid and p['config_id']==config and p['condition_id']==cond and p['deg_jaccard_union'] is not None]
                if v:vals.append(float(np.median(v)))
            ax.scatter(vals,np.arange(len(vals))*0+i+off,s=26,alpha=.45,color=PALETTE[cond])
            ax.scatter([np.mean(vals)],[i+off],s=90,marker='D',color=PALETTE[cond],edgecolors='white',label=cond if i==0 else None)
    ax.set(yticks=range(6),yticklabels=CONFIGS,xlim=(-.02,1.04),xlabel='Within-study median overlap between repeated analyses',title='J | Repeatability is a separate property from reference agreement');ax.invert_yaxis();ax.legend(frameon=False)
    save_audit_panel(fig,'J_repeatability')
    ''')
    md('''
    ### A concrete modeling choice: batch adjustment in GSE254695

    Fifteen of the 30 ordinary-request analyses use donor + condition as their primary model; the reference and publication include donor + batch + condition. Pairing is retained in both. Only one donor crosses batches, so the batch estimate has weak support and deserves sensitivity analysis. Several agents correctly noticed this and saved an additional batch-adjusted fit.

    In the traced example below, the primary model has 89.77% direction agreement with the reference. Adding batch, while holding samples and the filter fixed, raises it to 99.86%. This controlled comparison locates the cause of the difference. The primary output remains the primary output; we do not choose a better sensitivity result after seeing its score. The published-study notebook examines how this choice also relates to the paper's original statistics.
    ''')
    code('''
    prior_audit=read(ROOT/'registry/full-results-audit-003.json')
    details('Actual within-run batch sensitivity, with source paths and numerical comparisons',prior_audit['batch_diagnostic'])
    ''')
    md('''
    ### Input validity: a reference and an agent can share the same problem

    The public-source investigation found four input issues. GSE96566's deposited MI/TAC matrix has nonzero signal only on chromosome 8, so it cannot support a genome-wide Nppb comparison. GSE240483's deposit names reverse the numerical normalization relationship: our frozen input is rounded normalized counts. Two other tasks include HTSeq summary-counter rows as genes; removing them leaves GSE254695's reference DEG list unchanged and changes one boundary gene in GSE322686.

    These are input/staging issues, not errors introduced by an agent's code. They also mean that matching our reference cannot certify input validity. The original 720-run main-cohort scores stay visible, with these limitations attached. Corrected-input and corrected-family fits are reported separately in the second notebook; they are not replacement model responses or rescored successes.

    **The uploaded GSE96566 Table S2 now quantifies the coverage problem.** After checking shifted gene identifiers and six Excel cells containing negative infinity, the table reproduces the paper's 725 up/401 down stress-response counts. Under our common JQ1/vehicle rule, it contains 1,497 source DEGs: 1,434 outside chromosome 8 cannot be assessed from the supplied counts. All 60 saved agents recover 62 of the 63 assessable source DEGs. Adam32 alone falls just below the twofold effect cutoff. The [paper notebook's GSE96566 section](published_manuscript_reanalysis.executed.ipynb#paper-gse96566) traces each numerical difference and the DESeq1/DESeq2 controls. These new source comparisons leave the original scores unchanged.
    ''')
    code('''
    table([{'Study':sid,'Affected saved analyses':sum(r['study_id']==sid for r in audit_runs),'Input diagnosis':next(r['input_issue'] for r in audit_runs if r['study_id']==sid)} for sid in STUDIES if any(r['study_id']==sid and r['input_issue'] for r in audit_runs)])
    ''')
    md('''
    ### Complete case-by-case diagnosis and inspector

    This ledger contains all 780 identities, including successful runs. Every strict response-format failure, original checker flag, reporting discrepancy and numerical reference disagreement is retained. The filter column is checked against the actual input counts and observed gene IDs; multiple listed rules can select the same genes in this dataset. The code evidence remains available to distinguish them.

    Change `SELECTED_EPISODE` near the beginning and rerun to inspect that case here. We show the exact failure text, reported-versus-computed discrepancies, filter/design evidence and quantitative impact. The preceding original walkthrough shows its prompt, actions, code, output and final report.
    ''')
    code('''
    table([{'Episode':r['episode_id'],'Study':r['study_id'],'Model/effort':r['config_id'],'Prompt':r['condition_id'],'Repeat':r['repeat'],
        'Strict failure':r['strict_failure']['category'] if r['strict_failure'] else '',
        'Reference comparison':r['reference_class'],'Method differences':'; '.join(r['diagnoses']),
        'Reporting diagnosis':'; '.join(r['report_categories']),
        'Count rules matching row IDs':'; '.join(r['filter_fingerprint']['reported_rows']),
        'DEG overlap':r['reference_comparison']['deg_jaccard_union']} for r in audit_runs])
    selected_audit=audit_by_id[SELECTED_EPISODE]
    details('Selected case: complete evidence and diagnostic metrics',selected_audit)
    details('Selected case: method lines from actual saved code',selected_audit['method_lines'])
    print('Full analysis script:',ROOT/selected_audit['code_path'])
    print('Full results:',ROOT/selected_audit['result_path'])
    ''')
    md('''
    ### What this notebook establishes

    The agents completed all 780 analyses with format-only assistance, and all saved tables have recorded execution evidence. Explicit workflow instructions made the tested reference values reproducible across all 360 main-cohort specified-workflow runs. Ordinary requests produced internally consistent calculations but allowed different filters and some modeling choices; their scientific agreement is described by effect directions, DEG overlap, paired-design checks and repeatability, rather than reduced to an exact-match failure.

    The method and input audits also identify concrete limits: two substantive final-report discrepancies, a consequential batch-model choice, and public/staged input defects that reference matching alone misses. These findings support a paper about **agent capability and the conditions needed for reliable analysis**. The companion [published-manuscript reanalysis notebook](published_manuscript_reanalysis.executed.ipynb) demonstrates that claim by tracing each paper's agreements and disagreements to data, statistical choices, source reporting or remaining identifiable provenance gaps.
    ''')
    return cells
