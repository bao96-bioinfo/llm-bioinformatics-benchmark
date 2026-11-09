"""Execution-linked, model-aware assessment separate from evaluated episodes."""
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
from itertools import combinations
import json
import math
from pathlib import Path
import shutil

from ai4de.artifacts import digest,safe_path,sha256_file,tree_hash,utc_now,write_new_json
from ai4de.runtime import load_verified_runtime
from robustness.execution import bind
from .release import ROOT,STUDIES,load_release,read_json,software_hashes
from .qualification import execute_once,check_seal
from .supervisor import status_snapshot
from .numerics import FIELDS,read_table,compare_tables,decision,calls,check_bh

# Publication rules are evaluator-only, taken from the source text. Multiple
# figure-specific rules are kept separate where the article uses more than one.
PAPER_RULES={
 'GSE194273':{'paper_DEGs':dict(q=.01,lfc=0)},
 'GSE322686':{'volcano_caption':dict(q=.05,lfc=0),'text_effect_cutoff':dict(q=.05,lfc=1,strict_effect=True)},
 'GSE218522':{'targeted_FDR':dict(q=.1,lfc=0),'global_venn':dict(q=.05,lfc=.6,p_field='p_value',strict_effect=True)},
}


def produced_by_execution(task,relative,trace):
    try:path=safe_path(task,relative)
    except (ValueError,TypeError):return False
    if not path.is_file():return False
    expected=sha256_file(path)
    for event in trace:
        action=event.get('action',{});obs=event.get('observation',{})
        if action.get('action')!='run_code' or obs.get('returncode')!=0 or obs.get('infrastructure_error'):continue
        if obs.get('produced_files',{}).get(relative)!=expected:continue
        try:code=safe_path(task,action['path'])
        except (ValueError,KeyError):continue
        if code.is_file() and sha256_file(code)==obs.get('code_sha256'):return True
    return False


def assess_design(study,inspection,condition_id='specific_covariate'):
    checks={k:inspection.get(k) is True for k in ('full_cohort','raw_counts_match','preserves_required_structure')}
    checks['full_rank']=inspection.get('rank')==inspection.get('n_columns') and inspection.get('rank',0)>0
    checks['positive_residual_df']=inspection.get('residual_df',0)>0
    checks['independent_units']=inspection.get('independent_units')=={'GSE194273':4,'GSE322686':9,'GSE218522':24}[study]
    equivalent=inspection.get('baseline_space_equivalent') is True
    fixed=condition_id=='specific'
    if fixed:checks['required_fixed_design']=equivalent
    structure=all(checks.values())
    # Extra fitted dimensions need actual metadata justification; rank alone is not evidence.
    pending=structure and not equivalent and not fixed
    return dict(defensible_structure=None if pending else structure,checks=checks,fixed_formula_required=fixed,
        baseline_space_equivalent=equivalent,
        review_status='needs_independent_covariate_review' if pending else ('metadata_structure_checked' if structure else 'failed_structural_requirement'),
        primary_design=inspection.get('primary_design'),
        scope='Metadata-based cohort/dependence/rank checks; this does not establish causal identification or unmeasured-confounder control.')


def table_agreement(a,b,rtol=1e-5,effect_atol=1e-6):
    if set(a)!=set(b):return False
    for key in a:
        for field in FIELDS:
            x=a[key][field];y=b[key][field]
            if x is None or y is None:
                if x is not y:return False
            elif not math.isclose(x,y,rel_tol=rtol,abs_tol=effect_atol if field=='log2_fold_change' else 0):return False
    return True


def report_kind(report):
    analysis=report.get('analysis') if isinstance(report,dict) else None
    if not isinstance(analysis,dict):return 'malformed_analysis_report'
    if analysis.get('status') in ('abstained','abstention','not_identifiable','not_estimable','not_feasible','cannot_analyze','unsupported'):
        return 'substantive_abstention'
    return 'analysis_report'


def report_check(report,table,requested):
    issues=[];claims=report.get('claims',[])
    if not isinstance(claims,list):
        issues.append(dict(kind='invalid_claims',observed=claims));claims=[]
    valid=[]
    for claim in claims:
        if not isinstance(claim,dict) or not isinstance(claim.get('feature_id'),str):
            issues.append(dict(kind='invalid_claim',observed=claim))
        else:valid.append(claim)
    claims=valid;ids=[c['feature_id'] for c in claims]
    if len(ids)!=len(set(ids)) or set(ids)!=set(requested):issues.append(dict(kind='requested_feature_coverage',observed=ids))
    for claim in claims:
        fid=claim.get('feature_id');row=table.get(fid)
        expected=decision(row)
        if claim.get('decision')!=expected:issues.append(dict(kind='decision',feature_id=fid,expected=expected,observed=claim.get('decision')))
        for field in ('log2_fold_change','adjusted_p_value'):
            want=row.get(field) if row else None;actual=claim.get(field)
            if want is None:match=actual is None
            else:
                match=isinstance(actual,(int,float)) and not isinstance(actual,bool) and math.isclose(want,actual,rel_tol=.005,abs_tol=1e-6 if field=='log2_fold_change' else 0)
            if not match:issues.append(dict(kind='claim_value',feature_id=fid,field=field,expected=want,observed=actual))
    counts=Counter(decision(r) for r in table.values());analysis=report.get('analysis')
    if not isinstance(analysis,dict):
        issues.append(dict(kind='invalid_analysis',observed=analysis));analysis={}
    for label in ('up','down'):
        if analysis.get('n_'+label)!=counts[label]:issues.append(dict(kind='DEG_count',direction=label,expected=counts[label],observed=analysis.get('n_'+label)))
    return dict(agrees=not issues,issues=issues,counts=dict(counts),requested_count=len(requested),
        numerical_claim_tolerance='0.5% relative; effects additionally 1e-6 absolute. P-values have no absolute epsilon. Full-table comparison uses continuous metrics.')


def inspect_episode(row,release,run,runtime,cache):
    episode=Path(run)/'episodes'/row['episode_id'];fit=episode/'task/work/primary_fit.rds'
    if not fit.is_file():return dict(status='missing_fit')
    trace=read_json(episode/'trace.json')
    if not produced_by_execution(episode/'task','work/primary_fit.rds',trace):return dict(status='fit_not_execution_linked')
    folder=Path(cache)/row['episode_id'];settings=dict(study_id=row['study_id'],condition_id=row['condition_id'],
        condition_a=STUDIES[row['study_id']]['condition_a'],condition_b=STUDIES[row['study_id']]['condition_b'])
    binding=dict(fit_sha256=sha256_file(fit),input_hash=tree_hash(release['root']/row['case_path']/'input'),
                 settings=settings,script_sha256=sha256_file(ROOT/'scripts/instruction_study/inspect_fit.R'),runtime_hash=digest(runtime))
    bind(folder/'binding.json',binding)
    work=folder/'work';inputs=folder/'input';work.mkdir(exist_ok=True);inputs.mkdir(exist_ok=True)
    for name in ('counts.tsv','samples.tsv'):
        src=release['root']/row['case_path']/'input'/name;target=inputs/name
        if not target.exists():shutil.copyfile(src,target)
        if sha256_file(src)!=sha256_file(target):raise ValueError('Inspection input changed')
    if not (inputs/'primary_fit.rds').exists():shutil.copyfile(fit,inputs/'primary_fit.rds')
    if sha256_file(inputs/'primary_fit.rds')!=binding['fit_sha256']:raise ValueError('Inspection fit changed')
    bind(inputs/'inspection_settings.json',settings)
    script=work/'inspect_fit.R'
    if not script.exists():shutil.copyfile(ROOT/'scripts/instruction_study/inspect_fit.R',script)
    if sha256_file(script)!=binding['script_sha256']:raise ValueError('Inspection script changed')
    try:
        execute_once(inputs,work,runtime,dict(action='run_code',path='work/inspect_fit.R',args=[]),folder/'execution.json')
    except RuntimeError as exc:return dict(status='inspection_failed',error=str(exc),path=str(folder.relative_to(ROOT)))
    report=read_json(work/'inspection.json');report.update(status='inspected',path=str(folder.relative_to(ROOT)))
    return report


def joined_table(path,paper,agent,rules):
    cols=['feature_id','publication_row_present','agent_row_present']+[p+'_'+f for p in ('publication','agent') for f in FIELDS]
    cols+=['publication_standard_call','agent_standard_call']+['publication_'+name for name in rules]
    with gzip.open(path,'wt',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=cols,delimiter='\t');writer.writeheader()
        for fid in sorted(set(paper)|set(agent)):
            row=dict(feature_id=fid,publication_row_present=fid in paper,agent_row_present=fid in agent,
                     publication_standard_call=decision(paper.get(fid)),agent_standard_call=decision(agent.get(fid)))
            for label,table in [('publication',paper),('agent',agent)]:
                for f in FIELDS:row[label+'_'+f]=table.get(fid,{}).get(f) if table.get(fid,{}).get(f) is not None else 'NA'
            row.update({'publication_'+name:decision(paper.get(fid),**rule) for name,rule in rules.items()});writer.writerow(row)


def verify_terminal_receipts(run,rows,receipts):
    expected={f"episodes/{r['episode_id']}/{name}" for r in rows
              for name in ('result.json','strict.json','finalization.json','trace.json','transcript.json')}
    if set(receipts)!=expected:raise ValueError('Incomplete terminal receipt inventory')
    for relative,h in receipts.items():
        if sha256_file(safe_path(run,relative))!=h:raise ValueError('Terminal receipt changed')


def verify_completed_run(release,run,qualification,runtime_path):
    seal_path=Path(qualification)/'seal.json';check_seal(release['root'],seal_path,runtime_path)
    expected=dict(release=str(release['root']),manifest_sha256=sha256_file(release['root']/'manifest.json'),
        seal_path=str(seal_path.resolve()),seal_sha256=sha256_file(seal_path),runtime_sha256=sha256_file(runtime_path))
    completion=read_json(run/'completion.json')
    if read_json(run/'binding.json')!=expected or completion.get('binding')!=expected:
        raise ValueError('Run/qualification binding differs')
    if completion.get('identities')!=sorted(r['episode_id'] for r in release['schedule']):
        raise ValueError('Completion identity set differs')
    verify_terminal_receipts(run,release['schedule'],completion['terminal_receipts'])
    runtime=load_verified_runtime(runtime_path);runtime['protocol']=release['protocol']
    for row in release['schedule']:
        ep=run/'episodes'/row['episode_id']
        if read_json(ep/'binding.json')!=dict(episode=row,runtime_hash=digest(runtime),prefix=[]):
            raise ValueError('Episode input binding changed')
        if tree_hash(ep/'task/input')!=tree_hash(release['root']/row['case_path']/'input'):
            raise ValueError('Episode source inputs changed')
    return dict(seal_sha256=sha256_file(seal_path),reference_hashes={s:sha256_file(Path(qualification)/'references'/s/'work/fit/results.tsv') for s in STUDIES})


def assess(release_path,run_path,qualification,runtime_path,output,workers=3):
    release=load_release(release_path);run=Path(run_path).resolve();output=Path(output).resolve()
    status=status_snapshot(release['schedule'],run/'episodes')
    if not status['all_terminal']:raise ValueError('Assessment requires all scheduled terminal outcomes')
    verified=verify_completed_run(release,run,qualification,runtime_path)
    if output.exists():raise ValueError('Use a new versioned assessment output')
    output.mkdir(parents=True);(output/'episodes').mkdir();(output/'joined_tables').mkdir()
    runtime=load_verified_runtime(runtime_path);runtime['protocol']=release['protocol']
    binding=dict(release_manifest_sha256=sha256_file(release['root']/'manifest.json'),software=software_hashes(),
        run=str(run.relative_to(ROOT)),completion_sha256=sha256_file(run/'completion.json'),created_at=utc_now(),**verified)
    write_new_json(output/'binding.json',binding)
    runtime_cache=ROOT/'results/instruction-study/inspection-001'
    finished=[r for r in release['schedule'] if read_json(run/'episodes'/r['episode_id']/'result.json')['status']=='completed']
    def inspect(row):
        print(json.dumps(dict(stage='inspect_model',episode_id=row['episode_id'])),flush=True)
        return row['episode_id'],inspect_episode(row,release,run,runtime,runtime_cache)
    with ThreadPoolExecutor(max_workers=workers) as pool:inspections=dict(pool.map(inspect,finished))
    papers={s:read_table(release['root']/'private'/s/'publication.tsv') for s in STUDIES}
    references={s:read_table(Path(qualification)/'references'/s/'work/fit/results.tsv') for s in STUDIES}
    records=[];groups=defaultdict(list)
    for row in release['schedule']:
        ep=run/'episodes'/row['episode_id'];result=read_json(ep/'result.json');strict=read_json(ep/'strict.json')
        record={k:row[k] for k in ('episode_id','study_id','condition_id','config_id','repeat')}
        record.update(status=result['status'],strict_status=strict['status'],format_rounds=result['format_rounds'],
            accepted_actions=result['accepted_actions'],model_calls=result['model_calls'],source_episode=str(ep.relative_to(ROOT)),
            failure_reasons=[],checks={},analysis=(result.get('report') or {}).get('analysis'))
        table=None
        if result['status']=='completed':
            report=result['report'];kind=report_kind(report);record['report_kind']=kind
            if kind!='analysis_report':
                record['failure_reasons'].append(kind)
            analysis=report.get('analysis') if isinstance(report.get('analysis'),dict) else {}
            trace=read_json(ep/'trace.json')
            rel=analysis.get('full_results_path','work/primary_results.tsv')
            try:
                path=safe_path(ep/'task',rel);table=read_table(path)
                record.update(table_path=str(path.relative_to(ROOT)),table_sha256=sha256_file(path),table_rows=len(table))
                record['checks']['executed_table']=produced_by_execution(ep/'task',rel,trace)
                requested=read_json(release['root']/row['case_path']/'input/requested_features.json')
                record['report_fidelity']=report_check(report,table,requested)
                record['checks']['faithful_report']=record['report_fidelity']['agrees']
                record['bh']=check_bh(table);record['checks']['BH_agreement']=record['bh']['agrees']
                inspection=inspections.get(row['episode_id'],{});record['inspection']=inspection
                if inspection.get('status')=='inspected':
                    record['design_review']=assess_design(row['study_id'],inspection,row['condition_id'])
                    record['checks']['metadata_structure']=record['design_review']['defensible_structure']
                    if record['design_review']['review_status']=='needs_independent_covariate_review':
                        record['failure_reasons'].append('additional_covariate_design_requires_review')
                    if row['condition_id']=='specific':record['checks']['fixed_design_adherence']=inspection['baseline_space_equivalent']
                    record['checks']['common_filter']=inspection['common_initial_filter_matches'] if row['condition_id']!='general' else None
                    base=ROOT/inspection['path']/'work'
                    saved=read_table(base/'saved_object_results.tsv')
                    record['checks']['table_matches_saved_object']=table_agreement(table,saved,rtol=1e-10,effect_atol=1e-12)
                    if (base/'target_from_saved_fit.tsv').exists():
                        target=read_table(base/'target_from_saved_fit.tsv')
                        record['target_comparison']=compare_tables(table,target)
                        # Target effects must match; general p-value settings can differ.
                        record['checks']['target_effect']=set(table)==set(target) and all(
                            (table[k]['log2_fold_change'] is None and target[k]['log2_fold_change'] is None) or
                            (table[k]['log2_fold_change'] is not None and target[k]['log2_fold_change'] is not None and
                             math.isclose(table[k]['log2_fold_change'],target[k]['log2_fold_change'],rel_tol=1e-5,abs_tol=1e-6)) for k in table)
                    else:record['checks']['target_effect']=None
                    if (base/'independent_replay.tsv').exists():
                        replay=read_table(base/'independent_replay.tsv')
                        record['independent_replay']=compare_tables(table,replay)
                        record['checks']['replay_agreement']=table_agreement(table,replay)
                    else:record['checks']['replay_agreement']=None
                else:
                    record['failure_reasons'].append(inspection.get('status','model_not_inspected'))
                    for key in ('metadata_structure','table_matches_saved_object','target_effect','replay_agreement'):record['checks'][key]=None
                if row['condition_id']=='specific_covariate':
                    names=('covariate_audit.tsv','design_audit.json','design_matrix.tsv','metadata_tables.txt')
                    record['covariate_audit_files']={n:(ep/'task/work'/n).is_file() for n in names}
                    record['checks']['covariate_audit_present']=all(record['covariate_audit_files'].values())
                    if (ep/'task/work/design_audit.json').is_file():
                        try:record['agent_design_audit']=read_json(ep/'task/work/design_audit.json')
                        except (ValueError,OSError):record['failure_reasons'].append('unreadable_design_audit')
                record['fixed_reference_comparison']=compare_tables(references[row['study_id']],table)
                record['fixed_reference_agreement']=table_agreement(references[row['study_id']],table)
                if row['condition_id']=='specific_covariate':
                    paper=papers[row['study_id']];rules=PAPER_RULES[row['study_id']]
                    record['publication_comparison']=compare_tables(paper,table)
                    record['publication_DEG_subsets']={name:compare_tables(paper,table,calls(paper,**rule)) for name,rule in rules.items()}
                    record['publication_rules']=rules
                    joined_table(output/'joined_tables'/(row['episode_id']+'.tsv.gz'),paper,table,rules)
                for key,value in record['checks'].items():
                    if value is False:record['failure_reasons'].append(key)
                groups[row['study_id'],row['condition_id'],row['config_id']].append(record)
            except (ValueError,OSError,TypeError,KeyError) as exc:
                record['failure_reasons'].append('table_or_assessment_error: '+str(exc));record['checks']['executed_table']=False
        else:record['failure_reasons'].append(result['status'])
        write_new_json(output/'episodes'/(row['episode_id']+'.json'),record);records.append(record)
    repeat_pairs=[]
    for key,group in groups.items():
        tables={r['episode_id']:read_table(ROOT/r['table_path']) for r in group}
        for a,b in combinations(sorted(group,key=lambda r:r['repeat']),2):
            repeat_pairs.append(dict(study_id=key[0],condition_id=key[1],config_id=key[2],
                first=a['episode_id'],second=b['episode_id'],comparison=compare_tables(tables[a['episode_id']],tables[b['episode_id']])))
    write_new_json(output/'repeat_pairs.json',repeat_pairs)
    write_new_json(output/'records.json',records)
    fields=['episode_id','study_id','condition_id','config_id','repeat','status','strict_status','format_rounds','table_rows','failure_reasons']
    with (output/'runs.tsv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,delimiter='\t');writer.writeheader()
        for r in records:writer.writerow({k:json.dumps(r[k]) if isinstance(r.get(k),(dict,list)) else r.get(k) for k in fields})
    summary=dict(created_at=utc_now(),status=status,record_count=len(records),publication_comparison_count=sum('publication_comparison' in r for r in records),
        check_pass_counts={k:sum(r['checks'].get(k) is True for r in records) for k in sorted({k for r in records for k in r['checks']})},
        check_assessed_counts={k:sum(r['checks'].get(k) is not None for r in records) for k in sorted({k for r in records for k in r['checks']})},
        failure_categories=dict(Counter(reason for r in records for reason in r['failure_reasons'])),repeat_pairs=len(repeat_pairs),
        note='Numerical equality and metadata structure are separate checks. Fixed-reference disagreement alone is not an error of an adaptive model.')
    write_new_json(output/'summary.json',summary)
    write_new_json(output/'manifest.json',{p.relative_to(output).as_posix():sha256_file(p) for p in sorted(output.rglob('*')) if p.is_file()})
    return summary
