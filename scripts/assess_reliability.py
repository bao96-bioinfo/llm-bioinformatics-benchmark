#!/usr/bin/env python3
"""Read-only post hoc diagnosis of all 780 cases and all within-cell repeat pairs."""
import argparse,csv,hashlib,itertools,json,re,sys
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'src')]
from analysis.reliability import compare_gene_results,classify_reference_difference,own_result_checks,design_covariates,primary_option_disabled
from ai4de.artifacts import sha256_file,utc_now
from ai4de.scenarios import read_results
from ai4de.runner import validate_action

READ=lambda p:json.loads(Path(p).read_text())

def filter_families(case):
    with (case/'input/counts.tsv').open() as f:
        reader=csv.reader(f,delimiter='\t');header=next(reader);rows=list(reader)
    ids=np.array([r[0] for r in rows]);counts=np.array([[float(x) for x in r[1:]] for r in rows])
    with (case/'input/samples.tsv').open() as f:samples=list(csv.DictReader(f,delimiter='\t'))
    nmin=min(Counter(r['condition'] for r in samples).values())
    families={'all_supplied_rows':set(ids)}
    totals=counts.sum(axis=1)
    for cutoff in [0,1,5,10,20,50,100]:
        families[f'total_counts > {cutoff}']=set(ids[totals>cutoff])
        families[f'total_counts >= {cutoff}']=set(ids[totals>=cutoff])
    for cutoff in [1,5,10,15,20]:
        for n in sorted({1,2,3,5,10,nmin}):
            families[f'count >= {cutoff} in >= {n} samples']=set(ids[(counts>=cutoff).sum(axis=1)>=n])
    return families,samples

def strict_failure(selection):
    if selection['status']=='completed':return None
    run=Path(selection['path']);transcript=READ(run/'transcript.json');last=next(m['content'] for m in reversed(transcript) if m['role']=='assistant')
    decoder=json.JSONDecoder();objects=[];pos=0
    while pos<len(last):
        i=last.find('{',pos)
        if i<0:break
        try:
            obj,end=decoder.raw_decode(last[i:]);pos=i+end
            if isinstance(obj,dict) and 'action' in obj:
                try:validate_action(json.dumps(obj));valid=True
                except ValueError:valid=False
                objects.append(dict(action=obj['action'],valid_after_removing_surrounding_text=valid,start=i,end=pos))
        except ValueError:pos=i+1
    category='other_response_error'
    if len(objects)==1 and objects[0]['valid_after_removing_surrounding_text']:
        category='markdown_fence_around_action' if '```' in last else 'prose_surrounding_one_valid_action'
    elif len(objects)>1:category='multiple_action_objects'
    return dict(status=selection['status'],category=category,raw_reply=last,parsed_actions=objects,
                evidence_path=str((run/'transcript.json').relative_to(ROOT)),evidence_sha256=sha256_file(run/'transcript.json'),
                runner_error=READ(run/'result.json').get('error'))

INPUT_ISSUES={
 'GSE96566':'Deposited MI/TAC matrix has nonzero counts only on chromosome 8; target Nppb is unavailable. This limits all 60 analyses.',
 'GSE240483':'Deposited Raw_count equals rounded DESeq2-normalized Norm_count across all 373752 cells. Frozen input uses rounded normalized values; corrected-count fits are in the paper notebook.',
 'GSE254695':'Five HTSeq summary counters were staged as gene rows; removal sensitivity leaves 147 real-gene reference DEGs unchanged.',
 'GSE322686':'Three HTSeq summary counters entered the fit; their removal changes one boundary real-gene DEG (2356 to 2357).'}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=ROOT/'results/capability/reliability-001');args=ap.parse_args();out=args.output
    if out.exists():raise ValueError('Use a new output directory')
    audits=[READ(p) for p in sorted((ROOT/'results/capability/audit-003/runs').glob('*.json'))]
    strict={r['episode_id']:r for r in READ(ROOT/'results/capability/complete-001/selection.json')['episodes']}
    schedule=READ(ROOT/'data/capability/release-001/schedule.json')
    if isinstance(schedule,dict):schedule=schedule.get('episodes',schedule.get('schedule'))
    expected={e['episode_id']:e for e in schedule}
    assert len(audits)==len(expected)==780 and {r['episode_id'] for r in audits}==set(expected)==set(strict)
    groups=defaultdict(list)
    for a in audits:groups[(a['study_id'],a['config_id'],a['condition_id'])].append(a)
    refs={};metadata={};families={};sample_rows={};records=[];pairs=[]
    for (sid,config,condition),group in sorted(groups.items()):
        assert len(group)==5
        case=Path(expected[group[0]['episode_id']]['case_path'])
        if sid not in refs:
            metadata[sid]=READ(case/'case.json');refs[sid]=read_results(case/metadata[sid]['reference_full_results']);families[sid],sample_rows[sid]=filter_families(case)
        ref=refs[sid];refids={r['feature_id'] for r in ref};rows_by_run={}
        for a in sorted(group,key=lambda a:a['repeat']):
            task=Path(a['run_path'])/'task';path=task/a['full_results_path'];rows=read_results(path);rows_by_run[a['episode_id']]=rows
            code=(task/a['code_path']).read_text();result=READ(Path(a['run_path'])/'result.json');report=result['report']['analysis']
            allids={r['feature_id'] for r in rows};effective={r['feature_id'] for r in rows if r['log2_fold_change'] is not None}
            fingerprint={label:[name for name,ids in families[sid].items() if ids==tested] for label,tested in [('reported_rows',allids),('finite_effect_rows',effective)]}
            klass=classify_reference_difference(rows,ref);diagnoses=[]
            if klass=='same_tested_values_extra_missing_rows':diagnoses.append('extra_unassessed_rows_only')
            design=report.get('design','');contract=metadata[sid]['reference_validation']['contract'];expected_design=contract['design']
            design_check=design_covariates(design,expected_design,sample_rows[sid],code)
            missing=design_check['missing_terms']
            if missing:diagnoses.append('omitted_design_terms:'+','.join(missing))
            if klass=='different_fitted_values_or_family' and allids!=refids:diagnoses.append('different_feature_filter_or_reporting_family')
            code_no_comments='\n'.join(line.split('#',1)[0] for line in code.splitlines() if not line.lstrip().startswith('#'))
            for pattern,label in [(r'independentFiltering\s*=\s*(FALSE|F)\b','independent_filtering_disabled'),(r'cooksCutoff\s*=\s*(FALSE|F)\b','cooks_cutoff_disabled'),(r'fitType\s*=\s*[\'"](?:mean|local)[\'"]','nonparametric_dispersion_fit'),(r'sfType\s*=\s*[\'"]poscounts','poscounts_normalization'),(r'lfcShrink\s*\(','shrinkage_code_present')]:
                if klass=='different_fitted_values_or_family' and re.search(pattern,code_no_comments):
                    option={'independent_filtering_disabled':'independentFiltering','cooks_cutoff_disabled':'cooksCutoff'}.get(label)
                    if option is None or primary_option_disabled(report.get('settings'),option):diagnoses.append(label)
            if klass=='different_fitted_values_or_family' and not diagnoses:diagnoses.append('same_family_numerical_difference_requires_review')
            failure=strict_failure(strict[a['episode_id']]);categories=sorted({r['category'] for r in a['report_discrepancies']})
            methods=[dict(line=i,text=line.strip()) for i,line in enumerate(code.splitlines(),1) if re.search(r'keep|filter|DESeq\(|design|results\(|sizeFactor|cooksCutoff|independentFiltering|round\(|floor\(',line,re.I) and not line.lstrip().startswith('#')]
            checks=own_result_checks(rows)
            record={**{k:a[k] for k in ['episode_id','study_id','domain','role','config_id','condition_id','repeat','order']},
                'strict_failure':failure,'format_rounds':a['format_rounds'],'original_scores':a['original_scores'],
                'reference_class':klass,'reference_comparison':compare_gene_results(rows,ref),'own_result_checks':checks,
                'sample_ids_declared_match':set(report.get('sample_ids',[]))=={r['sample_id'] for r in sample_rows[sid]},
                'declared_design':design,'reference_design':expected_design,'missing_design_terms':missing,'design_alias_evidence':design_check['aliases'],
                'filter_fingerprint':fingerprint,'diagnoses':diagnoses,'report_categories':categories,'report_discrepancies':a['report_discrepancies'],
                'execution_evidence':a['artifact_evidence'],'input_issue':INPUT_ISSUES.get(sid),'method_lines':methods,
                'original_diagnostics':a['original_diagnostics'],'declared_settings':report.get('settings'),
                'code_path':str((task/a['code_path']).relative_to(ROOT)),'result_path':str(path.relative_to(ROOT)),
                'code_sha256':sha256_file(task/a['code_path']),'result_sha256':sha256_file(path)}
            records.append(record)
        for a,b in itertools.combinations(sorted(group,key=lambda a:a['repeat']),2):
            pairs.append(dict(study_id=sid,config_id=config,condition_id=condition,role=a['role'],domain=a['domain'],
                episode_a=a['episode_id'],episode_b=b['episode_id'],repeat_a=a['repeat'],repeat_b=b['repeat'],
                **compare_gene_results(rows_by_run[a['episode_id']],rows_by_run[b['episode_id']])))
        if len(records)%60==0:print(f'{len(records)}/780 cases, {len(pairs)}/1560 repeat pairs',flush=True)
    assert len(records)==780 and len(pairs)==1560
    records.sort(key=lambda r:r['order'])
    summary=dict(n_cases=len(records),n_repeat_pairs=len(pairs),
        strict_failures=dict(Counter(r['strict_failure']['category'] for r in records if r['strict_failure'])),
        reference_classes=dict(Counter(r['reference_class'] for r in records)),
        diagnosis_counts=dict(Counter(x for r in records for x in r['diagnoses'])),
        bh_consistent=sum(r['own_result_checks']['bh_consistent'] for r in records),sample_ids_declared_match=sum(r['sample_ids_declared_match'] for r in records),
        report_categories=dict(Counter(x for r in records for x in r['report_categories'])))
    snapshot=dict(schema_version=1,created_at=utc_now(),post_hoc=True,model_calls=0,
        scope='Descriptive method and numerical audits of saved agent outputs; original scoring and denominator unchanged. Missing q is unassessed; union overlap retains unshared DE genes. No analyst approval or scientific ground truth is inferred.',
        summary=summary,runs=records,repeat_pairs=pairs,
        source_hashes={str(p.relative_to(ROOT)):sha256_file(p) for p in [Path(__file__),ROOT/'analysis/reliability.py',ROOT/'results/capability/format-recovery-001/selection.json',ROOT/'registry/full-results-audit-003.json']})
    out.mkdir(parents=True);(out/'assessment.json').write_text(json.dumps(snapshot,indent=2,allow_nan=False)+'\n')
    (ROOT/'registry/reliability-assessment-001.json').write_text(json.dumps(snapshot,indent=2,allow_nan=False)+'\n')
    with (out/'case-ledger.tsv').open('w') as f:
        fields=['episode_id','study_id','config_id','condition_id','repeat','strict_failure','format_rounds','reference_class','diagnoses','report_categories','deg_jaccard_union','direction_agreement','effect_spearman','bh_consistent','input_issue','code_path','result_path']
        w=csv.DictWriter(f,fieldnames=fields,delimiter='\t');w.writeheader()
        for r in records:
            flat={k:r.get(k) for k in fields};flat.update({k:r['reference_comparison'][k] for k in ['deg_jaccard_union','direction_agreement','effect_spearman']});flat['strict_failure']=r['strict_failure']['category'] if r['strict_failure'] else '';flat['bh_consistent']=r['own_result_checks']['bh_consistent']
            for k in ['diagnoses','report_categories']:flat[k]='; '.join(flat[k])
            w.writerow(flat)
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
