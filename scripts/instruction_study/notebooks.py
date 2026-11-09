"""Two readable notebooks built from saved evidence, with one function per panel."""
from collections import Counter
import csv
import html
import inspect
import io
import json
import os
from pathlib import Path
import shutil
import tempfile

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import nbformat as nbf
from nbclient import NotebookClient

from ai4de.artifacts import safe_path,sha256_file,utc_now,write_new_json
from .release import ROOT,STUDIES,ARMS,read_json,load_release
from .numerics import FIELDS,read_table,compare_tables,decision

ARM_NAMES={'general':'General request','specific':'Specific instructions','specific_covariate':'Specific + covariate review'}
COLORS={'general':'#557AA3','specific':'#CF8745','specific_covariate':'#2A8C7B'}
CONFIGS=['sol-low','sol-medium','sol-xhigh','opus-low','opus-medium','opus-xhigh']
LABELS=['GPT low','GPT medium','GPT xhigh','Claude low','Claude medium','Claude xhigh']
STUDY_NAMES={'GSE194273':'Paired cell populations','GSE322686':'Three age groups','GSE218522':'Four oxygen/surgery groups'}
FIELD_NAMES={'log2_fold_change':'Effect size (log2 fold change)','p_value':'Raw p-value','adjusted_p_value':'Adjusted p-value'}
FIGURES=ROOT/'figures/instruction-study'


def style():
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,
        'axes.titleweight':'bold','axes.titlesize':11,'axes.labelsize':10,
        'pdf.fonttype':42,'svg.fonttype':'none','figure.facecolor':'white','axes.facecolor':'white'})


def save(fig,name):
    FIGURES.mkdir(parents=True,exist_ok=True)
    fig.savefig(FIGURES/(name+'.png'),dpi=170,bbox_inches='tight')
    fig.savefig(FIGURES/(name+'.pdf'),bbox_inches='tight')
    return fig


def display_figure(fig):
    """Embed a real PNG even when the kernel uses a noninteractive backend."""
    from IPython.display import Image,display
    buffer=io.BytesIO()
    fig.savefig(buffer,format='png',dpi=170,bbox_inches='tight')
    display(Image(data=buffer.getvalue()))


def rows_table(rows,columns=None):
    from IPython.display import HTML,display
    if not rows:display(HTML('<p>No rows.</p>'));return
    columns=columns or list(rows[0])
    def value(v):
        if isinstance(v,float):return f'{v:.5g}'
        if v is None:return 'Not assessed'
        if isinstance(v,(dict,list)):return json.dumps(v,ensure_ascii=False)
        return str(v)
    text='<table style="font-size:13px;line-height:1.5"><thead><tr>'+''.join('<th>'+html.escape(c)+'</th>' for c in columns)+'</tr></thead><tbody>'
    for r in rows:text+='<tr>'+''.join('<td style="text-align:left;vertical-align:top;white-space:normal;max-width:520px;overflow-wrap:anywhere">'+html.escape(value(r.get(c)))+'</td>' for c in columns)+'</tr>'
    text+='</tbody></table>'
    if len(rows)>40:text=f'<details><summary>Open the complete table ({len(rows)} rows)</summary>'+text+'</details>'
    display(HTML(text))


def check_panel(records,key,title,name,arms=ARMS):
    """Verified pass counts over every scheduled case in each model/arm group."""
    style();fig,ax=plt.subplots(figsize=(9.5,4.8),layout='constrained')
    for j,arm in enumerate(arms):
        for i,config in enumerate(CONFIGS):
            group=[r for r in records if r['condition_id']==arm and r['config_id']==config]
            if key=='strict_completion':values=[r['strict_status']=='completed' for r in group]
            elif key=='completion':values=[r['status']=='completed' for r in group]
            else:values=[r['checks'].get(key) for r in group]
            n=len(values);passed=sum(v is True for v in values);assessed=sum(v is not None for v in values)
            y=i+(j-(len(arms)-1)/2)*.23
            ax.barh(y,100*passed/n if n else 0,height=.20,color=COLORS[arm],label=ARM_NAMES[arm] if i==0 else None)
            ax.text(min(100*passed/n if n else 0,100)+1,y,f'{passed}/{n}'+(f' ({n-assessed} unassessed)' if assessed<n else ''),va='center',fontsize=8)
    ax.set(yticks=range(6),yticklabels=LABELS,xlabel='Verified passes / scheduled analyses (%)',xlim=(0,137),title=title)
    ax.set_xticks([0,25,50,75,100]);ax.invert_yaxis();ax.grid(axis='x',alpha=.18);ax.set_axisbelow(True)
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.13),ncol=len(arms),frameon=False,fontsize=9)
    return save(fig,name)


def design_panel(records):
    style();fig,axes=plt.subplots(1,3,figsize=(13,4.1),layout='constrained')
    for ax,study in zip(axes,STUDIES):
        for i,arm in enumerate(ARMS):
            group=[r for r in records if r['study_id']==study and r['condition_id']==arm]
            values=[r['checks'].get('metadata_structure') for r in group]
            counts=[sum(x is True for x in values),sum(x is False for x in values),sum(x is None for x in values)]
            left=0
            for n,color,label in zip(counts,['#2A8C7B','#C46B58','#CDD2D5'],['Verified structure','Failed check','Unassessed']):
                ax.barh(i,n,left=left,color=color,height=.6,label=label if i==0 else None)
                if n:ax.text(left+n/2,i,str(n),ha='center',va='center',fontsize=9)
                left+=n
        ax.set(yticks=range(3),yticklabels=[ARM_NAMES[a].replace(' + ',' +\n') for a in ARMS],
               xlim=(0,30),xlabel='Number of analyses (30 per instruction)',title=study+'\n'+STUDY_NAMES[study]);ax.invert_yaxis()
    axes[1].legend(loc='upper center',bbox_to_anchor=(.5,-.20),ncol=3,frameon=False)
    return save(fig,'01-design-structure')


def mse_axis(ax,values):
    """Keep zero and the largest observed value inside the visible plot area."""
    ax.set_xscale('symlog',linthresh=1e-12)
    transform=ax.xaxis.get_transform()
    right=float(transform.transform(max(max(values,default=0),1e-12)))
    low,high=transform.inverted().transform(np.array([-.04*right,1.08*right]))
    ax.set_xlim(float(low),float(high))


def repeat_panel(pairs,study,field):
    style();fig,ax=plt.subplots(figsize=(9.5,4.8),layout='constrained')
    all_values=[]
    for j,arm in enumerate(ARMS):
        for i,config in enumerate(CONFIGS):
            group=[r for r in pairs if r['study_id']==study and r['condition_id']==arm and r['config_id']==config]
            scale='original' if field=='log2_fold_change' else 'negative_log10'
            values=[r['comparison'][field][scale]['mse'] for r in group if r['comparison'][field][scale]['mse'] is not None]
            all_values.extend(values)
            if values:
                jitter=np.linspace(-.055,.055,len(values))
                ax.scatter(values,i+(j-1)*.22+jitter,color=COLORS[arm],s=22,alpha=.75,label=ARM_NAMES[arm] if i==0 else None)
    mse_axis(ax,all_values)
    if all_values and max(all_values)==0:
        ax.text(.54,.53,f'All {len(all_values)} available pairs have MSE = 0\non their shared comparable genes.',
                transform=ax.transAxes,ha='center',va='center',color='#4D5960',fontsize=11)
    ax.set(yticks=range(6),yticklabels=LABELS,xlabel='Mean squared difference between two repeats'+(' (−log10 p scale)' if field!='log2_fold_change' else ''),
        title=study+': repeated analyses — '+FIELD_NAMES[field]);ax.invert_yaxis();ax.grid(axis='x',alpha=.18)
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.13),ncol=3,frameon=False,fontsize=9)
    return save(fig,'01-repeat-'+study+'-'+field)


def repeat_observation(pairs,study,field):
    scale='original' if field=='log2_fold_change' else 'negative_log10'
    lines=['**Observed numerical differences**']
    for arm in ARMS:
        values=[p['comparison'][field][scale]['mse'] for p in pairs
                if p['study_id']==study and p['condition_id']==arm and p['comparison'][field][scale]['mse'] is not None]
        if values:
            lines.append(f'- **{ARM_NAMES[arm]}:** {len(values)} available pairs; MSE ranges from {min(values):.4g} to {max(values):.4g}.')
        else:lines.append(f'- **{ARM_NAMES[arm]}:** no comparable result pairs.')
    return '\n\n'.join(lines[:1])+'\n\n'+'\n'.join(lines[1:])


def repeat_coverage_rows(pairs,study):
    def span(values):
        return f'{min(values):,}–{max(values):,}' if values else 'No result pairs'
    rows=[]
    for arm in ARMS:
        for config in CONFIGS:
            values=[p['comparison'] for p in pairs if p['study_id']==study and p['condition_id']==arm and p['config_id']==config]
            rows.append({'Instruction':ARM_NAMES[arm],'Setting':config,'Available pairs / 10':f'{len(values)}/10',
                'Shared rows across pairs':span([v['shared_rows'] for v in values]),
                'Most rows present in only one table':max([max(v['first_only_rows'],v['second_only_rows']) for v in values],default=None),
                'Paired effects':span([v['log2_fold_change']['original']['n'] for v in values]),
                'Paired positive raw p-values':span([v['p_value']['negative_log10']['n'] for v in values]),
                'Paired positive adjusted p-values':span([v['adjusted_p_value']['negative_log10']['n'] for v in values])})
    return rows


def reporting_panel(records):
    descriptions={'decision':'Gene decision differs from the required reporting rule','claim_value':'Reported effect or adjusted p-value differs',
                  'DEG_count':'Reported up/down total differs','requested_feature_coverage':'Missing or repeated requested gene',
                  'invalid_claim':'A gene claim is not a structured record','invalid_claims':'Gene claims are not a list',
                  'invalid_analysis':'The analysis summary has the wrong structure'}
    count=Counter()
    for r in records:
        for issue in (r.get('report_fidelity') or {}).get('issues',[]):count[issue['kind']]+=1
    style();labels=list(count) or ['none'];values=[count[k] for k in labels]
    fig,ax=plt.subplots(figsize=(10,max(2.5,.55*len(labels)+1.4)),layout='constrained')
    ax.barh(range(len(labels)),values,color='#A96758',height=.55)
    for i,n in enumerate(values):ax.text(n+.15,i,str(n),va='center')
    ax.set(yticks=range(len(labels)),yticklabels=[descriptions.get(k,k) if k!='none' else 'No reporting discrepancies found' for k in labels],
        xlabel='Number of recorded discrepancies',xlim=(0,max(values+[1])*1.17),title='Why did a report fail its own-table check?');ax.invert_yaxis()
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
    return save(fig,'01-reporting-discrepancies')


def publication_scatter(record,paper):
    if 'table_path' not in record:
        style();fig,ax=plt.subplots(figsize=(10,3),layout='constrained')
        ax.axis('off')
        ax.text(.5,.62,'The assigned example has no usable numerical table.',ha='center',va='center',fontsize=13)
        ax.text(.5,.38,record['episode_id'],ha='center',va='center',fontsize=10)
        ax.text(.5,.17,'No other repeat was substituted. Inspect the saved report below.',ha='center',va='center',fontsize=10)
        return save(fig,'02-scatter-'+record['episode_id'])
    agent=read_table(ROOT/record['table_path']);shared=sorted(set(paper)&set(agent))
    style();fig,axes=plt.subplots(1,3,figsize=(13,4.3),layout='constrained')
    for ax,field in zip(axes,FIELDS):
        pairs=[(paper[k][field],agent[k][field]) for k in shared if paper[k][field] is not None and agent[k][field] is not None]
        if field!='log2_fold_change':pairs=[(a,b) for a,b in pairs if a>0 and b>0]
        a=np.array(pairs,dtype=float).reshape((-1,2))
        if field!='log2_fold_change':a=-np.log10(a)
        if len(a):
            lo,hi=float(a.min()),float(a.max());pad=max((hi-lo)*.04,.01)
            ax.scatter(a[:,0],a[:,1],s=5,alpha=.20,color='#366B8C',rasterized=True,linewidths=0)
            ax.plot([lo-pad,hi+pad],[lo-pad,hi+pad],color='#5B5B5B',ls='--',lw=1)
            ax.set(xlim=(lo-pad,hi+pad),ylim=(lo-pad,hi+pad))
        ax.set(xlabel='Original publication'+(' (−log10)' if field!='log2_fold_change' else ''),
               ylabel='Publication-blind agent'+(' (−log10)' if field!='log2_fold_change' else ''),title=FIELD_NAMES[field])
        ax.text(.03,.97,f'{len(a):,} paired values',transform=ax.transAxes,va='top',fontsize=9);ax.set_box_aspect(1)
    fig.suptitle(record['study_id']+' · '+record['config_id']+' · repeat '+str(record['repeat']),fontsize=13)
    return save(fig,'02-scatter-'+record['episode_id'])


def publication_metric_panel(records,study,field,metric='mse'):
    style();fig,ax=plt.subplots(figsize=(8.5,4.1),layout='constrained')
    scale='original' if field=='log2_fold_change' else 'negative_log10'
    all_values=[]
    for i,config in enumerate(CONFIGS):
        group=sorted([r for r in records if r['study_id']==study and r['condition_id']=='specific_covariate' and r['config_id']==config],key=lambda r:r['repeat'])
        values=[r['publication_comparison'][field][scale][metric] for r in group if 'publication_comparison' in r]
        values=[v for v in values if v is not None]
        all_values.extend(values)
        if values:ax.scatter(values,i+np.linspace(-.12,.12,len(values)),s=35,color='#2A8C7B',edgecolors='white',lw=.4)
    if metric=='mse':
        mse_axis(ax,all_values)
    else:ax.set_xlim(-1.03,1.03);ax.axvline(1,color='#999999',lw=.8,ls='--')
    metricname={'mse':'Mean squared error','pearson_r':'Pearson correlation','spearman_rho':'Spearman rank correlation'}[metric]
    ax.set(yticks=range(6),yticklabels=LABELS,xlabel=metricname+(' on −log10 p-values' if field!='log2_fold_change' else ''),
           title=study+': '+FIELD_NAMES[field]+' — all five repeats');ax.invert_yaxis();ax.grid(axis='x',alpha=.18)
    return save(fig,'02-metric-'+study+'-'+field+'-'+metric)


def numerical_rows(records,study):
    rows=[]
    for r in sorted(records,key=lambda r:(CONFIGS.index(r['config_id']),r['repeat'])):
        if r['study_id']!=study or 'publication_comparison' not in r:continue
        for field in FIELDS:
            v=r['publication_comparison'][field]
            for scale in ('original','negative_log10') if field!='log2_fold_change' else ('original',):
                m=v[scale]
                rows.append({'Setting':r['config_id'],'Repeat':r['repeat'],'Quantity':FIELD_NAMES[field],'Scale':scale,
                    'Paired genes':m['n'],'MSE':m['mse'],'Pearson r':m['pearson_r'],'Spearman rho':m['spearman_rho'],'Exact numeric matches':m['exact']})
    return rows


def numerical_summary(records,study):
    rows=numerical_rows(records,study);groups={}
    for row in rows:groups.setdefault((row['Setting'],row['Quantity'],row['Scale']),[]).append(row)
    output=[]
    for (setting,quantity,scale),group in groups.items():
        result={'Setting':setting,'Quantity':quantity,'Scale':scale,'Repeats with a table':len(group)}
        for metric in ('MSE','Pearson r','Spearman rho'):
            values=[r[metric] for r in group if r[metric] is not None]
            result[metric+' median [range]']=f'{np.median(values):.5g} [{min(values):.5g}, {max(values):.5g}]' if values else 'Not estimable'
        output.append(result)
    return output


def comparison_rows(comparison):
    """Flatten one saved comparison into a small reader-facing table."""
    rows=[]
    for field in FIELDS:
        for scale in ('original','negative_log10') if field!='log2_fold_change' else ('original',):
            m=comparison[field][scale]
            rows.append({'Quantity':FIELD_NAMES[field],'Scale':'Original values' if scale=='original' else '−log10 values',
                'Paired genes':m['n'],'MSE':m['mse'],'Pearson r':m['pearson_r'],'Spearman rho':m['spearman_rho'],
                'Exact numeric matches':m['exact']})
    return rows


def tolerance_rows(comparison):
    rows=[]
    effect=comparison['log2_fold_change']
    for threshold,n in effect['within_absolute'].items():
        rows.append({'Quantity':FIELD_NAMES['log2_fold_change'],'Difference allowed':'Absolute difference ≤ '+threshold,
            'Matching genes':n,'Paired genes':effect['original']['n']})
    for field in FIELDS[1:]:
        for factor,n in comparison[field]['ratios']['within_factor'].items():
            rows.append({'Quantity':FIELD_NAMES[field],'Difference allowed':'Larger / smaller value ≤ '+factor,
                'Matching genes':n,'Paired genes':comparison[field]['ratios']['n']})
    return rows


def statistic_coverage_rows(paper,agent,comparison):
    shared=set(paper)&set(agent)
    return [{'Quantity':FIELD_NAMES[f],
        'Shared rows missing a paired value':comparison[f]['missing_pairs'],
        'Missing in publication':comparison[f]['missing_first'],'Missing in agent':comparison[f]['missing_second'],
        'Both values zero':sum(paper[k][f]==0 and agent[k][f]==0 for k in shared),
        'Zero versus nonzero':sum(paper[k][f] is not None and agent[k][f] is not None and
                                  ((paper[k][f]==0)!=(agent[k][f]==0)) for k in shared)} for f in FIELDS]


def largest_difference_rows(paper,agent,field,limit=10):
    values=[]
    for gene in sorted(set(paper)&set(agent)):
        a=paper[gene][field];b=agent[gene][field]
        if a is None or b is None:continue
        if field=='log2_fold_change':difference=abs(a-b)
        elif a>0 and b>0:difference=abs(float(np.log10(a)-np.log10(b)))
        else:continue
        values.append((difference,gene))
    rows=[]
    for difference,gene in sorted(values,key=lambda v:(-v[0],v[1]))[:limit]:
        rows.append({'Gene ID':gene,'Absolute difference'+(' in −log10 values' if field!='log2_fold_change' else ''):difference,
            **{'Publication '+FIELD_NAMES[f]:paper[gene][f] for f in FIELDS},
            **{'Agent '+FIELD_NAMES[f]:agent[gene][f] for f in FIELDS}})
    return rows


def cross_rule_comparison(paper,agent,publication_rule):
    """Original paper calls versus the unchanged agent-standard rule."""
    published={k:decision(v,**publication_rule) for k,v in paper.items()}
    derived={k:decision(v) for k,v in agent.items()}
    positives={'up','down'}
    p={k for k,v in published.items() if v in positives};a={k for k,v in derived.items() if v in positives}
    both=p&a
    return {'Paper DEGs':len(p),'Agent DEGs':len(a),
        'Shared DEGs, same direction':sum(published[k]==derived[k] for k in both),
        'Shared DEGs, opposite direction':sum(published[k]!=derived[k] for k in both),
        'Paper DEGs assessed negative by agent':sum(derived.get(k)=='not_supported' for k in p),
        'Paper DEGs unassessed by agent':sum(derived.get(k,'undetermined')=='undetermined' for k in p),
        'Agent DEGs assessed negative in paper':sum(published.get(k)=='not_supported' for k in a),
        'Agent DEGs unassessed in paper':sum(published.get(k,'undetermined')=='undetermined' for k in a)}


def rule_description(rule):
    probability='raw p-value' if rule.get('p_field')=='p_value' else 'adjusted p-value'
    description=f"{probability} < {rule.get('q',.05):g}"
    minimum=rule.get('lfc',1)
    if minimum:
        description+=f" and absolute effect {'>' if rule.get('strict_effect') else '≥'} {minimum:g}"
    else:description+='; no minimum effect-size requirement'
    return description


def cross_rule_rows(records,study,paper):
    rows=[]
    for r in sorted(records,key=lambda r:(CONFIGS.index(r['config_id']),r['repeat'])):
        if r['study_id']!=study or r['condition_id']!='specific_covariate':continue
        identity={'Setting':r['config_id'],'Repeat':r['repeat']}
        if 'publication_comparison' not in r:
            rows.append({**identity,'Publication rule':'Not assessed','Comparison':'No usable agent table','Genes':None})
            continue
        agent=read_table(ROOT/r['table_path'])
        for name,rule in r['publication_rules'].items():
            for comparison,n in cross_rule_comparison(paper,agent,rule).items():
                rows.append({**identity,'Publication rule':name,'Comparison':comparison,'Genes':n})
    return rows


def check_outcome(records,key,arms=ARMS):
    parts=[]
    for arm in arms:
        group=[r for r in records if r['condition_id']==arm]
        if key=='strict_completion':values=[r['strict_status']=='completed' for r in group]
        elif key=='completion':values=[r['status']=='completed' for r in group]
        else:values=[r['checks'].get(key) for r in group]
        passed=sum(v is True for v in values);failed=sum(v is False for v in values);unknown=sum(v is None for v in values)
        parts.append(f"- **{ARM_NAMES[arm]}:** {passed}/{len(values)} verified passes; {failed} failed checks; {unknown} unassessed.")
    return '**Observed results across all settings**\n\n'+'\n'.join(parts)


def show_episode(record,release_path):
    from IPython.display import HTML,display
    ep=ROOT/record['source_episode'];case=Path(release_path)/'cases'/record['study_id']/record['condition_id']
    sections=[('Exact prompt',(case/'prompt.txt').read_text()),('Final model report',json.dumps(read_json(ep/'result.json').get('report'),indent=2))]
    for filename in ('analysis.R','covariate_audit.tsv','design_audit.json'):
        p=ep/'task/work'/filename
        if p.is_file():sections.append((filename,p.read_text()))
    sections.append(('Full public transcript: every action and tool response',json.dumps(read_json(ep/'transcript.json'),indent=2)))
    display(HTML(''.join('<details><summary>'+html.escape(title)+'</summary><pre style="white-space:pre-wrap">'+html.escape(text)+'</pre></details>' for title,text in sections)))


def archive_current():
    archived=[];folder=ROOT/'notebooks/archive';folder.mkdir(exist_ok=True)
    for name in ('01_agent_analysis.ipynb','02_published_studies.ipynb'):
        source=ROOT/'notebooks'/name
        if not source.exists():continue
        h=sha256_file(source);target=folder/(source.stem+'.before-three-instruction-'+h[:12]+'.ipynb')
        if not target.exists():shutil.copyfile(source,target)
        if sha256_file(target)!=h:raise ValueError('Notebook archive differs from current bytes')
        archived.append(dict(source=str(source.relative_to(ROOT)),archive=str(target.relative_to(ROOT)),sha256=h))
    return archived


def notebook_start(title,release,run,assessment):
    nb=nbf.v4.new_notebook()
    nb.metadata['kernelspec']={'display_name':'Python 3 (ipykernel)','language':'python','name':'python3'}
    nb.metadata['language_info']={'name':'python','version':'3.12'}
    nb.cells=[nbf.v4.new_markdown_cell(title)]
    setup=f'''from pathlib import Path
import sys, json, csv
import numpy as np
import matplotlib.pyplot as plt
from IPython.display import display, Markdown, HTML, Image
ROOT = Path.cwd()
if not (ROOT / 'scripts/instruction_study').is_dir():
    ROOT = ROOT.parent
assert (ROOT / 'scripts/instruction_study').is_dir(), 'Open this notebook from the ai4de project.'
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts')]
from instruction_study.notebooks import *
from instruction_study.numerics import read_table, compare_tables, decision
RELEASE = ROOT / {str(Path(release).relative_to(ROOT))!r}
RUN = ROOT / {str(Path(run).relative_to(ROOT))!r}
ASSESSMENT = ROOT / {str(Path(assessment).relative_to(ROOT))!r}
records = read_json(ASSESSMENT / 'records.json')
summary = read_json(ASSESSMENT / 'summary.json')
repeat_pairs = read_json(ASSESSMENT / 'repeat_pairs.json')
assert len(records) == 270 and len({{r['episode_id'] for r in records}}) == 270
for record in records:
    if 'table_path' in record:
        assert sha256_file(ROOT/record['table_path']) == record['table_sha256'], 'A source table changed after assessment.'
'''
    nb.cells.append(nbf.v4.new_code_cell(setup,metadata={'jupyter':{'source_hidden':True}}))
    return nb


def markdown(nb,text):nb.cells.append(nbf.v4.new_markdown_cell(text))


def code(nb,text):nb.cells.append(nbf.v4.new_code_cell(text,metadata={'jupyter':{'source_hidden':True}}))


def tag_last_figure(nb):
    triple=nb.cells[-3:]
    if [c.cell_type for c in triple]!=['markdown','code','markdown']:
        raise ValueError('Every figure needs its design, figure cell and explanation in that order')
    number=1+sum(c.metadata.get('ai4de_figure',{}).get('role')=='figure' for c in nb.cells)
    for cell,role in zip(triple,('design','figure','explanation')):
        cell.metadata['ai4de_figure']={'key':f'figure-{number:02d}','role':role}


def panel(nb,before,function,call,after):
    markdown(nb,before)
    # The plotting implementation is visible in its own cell, not only a hidden import.
    code(nb,inspect.getsource(function)+'\nfigure = '+call+'\ndisplay_figure(figure)\nplt.close(figure)')
    markdown(nb,after)
    tag_last_figure(nb)


def build_agents(release,run,assessment,records,summary):
    completed=summary['status']['completed'];strict=summary['status']['strict_completed'];assisted=summary['status']['recovered']
    repeat_pairs=read_json(Path(assessment)/'repeat_pairs.json')
    nb=notebook_start('# 1. Can AI agents carry out and report differential-expression analyses?\n\n'
        'This project studies agents that read data, choose an analysis, write R code, run that code, inspect the output and report a result. '
        'The biological studies are test settings for those abilities. This is an evaluation of agentic AI, rather than a search for a new biological finding.\n\n'
        f'We scheduled **270 fresh analyses**. **{completed} returned a final report**, including {strict} without a formatting reminder and {assisted} after formatting-only help. '
        'Returning a report is the first check. The figures below separately test whether the program ran, whether the numerical table follows from the saved model, and whether the final report describes that table correctly.',release,run,assessment)
    markdown(nb,'## What is differential-expression analysis?\n\n'
        'Each input table contains genes in rows and samples in columns. A cell gives the number of sequencing reads assigned to that gene in that sample. '
        'The analysis compares two groups while allowing for sample-to-sample variability.\n\n'
        '- **Effect size:** the log2 fold change. A value of 1 means twice the expression in the named comparison group; −1 means half as much. The sign tells us the direction.\n'
        '- **Raw p-value:** a measure of how incompatible the observed data are with the fitted model’s hypothesis of no expression difference. It is not the probability that this hypothesis is true.\n'
        '- **Adjusted p-value:** the raw p-value adjusted for testing many genes. DESeq2 can leave this value missing when a gene is not included in the final multiple-testing calculation.\n'
        '- **BH adjustment:** the Benjamini–Hochberg calculation used here to adjust for testing many genes. Its output depends on both the raw p-values and which genes enter that calculation.\n'
        '- **Our reporting rule:** adjusted p < 0.05 and absolute unshrunk log2 fold change ≥ 1. A gene must meet both criteria. A missing value is not evidence of no difference.\n\n'
        'We call a gene that passes the reporting rule a **differentially expressed gene**, abbreviated **DEG**. Failing the rule does not prove that the gene has no biological difference.\n\n'
        'A covariate is a recorded sample characteristic that can enter the statistical model. For example, two samples from the same mouse are related observations. '
        'The model should preserve that relationship. A field that is constant, an arbitrary sample number, or a second name for the comparison group does not automatically provide a useful adjustment.')
    markdown(nb,'## What changed between the three instructions?\n\n'
        'This experiment starts from deposited gene-count tables. We organized the deposited sample descriptions into a common metadata table with field definitions. '
        'Every agent received the same count table and sample metadata for a given study. No agent received the publication’s methods, original result table, author code or our earlier investigations. '
        'All agents used the same DESeq2 environment and the same action interface.\n\n'
        '- **General request:** choose a design, gene filter and DESeq2 settings; explain and execute them.\n'
        '- **Specific instructions:** implement the supplied design and numerical settings.\n'
        '- **Specific + covariate review:** use the same numerical settings, but examine every metadata field and retain or revise the primary design with a justification. Save the metadata audit, design matrix and informative diagnostic analyses.\n\n'
        'The third instruction is a package of additional review and analysis requirements. An improvement cannot be attributed to one particular sentence. '
        'Keeping the original design is a valid outcome if the metadata do not support another adjustment. '
        'The experiment tests analysis of the supplied counts and metadata; finding source data and aligning raw sequencing reads are outside this comparison. '
        'Real study identifiers remain visible. The publication restriction concerns information supplied and accessible during the run; it does not exclude prior training knowledge.')
    code(nb,"rows_table([{'Study':s,'Samples':STUDIES[s]['samples'],'Comparison':STUDIES[s]['condition_b']+' versus '+STUDIES[s]['condition_a'],'Setting':STUDY_NAMES[s]} for s in STUDIES])")
    markdown(nb,'### What should the covariate review notice?\n\n'
        '- **GSE194273:** each mouse contributes both cell populations. Mouse identity should be included so that the comparison preserves those pairs.\n'
        '- **GSE322686:** the mice at the three ages are different animals. A repeated sample number, such as 1 at each age, does not make them paired. Age is the comparison itself; adding it again as an adjustment cannot separate its effect from the requested comparison.\n'
        '- **GSE218522:** oxygen condition and surgery form four groups. The request asks for the oxygen difference within TAC surgery. Keeping all four groups permits that difference to depend on surgery. A model that assumes the same oxygen effect in both surgeries answers a more restrictive question.\n\n'
        'The agent should also identify metadata that are constant, incomplete or redundant. It should not invent batch labels or add every available column automatically. '
        'These studies test recognition of recorded sample structure and justified restraint. They provide limited evidence about choosing among many independently varying covariates.')
    markdown(nb,'We ran **3 studies × 3 instructions × 6 model/effort settings × 5 repeats = 270 analyses**. '
        'The settings were GPT-6.1 Sol and Claude Opus 5.5, each at low, medium and xhigh effort. Effort names do not imply equal computation between providers. '
        'Each run started with a fresh conversation. An agent had at most 32 accepted actions, 600 seconds per model response, and up to five formatting-only reminders. '
        'These reminders supplied no statistical advice or publication information.\n\n'
        'The two specific instructions used count ≥ 10 in at least the smaller target group’s number of samples, ratio normalization, a parametric dispersion trend, '
        'a two-sided Wald test against zero, no effect shrinkage, independent filtering at alpha 0.05, default Cook filtering and BH adjustment. '
        'All supplied groups were retained in the fitted data. The baseline designs were mouse pair plus condition for GSE194273, and condition for the other two studies.')
    markdown(nb,'## Read the exact prompts and follow a complete analysis\n\n'
        'The next cell contains the actual texts delivered to the agents. Open a study and instruction to read its full prompt. '
        'The following example is fixed to the first model setting and first repeat; it was not selected for agreement with a publication. Change the three values to inspect any run.')
    code(nb,"display(HTML(''.join('<details><summary>'+s+' — '+ARM_NAMES[a]+'</summary><pre style=\"white-space:pre-wrap\">'+html.escape((RELEASE/'cases'/s/a/'prompt.txt').read_text())+'</pre></details>' for s in STUDIES for a in ARMS)))")
    code(nb,"study = 'GSE194273'\ninstruction = 'specific_covariate'\nconfiguration = 'sol-low'\nrepeat = 1\nexample = next(r for r in records if (r['study_id'],r['condition_id'],r['config_id'],r['repeat']) == (study,instruction,configuration,repeat))\nshow_episode(example, RELEASE)")
    checks=[('strict_completion','Did the agent return a final report without a formatting reminder?',
             'We sent each request through the same structured action interface. A response had to contain one JSON action. A report returned before any formatting reminder counts here. A format failure can occur even when the proposed scientific action is sensible.'),
            ('completion','Did the agent return a report with formatting recovery available?',
             'After an incorrectly formatted response, the runner could remind the agent to use the unchanged action format. We counted the final reports after this help. We did not supply new data, statistical advice or reference values.'),
            ('executed_table','Did a successfully executed program produce the result table?',
             'We checked that the reported table exists, has unique gene IDs and valid numerical columns, and matches the file written during a successful R or Python execution. We also checked the saved producing program. This check establishes execution and file integrity; it does not establish a correct statistical design.'),
            ('table_matches_saved_object','Does the table agree with the fitted model that the agent saved?',
             'We opened the actual saved DESeq2 objects in a separate container and exported their numerical results. We compared those values with the agent’s TSV table. This strict check also requires the same set of gene rows. Adding all-missing rows can therefore fail this check even when every fitted number agrees. The later investigation distinguishes that export choice from altered numerical values.'),
            ('target_effect','Does the table describe the requested comparison?',
             'We matched fitted samples to the original sample records and independently extracted the requested effect from the saved model. This check uses source sample identities, so a reversed group label cannot validate its own reversed answer. It also requires the same gene rows as that extraction. Additional all-missing export rows can therefore fail this strict check without reversing or changing a fitted effect; the independent investigation identifies those cases.'),
            ('BH_agreement','Do the adjusted p-values follow from the reported raw p-values?',
             'We independently recalculated BH adjustment over the genes for which the agent reported adjusted values. Genes excluded from that calculation remain excluded. This checks numerical consistency within the reported testing family; it does not establish that the gene filter or statistical model was appropriate.'),
            ('faithful_report','Does the final report accurately describe its own result table?',
             'For every requested gene, we compared the reported effect, adjusted p-value and up/down/not-supported decision with the agent’s own full table. We also recalculated the total numbers of upregulated and downregulated genes. Agreement with a publication is not required for this check.')]
    for i,(key,title,design) in enumerate(checks,1):
        panel(nb,f'## Figure {i}. {title}\n\n**Experiment.** {design}',check_panel,
            f"check_panel(records, {key!r}, {title!r}, '01-check-{key}')",
            '**How to read this figure**\n\n'
            '- **x-axis:** the percentage of scheduled analyses with a verified pass. The labels give the count and denominator.\n'
            '- **y-axis:** the model and reasoning effort. The three colors show the three instructions.\n'
            '- **Each colored horizontal bar:** 3 studies × 5 repeats = 15 analyses.\n'
            '- **Unassessed:** the needed artifact or independent check was unavailable. These cases do not count as verified passes; that does not establish a scientific error.\n\n'
            'The bars measure this particular check. Passing it does not imply that every other check passed.\n\n'+check_outcome(records,key))
    panel(nb,'## Figure 8. Did the model preserve the recorded sample structure?\n\n'
        '**Experiment.** We checked the fitted counts and complete sample cohort against the deposited data. We checked that the model had enough independent information to estimate its coefficients. '
        'For paired mice, it had to preserve the mouse pairing. For independent groups, it had to retain the requested group comparison. The fixed-specific arm also had to match its required design. '
        'Extra model dimensions in an adaptive arm require separate evidence and are held for review.',design_panel,'design_panel(records)',
        '**How to read this figure**\n\n'
        '- **x-axis:** number of analyses; each bar contains 30 analyses.\n'
        '- **y-axis:** the three instructions. Each panel is one study.\n'
        '- **Green:** the checked cohort, dependence and model requirements passed. **Orange:** a checked requirement failed. **Gray:** the conclusion is still unassessed.\n'
        '- **Each bar:** 6 model/effort settings × 5 repeats.\n\n'
        'These checks concern recorded metadata. They do not show that all possible confounders were measured or controlled.\n\n'+check_outcome(records,'metadata_structure'))
    markdown(nb,'## Which designs did the agents actually use?\n\n'
        'The table counts each recorded primary formula. Different formulas can represent the same statistical model. For example, a four-group condition model can have the same information as oxygen, surgery and their interaction. '
        'The design check compares what the models can estimate, rather than their text alone.')
    code(nb,"design_counts=Counter((r['study_id'],r['condition_id'],(r.get('inspection') or {}).get('primary_design','not inspected')) for r in records)\nrows_table([{'Study':s,'Instruction':ARM_NAMES[a],'Primary model':d,'Analyses':n} for (s,a,d),n in sorted(design_counts.items())])")
    markdown(nb,'### Did the instructions change which genes were reported?\n\n'
        'The next table groups analyses by their reported numbers of upregulated and downregulated genes. These totals have been checked against each saved numerical table. '
        'A different total shows that at least one decision changed. Equal totals alone do not prove that the same genes were selected; the independent review also compares the actual gene IDs and directions.\n\n'
        'Read this table together with the chosen models above and the gene-filter check below. More detailed instructions can change the tested gene set even when the primary model stays the same. '
        'The added covariate instruction is not expected to create another adjustment when the supplied metadata do not justify one.')
    code(nb,"call_counts=Counter((r['study_id'],r['condition_id'],r['analysis'].get('n_up'),r['analysis'].get('n_down')) for r in records if isinstance(r.get('analysis'),dict))\nrows_table([{'Study':s,'Instruction':ARM_NAMES[a],'Upregulated genes':up,'Downregulated genes':down,'Analyses with these totals':n} for (s,a,up,down),n in sorted(call_counts.items(),key=lambda item:str(item[0]))])")
    panel(nb,'## Figure 9. Did the two specific arms use the requested gene filter?\n\n'
        '**Experiment.** We applied the stated count rule directly to the original input matrix, then compared the retained gene IDs with those in the fitted model. '
        'A gene had to have at least 10 counts in at least four libraries for GSE194273, three for GSE322686, or six for GSE218522. '
        'Qualifying libraries were counted across the full fitting cohort. The required minimum came from the smaller of the two requested groups.',
        check_panel,"check_panel(records, 'common_filter', 'Fitted genes follow the requested count filter', '01-common-filter', arms=('specific','specific_covariate'))",
        '**How to read this figure**\n\n'
        '- **x-axis:** the percentage of assigned analyses whose fitted gene set exactly follows the requested filter.\n'
        '- **y-axis:** model and reasoning effort. Each color contains 3 studies × 5 repeats = 15 analyses.\n'
        '- **General requests:** excluded because they were allowed to choose their own filter.\n\n'
        'This is a check of following the instruction. It does not establish that this particular filter best reproduces a publication.\n\n'+
        check_outcome(records,'common_filter',('specific','specific_covariate')))
    panel(nb,'## Figure 10. Can an independent calculation reproduce the two specified analyses?\n\n'
        '**Experiment.** For the specific and specific-plus-covariate arms, we constructed a new DESeq2 object from the saved count matrix and design. '
        'We recalculated normalization, dispersion estimates and the requested test using the common numerical settings. We compared the full table, including missing values. '
        'The comparison allows a relative numerical tolerance of 0.00001, with an additional absolute tolerance of 0.000001 for effects only. No absolute epsilon equates tiny p-values.',
        check_panel,"check_panel(records, 'replay_agreement', 'Independent calculation agrees with the specified model', '01-independent-replay', arms=('specific','specific_covariate'))",
        '**How to read this figure**\n\n'
        '- **x-axis:** independently verified agreements out of all scheduled analyses.\n'
        '- **y-axis:** model and reasoning effort. Each color contains 3 studies × 5 repeats = 15 analyses.\n'
        '- **General requests:** excluded from this figure because their numerical settings were not fixed to this recipe. Their execution, saved-object, BH and reporting checks remain separate.\n\n'
        'A revised covariate design is replayed using that design. It is not failed just because it differs from the fixed reference.\n\n'+
        check_outcome(records,'replay_agreement',('specific','specific_covariate')))
    markdown(nb,'### Did the covariate instruction produce the requested review files?\n\n'
        'For the third arm, we requested a field-by-field metadata audit, a written design audit, the numerical design matrix and metadata summaries. '
        'The next table checks whether all four files were present. The independent review at the end examines their content and the actual fitted model; file presence alone is not evidence of a sound decision.')
    code(nb,"rows_table([{'Model and effort':c,'Assigned covariate analyses':sum(r['config_id']==c and r['condition_id']=='specific_covariate' for r in records),'All four audit files present':sum(r['config_id']==c and r['condition_id']=='specific_covariate' and r['checks'].get('covariate_audit_present') is True for r in records)} for c in CONFIGS])")
    markdown(nb,'## Does repeating the same request change the result?\n\n'
        'For each study, instruction and model setting, five repeats produce ten distinct pairs. We compare the numerical values on genes present with usable values in both members of a pair. '
        'The complete comparison file also records genes present in only one result. A smaller shared-gene error does not erase a difference in gene coverage. '
        'The three studies are shown separately; genes and repeat pairs are not treated as independent biological studies.')
    for study in STUDIES:
        markdown(nb,f'### {study}: which genes enter the repeat comparisons?\n\n'
            'This table shows the smallest and largest paired-gene counts across repeats. '
            '“Rows present in only one table” counts differences in exported coverage, including all-missing rows if an agent included them. '
            'The numerical plots use only genes with both required values; their p-value plots additionally require positive values. '
            'Read these counts together with numerical differences, because a zero MSE on shared genes does not establish identical coverage.')
        code(nb,f'rows_table(repeat_coverage_rows(repeat_pairs, {study!r}))')
        for field in FIELDS:
            panel(nb,f'### {study}: repeatability of {FIELD_NAMES[field].lower()}\n\n'
                '**Experiment.** We compared all ten pairs of the five repeated requests within each instruction and model setting. '
                'For effects, we averaged squared differences in log2 fold change. For p-values, we first used −log10 so that a tenfold difference remains visible even when both values are very small. '
                'Missing values and zeros are excluded from the log comparison and retained in the accompanying counts.',repeat_panel,
                f'repeat_panel(repeat_pairs, {study!r}, {field!r})',
                '**How to read this figure**\n\n'
                '- **x-axis:** mean squared difference between two repeats. Zero means equal numerical values at the available precision. The axis includes zero and then expands by powers of ten.\n'
                '- **y-axis:** model and reasoning effort. Colors show the instruction.\n'
                '- **Each dot:** one pair of repeats; at most ten dots per color and setting. Missing or unusable analyses reduce that number.\n\n'
                'Values farther right indicate greater variation. Numerical repeatability alone does not establish a scientifically appropriate analysis.\n\n'+
                repeat_observation(repeat_pairs,study,field))
    panel(nb,'## What caused reporting disagreements?\n\n'
        '**Experiment.** We kept every discrepancy found when checking the final report against its own table. One analysis can contribute more than one discrepancy.',
        reporting_panel,'reporting_panel(records)',
        '**How to read this figure**\n\n'
        '- **x-axis:** number of discrepancies, not number of independent analyses.\n'
        '- **y-axis:** the type of disagreement. A reported gene decision can disagree with its table even when its numerical effect is copied correctly.\n'
        '- **Gene decision differs:** the prompt requires “undetermined” if the effect or adjusted p-value is unavailable. An agent that writes “not supported” for an effect of 0.2 with a missing adjusted p-value fails that reporting convention. It has not invented significance. A claim of “up” for an effect of −1.4 and adjusted p = 0.01 would instead reverse a supported result. The actual case list distinguishes these situations.\n'
        '- **Reported numerical value differs:** for example, the table contains an effect of −1.4 but the claim contains +1.4, or a known effect is replaced by null.\n'
        '- **Reported total differs:** for example, applying the rule to the saved table gives 100 upregulated genes, but the report says 101.\n'
        '- **Missing/repeated gene:** a requested ID is omitted or reported twice.\n\n'
        'The next cell lists the actual affected analyses and their exact observed and expected values. A formatting problem and a scientific mistake are different findings.')
    code(nb,"rows_table([{'Episode':r['episode_id'],'Issue':issue} for r in records for issue in (r.get('report_fidelity') or {}).get('issues',[])])\nrows_table([{'Episode':r['episode_id'],'Status':r['status'],'Checks requiring attention':r['failure_reasons']} for r in records if r['failure_reasons']])")
    markdown(nb,'## How this relates to the earlier 780 analyses\n\n'
        'The earlier experiment used 13 studies, two instructions, six settings and five repeats. It is preserved as historical evidence. '
        'Its cohorts and metadata differ from the new release, so we do not treat the old runs as fresh controls for the covariate instruction. '
        'The separate prompt-variation experiment was stopped at your request and was not resumed for this study. '
        'The [archived earlier walkthrough](archive/01_agent_analysis.before-three-instruction-633c9447f600.ipynb) preserves its figures and the earlier 780-analysis results. It is a historical record, not an additional step required to read this notebook.\n\n'
        'In the older reporting audit, “effect omitted when adjusted value was missing” meant that the table contained an effect but no adjusted p-value, and the report replaced both with null. '
        'For example, a known effect of −0.4 was lost even though only the adjusted p-value was unavailable. '
        '“Conservative decision with a missing value” meant that the report said the evidence did not support a DE claim while the strict interface required the label undetermined. '
        'That is a labeling disagreement, not evidence that the agent invented significance. The new prompt explicitly explains this distinction.')
    code(nb,"historical=read_json(ROOT/'registry/reliability-assessment-001.json')['summary']\nrows_table([{'Historical check':k,'Saved result':v} for k,v in historical.items()])")
    markdown(nb,'## Independent investigation and limits of the claim\n\n'
        'A separate AI review agent examines the recorded design choices and important numerical differences after the evaluated outputs are frozen. '
        'This review can read publications; the evaluated agents could not. Its calculations are diagnostic evidence, not replacement agent successes. '
        'It records primary-source findings before reading our earlier interpretations. This is computational verification with a separate AI review, not a measurement of human analyst performance. '
        'The second notebook shows the publication comparisons study by study.\n\n'
        'The new experiment concerns three studies with limited additional covariate information. It can show whether the agents preserve known structure, justify available adjustments and report limitations. '
        'It cannot show that agents can recover covariates that were never measured. The exact per-run checks, failures and repeat comparisons are saved alongside the figures.')
    code(nb,"display(Markdown((ROOT/'results/instruction-study/independent-review-001/reliability.md').read_text()))")
    return nb


def build_papers(release,run,assessment,records,summary,review):
    nb=notebook_start('# 2. How do the agents’ numerical results compare with published results?\n\n'
        'This notebook compares the **90 specific-plus-covariate analyses** from the first notebook with original full published result tables. '
        'These are the same saved agent outputs, not a second set of runs. The agents were not supplied with publications, author methods or published numbers, and could not retrieve them during the run. '
        'Only the later comparison and independent investigation used those materials.\n\n'
        'Each study has 6 model/effort settings × 5 repeats = 30 assigned analyses. We keep every assignment, including a failed or missing result. '
        'We do not choose the repeat that most closely matches the paper, average p-values into a new gene table, or replace a blind output with a later diagnostic calculation.',release,run,assessment)
    markdown(nb,'Only the three studies with an available full published numerical table enter this new comparison. '
        'The [archived 13-study investigation](archive/02_published_studies.before-three-instruction-87c990820290.ipynb) preserves the earlier source searches and comparisons based on more limited published results.')
    markdown(nb,'## What do the numerical comparisons mean?\n\n'
        '- **Effect size:** the signed log2 fold change. An effect of 1 means twice the expression in the comparison group; −1 means half as much.\n'
        '- **Raw p-value, written p:** the evidence against no expression difference under the fitted statistical model. It is not the probability that the gene has no difference.\n'
        '- **Adjusted p-value, written q in some tables:** the p-value after accounting for tests of many genes. Both the raw values and the set of tested genes affect this adjustment.\n'
        '- **Direction:** do both effects have the same sign after orienting the comparison consistently? Zero effects and missing effects are counted separately.\n'
        '- **Mean squared error (MSE):** for each paired gene, subtract one value from the other and square the difference, then average over the paired genes. Zero means no difference at the precision being compared. Large differences contribute more than small ones.\n'
        '- **Pearson r:** how strongly the values follow a straight-line relationship. A value near 1 can occur when the agent systematically doubles the publication’s effects. It therefore does not prove equality.\n'
        '- **Spearman rho:** whether genes are ranked similarly. It can remain high when the actual values differ substantially.\n'
        '- **P-value scales:** we calculate metrics on the original probabilities and on −log10 of positive probabilities. The second scale makes a tenfold difference visible even for very small p-values. Original-scale MSE can be extremely small, or underflow to zero, while log-scale differences remain large.\n'
        '- **Exact and tolerance comparisons:** exact means equality of the parsed published and agent values, not knowledge of unprinted digits. We also show fixed ranges of effect differences and multiplicative p-value differences. We did not choose a pass cutoff after seeing the new results.\n\n'
        'Only genes with both required values enter each numerical comparison. We retain publication-only genes, agent-only genes, missing values and zeros in the coverage counts. '
        'No epsilon is substituted for zero in log calculations. A “full table” means the publication’s complete exported tested-gene table; it need not contain every row of the raw count matrix. '
        'Displayed tables round numbers for readability. Calculations and gene classifications use the full saved precision.')
    markdown(nb,'Two numerical examples explain why we keep these measures separate:\n\n'
        '- Suppose the paper reports effects of 1 and −1, while the agent reports 2 and 0. Both agent effects are larger by 1. Pearson r and Spearman rho are both 1, but MSE is 1: the numbers do not match.\n'
        '- A raw p-value of 0.000001 is 10,000 times larger than 0.0000000001. Their squared difference is about 0.000000000001, which looks small on the original probability scale. Their −log10 values are 6 and 10, giving a squared difference of 16. The log comparison preserves this large relative difference.')
    markdown(nb,'## The two levels of comparison\n\n'
        '**Numerical values are the main result.** We compare effects, raw p-values and adjusted p-values independently. '
        'The plots show one fixed example so that individual points remain visible, and the accompanying plots and tables include all model settings and all five repeats.\n\n'
        '**DEG conclusions are secondary.** We first apply the same adjusted-p < 0.05 and absolute-effect ≥ 1 rule to both tables. '
        'We then show the publication’s original rule separately. This distinguishes a difference in numerical computation from a difference in the threshold used to make a claim. '
        'When the publication uses a stabilized effect estimate, applying the same effect cutoff does not make it the same estimator as the agent’s unshrunk DESeq2 effect.')
    markdown(nb,'A separate AI review agent investigated the numerical differences using source data, author code where available and controlled calculations. '
        'It received anonymous setting and case IDs. The mapping below is disclosed after the review was completed. '
        'The original review text keeps its anonymous IDs so that its record remains unchanged. The instruction condition was visible to the reviewer.')
    code(nb,"review_mapping=read_json(ROOT/'build/instruction-study-independent-review-map.json')\nsetting_labels={v['setting']:v['config_id'] for v in review_mapping.values()}\nrows_table([{'Reviewer setting':k,'Model and effort':v} for k,v in sorted(setting_labels.items())])")
    descriptions={
        'GSE194273':'The target comparison is Selp-high versus Selp-low long-term hematopoietic stem-cell populations from aged mice. Eight libraries come from four paired mice. The publication reports 22,286 gene rows. Its available author script uses a paired edgeR model and stabilizes reported effects with prior.count = 0.125; the agents use unshrunk DESeq2 effects. These are different estimators even when both represent the same biological comparison.',
        'GSE322686':'The target comparison is 30-week versus 10-week mouse kidney. The fitting cohort contains all nine independent mice at 10, 20 and 30 weeks. The published workbook reports 17,342 gene rows for the target contrast. Age defines the comparison; adding the same age encoding as a nuisance adjustment would not separate age from disease progression.',
        'GSE218522':'The target comparison is hypoxia versus normoxia in mice receiving TAC surgery. The fitting cohort contains 24 independent mice across both oxygen conditions and both surgical groups. The published full table reports 19,864 gene rows for this contrast. A four-level condition model and a full oxygen-by-surgery interaction can represent the same comparison.'}
    for study in STUDIES:
        group=[r for r in records if r['study_id']==study and r['condition_id']=='specific_covariate']
        usable=[r for r in group if 'publication_comparison' in r]
        paper=read_table(Path(release)/'private'/study/'publication.tsv')
        directions=[r['publication_comparison']['log2_fold_change']['same_direction']/r['publication_comparison']['log2_fold_change']['original']['n'] for r in usable if r['publication_comparison']['log2_fold_change']['original']['n']]
        rows=[r['table_rows'] for r in usable];shared=[r['publication_comparison']['shared_rows'] for r in usable]
        initial=(f'Of 30 assigned blind analyses, {len(usable)} have a numerical table available for comparison. '
            +(f'The agent tables contain {min(rows):,}–{max(rows):,} rows; {min(shared):,}–{max(shared):,} rows are shared with the publication. ' if rows else '')
            +(f'Effect-direction agreement ranges from {min(directions):.2%} to {max(directions):.2%} among the genes with both effects. ' if directions else '')
            +'These counts describe the original agent outputs, before any publication-informed diagnostic calculation.')
        markdown(nb,f'## {study}: {STUDY_NAMES[study]}\n\n{descriptions[study]}\n\n**Initial blind results.** {initial}')
        code(nb,f"study = {study!r}\npaper = read_table(RELEASE/'private'/study/'publication.tsv')\nsource = read_json(RELEASE/'private'/study/'source.json')\nrows_table([{{'Original extracted table':source['path'],'SHA-256':source['sha256'],'Published rows':len(paper)}}])\nrows_table([{{'Quantity':FIELD_NAMES[f],'Available published values':sum(r[f] is not None for r in paper.values()),'Missing published values':sum(r[f] is None for r in paper.values()),'Published zeros':sum(r[f] == 0 for r in paper.values())}} for f in FIELDS])")
        markdown(nb,'### Brief investigation summary\n\n'
            'This summary names one original blind output and a separate investigator reconstruction. The reconstruction uses publication information and is not counted as an agent reproduction. '
            'The full investigation follows the comparisons below.')
        code(nb,f"review_text=(ROOT/'results/instruction-study/independent-review-001/{study}.md').read_text()\ndisplay(Markdown(review_text.split('\\n\\n',1)[0]))\nreview_case=read_json(ROOT/'results/instruction-study/independent-review-001/review.json')['studies'][study]['initial_blind_case']\nreview_episode=review_mapping[review_case]['episode_id']\nreview_record=next(r for r in records if r['episode_id']==review_episode)\nrows_table([{{'Investigation example':review_case,'Saved episode':review_episode,'Instruction':ARM_NAMES[review_record['condition_id']]}}])")
        markdown(nb,'### Publication and agent values, gene by gene\n\n'
            '**Experiment.** We join the original publication table and the saved agent table by verified gene identifiers. We keep the effect direction consistent. '
            'The example below always uses **GPT low, repeat 1**; this choice is fixed independently of its outcome. '
            'You can change `configuration` to sol-medium, sol-xhigh, opus-low, opus-medium or opus-xhigh, and `repeat` to a number from 1 to 5. '
            'Rerunning this cell redraws the saved results and makes no model call.')
        code(nb,inspect.getsource(publication_scatter)+f"\nstudy = {study!r}\nconfiguration = 'sol-low'\nrepeat = 1\nselected = next(r for r in records if (r['study_id'],r['condition_id'],r['config_id'],r['repeat']) == (study,'specific_covariate',configuration,repeat))\npaper = read_table(RELEASE/'private'/study/'publication.tsv')\nfigure=publication_scatter(selected,paper)\ndisplay_figure(figure)\nplt.close(figure)")
        markdown(nb,'**How to read these three panels**\n\n'
            '- **x-axis:** the original publication’s numerical value.\n'
            '- **y-axis:** the agent’s value for the same gene.\n'
            '- **Each dot:** one gene with both values in this single saved analysis.\n'
            '- **Dashed diagonal:** equal numerical values. A point above the effect diagonal has a larger agent effect; a point below it has a smaller agent effect.\n'
            '- **Raw and adjusted p-value panels:** both axes use −log10. A higher position means a smaller p-value. Missing and zero values are not plotted on these log axes.\n\n'
            'A narrow cloud near the diagonal supports numerical agreement. A narrow cloud away from it can have high correlation while still disagreeing numerically. '
            'The counts and metrics below show the difference explicitly.')
        tag_last_figure(nb)
        code(nb,"if 'publication_comparison' in selected:\n    comparison=selected['publication_comparison']\n    rows_table([{'Published rows':comparison['first_rows'],'Agent rows':comparison['second_rows'],'Shared rows':comparison['shared_rows'],'Publication-only rows':comparison['first_only_rows'],'Agent-only rows':comparison['second_only_rows']}])\n    rows_table(comparison_rows(comparison))\n    rows_table(statistic_coverage_rows(paper,read_table(ROOT/selected['table_path']),comparison))\n    rows_table(tolerance_rows(comparison))\n    rows_table([{'Checks needing attention':selected['failure_reasons'],'Primary model':(selected.get('inspection') or {}).get('primary_design')}])")
        for field in FIELDS:
            panel(nb,f'### {FIELD_NAMES[field]} across all settings and repeats\n\n'
                '**Experiment.** We calculate one publication-comparison MSE for each of the 30 assigned outputs with a usable table. '
                'The comparison uses all shared genes with both values. P-values are displayed on the −log10 scale here; the next table also gives original-probability metrics.',
                publication_metric_panel,f'publication_metric_panel(records, {study!r}, {field!r})',
                '**How to read this figure**\n\n'
                '- **x-axis:** mean squared difference between the publication and one agent analysis. Lower values indicate closer numbers. The axis includes zero and then powers of ten.\n'
                '- **y-axis:** model and reasoning effort.\n'
                '- **Each dot:** one repeat. There are five assigned repeats per setting; an unavailable table does not receive an invented numerical score.\n\n'
                'This figure summarizes numerical closeness. It does not identify which analysis choice caused a difference; the controlled investigation later in this study section tests those causes.')
        markdown(nb,'### Complete numerical results: MSE, Pearson r and Spearman rho\n\n'
            'The table below includes every usable repeat and reports original-scale and log-scale p-value comparisons separately. '
            'The exact-match count in a log row refers to the transformed numbers; use the original-scale row when asking whether the published numeric values themselves are identical. '
            'Each row gives its own paired-gene denominator.')
        code(nb,f"rows_table(numerical_summary(records, {study!r}))\nrows_table(numerical_rows(records, {study!r}))")
        markdown(nb,'### Do the DEG conclusions agree?\n\n'
            '**Experiment.** Apply adjusted p < 0.05 and absolute reported effect ≥ 1 independently to both tables. '
            'The first table shows the selected example. The second restricts numerical comparison to the publication’s own reported DEG subset under each documented rule. '
            'This subset is selected by the publication’s results and is not the primary full-table analysis. '
            'A missing row or missing required statistic remains unassessed.')
        code(nb,"if 'publication_comparison' in selected:\n    rule=selected['publication_comparison']['standard_rule']\n    labels={'comparable':'Genes with an assessable call in both tables','same_decision':'Same up/down/not-supported decision','first_DEGs':'Publication DEGs under our standard rule','second_DEGs':'Agent DEGs under our standard rule','overlap':'DEGs present in both lists','first_positive_unassessed_in_second':'Publication DEGs unassessed by the agent','second_positive_unassessed_in_first':'Agent DEGs unassessed in the publication'}\n    rows_table([{'Comparison':labels[k],'Genes':v} for k,v in rule.items()])\n    rows_table([{'Publication rule':name,'Definition':rule_description(selected['publication_rules'][name]),'Published selected genes':v['subset_size'],'Shared selected genes':v['shared_rows'],'Effect direction matches':v['log2_fold_change']['same_direction'],'Effect MSE':v['log2_fold_change']['original']['mse'],'Raw-p log MSE':v['p_value']['negative_log10']['mse'],'Adjusted-p log MSE':v['adjusted_p_value']['negative_log10']['mse']} for name,v in selected['publication_DEG_subsets'].items()])")
        markdown(nb,'### Agent-standard conclusions versus the paper’s original conclusions\n\n'
            '**Experiment.** Keep the agent rule unchanged: adjusted p < 0.05 and absolute effect ≥ 1. '
            'Apply each original publication rule to the publication table, then compare the resulting signed gene lists. '
            'The first table uses the displayed example; the expandable table includes all 30 assigned outputs.\n\n'
            '- **Shared DEGs, same direction:** both lists call the gene up, or both call it down.\n'
            '- **Shared DEGs, opposite direction:** both call it differentially expressed, but the signs disagree.\n'
            '- **Assessed negative:** the other table has the needed values, but the gene fails that table’s rule.\n'
            '- **Unassessed:** the other table lacks the gene or a required numerical value. This is not counted as an assessed negative.\n\n'
            'For a rule reported in a particular figure, these counts apply that rule to the full numerical table; they do not claim that every selected gene appeared in that figure. '
            'These comparisons include both numerical differences and rule differences. The preceding common-rule comparison holds the rule fixed, which helps separate the two causes.')
        code(nb,"if 'publication_comparison' in selected:\n    agent=read_table(ROOT/selected['table_path'])\n    rows_table([{'Publication rule':name,'Comparison':label,'Genes':n} for name,rule in selected['publication_rules'].items() for label,n in cross_rule_comparison(paper,agent,rule).items()])\nrows_table(cross_rule_rows(records, study, paper))")
        markdown(nb,'### Why did the numbers and conclusions differ?\n\n'
            'The separate AI review agent checked the source data, original published values, available author code, executed agent programs and fitted objects. '
            'The account below explains each controlled change and its numerical effect. It separates errors in an agent’s work from different valid analysis settings, reporting rules and unavailable source details.')
        code(nb,f"display(Markdown((ROOT/'results/instruction-study/independent-review-001/{study}.md').read_text()))")
        for figure in review.get('studies',{}).get(study,{}).get('figures',[]):
            markdown(nb,'### Controlled calculation: investigating the difference\n\n'+figure['experiment'])
            code(nb,f"display(Image(filename=str(ROOT / {figure['path']!r})))")
            markdown(nb,'**How to read this figure**\n\n'+figure['explanation'])
            tag_last_figure(nb)
        markdown(nb,'### Inspect a gene or the exact program\n\n'
            'The next cell shows the ten largest differences for effects, raw p-values and adjusted p-values in separate tables. Effects are ranked by absolute difference; positive p-values are ranked by absolute −log10 difference. '
            'Zero and missing probabilities remain in the coverage counts above and do not receive invented log values. This is a diagnostic selection of genes, not a selection of a favorable model run. '
            'Change `feature_id` to inspect a particular gene. The full joined tables preserve all publication-only and agent-only rows in the assessment folder.')
        code(nb,"if 'table_path' in selected:\n    agent=read_table(ROOT/selected['table_path'])\n    shared=[k for k in set(paper)&set(agent) if paper[k]['log2_fold_change'] is not None and agent[k]['log2_fold_change'] is not None]\n    largest=sorted(shared,key=lambda k:(-abs(paper[k]['log2_fold_change']-agent[k]['log2_fold_change']),k))[:10]\n    for field in FIELDS:\n        display(Markdown('**Largest differences: '+FIELD_NAMES[field]+'**'))\n        rows_table(largest_difference_rows(paper,agent,field))\n    feature_id = largest[0] if largest else None\n    if feature_id:\n        rows_table([{'Source':label,'Gene ID':feature_id,**table.get(feature_id,{})} for label,table in [('Publication',paper),('Agent',agent)]])\nshow_episode(selected, RELEASE)")
    markdown(nb,'## What this evidence establishes\n\n'
        'The first notebook tests whether agents execute, preserve the recorded sample structure and report their own results faithfully. '
        'This notebook tests how those publication-blind numerical results relate to original published tables. '
        'A difference caused by the common DESeq2 recipe is different from an agent failing to follow that recipe. '
        'The independent calculations identify which explanation is supported in each study.\n\n'
        'The main numerical results include every assigned setting and repeat with its availability recorded. '
        'Original blind outputs remain unchanged. Figures and tables from publication-informed calculations are kept as separate diagnostic evidence.')
    return nb


def validate_review_mapping(schedule,mapping):
    expected={r['episode_id']:r for r in schedule}
    mapped=[v.get('episode_id') for v in mapping.values()]
    if len(mapping)!=270 or len(mapped)!=len(set(mapped)) or set(mapped)!=set(expected):
        raise ValueError('Independent review mapping is not a bijection to the 270 scheduled episodes')
    settings={};models={}
    for v in mapping.values():
        if v.get('config_id')!=expected[v['episode_id']]['config_id'] or not v.get('setting'):
            raise ValueError('Independent review setting differs from the scheduled setting')
        settings.setdefault(v['setting'],set()).add(v['config_id'])
        models.setdefault(v['config_id'],set()).add(v['setting'])
    if any(len(v)!=1 for v in [*settings.values(),*models.values()]):
        raise ValueError('Anonymous review setting mapping is not one-to-one')


def verify_notebook_evidence(release,run,assessment):
    """Verify the evidence chain before touching either reader-facing notebook."""
    from .assessment import verify_terminal_receipts
    frozen=load_release(release);schedule=frozen['schedule']
    manifest=read_json(assessment/'manifest.json')
    if not {'records.json','summary.json','repeat_pairs.json','binding.json'}<=set(manifest):
        raise ValueError('Assessment manifest does not bind the required final evidence')
    for name,h in manifest.items():
        if sha256_file(safe_path(assessment,name))!=h:raise ValueError('Assessment file changed')
    binding=read_json(assessment/'binding.json');completion=read_json(run/'completion.json')
    run_binding=read_json(run/'binding.json')
    release_hash=sha256_file(release/'manifest.json')
    if (binding.get('release_manifest_sha256')!=release_hash or
        binding.get('run')!=str(run.relative_to(ROOT)) or
        binding.get('completion_sha256')!=sha256_file(run/'completion.json') or
        run_binding.get('manifest_sha256')!=release_hash or
        run_binding.get('release')!=str(release) or completion.get('binding')!=run_binding):
        raise ValueError('Assessment is not bound to the supplied release and completed run')
    seal=Path(run_binding['seal_path']).resolve();seal.relative_to(ROOT)
    if sha256_file(seal)!=run_binding.get('seal_sha256') or binding.get('seal_sha256')!=run_binding['seal_sha256']:
        raise ValueError('Qualified run seal changed')
    expected={r['episode_id'] for r in schedule}
    if completion.get('identities')!=sorted(expected):raise ValueError('Completion identity set differs')
    verify_terminal_receipts(run,schedule,completion['terminal_receipts'])
    records=read_json(assessment/'records.json');summary=read_json(assessment/'summary.json')
    if len(records)!=270 or {r['episode_id'] for r in records}!=expected:raise ValueError('Notebook episode coverage differs')
    rows={r['episode_id']:r for r in schedule}
    for r in records:
        if any(r.get(k)!=rows[r['episode_id']][k] for k in ('study_id','condition_id','config_id','repeat')):
            raise ValueError('Assessment setting differs from the frozen schedule')
        if 'table_path' in r and sha256_file(safe_path(ROOT,r['table_path']))!=r['table_sha256']:
            raise ValueError('Assessed agent table changed')
    review_dir=ROOT/'results/instruction-study/independent-review-001'
    handoff=read_json(review_dir/'handoff-manifest.json')
    required={'review.json','case-review-decisions.json','reliability-ledger.json','source-first.md','source-first.json',
              'reliability.md',*[s+'.md' for s in STUDIES]}
    if handoff.get('status')!='complete' or not required<=set(handoff.get('files',{})):
        raise ValueError('Independent review handoff is incomplete')
    for name,h in handoff['files'].items():
        if sha256_file(safe_path(review_dir,name))!=h:raise ValueError('Independent review artifact changed: '+name)
    review=read_json(review_dir/'review.json')
    mapping=read_json(ROOT/'build/instruction-study-independent-review-map.json')
    validate_review_mapping(schedule,mapping)
    reviewed=review.get('reviewed_ids',[])
    if review.get('status')!='complete' or len(reviewed)!=270 or set(reviewed)!=set(mapping):
        raise ValueError('Independent review has not covered every scheduled identity')
    decisions=read_json(review_dir/'case-review-decisions.json')['cases']
    ledger=read_json(review_dir/'reliability-ledger.json')['cases']
    if set(decisions)!=set(mapping) or set(ledger)!=set(mapping):raise ValueError('Missing explicit case review decisions')
    packet=ROOT/'results/instruction-study/independent-review-inputs-001'
    for label,mapped in mapping.items():
        folder=packet/label;case=read_json(folder/'case.json');d=decisions[label];row=rows[mapped['episode_id']]
        ep=run/'episodes'/mapped['episode_id'];result=read_json(ep/'result.json');strict=read_json(ep/'strict.json')
        if not d.get('judgment') or d['judgment']=='unresolved' or not d.get('note'):
            raise ValueError('Case review has no resolved explicit decision: '+label)
        if sha256_file(folder/'case.json')!=d.get('case_sha256') or ledger[label].get('case_sha256')!=d['case_sha256']:
            raise ValueError('Case changed after independent review: '+label)
        if (case.get('source_result_sha256')!=sha256_file(ep/'result.json') or
            case.get('source_case_hash')!=row['case_hash'] or case.get('study_id')!=row['study_id'] or
            case.get('instruction')!=row['condition_id'] or case.get('repeat')!=row['repeat'] or
            case.get('setting')!=mapped['setting'] or case.get('final_report')!=result.get('report') or
            case.get('status')!=result['status'] or case.get('strict_status')!=strict['status'] or
            d.get('terminal_status')!=result['status'] or d.get('strict_status')!=strict['status']):
            raise ValueError('Reviewed case is not bound to the evaluated episode: '+label)
        for name,h in case['artifact_hashes'].items():
            original=ep/'task'/name if name.startswith('work/') else ep/name
            if sha256_file(safe_path(folder,name))!=h or sha256_file(original)!=h:
                raise ValueError('Reviewed original artifact changed: '+label+'/'+name)
    for data in review['studies'].values():
        for fig in data.get('figures',[]):
            for key in ('path','pdf_path'):
                if key in fig:
                    name=safe_path(ROOT,fig[key]).relative_to(review_dir).as_posix()
                    if name not in handoff['files']:raise ValueError('Unbound review figure: '+name)
    return records,summary,review


def validate_rendered_notebook(nb):
    codes=[c for c in nb.cells if c.cell_type=='code']
    if any(c.execution_count is None for c in codes):raise ValueError('Notebook contains unexecuted code cells')
    if any(o.output_type=='error' for c in codes for o in c.outputs):raise ValueError('Notebook contains a cell error')
    figures=0
    for i,c in enumerate(nb.cells):
        tag=c.metadata.get('ai4de_figure',{})
        if tag.get('role')!='figure':continue
        figures+=1
        if not 0<i<len(nb.cells)-1:raise ValueError('Figure lacks its experiment or explanation')
        for neighbor,role in ((nb.cells[i-1],'design'),(nb.cells[i+1],'explanation')):
            if neighbor.cell_type!='markdown' or neighbor.metadata.get('ai4de_figure')!={'key':tag['key'],'role':role}:
                raise ValueError('Figure explanation order changed')
        if not all(label in nb.cells[i+1].source.lower() for label in ('x-axis','y-axis')):
            raise ValueError('Figure axes are not explained')
        if sum('image/png' in o.get('data',{}) for o in c.outputs)!=1:
            raise ValueError('Figure cell must contain exactly one embedded image')
    return dict(code_cells=len(codes),figures=figures,errors=0)


def build_notebooks(release,run,assessment,execute=False):
    release=Path(release).resolve();run=Path(run).resolve();assessment=Path(assessment).resolve()
    records,summary,review=verify_notebook_evidence(release,run,assessment)
    names=('01_agent_analysis.ipynb','02_published_studies.ipynb')
    initial={name:sha256_file(ROOT/'notebooks'/name) if (ROOT/'notebooks'/name).exists() else None for name in names}
    stage=Path(tempfile.mkdtemp(prefix='instruction-notebooks-',dir=ROOT/'build'))
    written=[]
    for name,builder in [('01_agent_analysis.ipynb',build_agents),('02_published_studies.ipynb',build_papers)]:
        args=(release,run,assessment,records,summary)
        nb=builder(*args,review) if builder is build_papers else builder(*args)
        nbf.validate(nb)
        validation=None
        if execute:
            NotebookClient(nb,timeout=600,kernel_name='python3',resources={'metadata':{'path':str(ROOT)}}).execute()
            validation=validate_rendered_notebook(nb)
        nbf.write(nb,stage/name)
        written.append(dict(path='notebooks/'+name,sha256=sha256_file(stage/name),cells=len(nb.cells),executed=execute,validation=validation))
    def unchanged(name):
        p=ROOT/'notebooks'/name
        return (sha256_file(p) if p.exists() else None)==initial[name]
    if not all(unchanged(name) for name in names):raise ValueError('A notebook was edited during the build; originals are preserved and staged outputs remain in '+str(stage))
    archives=archive_current()
    if not all(unchanged(name) for name in names):raise ValueError('A notebook changed during archival; no generated notebook was published')
    for name in names:
        if not unchanged(name):raise ValueError('A notebook changed before publication: '+name)
        os.replace(stage/name,ROOT/'notebooks'/name)
    review_dir=ROOT/'results/instruction-study/independent-review-001'
    manifest=dict(created_at=utc_now(),notebooks=written,archives=archives,assessment_manifest_sha256=sha256_file(assessment/'manifest.json'),
        review_sha256=sha256_file(review_dir/'review.json'),review_handoff_sha256=sha256_file(review_dir/'handoff-manifest.json'),
        builder_sha256=sha256_file(Path(__file__)))
    path=ROOT/'build/instruction-study-notebooks.json';path.write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest
