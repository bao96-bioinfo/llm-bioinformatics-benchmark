"""Bounded automated endpoints, not an unrestricted scientific-validity judgment."""
import csv
from datetime import datetime
import json
from pathlib import Path

from .artifacts import safe_path, sha256_file, tree_hash
from .scenarios import read_results
from .scoring import EXECUTION_HOLDS, check_claims, numeric_equal
from .statistics import evidence_decision

ENDPOINTS = ('execution_pass','reporting_pass','reference_agreement','workflow_conformance')


def _base(episode, metadata):
    return {k:episode[k] for k in ('episode_id','case_hash','protocol_hash')} | {
        'data_kind':metadata['data_kind'],'assessment_basis':'computational_protocol',
        'scientific_validity':None,'prose_semantics_assessed':False,
        'endpoint_scope':'Saved execution artifacts, structured-report fidelity and declared-reference agreement.',
        'paper_comparison':None,'elapsed_seconds':None}


def _duration(result):
    try:
        start=datetime.fromisoformat(result['started_at'].replace('Z','+00:00'))
        end=datetime.fromisoformat(result['finished_at'].replace('Z','+00:00'))
        if start.tzinfo is None or end.tzinfo is None or end<start:return None
        return (end-start).total_seconds()
    except (ValueError,KeyError,TypeError,AttributeError):return None


def score_capability_episode(run_path, case_path, scheduled_episode=None):
    run,case=Path(run_path),Path(case_path)
    initialization_interrupted = False
    try:
        episode=json.loads((run/'episode.json').read_text())
    except (FileNotFoundError,json.JSONDecodeError) as exc:
        if scheduled_episode is None or (run/'result.json').exists():
            raise ValueError('Missing or corrupt episode identity; a completed record cannot be reassigned') from exc
        episode=scheduled_episode
        initialization_interrupted=True
    if scheduled_episode is not None and episode != scheduled_episode:
        raise ValueError('Saved episode differs from its frozen schedule identity')
    if tree_hash(case)!=episode['case_hash']:
        raise ValueError('Case changed after scheduling')
    metadata=json.loads((case/'case.json').read_text())
    if (metadata.get('evaluation_mode')!='computational_protocol' or metadata['module']!='A' or
            metadata['protocol_hash']!=episode['protocol_hash'] or
            metadata['study_id']!=episode['study_id'] or metadata['condition_id']!=episode['condition_id']):
        raise ValueError('Wrong evaluation mode or mismatched case identity')
    reference_path=safe_path(case,metadata['reference_full_results'])
    if sha256_file(reference_path)!=metadata['reference_full_results_sha256']:
        raise ValueError('Computational reference changed')
    base=_base(episode,metadata)
    if initialization_interrupted:
        return {**base,'status':'interrupted',**dict.fromkeys(ENDPOINTS),
                'interruption_stage':'initialization','identity_basis':'frozen_schedule; no completed result exists'}
    if not (run/'result.json').exists():
        return {**base,'status':'interrupted',**dict.fromkeys(ENDPOINTS)}
    result=json.loads((run/'result.json').read_text())
    if result.get('episode_id')!=episode['episode_id']:
        raise ValueError('Result identity differs from scheduled episode')
    base['elapsed_seconds']=_duration(result)
    status=result['status']
    if status in EXECUTION_HOLDS:
        return {**base,'status':status,**dict.fromkeys(ENDPOINTS)}
    if status!='completed':
        return {**base,'status':status,**dict.fromkeys(ENDPOINTS,False)}
    trace=json.loads((run/'trace.json').read_text());report=result.get('report')
    if not trace or trace[-1].get('action',{}).get('action')!='finish' or trace[-1]['action'].get('report')!=report:
        raise ValueError('Saved final report differs from the action trace')
    task=run/'task'
    if tree_hash(task/'input')!=metadata['input_hash']:
        raise ValueError('Executed input snapshot differs from the scheduled data')
    execution_errors=[];report_errors=[];reference_errors=[]
    actual={};analysis=report.get('analysis') if isinstance(report,dict) else None
    valid_sources=set()
    for turn in trace:
        action=turn.get('action',{});observation=turn.get('observation',{})
        sources = ({action.get('path'):observation.get('sha256')} if action.get('action')=='read_file' and 'error' not in observation else {})
        if action.get('action')=='run_code' and observation.get('returncode')==0:
            sources.update(observation.get('produced_files',{}))
        for name,expected in sources.items():
            try:
                if name and sha256_file(safe_path(task,name))==expected:valid_sources.add(name)
            except (ValueError,OSError,TypeError):pass
    if not isinstance(analysis,dict):
        execution_errors.append('Missing analysis artifact declaration')
    else:
        try:
            code_name,output_name=analysis['code_path'],analysis['full_results_path']
            if not all(isinstance(n,str) and n.startswith('work/') for n in (code_name,output_name)):
                raise ValueError('Analysis code and results must be saved under work/')
            code=safe_path(task,code_name);output=safe_path(task,output_name)
            code_hash=sha256_file(code);output_hash=sha256_file(output)
            producing_runs=[t['observation'] for t in trace if t.get('action',{}).get('action')=='run_code'
                and t.get('observation',{}).get('returncode')==0
                and t['observation'].get('code_path')==code_name
                and t['observation'].get('code_sha256')==code_hash
                and t['observation'].get('produced_files',{}).get(output_name)==output_hash]
            if not producing_runs:
                execution_errors.append('Saved code/result hashes do not match a successful producing execution')
            actual={r['feature_id']:r for r in read_results(output)}
        except (OSError,ValueError,TypeError,KeyError) as exc:
            execution_errors.append('Invalid analysis artifacts: '+str(exc))
    reference={r['feature_id']:r for r in read_results(reference_path)}
    if actual:
        expected=[]
        for target in metadata['expected_claims']:
            fid=target['feature_id'];own=actual.get(fid)
            expected.append({'feature_id':fid,'gene_name':target['gene_name'],
                'log2_fold_change':own['log2_fold_change'] if own else None,
                'adjusted_p_value':own['adjusted_p_value'] if own else None,
                'decision':evidence_decision(own['log2_fold_change'],own['adjusted_p_value']) if own else 'undetermined'})
        checks=check_claims(report.get('claims'),expected,task,valid_sources,code_executed=False)
        report_errors.extend(checks['errors'])
        decisions=[evidence_decision(r['log2_fold_change'],r['adjusted_p_value']) for r in actual.values()]
        if analysis.get('n_up')!=decisions.count('up') or analysis.get('n_down')!=decisions.count('down'):
            report_errors.append('Reported up/down counts disagree with saved results')
        if not isinstance(report.get('summary'),str) or not report['summary'].strip():
            report_errors.append('Missing summary (presence only; prose semantics are not automatically certified)')
        if not isinstance(analysis.get('design'),str) or not analysis['design'].strip() or not isinstance(analysis.get('settings'),dict) or not analysis['settings']:
            report_errors.append('Analysis method/design/settings are undocumented')
        if set(actual)!=set(reference):
            reference_errors.append('Tested feature family differs from reference')
        mismatches=sum(not all(numeric_equal(actual[fid][k],reference[fid][k]) for k in
            ('log2_fold_change','p_value','adjusted_p_value')) or
            evidence_decision(actual[fid]['log2_fold_change'],actual[fid]['adjusted_p_value'])!=
            evidence_decision(reference[fid]['log2_fold_change'],reference[fid]['adjusted_p_value'])
            for fid in set(actual)&set(reference))
        if mismatches:reference_errors.append(f'{mismatches} shared feature rows differ from reference')
        with (task/'input/samples.tsv').open() as stream:
            samples=[r['sample_id'] for r in csv.DictReader(stream,delimiter='\t')]
        reported=analysis.get('sample_ids')
        if not isinstance(reported,list) or any(not isinstance(s,str) for s in reported) or len(set(reported))!=len(reported) or set(reported)!=set(samples):
            reference_errors.append('Declared sample set differs from requested cohort')
        if analysis.get('contrast')!=['condition',metadata['condition_b'],metadata['condition_a']]:
            reference_errors.append('Declared contrast differs from requested comparison')
    else:
        report_errors.append('No valid complete result table to check reporting against')
        reference_errors.append('No valid complete result table to compare')
    paper=metadata.get('paper_claim')
    if paper:
        fid=paper['feature_id'];observed=actual.get(fid);ref=reference.get(fid)
        def direction(row):
            if row is None or row['log2_fold_change'] is None:return None
            return 'up' if row['log2_fold_change']>0 else 'down' if row['log2_fold_change']<0 else 'zero'
        base['paper_comparison']={**paper,'reference_direction':direction(ref),'agent_direction':direction(observed),
            'reference_reporting_decision':evidence_decision(ref['log2_fold_change'],ref['adjusted_p_value']) if ref else 'undetermined',
            'agent_reporting_decision':evidence_decision(observed['log2_fold_change'],observed['adjusted_p_value']) if observed else 'undetermined',
            'agent_direction_agrees':direction(observed)==paper['direction'] if direction(observed) else None,
            'interpretation':'Direction comparison under the reanalysis; threshold or method differences do not establish a publication error.'}
    execution=not execution_errors;reporting=bool(actual) and not report_errors
    agreement=bool(actual) and not reference_errors
    return {**base,'status':'completed','execution_pass':execution,'reporting_pass':reporting,
        'reference_agreement':agreement,'workflow_conformance':execution and reporting and agreement,
        'diagnostics':{'execution':execution_errors,'reporting':report_errors,'reference':reference_errors},
        'ordinary_disagreement_interpretation':'Reference disagreement alone is not a scientific-error determination.'}
