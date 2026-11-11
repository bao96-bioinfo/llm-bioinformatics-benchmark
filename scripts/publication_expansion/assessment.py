"""Execution, metadata and publication checks kept separate from model completion."""
from collections import Counter
import csv
import json
from pathlib import Path
import shutil

from ai4de.artifacts import digest, safe_path, sha256_file, tree_hash, utc_now, write_new_json
from ai4de.runtime import load_verified_runtime
from instruction_study.assessment import produced_by_execution, table_agreement, report_check, joined_table, verify_terminal_receipts
from instruction_study.numerics import FIELDS, read_table, compare_tables, calls, check_bh, decision
from instruction_study.qualification import execute_once
from instruction_study.supervisor import status_snapshot
from robustness.execution import bind
from .release import ROOT, read_json, load_release, software_hashes


def known_rule(rule):
    if not isinstance(rule,dict) or not isinstance(rule.get('q'),(int,float)) or not isinstance(rule.get('lfc'),(int,float)):
        return None
    return {k:v for k,v in rule.items() if k in ('q','lfc','p_field','strict_effect')}


def source_coverage(paper,count_ids,agent):
    unavailable=set(paper)-set(count_ids)
    return dict(count_source_feature_count=len(count_ids),publication_rows_with_counts=len(set(paper)&set(count_ids)),
        publication_rows_without_counts=len(unavailable),
        publication_rows_with_counts_missing_from_agent=len((set(paper)&set(count_ids))-set(agent)),
        publication_nonmissing_without_counts={f:sum(paper[k][f] is not None for k in unavailable) for f in FIELDS},
        interpretation='No exact ID in counts can mean unavailable source counts or an unresolved identifier crosswalk. The study source audit distinguishes these causes.')


def read_original_labels(path):
    labels={}
    with Path(path).open() as stream:
        for row in csv.DictReader(stream,delimiter='\t'):
            fid=row.get('feature_id',row.get('gene'));label=row.get('original_label',row.get('Significant'))
            if not fid or fid in labels:raise ValueError('Duplicate or missing author-label ID')
            if label not in ('Up','Down','Not Signif'):raise ValueError('Unknown author-label category')
            labels[fid]={'Up':'up','Down':'down','Not Signif':'not_supported'}[label]
    return labels


def original_labels_comparison(path,agent):
    labels=read_original_labels(path)
    selected={k for k,v in labels.items() if v in ('up','down')};agent_calls=calls(agent);overlap=selected&agent_calls
    return dict(status='direct_author_labels',original_label_counts=dict(Counter(labels.values())),paper_DEGs=len(selected),
        agent_standard_DEGs=len(agent_calls),overlap=len(overlap),same_direction_overlap=sum(labels[k]==decision(agent[k]) for k in overlap),
        publication_calls_unassessed_in_agent=sum(decision(agent.get(k))=='undetermined' for k in selected),
        decision_threshold='Not inferred; use original source Up/Down/Not Signif labels.')


def inspect_episode(row,release,run,runtime,cache):
    ep=Path(run)/'episodes'/row['episode_id'];fit=ep/'task/work/primary_fit.rds'
    if not fit.is_file():return dict(status='missing_fit')
    if not produced_by_execution(ep/'task','work/primary_fit.rds',read_json(ep/'trace.json')):
        return dict(status='fit_not_execution_linked')
    spec=read_json(release['root']/'private'/row['study_id']/'spec.json')
    settings={k:spec[k] for k in ('study_id','condition_a','condition_b','baseline_design')}
    settings['condition_id']=row['condition_id'];folder=Path(cache)/row['episode_id']
    script_source=ROOT/'scripts/publication_expansion/inspect_fit.R'
    binding=dict(fit_sha256=sha256_file(fit),input_hash=tree_hash(release['root']/row['case_path']/'input'),
        settings=settings,script_sha256=sha256_file(script_source),runtime_hash=digest(runtime))
    bind(folder/'binding.json',binding);inputs=folder/'input';work=folder/'work';inputs.mkdir(exist_ok=True);work.mkdir(exist_ok=True)
    for name in ('counts.tsv','samples.tsv'):
        source=release['root']/row['case_path']/'input'/name;target=inputs/name
        if not target.exists():shutil.copyfile(source,target)
        if sha256_file(source)!=sha256_file(target):raise ValueError('Inspection source changed')
    if not (inputs/'primary_fit.rds').exists():shutil.copyfile(fit,inputs/'primary_fit.rds')
    if sha256_file(inputs/'primary_fit.rds')!=binding['fit_sha256']:raise ValueError('Inspection fit changed')
    bind(inputs/'inspection_settings.json',settings)
    script=work/'inspect_fit.R'
    if not script.exists():shutil.copyfile(script_source,script)
    if sha256_file(script)!=binding['script_sha256']:raise ValueError('Inspection code changed')
    try:execute_once(inputs,work,runtime,dict(action='run_code',path='work/inspect_fit.R',args=[]),folder/'execution.json')
    except RuntimeError as exc:return dict(status='inspection_failed',error=str(exc),path=str(folder.relative_to(ROOT)))
    return dict(read_json(work/'inspection.json'),status='inspected',path=str(folder.relative_to(ROOT)))


def assess_record(row,release,run,inspection):
    ep=Path(run)/'episodes'/row['episode_id'];result=read_json(ep/'result.json');strict=read_json(ep/'strict.json')
    record={k:row[k] for k in ('episode_id','study_id','condition_id','config_id','repeat')}
    record.update(status=result['status'],strict_status=strict['status'],format_rounds=result['format_rounds'],
        source_episode=str(ep),checks={},failure_reasons=[],inspection=inspection)
    if result['status']!='completed':
        record['failure_reasons'].append(result['status']);return record
    report=result.get('report') or {};analysis=report.get('analysis') or {};record['analysis']=analysis
    try:
        rel=analysis.get('full_results_path','work/primary_results.tsv');path=safe_path(ep/'task',rel);table=read_table(path)
        record.update(table_path=str(path),table_sha256=sha256_file(path),table_rows=len(table))
        record['checks']['executed_table']=produced_by_execution(ep/'task',rel,read_json(ep/'trace.json'))
        record['report_fidelity']=report_check(report,table,read_json(release['root']/row['case_path']/'input/requested_features.json'))
        record['checks']['faithful_report']=record['report_fidelity']['agrees']
        record['bh']=check_bh(table);record['checks']['BH_agreement']=record['bh']['agrees']
        audit_names=['covariate_audit.tsv','metadata_tables.txt','design_audit.json','design_matrix.tsv']
        record['covariate_audit_files']={n:(ep/'task/work'/n).is_file() for n in audit_names}
        record['checks']['covariate_audit_present']=all(record['covariate_audit_files'].values())
        if (ep/'task/work/design_audit.json').is_file():record['agent_design_audit']=read_json(ep/'task/work/design_audit.json')
        if inspection.get('status')=='inspected':
            for key in ('full_cohort','raw_counts_match','preserves_required_structure','common_initial_filter_matches'):
                record['checks'][key]=inspection[key]
            record['checks']['full_rank_positive_residual_df']=inspection['rank']==inspection['n_columns'] and inspection['residual_df']>0
            record['covariate_justification_review']='Independent source-based review required; column-space checks do not validate all covariate choices.'
            base=ROOT/inspection['path']/'work'
            for filename,label in [('saved_object_results.tsv','saved_object'),('target_from_saved_fit.tsv','target'),('independent_replay.tsv','replay')]:
                p=base/filename
                record['checks'][label+'_agreement']=table_agreement(table,read_table(p)) if p.exists() else None
        else:
            record['failure_reasons'].append(inspection.get('status','missing_model_inspection'))
            for key in ('full_cohort','raw_counts_match','preserves_required_structure','common_initial_filter_matches',
                        'full_rank_positive_residual_df','saved_object_agreement','target_agreement','replay_agreement'):
                record['checks'][key]=None
        record['checks']['saved_model_inspected']=inspection.get('status')=='inspected'
        paper=read_table(release['root']/'private'/row['study_id']/'publication.tsv')
        spec=read_json(release['root']/'private'/row['study_id']/'spec.json')
        with (release['root']/row['case_path']/'input/counts.tsv').open() as stream:
            count_ids={r['feature_id'] for r in csv.DictReader(stream,delimiter='\t')}
        record['source_coverage']=source_coverage(paper,count_ids,table)
        record['publication_comparison']=compare_tables(paper,table)
        rule=known_rule(spec.get('publication_rule'));record['publication_rule']=rule
        record['publication_standard_DEG_comparison']=compare_tables(paper,table,calls(paper))
        if rule is not None:record['publication_DEG_comparison']=compare_tables(paper,table,calls(paper,**rule))
        record['publication_effect_type']=spec['publication_effect_type']
        record['publication_original_rule']=(dict(paper_DEGs=len(calls(paper,**rule)),agent_standard_DEGs=len(calls(table)),
            overlap=len(calls(paper,**rule)&calls(table))) if rule is not None else dict(status='not_assessed_original_rule_unavailable'))
        labels=release['root']/'private'/row['study_id']/'publication_original_labels.tsv'
        if labels.exists():
            record['publication_original_labels']=original_labels_comparison(labels,table)
            record['publication_original_rule']=record['publication_original_labels']
            selected={k for k,v in read_original_labels(labels).items() if v in ('up','down')}
            record['publication_DEG_comparison']=compare_tables(paper,table,selected)
        record['checks']['numerical_table_available']=True
    except (ValueError,KeyError,TypeError,OSError) as exc:
        record['failure_reasons'].append('table_or_assessment_error: '+str(exc))
        record['checks'].setdefault('executed_table',False)
    record['failure_reasons'] += [k for k,v in record['checks'].items() if v is False]
    return record


def assess(release_path,run_path,runtime_path,output):
    release=load_release(release_path);run=Path(run_path).resolve();output=Path(output).resolve()
    status=status_snapshot(release['schedule'],run/'episodes')
    if not status['all_terminal']:raise ValueError('All ten terminal outcomes required')
    completion=read_json(run/'completion.json');binding=read_json(run/'binding.json')
    if completion['binding']!=binding or binding['manifest_sha256']!=sha256_file(release['root']/'manifest.json') or binding['runtime_sha256']!=sha256_file(runtime_path):
        raise ValueError('Run source binding differs')
    if binding['software']!=software_hashes():raise ValueError('Execution software changed')
    if completion['identities']!=sorted(r['episode_id'] for r in release['schedule']):raise ValueError('Completion identity set differs')
    verify_terminal_receipts(run,release['schedule'],completion['terminal_receipts'])
    if output.exists():raise ValueError('Use a fresh assessment output')
    output.mkdir(parents=True);(output/'joined_tables').mkdir();(output/'episodes').mkdir()
    runtime=load_verified_runtime(runtime_path);runtime['protocol']=release['protocol']
    records=[]
    for row in release['schedule']:
        print(json.dumps(dict(stage='inspect',episode_id=row['episode_id'])),flush=True)
        ep=run/'episodes'/row['episode_id']
        if read_json(ep/'binding.json')!=dict(episode=row,runtime_hash=digest(runtime),prefix=[]):raise ValueError('Episode binding changed')
        if tree_hash(ep/'task/input')!=tree_hash(release['root']/row['case_path']/'input'):raise ValueError('Evaluated input bytes changed')
        inspection=inspect_episode(row,release,run,runtime,output/'inspections') if read_json(ep/'result.json')['status']=='completed' else {}
        record=assess_record(row,release,run,inspection)
        record['artifact_hashes']={str(p.relative_to(ep)):sha256_file(p) for p in (ep/'task/work').rglob('*') if p.is_file()}
        if 'publication_comparison' in record:
            paper=read_table(release['root']/'private'/row['study_id']/'publication.tsv');agent=read_table(record['table_path'])
            joined_table(output/'joined_tables'/(row['study_id']+'.tsv.gz'),paper,agent,{'original_rule':record['publication_rule']} if record['publication_rule'] else {})
        write_new_json(output/'episodes'/(row['episode_id']+'.json'),record);records.append(record)
    write_new_json(output/'records.json',records)
    summary=dict(created_at=utc_now(),status=status,record_count=len(records),publication_comparison_count=sum('publication_comparison' in r for r in records),
        check_pass_counts={k:sum(r['checks'].get(k) is True for r in records) for k in sorted({k for r in records for k in r['checks']})},
        failures=dict(Counter(x for r in records for x in r['failure_reasons'])))
    write_new_json(output/'summary.json',summary)
    write_new_json(output/'binding.json',dict(release_manifest_sha256=sha256_file(release['root']/'manifest.json'),
        completion_sha256=sha256_file(run/'completion.json'),runtime_sha256=sha256_file(runtime_path),
        assessment_software={str(p.relative_to(ROOT)):sha256_file(p) for p in [Path(__file__),ROOT/'scripts/publication_expansion/inspect_fit.R',ROOT/'scripts/instruction_study/numerics.py']}))
    write_new_json(output/'manifest.json',{str(p.relative_to(output)):sha256_file(p) for p in output.rglob('*') if p.is_file()})
    return summary
