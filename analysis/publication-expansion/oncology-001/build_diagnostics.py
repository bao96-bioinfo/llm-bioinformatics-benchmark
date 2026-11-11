"""Summarize preserved reviewer tables on matched and source-defined scopes."""
import csv
import sys
from reviewlib import *
from instruction_study.numerics import decision
from instruction_study.assessment import table_agreement

study=sys.argv[1]; p=paths(study)
paper=read_table(p['private']/'publication.tsv')
primary_path=p['ep']/'task/work/primary_results.tsv'
primary=read_table(primary_path)
spec=read_json(p['private']/'spec.json')
rule=known_rule(spec.get('publication_rule'))
labels=p['private']/'publication_original_labels.tsv'
original_selected=None
if labels.exists():
    lab=read_original_labels(labels);original_selected={k for k,v in lab.items() if v in ('up','down')}
elif rule:
    original_selected=calls(paper,**rule)
variants={'blind_primary':primary_path}
if study=='GSE136630':
    variants['blind_condition_only_diagnostic']=p['ep']/'task/work/diagnostic_condition_only_results.tsv'
for f in sorted(p['analysis'].glob('controls-*/work/*_alpha*.tsv')):
    variants[f.parent.parent.name+'__'+f.stem]=f
for f in sorted(p['output'].glob('control_*_BH_family.tsv')):
    variants[f.stem]=f
scopes={'all_available_publication_rows':None,'fixed_primary_shared_rows':set(paper)&set(primary),
        'publication_standard_DEGs':calls(paper)}
complete_intersection=p['analysis']/'source18_common_counts.tsv'
if complete_intersection.exists():
    with complete_intersection.open() as stream:
        complete_ids={r['feature_id'] for r in csv.DictReader(stream,delimiter='\t')}
    scopes['fixed_primary_and_complete18_intersection']=set(paper)&set(primary)&complete_ids
if original_selected is not None:scopes['publication_original_DEGs']=original_selected
records={};summary=[]
for name,path in variants.items():
    tab=read_table(path)
    records[name]=dict(table_path=rel(path),sha256=sha(path),scopes={})
    for scope,subset in scopes.items():
        m=compare_tables(paper,tab,subset);records[name]['scopes'][scope]=m
        row=dict(variant=name,scope=scope,table_rows=len(tab),shared_rows=m['shared_rows'])
        for field in FIELDS:
            s=m[field];o=s['original']
            for key in ['n','mse','pearson_r','spearman_rho','exact','median_absolute_difference']:
                row[field+'_'+key]=o[key]
            row[field+'_missing_result']=s['missing_second']
            if field=='log2_fold_change':
                row[field+'_same_direction']=s['same_direction']
                for key in ['0.001','0.01','0.1']:
                    row[field+'_within_'+key]=s['within_absolute'][key]
            else:
                row[field+'_positive_n']=s['negative_log10']['n']
                row[field+'_log_mse']=s['negative_log10']['mse']
                row[field+'_median_ratio']=s['ratios']['median']
                row[field+'_one_zero']=s['one_zero'];row[field+'_both_zero']=s['both_zero']
                for key in ['1.01','1.1','2','10']:
                    row[field+'_within_factor_'+key]=s['ratios']['within_factor'][key]
        summary.append(row)
new_json(p['output']/'all_diagnostic_comparisons.json',records)
with (p['output']/'diagnostic_metrics.tsv').open('x') as stream:
    writer=csv.DictWriter(stream,fieldnames=list(summary[0]),delimiter='\t');writer.writeheader();writer.writerows(summary)
inspection=p['analysis']/'inspection/work'
check=dict(inspection=read_json(inspection/'inspection.json'),agreements={})
for name in ['saved_object_results.tsv','target_from_saved_fit.tsv','independent_replay.tsv']:
    check['agreements'][name]=table_agreement(primary,read_table(inspection/name))
new_json(p['output']/'model_inspection_review.json',check)
with (p['public']/'counts.tsv').open() as stream:
    count_ids={r['feature_id'] for r in csv.DictReader(stream,delimiter='\t')}
coverage=[]
for fid,row in paper.items():
    r=primary.get(fid)
    coverage.append(dict(feature_id=fid,has_source_counts=fid in count_ids,in_primary_table=fid in primary,
        source_standard_call=decision(row),primary_standard_call=decision(r),
        source_original_DEG=None if original_selected is None else fid in original_selected,
        source_effect_available=row['log2_fold_change'] is not None,source_p_available=row['p_value'] is not None,
        source_q_available=row['adjusted_p_value'] is not None,
        primary_effect_available=r is not None and r['log2_fold_change'] is not None,
        primary_p_available=r is not None and r['p_value'] is not None,
        primary_q_available=r is not None and r['adjusted_p_value'] is not None))
with (p['output']/'publication_feature_coverage.tsv').open('x') as stream:
    writer=csv.DictWriter(stream,fieldnames=list(coverage[0]),delimiter='\t');writer.writeheader();writer.writerows(coverage)
print(study, 'variants',len(variants),'diagnostic rows',len(summary),'inspection',check['agreements'])
