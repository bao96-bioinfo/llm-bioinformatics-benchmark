#!/usr/bin/env python3
"""Build an intuitive, portable walkthrough of the post-run manuscript audit."""
from pathlib import Path
import argparse
import textwrap
import nbformat as nbf
from nbclient import NotebookClient

ROOT=Path(__file__).resolve().parents[1]


def build():
    cells=[]
    def md(source):cells.append(nbf.v4.new_markdown_cell(textwrap.dedent(source).strip()))
    def code(source, visible=False):
        cells.append(nbf.v4.new_code_cell(textwrap.dedent(source).strip(),
            metadata={} if visible else {'jupyter':{'source_hidden':True}}))
    md('''
    # What did the agents actually do, and do their results agree with the papers?

    We gave agents counts, sample information and a DE task. An ordinary prompt let the agent choose its workflow. A specified-workflow prompt supplied the analytical settings. We saved the prompts, code, tool observations, tables and final reports. This notebook audits those saved artifacts and compares them with the published studies.

    **There are 780 final analyses:** 13 studies × 6 model/effort configurations × 2 prompt types × 5 repeats. GPT-6.1 Sol and Claude Opus 5.5 each use low, medium and xhigh reasoning effort. The original strict interface completed 666; format-only assistance completed the other 114. The main comparison contains 12 new studies and 720 analyses; Wenric contributes 60 development-example analyses. Those groups stay separate.

    We compare four different objects: **the agent's table**, **what its final report says**, **our standardized DESeq2 reference**, and **the original paper's results**. A difference between two of them does not by itself identify an error. Our reference is a declared computational workflow, not measured human performance or biological truth. There has been no independent human validation.

    This is a post-run audit. It preserves the original scores and all 780 outcomes. The panels below explain one question at a time. Code is folded for readability; expand a cell to see its calculation and plotting. No cell calls a model.
    ''')
    code(r'''
    from pathlib import Path
    import json, csv, math
    from collections import Counter
    import numpy as np
    from html import escape
    from itertools import islice
    import matplotlib.pyplot as plt
    from IPython.display import display, Markdown, HTML

    ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents]
                if (p / 'registry/full-results-audit-003.json').exists())
    snapshot = json.loads((ROOT / 'registry/full-results-audit-003.json').read_text())
    runs = snapshot['runs']
    assert len(runs) == 780 and len({r['episode_id'] for r in runs}) == 780
    main = [r for r in runs if r['role'] == 'pilot_new']
    assert len(main) == 720
    FIGURES = ROOT / 'figures/capability/audit-003'
    FIGURES.mkdir(parents=True, exist_ok=True)
    COLORS = {'ordinary':'#D47A3B', 'specific':'#176B87', 'muted':'#8A95A4', 'good':'#238B78'}
    plt.rcParams.update({'font.size':11, 'axes.spines.top':False, 'axes.spines.right':False,
                         'figure.facecolor':'white', 'axes.titleweight':'bold', 'savefig.facecolor':'white'})
    def save_panel(fig, name):
        fig.tight_layout()
        for extension in ['png', 'svg', 'pdf']:
            fig.savefig(FIGURES / f'{name}.{extension}', dpi=220, bbox_inches='tight')
        plt.show()
    def show_table(rows):
        columns = list(rows[0]) if rows else []
        def cell(value):
            if isinstance(value, float): return f'{value:.4g}'
            return escape(str(value))
        header = '<tr>' + ''.join('<th>'+escape(str(k))+'</th>' for k in columns) + '</tr>'
        body = ''.join('<tr>'+''.join('<td>'+cell(row.get(k,''))+'</td>' for k in columns)+'</tr>' for row in rows)
        display(HTML('<table>'+header+body+'</table>'))
    print('Verified 780 unique saved identities. Panels use the portable audit snapshot.')
    ''')
    md('''
    ## First, follow one actual analysis

    Change the four controls below to inspect a different saved analysis. We first read its exact task prompt, then its executed code and final report. We do not generate a new response. The detailed artifacts are in the local project; if you open a GitHub-only copy, the compact metrics and all panels still work, while this detailed view explains which local files are missing.
    ''')
    code(r'''
    STUDY = 'GSE254695'
    MODEL_EFFORT = 'sol-medium'
    PROMPT = 'ordinary'       # ordinary or specific
    REPEAT = 1                # 1 through 5
    example = next(r for r in runs if (r['study_id'],r['config_id'],r['condition_id'],r['repeat'])
                   == (STUDY,MODEL_EFFORT,PROMPT,REPEAT))
    print('Saved episode:', example['episode_id'])
    local_audit = ROOT / example['local_audit_path']
    if local_audit.exists():
        detail = json.loads(local_audit.read_text())
        task = Path(detail['run_path']) / 'task'
        prompt_path = ROOT / 'data/capability/release-001/cases' / STUDY / PROMPT / 'prompt.txt'
        display(Markdown('### Exact prompt\n```text\n' + prompt_path.read_text() + '\n```'))
        display(Markdown('### Saved analysis code\n```r\n' + (task/detail['code_path']).read_text() + '\n```'))
        report = json.loads((Path(detail['run_path'])/'result.json').read_text())['report']
        display(Markdown('### Final agent report\n```json\n' + json.dumps(report,indent=2) + '\n```'))
        print('Full table:', task/detail['full_results_path'])
        with (task/detail['full_results_path']).open() as stream:
            show_table(list(islice(csv.DictReader(stream,delimiter='\t'),8)))
    else:
        print('Detailed local artifacts are absent:', local_audit)
        print('Compact saved metrics:')
        print(json.dumps(example,indent=2))
    ''',visible=True)
    md('''
    ## Panel A — Did recorded code execution produce the saved result tables?

    We compare each final report's code and output-file hashes with successful execution observations. For 769 analyses, the declared script directly produced the saved table. In 11 analyses, a recorded driver script generated or sourced the declared analysis script and produced the matching table. The original checker did not recognize those driver cases.

    The x-axis counts analyses, and the two segments explain the source of execution evidence. The denominator is all 780 analyses. This establishes recorded execution evidence; it does not mean that we independently reran all 780 scripts or that every method choice is scientifically justified.
    ''')
    code(r'''
    direct = sum(r['direct_execution'] for r in runs)
    driver = sum(r['driver_execution'] for r in runs)
    assert direct + driver == 780 and not any(r['direct_execution'] and r['driver_execution'] for r in runs)
    fig, ax = plt.subplots(figsize=(9,2.9))
    ax.barh([0],[direct],color=COLORS['specific'],label=f'Declared script: {direct}')
    ax.barh([0],[driver],left=[direct],color=COLORS['ordinary'],label=f'Recorded driver: {driver}')
    ax.set(yticks=[],xlim=(0,800),xlabel='Analyses with matching recorded code and result hashes',
           title='A | Recorded execution supports all 780 saved tables')
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.3),ncol=2,frameon=False)
    save_panel(fig,'A_recorded_execution')
    ''')
    md('''
    ## Panel B — Did the agent reproduce the workflow we specified?

    We compare every gene's log2 fold change, p-value and adjusted p-value with the standardized reference. The frozen tolerance is **0.5% relative or 0.000001 absolute**; missing values must match. The original endpoint also checks the tested-gene list and declared contrast. It is a workflow-agreement criterion, not biological truth or exact bitwise equality.

    The lighter bar shows the original endpoint. The darker bar shows a separately labelled table audit: every reference-tested row matches the same numerical tolerance, allowing additional rows only when all three inferential values are missing. Two specified-workflow analyses fall into this added-row category. One ordinary analysis also uses clearly documented aliases for the contrast labels. These audit results do not replace the frozen scores.

    The x-axis is the fraction of the 360 analyses per prompt across the 12 main studies. Specified-workflow prompts achieve numerical agreement on all reference-tested rows in 360/360 cases. Ordinary-prompt differences can reflect alternative filtering or modeling choices; this panel alone cannot call them errors.
    ''')
    code(r'''
    conditions = ['ordinary','specific']
    original=[]; audited=[]
    for condition in conditions:
        group=[r for r in main if r['condition_id']==condition]
        original.append(sum(r['original_scores']['reference_agreement'] for r in group))
        audited.append(sum(r['reference_table_category']!='different_tested_family_or_values' for r in group))
    fig,ax=plt.subplots(figsize=(9,3.6))
    y=np.arange(2)
    ax.barh(y-.17,np.array(original)/360,height=.3,color=COLORS['muted'],label='Original reference endpoint')
    ax.barh(y+.17,np.array(audited)/360,height=.3,color=COLORS['specific'],label='Tested rows match; blank extra rows allowed')
    for yy,counts,offset in [(y,original,-.17),(y,audited,.17)]:
        for i,n in enumerate(counts): ax.text(n/360+.012,yy[i]+offset,f'{n}/360',va='center')
    ax.set(yticks=y,yticklabels=['Ordinary prompt','Specified workflow'],xlim=(0,1.18),
           xlabel='Fraction of analyses matching the reference under the stated criterion',
           title='B | Specifying the workflow makes numerical agreement consistent')
    ax.set_xticks([0,.25,.5,.75,1],['0%','25%','50%','75%','100%'])
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.25),frameon=False)
    save_panel(fig,'B_workflow_agreement')
    ''')
    md('''
    ## Panel C — Why did final reports fail the strict reporting checks?

    We compare statements in the final report with that agent's own saved table, not with our preferred reference. The x-axis counts analyses with each kind of discrepancy. One analysis can appear in more than one category, so the bars should not be added together.

    An available effect withheld when q is missing is incomplete reporting, but it is different from an invented number. A rounded number is different from a wrong biological direction. A text settings description or two valid source paths can violate a machine schema despite containing useful evidence. We retain those distinctions.

    Two clear examples need correction: one report states 758 up/648 down although its table gives 819 up/587 down; another says `not_supported` where the task rule requires `undetermined`. The plot is an audit of observed discrepancies, not certification that all unflagged reports are scientifically complete.
    ''')
    code(r'''
    labels={
        'withheld_effect_with_unavailable_q':'Available effect omitted when q is missing',
        'conservative_missing_value_decision':'Conservative decision with a missing value',
        'settings_as_text':'Settings supplied as text instead of a dictionary',
        'rounding_compatible_difference':'Difference compatible with displayed rounding',
        'multiple_valid_sources_in_single_field':'Two valid paths placed in one source field',
        'direction_count_mismatch':'Reported up/down totals disagree with the table',
        'reporting_decision_discrepancy':'Decision disagrees with the task rule'}
    counts=Counter(c for r in runs for c in r['report_categories'])
    order=sorted(labels,key=lambda k:counts[k],reverse=True)
    fig,ax=plt.subplots(figsize=(10,4.8))
    ax.barh(np.arange(len(order)),[counts[k] for k in order],
            color=[COLORS['ordinary'] if k in ['direction_count_mismatch','reporting_decision_discrepancy'] else COLORS['specific'] for k in order])
    for i,k in enumerate(order):ax.text(counts[k]+.4,i,str(counts[k]),va='center')
    ax.set(yticks=np.arange(len(order)),yticklabels=[labels[k] for k in order],xlim=(0,44),
           xlabel='Analyses with this discrepancy (out of 780; categories overlap)',
           title='C | A strict reporting failure can have several different causes')
    ax.invert_yaxis()
    save_panel(fig,'C_reporting_discrepancies')
    ''')
    md('''
    ## Panel D — How much of each original paper can we compare?

    We searched the paper, GEO records, supplements and linked repositories for the exact cohort and contrast. Three studies provide complete exported numerical tables; three provide selected genes only. Wenric provides a different effect-size quantity. Five studies support only limited named-gene or expression checks. The remaining study has a deposited count-coverage problem.

    The x-axis counts studies. This panel defines the scope of the paper comparison before showing agreement. Selected-gene tables cannot tell us how many unpublished/nonselected genes the agent classified differently. “Not retrieved” does not prove that a table or code never existed.
    ''')
    code(r'''
    coverage=snapshot['coverage']
    categories=[('Complete exported numerical table',sum(c['coverage']=='complete_tested_table' for c in coverage)),
                ('Selected genes with numerical results',sum(c['coverage']=='selected_DEGs' for c in coverage)),
                ('Different effect quantity: direction only',sum(c['compatibility']=='same_contrast_different_estimand' for c in coverage)),
                ('Named-gene/expression evidence only',sum(c['compatibility']=='claim_only' for c in coverage)),
                ('Count coverage compromised',sum(c['compatibility']=='input_coverage_anomaly' for c in coverage))]
    assert sum(n for _,n in categories)==len(coverage)==13
    fig,ax=plt.subplots(figsize=(9,4.2))
    ax.barh(np.arange(5),[n for _,n in categories],color=[COLORS['specific'],COLORS['good'],COLORS['muted'],COLORS['muted'],COLORS['ordinary']])
    for i,(_,n) in enumerate(categories):ax.text(n+.08,i,str(n),va='center')
    ax.set(yticks=np.arange(5),yticklabels=[label for label,_ in categories],xlim=(0,5.6),
           xlabel='Number of studies (13 total)',title='D | Matched numerical paper tables are available for six studies')
    ax.invert_yaxis();save_panel(fig,'D_publication_coverage')
    show_table([{'Study':c['study_id'],'Coverage':c['coverage'],
                 'Published rows':c['n_published_rows'],'Interpretation':c['interpretation']} for c in coverage])
    ''')
    md('''
    ## Panel E — Do agent and published tables point in the same direction?

    For each applicable analysis, we join the agent and published tables using the explicitly checked gene IDs. We count a direction match when both finite effects are positive, both negative, or both zero. We divide by the number of finite matched pairs. The source table's effect was reversed once for GSE200616 to match the task contrast; it is not reversed again here.

    The x-axis is direction agreement. Each dot is the mean across 30 runs for one study and prompt; each line spans the observed minimum and maximum. These are descriptive ranges, not confidence intervals. Each run uses its own matched-gene set, so the denominator may change with its filter. This is not a controlled model-ranking test. Labels identify selected-only tables. Ranges of matched-gene counts are shown beneath the plot; exact per-run counts are retained in the snapshot.

    High agreement means estimated changes generally point the same way. It does not mean the same DEG list, effect size or adjusted p-value. Wenric is excluded from this numerical-effect panel because its arithmetic mean of paired ratios is a different quantity.
    ''')
    code(r'''
    studies=[c['study_id'] for c in coverage if c['compatibility']=='matched']
    fig,ax=plt.subplots(figsize=(10,5))
    summary=[]
    for i,study in enumerate(studies):
        for offset,condition in [(-.13,'ordinary'),(.13,'specific')]:
            group=[r for r in runs if r['study_id']==study and r['condition_id']==condition]
            values=np.array([r['publication']['lfc_sign_agreement'] for r in group])*100
            mid=values.mean()
            ax.plot([values.min(),values.max()],[i+offset,i+offset],color=COLORS[condition],marker='|')
            ax.scatter(mid,i+offset,color=COLORS[condition],label={'ordinary':'Ordinary prompt','specific':'Specified workflow'}[condition] if i==0 else None)
            pairs=[r['publication']['n_finite_effect_pairs'] for r in group]
            summary.append({'Study':study,'Prompt':condition,'Runs':len(group),
                            'Minimum matched finite genes':min(pairs),'Maximum matched finite genes':max(pairs),
                            'Mean direction agreement':mid})
    selected={c['study_id'] for c in coverage if c['coverage']=='selected_DEGs'}
    ax.set(yticks=np.arange(len(studies)),yticklabels=[s+(' (selected genes)' if s in selected else '') for s in studies],
           xlim=(97,100.25),xlabel='Same-direction fraction among finite matched effects (%)',
           title='E | Matched published effects usually point in the same direction')
    ax.invert_yaxis();ax.legend(frameon=False,loc='lower left')
    save_panel(fig,'E_published_direction')
    show_table(summary)
    ''')
    md('''
    ## Panel F — Why can the effect agree while the DEG decision changes?

    We show three prespecified named genes for which a matched published row is available. Each gene has the published effect and adjusted p-value beside the standardized reference effect and adjusted p-value. The x-axis is log2 fold change; the y-axis identifies the gene and study. Labels print the q-values.

    Cebpb has approximately the same decrease in both analyses. The paper's FDR-only rule calls it DE, while our additional |log2FC|>=1 rule does not. Myh6 and TRIM9 illustrate close effect estimates with different q-values. Differences in method, fitting cohort, filtering, tested-gene family and version can affect q-values. We have not isolated all of those causes, and the plot does not call either paper wrong.
    ''')
    code(r'''
    cases=[('GSE194273','Cebpb'),('GSE218522','Myh6'),('GSE239853','TRIM9')]
    fig,ax=plt.subplots(figsize=(10,4.3))
    for i,(study,gene) in enumerate(cases):
        claim=next(r['paper_claim'] for r in runs if r['study_id']==study and r['condition_id']=='specific')
        for offset,key,label,color in [(-.13,'published_table_row','Published',COLORS['ordinary']),
                                       (.13,'reference_row','Standardized reference',COLORS['specific'])]:
            value=claim[key] if key=='published_table_row' else snapshot['reference_claim_rows'][study]
            ax.scatter(value['log2_fold_change'],i+offset,color=color,label=label if i==0 else None,s=55)
            ax.text(value['log2_fold_change']+.06,i+offset,f"q={value['adjusted_p_value']:.3g}",va='center',fontsize=10)
    ax.axvline(0,color='#B6BDC6',lw=1)
    ax.set(yticks=np.arange(3),yticklabels=[f'{gene} | {study}' for study,gene in cases],
           xlim=(-.85,1.05),xlabel='Estimated log2 fold change',
           title='F | Similar effects do not guarantee the same significance decision')
    ax.invert_yaxis();ax.legend(frameon=False,loc='upper center',bbox_to_anchor=(.5,-.24),ncol=2)
    save_panel(fig,'F_effects_and_q_values')
    ''')
    md('''
    ## Panel G — Does the compromised input drive the workflow-agreement result?

    A fresh download confirms that the GSE96566 MI/TAC count matrix has nonzero counts only on chromosome 8. That dataset cannot support our intended genome-wide demonstration. We retain its original 60 outcomes and show a separate post hoc sensitivity analysis excluding it.

    We calculate the original frozen reference-endpoint fraction within each biological domain, then average the four domain fractions equally. This matters because removing one study leaves two studies in one domain and three in the others. The y-axis is this equally weighted fraction. The bars compare the original 12-study main set with the 11-study sensitivity set for each prompt. This diagnoses dependence on the affected study; it does not repair the input or replace the original score.
    ''')
    code(r'''
    rows=[]
    for condition in ['ordinary','specific']:
        for scope,excluded in [('All 12 studies',None),('Exclude GSE96566','GSE96566')]:
            group=[r for r in main if r['condition_id']==condition and r['study_id']!=excluded]
            domains=sorted({r['domain'] for r in group})
            rate=np.mean([np.mean([r['original_scores']['reference_agreement'] for r in group if r['domain']==d]) for d in domains])
            rows.append({'Prompt':condition,'Scope':scope,'Analyses':len(group),'Domains':len(domains),'Domain-weighted fraction':rate})
    fig,ax=plt.subplots(figsize=(8,4.2))
    for j,scope in enumerate(['All 12 studies','Exclude GSE96566']):
        values=[r['Domain-weighted fraction'] for r in rows if r['Scope']==scope]
        bars=ax.bar(np.arange(2)+(j-.5)*.32,values,width=.3,color=[COLORS['muted'],COLORS['specific']][j],label=scope)
        ax.bar_label(bars,labels=[f'{v:.1%}' for v in values],padding=4)
    ax.set(xticks=[0,1],xticklabels=['Ordinary prompt','Specified workflow'],ylim=(0,1.12),
           ylabel='Reference agreement\n(equal weight per domain)',
           title='G | Excluding the compromised study preserves the prompt difference')
    ax.set_yticks([0,.25,.5,.75,1],['0%','25%','50%','75%','100%'])
    ax.legend(frameon=False,loc='upper center',bbox_to_anchor=(.5,-.15),ncol=2)
    save_panel(fig,'G_input_sensitivity')
    show_table(rows)
    ''')
    md('''
    ## Panel H — How much recorded execution time did the completed analyses require?

    For each case, we sum its original and recovery attempt intervals, counting each saved segment once. Time waiting between attempts is excluded. One interrupted segment has no usable duration; its case is shown as missing rather than assigned a fabricated total. The historical selected-attempt time and this cumulative time are different measures.

    Each point is one main-study case, and the horizontal marker is the median of recorded totals for its model/effort setting. The x-axis shows configurations and the y-axis shows cumulative minutes on a logarithmic scale. Equal vertical distances represent equal ratios, which keeps both typical runs and long interruptions visible. Scheduling, CLI behavior and recovery affect these values. They are descriptive runtime measurements, not calibrated API cost or a controlled speed ranking.
    ''')
    code(r'''
    configs=['sol-low','sol-medium','sol-xhigh','opus-low','opus-medium','opus-xhigh']
    fig,ax=plt.subplots(figsize=(10,4.7))
    rng=np.random.default_rng(0)
    time_rows=[]
    for i,config in enumerate(configs):
        values=np.array([r['total_attempt_seconds']/60 for r in main if r['config_id']==config and r['total_attempt_seconds'] is not None])
        ax.scatter(i+rng.uniform(-.16,.16,len(values)),values,s=12,alpha=.3,color=COLORS['specific'])
        ax.plot([i-.22,i+.22],[np.median(values)]*2,lw=3,color=COLORS['ordinary'])
        time_rows.append({'Configuration':config,'Recorded totals':len(values),'Median minutes':np.median(values)})
    ax.set_yscale('log')
    ax.set_yticks([.5,1,2,5,10,20,50],['0.5','1','2','5','10','20','50'])
    ax.set(xticks=np.arange(6),xticklabels=configs,ylabel='Recorded attempt minutes (log scale)',
           title='H | Cumulative runtime varies across model and effort settings')
    save_panel(fig,'H_cumulative_runtime')
    show_table(time_rows)
    print('Cases with incomplete total timing, all 780:',sum(r['total_attempt_seconds'] is None for r in runs))
    ''')
    md('''
    ## What we can and cannot attribute

    **Agent errors:** we found concrete mismatches between some reports and their own tables. Alternative filtering or a different primary model is recorded as a method difference unless the evidence shows that it is invalid. For GSE254695, a saved agent sensitivity fit isolates a substantial contribution from adding batch; that comparison is in the snapshot and full report.

    **Benchmark/input issues:** two studies include HTSeq summary counters as genes; all agent and reference fits inherited them. Isolated counter-removal refits changed no standardized DEGs in GSE254695 and one in GSE322686. GSE96566 has a much more serious transcriptome-coverage problem. These findings must inform corrected future evaluation tasks.

    **Original-paper issues:** we documented specific reporting inconsistencies and source-label ambiguities. We did not establish that an original paper's DE computation was wrong. The retrieved paired edgeR script for GSE194273 was inspected but not executed because its required processed input and upstream selection were unavailable. Linked repositories for other studies may cover different assays or upstream processing; they are not counted as the missing DEG code.

    The agentic-AI claim supported here is consistent execution of a specified DE workflow, together with a transparent account of reporting and method-choice limitations. High directional agreement with available published results supplies demonstrations of that capability. It does not establish complete replication of all 13 papers or independent biological validation.

    Read [the full evidence report](../docs/research/full-results-audit-003.md) and the 13 [study dossiers](../docs/research/manuscript-audit/). Each dossier records exact sources, table coverage, code revisions and unresolved details. The original recovery notebook was preserved; this is a separate audit notebook.
    ''')
    code(r'''
    # Machine-readable study and per-run records can be exported for inspection.
    show_table([{'Study':c['study_id'],'Original code status':c['code']['status'],
                 'Dossier':c['dossier']} for c in coverage])
    print('Snapshot:', ROOT/'registry/full-results-audit-003.json')
    print('Detailed publication comparisons:', ROOT/snapshot['publication_directory'])
    print('Individual figure exports:', FIGURES)
    ''')
    notebook=nbf.v4.new_notebook(cells=cells,metadata={
        'kernelspec':{'display_name':'Python (ai4de)','language':'python','name':'ai4de'},
        'language_info':{'name':'python','version':'3.12'}})
    for cell in notebook.cells:
        if cell.cell_type == "code": compile(cell.source, "audit_notebook_cell", "exec")
    return notebook


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    notebook=build()
    source=ROOT/'notebooks/agentic_de_audit.ipynb'
    nbf.write(notebook,source)
    if args.execute:
        NotebookClient(notebook,timeout=240,kernel_name='ai4de',resources={'metadata':{'path':str(ROOT)}}).execute()
        nbf.write(notebook,ROOT/'notebooks/agentic_de_audit.executed.ipynb')
    print(source)


if __name__=='__main__':main()
