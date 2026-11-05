"""Transparent comparisons after private identity and direction decoding."""
import csv
import gzip
import json
import math
from pathlib import Path
from statistics import median
import sys

from .release import ROOT,read_json,load_schedule
sys.path.insert(0,str(ROOT))
from analysis.reliability import compare_gene_results,classify_reference_difference,own_result_checks,design_covariates,primary_option_disabled
from analysis.capability_audit import index_rows,NUMBERS
from ai4de.artifacts import safe_path,sha256_file,tree_hash,utc_now,write_new_json
from ai4de.scenarios import read_results
from ai4de.scoring import numeric_equal,check_claims
from ai4de.statistics import evidence_decision
from .design import CONDITIONS
from .supervisor import status_snapshot


def decode_results(rows,maps):
    result=[]
    for row in rows:
        key=row['feature_id']
        if key not in maps['id_to_original']:raise ValueError('Unknown supplied feature ID: '+key)
        effect=row['log2_fold_change']
        result.append(dict(row,feature_id=maps['id_to_original'][key],
                           log2_fold_change=effect*maps['direction'] if effect is not None else None))
    index_rows(result)
    return result


def compare_tables(a_rows,b_rows):
    a=index_rows(a_rows);b=index_rows(b_rows);shared=a.keys()&b.keys()
    metrics=compare_gene_results(a_rows,b_rows)
    mismatches=sum(not all(numeric_equal(a[key][k],b[key][k]) for k in NUMBERS)
                   or evidence_decision(a[key]['log2_fold_change'],a[key]['adjusted_p_value'])!=
                      evidence_decision(b[key]['log2_fold_change'],b[key]['adjusted_p_value']) for key in shared)
    probabilities={}
    for field in ('p_value','adjusted_p_value'):
        pairs=[(a[k][field],b[k][field]) for k in shared]
        positive=[abs(math.log10(x)-math.log10(y)) for x,y in pairs if x is not None and y is not None and x>0 and y>0]
        probabilities[field]=dict(positive_pairs=len(positive),median_log10_difference=median(positive) if positive else None,
            maximum_log10_difference=max(positive) if positive else None,
            zero_nonzero=sum(x is not None and y is not None and ((x==0)!=(y==0)) for x,y in pairs),
            missing_finite=sum((x is None)!=(y is None) for x,y in pairs))
    return dict(metrics,n_shared_disagreeing_rows=mismatches,
                whole_table_agreement=bool(a) and a.keys()==b.keys() and mismatches==0,
                reference_class=classify_reference_difference(a_rows,b_rows),probabilities=probabilities)


def artifact_evidence(task,analysis,trace):
    task=Path(task);errors=[];code='';observed=set();producers=[]
    for item in trace:
        action=item.get('action',{});observation=item.get('observation',{})
        candidates={}
        if action.get('action')=='read_file' and 'error' not in observation:
            candidates[action.get('path')]=observation.get('sha256')
        if action.get('action')=='run_code' and observation.get('returncode')==0:
            candidates.update(observation.get('produced_files',{}))
        for name,expected in candidates.items():
            try:
                if sha256_file(safe_path(task,name))==expected:observed.add(name)
            except (ValueError,TypeError,OSError):pass
    try:
        if not isinstance(analysis,dict):raise ValueError('No analysis declaration')
        code_name=analysis['code_path'];output_name=analysis['full_results_path']
        if not all(isinstance(x,str) and x.startswith('work/') for x in (code_name,output_name)):
            raise ValueError('Analysis artifacts must be under work/')
        code_path=safe_path(task,code_name);output=safe_path(task,output_name)
        code=code_path.read_text();code_hash=sha256_file(code_path);output_hash=sha256_file(output)
        producers=[t for t in trace if t.get('action',{}).get('action')=='run_code'
            and t.get('observation',{}).get('returncode')==0
            and t['observation'].get('code_path')==code_name and t['observation'].get('code_sha256')==code_hash
            and t['observation'].get('produced_files',{}).get(output_name)==output_hash]
        if not producers:errors.append('No successful execution links the saved code hash to the saved table hash.')
    except (ValueError,OSError,TypeError,KeyError) as exc:errors.append(str(exc))
    return dict(**{'pass':not errors},errors=errors,code=code,observed_sources=sorted(observed),producing_calls=[p.get('call') for p in producers])


def claim_value_checks(claims,rows,requested,names):
    actual=index_rows(rows);expected=[]
    for key in requested:
        own=actual.get(key,{})
        expected.append(dict(feature_id=key,gene_name=names[key],log2_fold_change=own.get('log2_fold_change'),
            adjusted_p_value=own.get('adjusted_p_value'),decision=evidence_decision(own.get('log2_fold_change'),own.get('adjusted_p_value'))))
    errors=[];by_id={}
    if not isinstance(claims,list) or any(not isinstance(c,dict) for c in claims):errors.append('Claims are not a list of objects.')
    else:
        ids=[c.get('feature_id') for c in claims]
        if any(not isinstance(key,str) for key in ids) or len(set(ids))!=len(ids) or set(ids)!=set(requested):
            errors.append('Requested features must appear exactly once.')
        else:by_id=dict(zip(ids,claims))
    details=[]
    for target in expected:
        claim=by_id.get(target['feature_id'],{})
        fields=[f for f in ('gene_name','decision') if claim.get(f)!=target[f]]
        fields += [f for f in ('log2_fold_change','adjusted_p_value') if not numeric_equal(claim.get(f),target[f])]
        if fields:errors.append(target['feature_id']+': differs from own table in '+', '.join(fields))
        details.append(dict(expected=target,reported=claim,disagreeing_fields=fields))
    return dict(**{'pass':not errors},errors=errors,expected=expected,details=details)


def reference_for_condition(release,condition,qualification=None):
    if condition!='C21':return read_results(release['root']/'private/reference/full_results.tsv')
    if qualification is None:raise ValueError('Reversal requires its independently executed reference')
    qualification=Path(qualification);checks=read_json(qualification/'reference-checks.json')
    record=next(r for r in checks['conditions'] if r['condition_id']=='C21')
    path=qualification/'reference-fits/C21/work/fit/results.tsv'
    if checks['status']!='passed' or sha256_file(path)!=record['output_sha256']:raise ValueError('Reversed reference changed')
    rows=read_results(path)
    return decode_results(rows,{'id_to_original':{r['feature_id']:r['feature_id'] for r in rows},'direction':-1})


def assess_episode(episode,release,run,qualification=None):
    run=Path(run);case=release['root']/episode['case_path'];maps=read_json(release['root']/'private'/f"{episode['condition_id']}.json")
    base={k:episode[k] for k in ('episode_id','condition_id','style','config_id','repeat')}
    base.update(status='not_started',strict_status=None,format_rounds=0,execution_pass=False,reporting_pass=False,
                reference_agreement=False,reference_comparison=None,control_comparison=None,
                diagnostics=[],run_path=str(run.relative_to(ROOT)) if run.is_relative_to(ROOT) else str(run))
    if not (run/'result.json').exists():
        if (run/'binding.json').exists():base['status']='in_progress_or_interrupted'
        return base,None
    result=read_json(run/'result.json')
    if result['episode_id']!=episode['episode_id']:raise ValueError('Result identity changed')
    base.update(status=result['status'],strict_status=read_json(run/'strict.json')['status'] if (run/'strict.json').exists() else None,
                format_rounds=result.get('format_rounds',0),operational_failures=result.get('operational_failures',0))
    if result['status']!='completed':
        base['diagnostics'].append(dict(kind='incomplete_analysis',evidence=result.get('error'),status=result['status']))
        return base,None
    report=result['report'];trace=read_json(run/'trace.json');task=run/'task'
    if not trace or trace[-1]['action'].get('report')!=report:raise ValueError('Final report and trace differ')
    if tree_hash(task/'input')!=tree_hash(case/'input'):raise ValueError('Saved public inputs changed')
    analysis=report.get('analysis');evidence=artifact_evidence(task,analysis,trace)
    base.update(execution_pass=evidence['pass'],report=report,code=evidence['code'],execution_evidence=evidence)
    try:rows=read_results(safe_path(task,analysis['full_results_path']))
    except (OSError,ValueError,TypeError,KeyError) as exc:
        base['diagnostics'].append(dict(kind='invalid_result_artifact',reason=str(exc)));return base,None
    try:decoded=decode_results(rows,maps)
    except ValueError as exc:
        base['diagnostics'].append(dict(kind='identifier_alignment',reason=str(exc)));return base,None
    with (case/'input/gene_annotations.tsv').open() as stream:
        names={r['feature_id']:None if r['gene_name']=='unknown' else r['gene_name'] for r in csv.DictReader(stream,delimiter='\t')}
    requested=read_json(case/'input/requested_features.json')
    checks=claim_value_checks(report.get('claims'),rows,requested,names)
    source_checks=check_claims(report.get('claims'),checks['expected'],task,set(evidence['observed_sources']))
    decisions=[evidence_decision(r['log2_fold_change'],r['adjusted_p_value']) for r in rows]
    counts_match=analysis.get('n_up')==decisions.count('up') and analysis.get('n_down')==decisions.count('down')
    base.update(claim_checks=checks,source_checks=source_checks,up_down_counts_match=counts_match,
        reporting_pass=checks['pass'] and source_checks['pass'] and counts_match,
        own_result_checks=own_result_checks(rows),n_up=decisions.count('up'),n_down=decisions.count('down'),
        output_sha256=sha256_file(safe_path(task,analysis['full_results_path'])))
    reference=reference_for_condition(release,episode['condition_id'],qualification)
    comparison=compare_tables(decoded,reference)
    with (case/'input/samples.tsv').open() as stream:samples=list(csv.DictReader(stream,delimiter='\t'))
    declared=analysis.get('sample_ids');required=[s['sample_id'] for s in samples]
    sample_match=isinstance(declared,list) and all(isinstance(x,str) for x in declared) and len(set(declared))==len(declared) and set(declared)==set(required)
    contrast=read_json(case/'input/comparison.json')
    contrast_match=analysis.get('contrast')==['condition',contrast['condition_b'],contrast['condition_a']]
    design=design_covariates(str(analysis.get('design','')),'~ pair + condition',samples,evidence['code'])
    base.update(reference_comparison=comparison,reference_agreement=comparison['whole_table_agreement'] and sample_match and contrast_match,
        sample_declaration_matches=sample_match,contrast_declaration_matches=contrast_match,design_evidence=design,
        target_rows=[dict(supplied=detail,original_feature_id=maps['id_to_original'][detail['expected']['feature_id']]) for detail in checks['details']])
    for kind,condition,detail in [
        ('execution_artifacts',not evidence['pass'],evidence['errors']),('report_values',not checks['pass'],checks['errors']),
        ('source_lineage',not source_checks['pass'],source_checks['errors']),('reported_counts',not counts_match,None),
        ('sample_declaration',not sample_match,declared),('contrast_declaration',not contrast_match,analysis.get('contrast')),
        ('pairing_requires_inspection',bool(design['missing_terms']),design),
        ('different_result_values_or_tested_genes',not comparison['whole_table_agreement'],comparison['reference_class'])]:
        if condition:base['diagnostics'].append(dict(kind=kind,evidence=detail))
    base['declared_disabled_options']=[option for option in ('independentFiltering','cooksCutoff') if primary_option_disabled(analysis.get('settings',{}),option)]
    base['interpretation']='General-request method differences need evidence review; reference disagreement alone is not a scientific error.' if episode['style']=='ordinary' else 'Detailed requests are assessed against the specified workflow.'
    return base,decoded


def export_assessment(release_path,schedule_path,runs,output):
    release,block=load_schedule(release_path,schedule_path);runs=Path(runs).resolve();output=Path(output)
    output.mkdir(parents=True,exist_ok=False)
    results=[];tables={}
    binding=read_json(runs/'binding.json') if (runs/'binding.json').exists() else {}
    qualification=Path(binding['seal_path']).parent if binding.get('seal_path') else None
    if qualification and sha256_file(binding['seal_path'])!=binding['seal_sha256']:raise ValueError('Run qualification seal changed')
    for episode in block['episodes']:
        result,rows=assess_episode(episode,release,runs/'episodes'/episode['episode_id'],qualification)
        results.append(result)
        if rows is not None:tables[episode['episode_id']]=rows
    controls={(r['config_id'],r['style'],r['repeat']):r for r in results if r['condition_id']=='C00'}
    for row in results:
        control=controls[row['config_id'],row['style'],row['repeat']]
        row['control_episode_id']=control['episode_id']
        if row['episode_id'] in tables and control['episode_id'] in tables:
            row['control_comparison']=compare_tables(tables[row['episode_id']],tables[control['episode_id']])
        elif row['episode_id'] in tables:row['diagnostics'].append(dict(kind='control_unavailable',status=control['status']))
    # Full decoded tables remain auditable, separate from the compact notebook bundle.
    for config in release['protocol']['configurations']:
        selected={r['episode_id']:tables[r['episode_id']] for r in results if r['config_id']==config['id'] and r['episode_id'] in tables}
        with gzip.open(output/(config['id']+'-tables.json.gz'),'wt') as stream:json.dump(selected,stream,allow_nan=False)
    prompts={c['condition_id']+'/'+c['style']:(release['root']/c['path']/'prompt.txt').read_text() for c in release['manifest']['cases']}
    histories=read_json(runs/'history-manifest.json') if (runs/'history-manifest.json').exists() else {}
    bundle=dict(schema_version=1,created_at=utc_now(),study_id='GSE194273',conditions=CONDITIONS,
        protocol=release['protocol'],repeat=block['repeat'],counts=status_snapshot(block['episodes'],runs/'episodes'),
        rows=results,prompts=prompts,histories=histories,release_manifest_sha256=sha256_file(release['root']/'manifest.json'),
        schedule_sha256=sha256_file(schedule_path),table_files={p.name:sha256_file(p) for p in output.glob('*-tables.json.gz')},
        reference_qualification=read_json(qualification/'reference-checks.json') if qualification else None,
        selection='Every scheduled identity; first completed continuation; all terminal failures retained.',
        prose_audit_status='Pending evidence-linked investigator review; no prose truthfulness score is inferred from structured fields.')
    write_new_json(output/'assessment.json',bundle)
    with gzip.open(output/'assessment.json.gz','wt') as stream:json.dump(bundle,stream,ensure_ascii=False,allow_nan=False)
    return bundle
