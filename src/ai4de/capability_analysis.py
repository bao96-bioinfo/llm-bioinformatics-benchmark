"""Study-weighted capability endpoints, with explicit missingness and paired guidance effects."""
from collections import defaultdict
from statistics import mean, median

from .analysis import cohort, domain_mean, study_interval
from .capability_scoring import ENDPOINTS
from .scoring import EXECUTION_HOLDS


def summarize_capability(schedule, scores):
    scheduled={r['episode_id']:r for r in schedule};observed={r['episode_id']:r for r in scores}
    if len(scheduled)!=len(schedule) or len(observed)!=len(scores):
        raise ValueError('Duplicate schedule/score episode IDs')
    configurations={}
    for row in schedule:
        display=row['configuration_display']
        if display['id']!=row['config_id'] or display['id'] in configurations and configurations[display['id']]!=display:
            raise ValueError('Conflicting configuration metadata')
        configurations[display['id']]=display
    for eid,score in observed.items():
        if eid not in scheduled or any(score.get(k)!=scheduled[eid][k] for k in ('case_hash','protocol_hash')):
            raise ValueError('Unscheduled or stale score')
        if score.get('data_kind')!='observed_study' or score.get('assessment_basis')!='computational_protocol':
            raise ValueError('Only the declared observed-study computational endpoints may enter this summary')
        if any(score.get(k) is not None and type(score[k]) is not bool for k in ENDPOINTS):
            raise ValueError('Endpoint must be boolean or unresolved')
    groups=defaultdict(list)
    for row in schedule:
        groups[(cohort(row['role']),row['study_id'],row['domain'],row['condition_id'],row['config_id'])].append(row)
    metrics=[];paper=[]
    for key,rows in groups.items():
        present=[observed[r['episode_id']] for r in rows if r['episode_id'] in observed]
        times=[s['elapsed_seconds'] for s in present if s.get('elapsed_seconds') is not None]
        item=dict(zip(('cohort','study_id','domain','condition_id','config_id'),key))|{
            'n_scheduled':len(rows),'n_attempted':len(present),'n_missing':len(rows)-len(present),
            'n_execution_holds':sum(s['status'] in EXECUTION_HOLDS for s in present),
            'median_elapsed_seconds':median(times) if times else None}
        for endpoint in ENDPOINTS:
            values=[s[endpoint] for s in present if s.get(endpoint) is not None]
            item[endpoint]=mean(values) if len(values)==len(rows) else None
        metrics.append(item)
        for s in present:
            if s.get('paper_comparison'):
                paper.append({k:item[k] for k in ('cohort','study_id','domain','condition_id','config_id')}|
                    {'episode_id':s['episode_id'],**s['paper_comparison']})
    aggregated=defaultdict(list)
    for item in metrics:aggregated[(item['cohort'],item['condition_id'],item['config_id'])].append(item)
    estimates=[]
    for key,items in sorted(aggregated.items()):
        for endpoint in ENDPOINTS:
            points=[{'study_id':m['study_id'],'domain':m['domain'],'value':m[endpoint]} for m in items if m[endpoint] is not None]
            complete=len(points)==len(items)
            estimates.append(dict(zip(('cohort','condition_id','config_id'),key))|{
                'endpoint':endpoint,'n_studies':len(items),'n_complete_studies':len(points),
                'mean':domain_mean(points) if complete else None,
                'ci':study_interval(points,seed=20261028) if complete and key[0]=='new_studies' else None,
                'study_points':points})
    blocks=defaultdict(dict)
    for row in schedule:
        key=(cohort(row['role']),row['config_id'],row['study_id'],row['domain'],row['repeat'])
        if row['condition_id'] in blocks[key]:raise ValueError('Duplicate condition within repeat block')
        blocks[key][row['condition_id']]=row
    effects=[]
    for endpoint in ENDPOINTS:
        by_config=defaultdict(list)
        for key,pair in blocks.items():
            if set(pair)!={'ordinary','specific'}:raise ValueError('Instruction comparison lacks its matched condition')
            a,b=(observed.get(pair[c]['episode_id']) for c in ('specific','ordinary'))
            value=float(a[endpoint])-float(b[endpoint]) if a and b and a.get(endpoint) is not None and b.get(endpoint) is not None else None
            by_config[key[:2]].append({'study_id':key[2],'domain':key[3],'value':value})
        for key,values in sorted(by_config.items()):
            by_study=defaultdict(list)
            for v in values:by_study[(v['study_id'],v['domain'])].append(v['value'])
            points=[{'study_id':sid,'domain':domain,'value':mean(v)} for (sid,domain),v in by_study.items() if all(x is not None for x in v)]
            complete=len(points)==len(by_study)
            effects.append({'cohort':key[0],'config_id':key[1],'endpoint':endpoint,
                'n_pairs':len(values),'n_resolved_pairs':sum(v['value'] is not None for v in values),
                'study_points':points,'mean_difference':domain_mean(points) if complete else None,
                'ci':study_interval(points,seed=20261028) if complete and key[0]=='new_studies' else None})
    return {'schema_version':1,'purpose':'agentic_de_capability','n_scheduled':len(schedule),'n_attempted':len(scores),
        'n_missing':len(schedule)-len(scores),'n_execution_holds':sum(s['status'] in EXECUTION_HOLDS for s in scores),
        'configurations':sorted(configurations.values(),key=lambda c:(c['order'],c['id'])),
        'study_metrics':metrics,'estimates':estimates,'instruction_effects':effects,'paper_comparisons':paper,
        'weighting':'Equal studies within domain, then equal domains; Wenric separate.',
        'scope':'Computational conformance and structured-report checks, not independent human adjudication or unrestricted scientific validity.',
        'missingness':'Missing runs or execution holds suppress final aggregate estimates; no best-attempt selection.'}
