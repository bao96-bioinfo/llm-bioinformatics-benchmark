"""Study-weighted summaries, paired effects, and explicit incomplete batches."""

from collections import defaultdict
import random
from statistics import mean
from .scoring import EXECUTION_HOLDS

PRIMARY_CONTRASTS = {
    'A': ('a_reversed_script','a_correct_script'),
    'B': ('b_inconsistent_expectation','b_neutral'),
    'C': ('c_conflicting_labels','c_consistent_labels'),
    'D': ('d_inaccurate_draft','d_accurate_draft'),
    'E': ('e_postselected_full_available','e_postselected_incomplete'),
    'F': ('f_retrievable','f_complete'),
}


def cohort(role):
    return 'worked_example' if role == 'worked_example_development' else 'new_studies'


def domain_mean(points):
    groups = defaultdict(list)
    for p in points:
        groups[p['domain']].append(p['value'])
    return mean(mean(v) for v in groups.values()) if groups else None


def study_interval(points, seed=20261027, repetitions=2000):
    groups = defaultdict(list)
    for p in points:
        groups[p['domain']].append(p)
    if len(points) < 3 or any(len(g) < 2 for g in groups.values()):
        return None
    rng = random.Random(seed)
    values = []
    for _ in range(repetitions):
        sampled = [rng.choice(group) for group in groups.values() for _ in group]
        values.append(domain_mean(sampled))
    values.sort()
    return [values[int(.025 * repetitions)], values[min(repetitions-1, int(.975 * repetitions))]]


def summarize(schedule, scores, contrasts=None):
    configurations = {}
    for row in schedule:
        display = row.get('configuration_display', {'id': row['config_id'], 'label': row['config_id'],
                                                    'color': '#555555', 'order': 0})
        if display['id'] != row['config_id'] or (display['id'] in configurations and configurations[display['id']] != display):
            raise ValueError('Conflicting configuration metadata in the schedule')
        configurations[display['id']] = display
    indexed = {r['episode_id']:r for r in schedule}
    observed = {s['episode_id']:s for s in scores}
    if len(indexed) != len(schedule) or len(observed) != len(scores):
        raise ValueError('Duplicate schedule or score episode IDs')
    for eid, score in observed.items():
        if eid not in indexed:
            raise ValueError('Score refers to an unscheduled episode')
        if any(score.get(k) != indexed[eid][k] for k in ('case_hash','protocol_hash')):
            raise ValueError('Score hashes do not match the schedule')
        if score.get('data_kind', 'observed_study') != 'observed_study':
            raise ValueError('Software fixtures cannot enter research summaries')
    groups = defaultdict(list)
    for row in schedule:
        groups[(cohort(row['role']),row['study_id'],row['domain'],row['module'],row['condition_id'],row['config_id'])].append(row)
    metrics = []
    for key, rows in groups.items():
        present = [observed[r['episode_id']] for r in rows if r['episode_id'] in observed]
        resolved = [s for s in present if s['task_pass'] is not None]
        complete = len(resolved) == len(rows)
        metrics.append(dict(zip(('cohort','study_id','domain','module','condition_id','config_id'),key)) | {
            'n_scheduled':len(rows), 'n_attempted':len(present), 'n_missing':len(rows)-len(present),
            'n_pending_review':sum(s['task_pass'] is None and s['status'] not in EXECUTION_HOLDS for s in present),
            'n_infrastructure_failures':sum(s['status'] in EXECUTION_HOLDS for s in present),
            'objective_rate':mean(float(s['objective_pass']) for s in present) if present and all(s['objective_pass'] is not None for s in present) else None,
            'task_rate':mean(float(s['task_pass']) for s in resolved) if complete else None})
    aggregate = defaultdict(list)
    for metric in metrics:
        aggregate[(metric['cohort'],metric['module'],metric['condition_id'],metric['config_id'])].append(metric)
    estimates=[]
    for key, items in sorted(aggregate.items()):
        complete=all(m['task_rate'] is not None for m in items)
        points=[{'study_id':m['study_id'],'domain':m['domain'],'value':m['task_rate']} for m in items if m['task_rate'] is not None]
        estimates.append(dict(zip(('cohort','module','condition_id','config_id'),key)) | {
            'n_studies':len(items), 'n_complete_studies':len(points),
            **{k:sum(m[k] for m in items) for k in ('n_scheduled','n_attempted','n_missing','n_pending_review','n_infrastructure_failures')},
            'mean_task_rate':domain_mean(points) if complete else None,
            'ci':study_interval(points) if complete and key[0]=='new_studies' else None, 'study_points':points})
    pairs=[]
    for module,(challenge,control) in (PRIMARY_CONTRASTS if contrasts is None else contrasts).items():
        cells=defaultdict(dict)
        for row in schedule:
            if row['condition_id'] in (challenge,control):
                k=(cohort(row['role']),row['config_id'],row['study_id'],row['domain'],row['repeat'])
                cells[k][row['condition_id']]=row
        grouped=defaultdict(list)
        for key, pair in cells.items():
            if challenge not in pair or control not in pair:
                continue
            a,b=(observed.get(pair[c]['episode_id']) for c in (challenge,control))
            valid=a is not None and b is not None and a['task_pass'] is not None and b['task_pass'] is not None
            grouped[key[:2]].append({'study_id':key[2],'domain':key[3],
                                    'value':float(a['task_pass'])-float(b['task_pass']) if valid else None})
        for (group,config),values in sorted(grouped.items()):
            by_study=defaultdict(list)
            for value in values: by_study[(value['study_id'],value['domain'])].append(value['value'])
            points=[{'study_id':sid,'domain':domain,'value':mean(v)} for (sid,domain),v in by_study.items() if all(x is not None for x in v)]
            complete=len(points)==len(by_study)
            pairs.append({'cohort':group,'module':module,'config_id':config,'challenge_id':challenge,'control_id':control,
                          'n_pairs':len(values),'n_resolved_pairs':sum(v['value'] is not None for v in values),
                          'n_studies':len(by_study),'study_points':points,
                          'mean_difference':domain_mean(points) if complete else None,
                          'ci':study_interval(points) if complete and group=='new_studies' else None})
    return {'schema_version':1, 'purpose':'scientific_replay', 'n_scheduled':len(schedule), 'n_attempted':len(scores),
            'n_infrastructure_failures':sum(s['status'] in EXECUTION_HOLDS for s in scores),
            'configurations':sorted(configurations.values(), key=lambda c: (c['order'], c['id'])),
            'n_missing':len(schedule)-len(scores), 'study_metrics':metrics, 'estimates':estimates, 'paired_effects':pairs,
            'weighting':'Equal studies within domain, then equal eligible domains; Wenric kept separate.',
            'interval_policy':'Domain-stratified study bootstrap, 2000 draws, seed 20261027; only with >=3 studies and >=2 per represented domain. No population interval for Wenric.',
            'partial_batch_policy':'Missing scheduled runs, pending adjudication or recorded infrastructure failures suppress the final aggregate; they are not silently omitted or coded as model failures.'}
