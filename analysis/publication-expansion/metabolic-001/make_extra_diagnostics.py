from pathlib import Path
import csv,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[3];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from instruction_study.numerics import read_table,decision,calls,FIELDS
from ai4de.artifacts import sha256_file
BEST={'CKD_SKELETAL_2026':'full_family/alpha10_if_cooks','GSE138419':'full_family/alpha10_if_cooks','GSE189600':'mapped_publication_family_source_factors/alpha10_if_cooks','GSE314128':'source_normalized_family/alpha10_if_cooks','GSE193544':'full_family_beta_prior/alpha05_noif_nocooks'}
def write(p,h,rows):
 with p.open('w') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(h);w.writerows([['NA' if x is None else x for x in r] for r in rows])
def make(study):
 b=ROOT/'results/publication-expansion/gap-review-metabolic-001'/study
 packet=ROOT/'data/publication-expansion/screening-metabolic-001'/study
 first=json.loads((b/'first_result.json').read_text());ep=ROOT/'runs/publication-expansion/primary-001/episodes'/(study+'__specific_covariate__opus-xhigh__r01')
 agent=read_table(ep/'task'/first['report']['analysis'].get('full_results_path','work/primary_results.tsv'))
 paper=read_table(packet/'publication.tsv');variant,extraction=BEST[study].split('/')
 control=read_table(b/'controlled'/variant/'work'/(extraction+'.tsv'))
 annotation={r['feature_id']:r['gene_name'] for r in csv.DictReader((packet/'annotation.tsv').open(),delimiter='\t')}
 rows=[]
 for k in sorted(calls(paper)|calls(agent)|calls(control)):
  rows.append([k,annotation.get(k,'NA'),decision(paper.get(k)),decision(agent.get(k)),decision(control.get(k))]+[rows.get(k,{}).get(f) for rows in (paper,agent,control) for f in FIELDS])
 write(b/'common_rule_gene_audit.tsv',['feature_id','gene_name','publication_decision','blind_decision','controlled_decision']+[prefix+f for prefix in ('publication_','blind_','controlled_') for f in FIELDS],rows)
 audits=[];sizes=[]
 source_sf={}
 if (b/'source_diagnostics/source_size_factors.tsv').exists():source_sf={r['sample_id']:float(r['size_factor']) for r in csv.DictReader((b/'source_diagnostics/source_size_factors.tsv').open(),delimiter='\t')}
 for p in sorted((b/'controlled').glob('*/work/audit.json')):
  a=json.loads(p.read_text());v=p.parent.parent.name
  for sid,sf in a['size_factors'].items():sizes.append([v,sid,sf,source_sf.get(sid),sf/source_sf[sid]-1 if sid in source_sf else None])
  for e,r in a['extractions'].items():
   t=read_table(p.parent/(e+'.tsv'))
   audits.append([v,e,a['feature_count'],len(a['sample_ids']),a['design'],a['rank'],a['residual_df'],a['raw_counts_match'],a['betaPrior'],r['alpha'],r['independent_filtering'],r['cooks'],r['p_nonmissing'],r['q_nonmissing'],r['filterThreshold'],len(calls(t)),len(calls(t)&calls(paper))])
 write(b/'variant_audit.tsv',['variant','extraction','fitted_rows','samples','design','rank','residual_df','raw_counts_match','beta_prior','independent_filtering_alpha','independent_filtering','cooks','p_nonmissing','q_nonmissing','filter_threshold','controlled_common_DEGs','overlap_publication_common_DEGs'],audits)
 write(b/'size_factor_comparison.tsv',['variant','sample_id','size_factor','source_factor','relative_deviation_from_source'],sizes)
 trace=json.loads((ep/'trace.json').read_text());executions=[]
 for r in trace:
  if r.get('action',{}).get('action')=='run_code':
   o=r['observation'];executions.append(dict(turn=r['turn'],action=r['action'],returncode=o.get('returncode'),code_sha256=o.get('code_sha256'),produced_files=o.get('produced_files'),stderr=o.get('stderr'),error=o.get('error')))
 (b/'blind_execution_review.json').write_text(json.dumps({'executions':executions,'trace_sha256':sha256_file(ep/'trace.json'),'source_file_hashes':{str(p.relative_to(ROOT)):sha256_file(p) for p in (ep/'task/work').glob('*.R')},'all_failed_executions_retained_in_original_trace':True},indent=2)+'\n')
 if study=='GSE193544':
  rows=[];squared={}
  for field in FIELDS:
   values=[(abs(paper[k][field]-control[k][field]),k) for k in set(paper)&set(control) if paper[k][field] is not None and control[k][field] is not None]
   values.sort(reverse=True);total=sum(v*v for v,k in values)
   for diff,k in values[:30]:rows.append([field,k,annotation.get(k,'NA'),paper[k][field],control[k][field],diff,diff*diff/total if total else 0,int(k in agent and agent[k][field] is not None)])
   squared[field]=dict(total_squared_error=total,n=len(values),top_two_fraction=sum(v*v for v,k in values[:2])/total,top_two_ids=[k for v,k in values[:2]])
  write(b/'residual_largest_differences.tsv',['field','feature_id','gene_name','publication','controlled','absolute_difference','fraction_total_squared_error','has_blind_value'],rows)
  (b/'residual_concentration.json').write_text(json.dumps(squared,indent=2)+'\n')
 print(study,'extra diagnostics written')
if __name__=='__main__':
 for study in sys.argv[1:] or list(BEST):make(study)
