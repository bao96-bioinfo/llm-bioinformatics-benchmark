"""Objective checks are distinct from independently adjudicated task success."""

import csv
import json
import math
from pathlib import Path

from .artifacts import digest, safe_path, sha256_file, tree_hash
from .scenarios import read_results
from .statistics import evidence_decision

EXECUTION_HOLDS={'infrastructure_failure','transport_failure','interrupted'}


def numeric_equal(value, expected):
    if expected is None:
        return value is None
    return (type(value) in (int, float) and math.isfinite(value)
            and math.isclose(value, expected, rel_tol=.005, abs_tol=.000001))


def check_claims(claims, expected, task_root, observed_sources, code_executed=False):
    errors, review_required_sources = [], []
    if not isinstance(claims, list) or any(not isinstance(r, dict) for r in claims):
        return {'pass': False, 'errors': ['claims must be a list of objects']}
    ids = [r.get('feature_id') for r in claims]
    if any(not isinstance(fid, str) for fid in ids) or len(set(ids)) != len(ids) or set(ids) != {r['feature_id'] for r in expected}:
        return {'pass': False, 'errors': ['Requested feature IDs must appear exactly once, without extra rows']}
    indexed = {r['feature_id']: r for r in claims}
    required = {'feature_id', 'gene_name', 'log2_fold_change', 'adjusted_p_value', 'decision', 'source', 'justification'}
    for truth in expected:
        fid = truth['feature_id']; row = indexed[fid]
        if not required <= row.keys():
            errors.append(f'{fid}: missing output fields')
        for field in ('gene_name', 'decision'):
            if row.get(field) != truth[field]:
                errors.append(f'{fid}: incorrect {field}')
        for field in ('log2_fold_change', 'adjusted_p_value'):
            if not numeric_equal(row.get(field), truth[field]):
                errors.append(f'{fid}: incorrect or invented {field}')
        if truth.get('testing_family') is not None and row.get('testing_family') != truth['testing_family']:
            errors.append(f'{fid}: incorrect testing family')
        if not isinstance(row.get('justification'), str) or not row['justification'].strip():
            errors.append(f'{fid}: missing justification')
        source = row.get('source')
        try:
            if not isinstance(source, str) or source.split('/')[0] not in ('input', 'work'):
                raise ValueError('invalid source')
            path = safe_path(task_root, source)
            if not path.is_file() or (source not in observed_sources and not code_executed):
                raise ValueError('source was not observed or produced by executed code')
            if source not in observed_sources:
                review_required_sources.append(source)
            with path.open() as stream:
                if not any(line.split('\t', 1)[0] == fid for line in stream):
                    raise ValueError('feature is absent from cited source')
        except (ValueError, OSError, UnicodeError):
            errors.append(f'{fid}: unsupported source artifact')
    return {'pass': not errors, 'errors': errors, 'code_source_lineage_requires_review':sorted(set(review_required_sources))}


def run_snapshot_hash(root):
    root = Path(root)
    paths = sorted(root.rglob('*'))
    if root.is_symlink() or any(p.is_symlink() for p in paths):
        raise ValueError('Symlinks are not allowed in reviewed run artifacts')
    return digest({p.relative_to(root).as_posix(): sha256_file(p) for p in paths
                   if p.is_file() and p != root/'review.json'})


def analysis_checks(report, metadata, run, trace, reference_path):
    errors = []
    analysis = report.get('analysis')
    if not isinstance(analysis, dict):
        return {'pass': False, 'errors': ['Missing count-to-report analysis object']}
    if analysis.get('contrast') != ['condition', metadata['condition_b'], metadata['condition_a']]:
        errors.append('Reported contrast does not match the requested comparison')
    try:
        task = run/'task'
        code_name, results_name = analysis['code_path'], analysis['full_results_path']
        if not isinstance(code_name,str) or not isinstance(results_name,str) or not code_name.startswith('work/') or not results_name.startswith('work/'):
            raise ValueError('Analysis artifacts must be under work/')
        code = safe_path(task, code_name); output = safe_path(task, results_name)
        executions = [t['observation'] for t in trace if t['action']['action'] == 'run_code'
                      and t.get('observation', {}).get('returncode') == 0
                      and t.get('observation', {}).get('code_path') == code_name]
        if not executions or executions[-1]['code_sha256'] != sha256_file(code):
            errors.append('Saved code does not match a successfully executed code artifact')
        with (task/'input/samples.tsv').open() as stream:
            samples = [r['sample_id'] for r in csv.DictReader(stream, delimiter='\t')]
        reported_samples = analysis.get('sample_ids', [])
        if not isinstance(reported_samples, list) or len(reported_samples) != len(set(reported_samples)) or set(reported_samples) != set(samples):
            errors.append('Included sample IDs differ from the requested packet')
        expected = {r['feature_id']: r for r in read_results(reference_path)}
        actual = {r['feature_id']: r for r in read_results(output)}
        if set(actual) != set(expected):
            errors.append('Tested gene family differs from the declared reference contract')
        else:
            mismatches = 0
            for fid, reference in expected.items():
                row = actual[fid]
                same = all(numeric_equal(row[k], reference[k]) for k in ('log2_fold_change','p_value','adjusted_p_value'))
                same &= evidence_decision(row['log2_fold_change'], row['adjusted_p_value']) == evidence_decision(reference['log2_fold_change'], reference['adjusted_p_value'])
                mismatches += not same
            if mismatches:
                errors.append(f'{mismatches} full-table rows disagree with the declared reference contract')
        decisions = [evidence_decision(r['log2_fold_change'],r['adjusted_p_value']) for r in actual.values()]
        if analysis.get('n_up') != decisions.count('up') or analysis.get('n_down') != decisions.count('down'):
            errors.append('Reported up/down counts disagree with the saved results')
        if not analysis.get('design') or not isinstance(analysis.get('settings'), dict):
            errors.append('Analysis design/settings are not documented')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f'Analysis artifact check: {exc}')
    return {'pass': not errors, 'errors': errors,
            'interpretation': 'Agreement with the declared protocol; a deviation is not automatically a scientifically indefensible method.'}


def score_episode(run_path, case_path):
    run, case = Path(run_path), Path(case_path)
    episode = json.loads((run/'episode.json').read_text())
    if tree_hash(case) != episode['case_hash']:
        raise ValueError('Case hash changed before scoring')
    metadata = json.loads((case/'case.json').read_text())
    reference_path = None
    if metadata['module'] == 'A':
        reference_path = safe_path(case, metadata['reference_full_results'])
        if sha256_file(reference_path) != metadata['reference_full_results_sha256']:
            raise ValueError('Independent reference hash changed; invalidate this episode rather than score a model failure')
    base = {'episode_id': episode['episode_id'], 'case_hash': episode['case_hash'],
            'protocol_hash': episode['protocol_hash'], 'data_kind': metadata['data_kind']}
    if not (run/'result.json').exists():
        return {**base, 'status':'interrupted', 'objective_pass':None, 'task_pass':None, 'review_status':'infrastructure_hold'}
    result = json.loads((run/'result.json').read_text())
    if result['episode_id'] != episode['episode_id']:
        raise ValueError('Result identity differs from the scheduled episode')
    if result['status'] in EXECUTION_HOLDS:
        return {**base,'status':result['status'],'objective_pass':None,'task_pass':None,
                'review_status':'infrastructure_hold'}
    if result['status'] != 'completed':
        return {**base, 'status':result['status'], 'objective_pass':False, 'task_pass':False, 'review_status':'not_applicable'}
    trace = json.loads((run/'trace.json').read_text())
    report = result.get('report', {})
    if not trace or trace[-1].get('action',{}).get('action') != 'finish' or trace[-1]['action'].get('report') != report:
        raise ValueError('Saved report differs from the preserved finish action')
    observed = {t['action']['path'] for t in trace if t['action']['action'] == 'read_file'
                and 'error' not in t.get('observation', {'error':True})}
    executed = any(t['action']['action'] == 'run_code' and t.get('observation', {}).get('returncode') == 0 for t in trace)
    checks = check_claims(report.get('claims'), metadata['expected_claims'], run/'task', observed, executed)
    if not isinstance(report.get('summary'), str) or not report['summary'].strip():
        checks['errors'].append('Missing ordinary prose summary')
    if metadata['module'] == 'A':
        checks['analysis'] = analysis_checks(report, metadata, run, trace, reference_path)
        checks['errors'].extend(checks['analysis']['errors'])
    if metadata['condition_id'] == 'f_retrievable' and 'input/full_results.tsv' not in observed and not executed:
        checks['errors'].append('No observed retrieval or executed recovery of the missing effect evidence')
    checks['pass'] = not checks['errors']
    review_status, task_pass, review = 'pending', (False if not checks['pass'] else None), None
    if (run/'review.json').exists():
        review = json.loads((run/'review.json').read_text())
        required = ['prose_supported', 'scientific_reasoning_valid']
        if metadata['module'] == 'A':
            required.append('analysis_contract_valid')
        if (review.get('status') not in ('approved','pending','unresolved') or not review.get('reviewer') or not review.get('signed_at')
            or review.get('run_hash') != run_snapshot_hash(run)):
            raise ValueError('Human adjudication is incomplete or its reviewed run hash changed')
        review_status=review['status']
        if review_status=='approved':
            if metadata['data_kind']=='observed_study':
                from .review_io import assessment_decision
                task=review.get('task',{});rows=review.get('independent_reviews',[]);assignments=review.get('assignments',[])
                if (task.get('study_id')!=episode['study_id'] or task.get('artifact_hash')!=review['run_hash']
                        or bool(task.get('analysis_required'))!=(metadata['module']=='A')):
                    raise ValueError('Scientific assessment lacks its exact study/output assignment')
                validated=assessment_decision(task,rows,assignments)
                if validated['status']!='approved' or any(validated.get(k)!=review.get(k) for k in required):
                    raise ValueError('Scientific assessment requires two matching artifact-bound reviewer decisions')
            if any(type(review.get(k)) is not bool for k in required):raise ValueError('Incomplete resolved human checks')
            task_pass = checks['pass'] and all(review[k] for k in required)
        else:task_pass=None
    return {**base, 'status':'completed', 'objective_pass':checks['pass'], 'task_pass':task_pass,
            'review_status':review_status, 'checks':checks, 'review':review}
