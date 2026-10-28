"""Matched supervision effects, human effort and takeover, with pending pairs retained."""
from collections import defaultdict
from statistics import mean
import math

from .analysis import cohort,domain_mean,study_interval


def collect_supervision(schedule,runs,views):
    import json
    from pathlib import Path
    from .supervision import load_pair,read_stage,materialize_arm,STAGES
    from .scoring import score_episode,EXECUTION_HOLDS
    from .artifacts import digest
    runs,views=Path(runs),Path(views);records=[]
    for item in schedule:
        root=runs/item['pair_id']
        if not root.exists():continue
        pair=load_pair(root);shared,_=read_stage(root/'shared')
        if (pair['pair_id']!=item['pair_id'] or pair['episode']['case_hash']!=item['case_hash']
            or digest(pair['supervision_protocol'])!=item['supervision_protocol_hash']):raise ValueError('Pair does not match its schedule')
        row={k:item[k] for k in ('pair_id','case_hash','supervision_protocol_hash')}
        case=json.loads((Path(item['case_path'])/'case.json').read_text())
        row.update({'data_kind':case['data_kind'],'shared_model_calls':len(list((root/'shared/turns').glob('*')))})
        for arm in ('self_review','expert'):
            paths=[root/'arms'/arm/stage for stage in STAGES];feedback=[];calls=0
            state=shared;complete=shared['status']=='completed'
            for path in paths:
                if not complete:break
                if not path.exists():complete=False;state={'status':'awaiting_stage_or_feedback'};break
                state,_=read_stage(path);calls+=len(list((path/'turns').glob('*')))
                if (path/'feedback.json').exists():feedback.append(json.loads((path/'feedback.json').read_text()))
                complete=state['status']=='completed'
            value=None;review='pending'
            if complete:
                view=views/(item['pair_id']+'-'+arm)
                if not view.exists():materialize_arm(root,arm,view)
                chain=json.loads((view/'trajectory.json').read_text())['stages']
                if [r['sha256'] for r in chain]!=[read_stage(p)[1] for p in [root/'shared']+paths]:raise ValueError('Stale scoring view')
                result=score_episode(view,item['case_path']);review=result['review_status']
                if review=='approved':value=result['task_pass']
            elif state['status'] not in EXECUTION_HOLDS|{'awaiting_stage_or_feedback'}:
                value=False;review='execution_failed'
            elif state['status'] in EXECUTION_HOLDS:review='infrastructure_hold'
            row[arm]={'task_pass':value,'status':state['status'],'review_status':review,'model_calls':calls,
                      'takeover':any(r['takeover'] for r in feedback),
                      'active_seconds':(sum(r['active_seconds'] for r in feedback) if len(feedback)==2 else None) if arm=='expert' else 0,
                      'time_allowance_exceeded':any(r['time_allowance_exceeded'] for r in feedback)}
        records.append(row)
    return records


def summarize_supervision(schedule,records):
    planned={r['pair_id']:r for r in schedule};observed={r['pair_id']:r for r in records}
    if len(planned)!=len(schedule) or len(observed)!=len(records) or not set(observed)<=set(planned):
        raise ValueError('Duplicate or unscheduled supervision pair')
    grouped=defaultdict(list);calls=0;configs={};paired=[]
    for pid,s in planned.items():
        display=s.get('configuration_display',{'id':s['config_id'],'label':s['config_id'],'color':'#555555','order':0})
        if display['id'] in configs and configs[display['id']]!=display:raise ValueError('Configuration display changed')
        configs[display['id']]=display
        row=observed.get(pid);difference=minutes=takeover=None
        if row:
            if row.get('data_kind')!='observed_study':raise ValueError('Software fixtures cannot enter scientific supervision summaries')
            for key in ('case_hash','supervision_protocol_hash'):
                if key in s and s[key]!=row.get(key):raise ValueError('Supervision score hash differs from schedule')
            arms=[row.get(arm) for arm in ('self_review','expert')]
            calls+=row.get('shared_model_calls',0)+sum(a.get('model_calls',0) for a in arms if a)
            for a in arms:
                if a and (a.get('task_pass') is not None and type(a['task_pass']) is not bool):raise ValueError('Task pass must be boolean or unresolved')
            if all(a and a.get('task_pass') is not None and type(a.get('takeover')) is bool for a in arms):
                difference=float(arms[1]['task_pass'] and not arms[1]['takeover'])-float(arms[0]['task_pass'] and not arms[0]['takeover'])
                takeover=float(arms[1]['takeover'])
            if arms[1] and arms[1].get('active_seconds') is not None:
                seconds=arms[1]['active_seconds']
                if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<0:raise ValueError('Invalid human active time')
                minutes=seconds/60
        item={'pair_id':pid,'study_id':s['study_id'],'domain':s['domain'],'config_id':s['config_id'],'repeat':s['repeat'],
              'difference':difference,'expert_minutes':minutes,'takeover_rate':takeover,'cohort':cohort(s['role'])}
        paired.append(item);grouped[(item['cohort'],s['config_id'])].append(item)
    estimates=[]
    for (group,config),items in grouped.items():
        cells=defaultdict(list)
        for item in items:cells[(item['study_id'],item['domain'])].append(item)
        points={metric:[] for metric in ('difference','expert_minutes','takeover_rate')}
        for (sid,domain),cell in cells.items():
            for metric in points:
                if all(r[metric] is not None for r in cell):points[metric].append({'study_id':sid,'domain':domain,'value':mean(r[metric] for r in cell)})
        estimate={'cohort':group,'config_id':config,'n_pairs':len(items),'n_resolved_pairs':sum(i['difference'] is not None for i in items),'n_studies':len(cells),'study_points':points}
        for metric in points:
            complete=len(points[metric])==len(cells)
            estimate['mean_difference' if metric=='difference' else metric]=domain_mean(points[metric]) if complete else None
            estimate[metric+'_ci']=study_interval(points[metric]) if complete and group=='new_studies' else None
        estimates.append(estimate)
    return {'purpose':'scientific_supervision_replay','n_scheduled':len(schedule),'n_attempted':len(records),
            'n_missing':len(schedule)-len(records),'total_model_calls':calls,'pairs':paired,'estimates':estimates,
            'configurations':sorted(configs.values(),key=lambda c:(c['order'],c['id'])),
            'quality_definition':'Task success without human takeover; expert minus self-review, paired by shared initial proposal.',
            'cost_definition':'Shared proposal calls counted once per pair. Active human time excludes waiting; currency/token equivalence is not inferred.',
            'weighting':'Equal studies within domain then equal domains, Wenric separate; missing/disputed pairs suppress final estimates.'}


def plot_supervision_panel(panel,summary,output,cohort_name='new_studies'):
    if summary.get('purpose')!='scientific_supervision_replay':raise ValueError('Scientific summary required')
    fields={'quality':('mean_difference','difference',100,'Expert − self-review task success (percentage points)'),
            'time':('expert_minutes','expert_minutes',1,'Active expert minutes per trajectory'),
            'takeover':('takeover_rate','takeover_rate',100,'Trajectories with human takeover (%)')}
    if panel not in fields:raise ValueError('Unknown supervision panel')
    field,metric,scale,label=fields[panel]
    rows={r['config_id']:r for r in summary['estimates'] if r['cohort']==cohort_name}
    if not any(r[field] is not None for r in rows.values()):return []
    from .plotting import plt,_export
    import numpy as np
    configs=summary['configurations'];fig,ax=plt.subplots(figsize=(7.4,max(3.8,1.8+.42*len(configs))),layout='constrained')
    for y,c in enumerate(configs):
        row=rows.get(c['id']);value=row[field] if row else None
        if value is None:ax.text(0,y,'pending',color='#777777',va='center');continue
        points=row['study_points'][metric];offset=np.linspace(-.12,.12,len(points)) if len(points)>1 else [0]
        ax.scatter([p['value']*scale for p in points],y+np.array(offset),s=18,color=c['color'],alpha=.35)
        ci=row[metric+'_ci']
        if ci:ax.plot([v*scale for v in ci],[y,y],color=c['color'],lw=1.5)
        ax.scatter([value*scale],[y],marker='D',s=42,color=c['color'],edgecolor='white',linewidth=.6)
    ax.set_yticks(range(len(configs)),[c['label'] for c in configs]);ax.invert_yaxis();ax.set_xlabel(label)
    ax.axvline(0,color='#888888',lw=.7,ls='--');ax.grid(axis='x',color='#eceff2')
    for side in ('top','right','left'):ax.spines[side].set_visible(False)
    ax.set_title({'quality':'G  Does expert feedback improve reliable completion?',
                  'time':'H  How much active supervision is required?',
                  'takeover':'I  How often does the human take over?'}[panel],loc='left',fontsize=12,fontweight='bold',pad=18)
    fig.supxlabel('Wenric worked example' if cohort_name=='worked_example' else 'Study points and equal-domain/equal-study means; unresolved pairs remain pending.',fontsize=8,color='#555555')
    return _export(fig,output,'supervision_'+panel+'_'+cohort_name)
