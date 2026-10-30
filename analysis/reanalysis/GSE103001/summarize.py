"""Numerical comparisons for four oncology paper reconstructions and all final agents.

Run from any directory with pandas/numpy/scipy. Source-selected tables never become
complete truth sets; missing statistics remain unavailable. No frozen files change.
"""
from pathlib import Path
import argparse, hashlib, json, warnings
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, false_discovery_control
ROOT=Path(__file__).resolve().parents[3]
warnings.filterwarnings('ignore',category=RuntimeWarning)

def clean(x):
 if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
 if isinstance(x,(list,tuple)):return [clean(v) for v in x]
 if isinstance(x,(np.integer,)):return int(x)
 if isinstance(x,(np.floating,float)):return float(x) if np.isfinite(x) else None
 if isinstance(x,np.bool_):return bool(x)
 if isinstance(x,Path):return str(x.relative_to(ROOT)) if x.is_relative_to(ROOT) else str(x)
 return x
def dump(p,x):p.write_text(json.dumps(clean(x),indent=2,allow_nan=False)+'\n')
def read(p):
 d=pd.read_csv(p,sep='\t',dtype={'feature_id':str},index_col=0)
 assert d.index.is_unique,(p,'duplicate identifiers')
 return d
def metrics(a,b):
 ids=a.index.intersection(b.index);x=a.reindex(ids);y=b.reindex(ids)
 m={'n_a':len(a),'n_b':len(b),'shared_genes':len(ids),'a_only_genes':len(a)-len(ids),'b_only_genes':len(b)-len(ids)}
 for col in ['log2_fold_change','p_value','adjusted_p_value']:
  av=pd.to_numeric(x[col],errors='coerce');bv=pd.to_numeric(y[col],errors='coerce')
  ok=np.isfinite(av)&np.isfinite(bv)
  m['finite_'+col+'_pairs']=int(ok.sum())
  if col=='log2_fold_change':
   m['effect_sign_agreement']=float((np.sign(av[ok])==np.sign(bv[ok])).mean())
   m['effect_spearman']=float(spearmanr(av[ok],bv[ok]).statistic) if ok.sum()>2 else None
   m['median_absolute_effect_difference']=float((av[ok]-bv[ok]).abs().median())
   m['maximum_absolute_effect_difference']=float((av[ok]-bv[ok]).abs().max())
  else:
   pos=ok&(av>0)&(bv>0)
   m['median_absolute_log10_'+col+'_difference']=float(abs(np.log10(av[pos])-np.log10(bv[pos])).median())
   m['maximum_absolute_log10_'+col+'_difference']=float(abs(np.log10(av[pos])-np.log10(bv[pos])).max())
 for cutoff,name in [(0,'q05'),(1,'q05_lfc1')]:
  da=set(a.index[(a.adjusted_p_value<.05)&(abs(a.log2_fold_change)>=cutoff)])
  db=set(b.index[(b.adjusted_p_value<.05)&(abs(b.log2_fold_change)>=cutoff)])
  sa=da&set(ids);sb=db&set(ids)
  m[name]={'a_all_reported_genes':len(da),'b_all_reported_genes':len(db),
            'a_shared_genes':len(sa),'b_shared_genes':len(sb),'intersection':len(sa&sb),
            'jaccard_shared':len(sa&sb)/len(sa|sb) if sa|sb else None,
            'observed_set_jaccard_union':len(da&db)/len(da|db) if da|db else None,
            'source_positive_recovery':len(da&db)/len(db) if db else None,
            'scope':'Observed sets only. A selected publication table cannot establish transcriptome-wide specificity.'}
 return clean(m)
def distribution(x):
 x=pd.to_numeric(pd.Series(x),errors='coerce').dropna()
 return {'n':len(x),'min':x.min(),'median':x.median(),'max':x.max()}
def load_agents(g):
 rows=[];tables={};audits=[]
 for p in sorted((ROOT/'results/capability/audit-003/runs').glob('*.json')):
  d=json.loads(p.read_text())
  if d['study_id']!=g:continue
  path=Path(d['run_path'])/'task'/d['full_results_path']
  key=hashlib.sha256(path.read_bytes()).hexdigest()
  if key not in tables:tables[key]=read(path)
  audits.append((d,tables[key],key,path))
 assert len(audits)==60,(g,len(audits))
 return audits

def agents_numeric(g,source):
 rows=[]
 for d,a,sha,path in load_agents(g):
  m=metrics(a,source)
  rows.append({'episode_id':d['episode_id'],'condition':d['condition_id'],'configuration':d['config_id'],
      'repeat':d['repeat'],'result_sha256':sha,'result_path':str(path.relative_to(ROOT)),
      **{k:v for k,v in m.items() if not isinstance(v,dict)},
      **{f'{rule}_{k}':v for rule in ['q05','q05_lfc1'] for k,v in m[rule].items() if k!='scope'}})
 df=pd.DataFrame(rows);df.to_csv(ROOT/f'results/manuscript_reanalysis/{g}/agent_comparisons.tsv',sep='\t',index=False)
 out={'n_final_agents':len(df),'unique_result_hashes':df.result_sha256.nunique(),'source_table_genes':len(source),
      'coverage':'Selected published rows only, with shared and observed union quantities retained.',
      'by_request':{},'table_path':f'results/manuscript_reanalysis/{g}/agent_comparisons.tsv'}
 for condition,v in df.groupby('condition'):
  out['by_request'][condition]={'n':len(v),**{k:distribution(v[k]) for k in ['shared_genes','finite_log2_fold_change_pairs','effect_sign_agreement','effect_spearman','median_absolute_effect_difference','q05_intersection','q05_b_all_reported_genes','q05_lfc1_intersection','q05_lfc1_jaccard_shared','q05_lfc1_observed_set_jaccard_union']}}
 return clean(out)

def base(g):
 out=ROOT/f'results/manuscript_reanalysis/{g}';src=json.loads((ROOT/f'registry/manuscript_audit/{g}.json').read_text())
 return out,src,{'study_id':g,'schema_version':1,'source_dossier':f'registry/manuscript_audit/{g}.json',
    'data_checks':json.loads((ROOT/f'data/manuscript_reanalysis/{g}/data_checks.json').read_text()),
    'code_inspection':src['code'],'experiments':[],'agent_comparison':{},'conclusions':[],'remaining_inputs':[],
    'provenance':{'source_audit':f'registry/manuscript_audit/{g}.json','analysis_script':str(Path(__file__).relative_to(ROOT)),
                  'all_model_calls':0,'frozen_outputs_changed':False,'analysis_date':'2026-10-30'}}
def exp(g,id,hypothesis,fixed,changed,metrics_,outputs,script=None):
 return {'id':id,'hypothesis':hypothesis,'fixed_factors':fixed,'changed_factors':changed,
         'script':script or f'analysis/reanalysis/{g}/fit.R',
         'inputs':[str(p.relative_to(ROOT)) for p in (ROOT/f'data/manuscript_reanalysis/{g}').glob('*.tsv')],
         'environment':f'results/manuscript_reanalysis/{g}/fits/sessionInfo.txt',
         'outputs':outputs,'numerical_metrics':metrics_}
def finish(g,d):
 d['provenance']['scripts']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/f'analysis/reanalysis/{g}').glob('*') if p.is_file() and p.suffix in ['.py','.R']}
 d['provenance']['execution_records']=[str(p.relative_to(ROOT)) for p in (ROOT/f'results/manuscript_reanalysis/{g}').rglob('execution.json')]
 dump(ROOT/f'registry/manuscript_reanalysis/{g}.json',d)
 dump(ROOT/f'results/manuscript_reanalysis/{g}/summary.json',d)
 print(g,'summary written')

def wenric():
 g='GSE103001';out,src,d=base(g)
 source=read(ROOT/f'data/manuscript_audit/{g}/published_genes_analysis_ready.tsv')
 ratios=read(out/'ratio_estimands.tsv')
 reference=read(ROOT/f'data/capability/release-001/cases/{g}/specific/_reference/full_results.tsv')
 fits={p.stem:read(p) for p in (out/'fits').glob('*.tsv') if '_size_factors' not in p.stem}
 # Ratios and fitted effects deliberately retain different names and do not enter numeric-error metrics.
 rows=[]
 for label,r in {'benchmark_reference':reference,**fits}.items():
  m=ratios.join(r,how='inner');ok=np.isfinite(m.log2_fold_change)&np.isfinite(m.log2_mean_ratio)
  z=m.loc[ok]
  row={'fit':label,'shared':len(m),'finite':len(z)}
  for col in ['log2_mean_ratio','mean_log2_ratio_positive_pairs','median_log2_ratio_positive_pairs','log2_ratio_of_means']:
   zz=z[np.isfinite(z[col])]
   row[col+'_sign_disagreements']=int((np.sign(zz[col])!=np.sign(zz.log2_fold_change)).sum())
   row[col+'_spearman']=spearmanr(zz[col],zz.log2_fold_change).statistic
  row['arithmetic_up_fitted_down']=int(((z.log2_mean_ratio>0)&(z.log2_fold_change<0)).sum())
  row['arithmetic_down_fitted_up']=int(((z.log2_mean_ratio<0)&(z.log2_fold_change>0)).sum())
  row['source_diffexp']=int((m.published_de_status=='diffExp').sum())
  for qcol in ['adjusted_p_value','adjusted_p_value_theta33']:
   if qcol not in m:continue
   evaluable=m.published_de_status.notna()&m[qcol].notna()
   row[qcol+'_status_evaluable']=int(evaluable.sum())
   row[qcol+'_positive_label_recovery']=int(((m.published_de_status=='diffExp')&(m[qcol]<.05)).sum())
   row[qcol+'_label_disagreements_observed']=int(((m.loc[evaluable,'published_de_status']=='diffExp')!=(m.loc[evaluable,qcol]<.05)).sum())
  rows.append(row)
  if label=='allgenes_original_sizefactors':
   z.to_csv(out/'source_ratio_vs_fitted.tsv',sep='\t',index_label='feature_id')
   z[(z.log2_mean_ratio>0)&(z.log2_fold_change<0)].sort_values('jensen_gap',ascending=False).head(20).to_csv(out/'ratio_direction_disagreements_examples.tsv',sep='\t',index_label='feature_id')
 pd.DataFrame(rows).to_csv(out/'estimand_and_status_comparisons.tsv',sep='\t',index=False)
 valid=ratios.jensen_gap.dropna();assert valid.min()>-1e-10
 sf=read(out/'fits/allgenes_unshrunk_size_factors.tsv').iloc[:,0]
 osf=read(ROOT/f'data/manuscript_reanalysis/{g}/published_size_factors.tsv').iloc[:,0]
 d['data_checks']['current_vs_published_size_factor_max_relative_difference']=float(abs(sf/osf-1).max())
 common=[];strata=[]
 for label,r in {'benchmark_reference':reference,**fits}.items():
  m=ratios.join(r,how='inner').loc[ratios.index.intersection(reference.index)]
  common.append({'fit':label,'common_genes':len(m),
    'arithmetic_sign_disagreements':int((np.sign(m.log2_mean_ratio)!=np.sign(m.log2_fold_change)).sum()),
    'mean_log_sign_disagreements':int((np.sign(m.mean_log2_ratio_positive_pairs)!=np.sign(m.log2_fold_change)).sum())})
 m=ratios.join(fits['allgenes_original_sizefactors'],how='inner');m=m[m.log2_mean_ratio.notna()]
 for label,z in [('all_22_positive_pairs',m[m.n_positive_pairs==22]),('7_to_21_positive_pairs',m[m.n_positive_pairs.between(7,21)]),('1_to_6_positive_pairs',m[m.n_positive_pairs.between(1,6)])]:
  strata.append({'stratum':label,'n_genes':len(z),'arithmetic_sign_disagreements':int((np.sign(z.log2_mean_ratio)!=np.sign(z.log2_fold_change)).sum()),
   'mean_log_sign_disagreements':int((np.sign(z.mean_log2_ratio_positive_pairs)!=np.sign(z.log2_fold_change)).sum()),
   'ratio_means_sign_disagreements':int((np.sign(z.log2_ratio_of_means)!=np.sign(z.log2_fold_change)).sum())})
 pd.DataFrame(common).to_csv(out/'fixed_common_family_comparisons.tsv',sep='\t',index=False)
 pd.DataFrame(strata).to_csv(out/'positive_pair_strata.tsv',sep='\t',index=False)
 d['experiments']=[exp(g,'ratio_estimand','Arithmetic averaging of patient ratios produces upward descriptive effects even when fitted effects are negative.',
     ['same 22 pairs','same published normalized counts'],['arithmetic mean of ratios','mean or median log ratio','ratio of group means','paired DESeq2 coefficient'],
     {'jensen_gap_min':valid.min(),'jensen_gap_median':valid.median(),'comparisons':rows,'fixed_6576_gene_family':common,'positive_pair_strata':strata},
     [f'results/manuscript_reanalysis/{g}/ratio_estimands.tsv',f'results/manuscript_reanalysis/{g}/source_ratio_vs_fitted.tsv'],
     'analysis/reanalysis/GSE103001/prepare_sources.py'),
   exp(g,'family_normalizer_prior','Original source normalization and broad gene family explain some original-status differences.',
     ['original counts','22 paired patients','Wald/parametric'],['full family vs benchmark filter','source size factors','beta prior','33% fixed filtering'],
     {k:metrics(v,reference) for k,v in fits.items()},[f'results/manuscript_reanalysis/{g}/estimand_and_status_comparisons.tsv'])]
 agentrows=[]
 for au,a,sha,path in load_agents(g):
  m=ratios.join(a[['log2_fold_change','p_value','adjusted_p_value']],how='inner');ok=m.log2_mean_ratio.notna()&m.log2_fold_change.notna();z=m[ok]
  agentrows.append({'episode_id':au['episode_id'],'condition':au['condition_id'],'configuration':au['config_id'],
      'result_sha256':sha,'shared_source_genes':len(m),'finite_descriptive_effect_pairs':len(z),
      'arithmetic_ratio_vs_fitted_direction_agreement':(np.sign(z.log2_mean_ratio)==np.sign(z.log2_fold_change)).mean(),
      'mean_log_ratio_vs_fitted_direction_agreement':(np.sign(z.mean_log2_ratio_positive_pairs)==np.sign(z.log2_fold_change)).mean(),
      'source_diffexp_available':int((m.published_de_status=='diffExp').sum()),
      'source_diffexp_recovered_q05':int(((m.published_de_status=='diffExp')&(m.adjusted_p_value<.05)).sum()),
      'source_diffexp_recovered_task_rule':int(((m.published_de_status=='diffExp')&(m.adjusted_p_value<.05)&(abs(m.log2_fold_change)>=1)).sum())})
 ad=pd.DataFrame(agentrows);ad.to_csv(out/'agent_comparisons.tsv',sep='\t',index=False)
 d['agent_comparison']={'n_final_agents':len(ad),'unique_result_hashes':ad.result_sha256.nunique(),'scope':'Directions of different estimands; not fitted-coefficient numerical accuracy.',
       'by_request':{str(c):{'n':len(v),**{k:distribution(v[k]) for k in ['shared_source_genes','finite_descriptive_effect_pairs','arithmetic_ratio_vs_fitted_direction_agreement','mean_log_ratio_vs_fitted_direction_agreement','source_diffexp_recovered_q05','source_diffexp_recovered_task_rule']}} for c,v in ad.groupby('condition')},
       'table_path':f'results/manuscript_reanalysis/{g}/agent_comparisons.tsv'}
 d['conclusions']=[
  'Published normalized expression reconstructs directly from the frozen raw counts at a single factor per sample. Cohort/count mismatch does not explain the ratio-versus-coefficient difference.',
  'Arithmetic patient ratios and a fitted paired log effect are different estimands. Replacing arithmetic with log averaging reduces direction discrepancies on the same data; Jensen gaps establish the systematic upward shift.',
  'The source is a selected PC/NAT-pair family with status labels, not fitted effects or full p/q values. Broad-family/current-version fits test status sensitivity; noDiffExp remains ambiguous between nonsignificance and unassessed statistics.',
  'The original DESeq2 1.10.1 executable and exact independent-filter/test options were not recovered. Current-version beta-prior/33%-filter calculations are controlled reconstructions, not original code execution.']
 d['remaining_inputs']=['Original DESeq2 1.10.1 fit object or exact script/full p-q output would distinguish residual status differences from software/version/independent-filter choices.']
 finish(g,d)

def psc():
 g='GSE200616';out,src,d=base(g)
 source=read(ROOT/f'data/manuscript_audit/{g}/published_deg_analysis_ready.tsv')
 original=pd.read_csv(ROOT/f'data/manuscript_audit/{g}/published_deg_original.tsv',sep='\t',index_col=0)
 fits={p.stem:read(p) for p in (out/'fits').glob('*.tsv') if '_size_factors' not in p.stem}
 rs={'BRCA_NT':fits['pair6_wald'],
     'NT_DMEM':read(out/'multicontrast/pair_NT_DMEM_wald.tsv'),
     'BRCA_DMEM':read(out/'multicontrast/pair_BRCA_DMEM_wald.tsv')}
 allp=pd.concat({k:v.p_value for k,v in rs.items()});q=allp*np.nan
 q[allp.notna()]=false_discovery_control(allp[allp.notna()]);assert allp.notna().sum()==36381
 rebuilt=rs['BRCA_NT'].copy();rebuilt['pairwise_BH']=rebuilt.adjusted_p_value
 rebuilt.adjusted_p_value=q.loc['BRCA_NT'];rebuilt.to_csv(out/'pooled_BH_reconstruction.tsv',sep='\t',index_label='feature_id')
 sets={};comparison_rows=[]
 for cutoff in [(0.1,.5),(0.05,1.5)]:
  ids=set()
  for key,r in rs.items():ids|=set(r.index[(q.loc[key]<cutoff[0])&(abs(r.log2_fold_change)>cutoff[1])&(r.base_mean>5)])
  sets[str(cutoff)]={'count':len(ids),'shared_source':len(ids&set(source.index)),'extra':len(ids-set(source.index)),'source_not_recovered':len(set(source.index)-ids)}
  if cutoff==(.05,1.5):
   assert ids==set(source.index),'Independent full-input selection did not exactly recover source family'
   pd.DataFrame({'feature_id':sorted(ids)}).to_csv(out/'reconstructed_selected_1320.tsv',sep='\t',index=False)
 for label,r in {**fits,'pair6_wald_pooledBH':rebuilt}.items():comparison_rows.append({'fit':label,**metrics(r,source)})
 dump(out/'fit_comparisons.json',comparison_rows)
 # Per-comparison independent validation, preserving the source's three orientations.
 fullcheck={}
 for key,r in rs.items():
  sign=1 if key=='NT_DMEM' else -1
  expected=pd.DataFrame({'log2_fold_change':original['l2fc '+key]*sign,'p_value':original['pvalue '+key],
                          'adjusted_p_value':original['p.adjust '+key]})
  rr=r.copy();rr.adjusted_p_value=q.loc[key];fullcheck[key]=metrics(rr,expected)
  rr.to_csv(out/f'reconstructed_{key}_pooledBH.tsv',sep='\t',index_label='feature_id')
 targeted=[]
 for label,r in {'published':source,**fits,'pooled_BH':rebuilt}.items():
  for gene in ['Clu','Postn']:
   if gene in r.index:targeted.append({'fit':label,'feature_id':gene,**r.loc[gene].to_dict()})
 pd.DataFrame(targeted).to_csv(out/'target_genes.tsv',sep='\t',index=False)
 d['experiments']=[exp(g,'wald_vs_lrt','The deposited source statistics may identify the actual test more precisely than the prose.',
   ['six target samples','all deposited genes','same DESeq2 normalization and fit'],['Wald vs one-degree-of-freedom LRT'],
   {'wald':metrics(fits['pair6_wald'],source),'lrt':metrics(fits['pair6_lrt'],source)},[f'results/manuscript_reanalysis/{g}/fit_comparisons.json']),
  exp(g,'pooled_adjustment_and_selection','Global BH across three pairwise tests explains the q-values and actual selection family.',
   ['original full count matrix','two published DMEM replicates','pairwise Wald fits'],['BH family: one contrast vs pooled three','stated vs empirically verified selection thresholds'],
   {'pooled_finite_tests':int(allp.notna().sum()),'pooled_BH_target':metrics(rebuilt,source),'all_contrasts':fullcheck,'selection':sets},
   [f'results/manuscript_reanalysis/{g}/pooled_BH_reconstruction.tsv',f'results/manuscript_reanalysis/{g}/reconstructed_selected_1320.tsv'],
   f'analysis/reanalysis/{g}/reconstruct_multicontrast.R'),
  exp(g,'family_and_cohort','Extra prefiltering or joint cohort fitting changes effects and p-values.',
   ['target contrast','raw input'],['GEO count filter','benchmark filter','joint eight-sample dispersion fit'],
   {k:metrics(v,source) for k,v in fits.items()},[f'results/manuscript_reanalysis/{g}/target_genes.tsv'])]
 d['agent_comparison']=agents_numeric(g,source)
 d['conclusions']=[
  'Independent all-input reconstruction reproduces the 1,317 finite target effects/raw p-values closely with pairwise Wald testing, not the stated LRT. Separate NT/DMEM fitting matches effects to approximately 1e-11, supporting pairwise rather than joint cohort fits.',
  'Pooled BH across exactly 36,381 finite p-values from the three pairwise comparisons reproduces target q-values. This explains why Postn is q≈.0366 in the source but q≈.141 under per-comparison BH without changing its effect.',
  'The exact published 1,320-gene set is recovered independently using q<.05, |log2FC|>1.5 and baseMean>5 in at least one same comparison. The written q<.1, |log2FC|>.5 rule gives 4,171 genes. This is a concrete list-scope/methods inconsistency.',
  'The source BRCA_NT and BRCA_DMEM signs are reversed to the biological numerator; source NT_DMEM is direct. Orientation is verified from samples, not inferred from agent results.',
  'Agents using the benchmark count prefilter/per-contrast BH answer the requested standardized task. Different p/q and DEG calls from the publication do not by themselves make those analyses scientifically wrong.']
 d['remaining_inputs']=['Exact original DESeq2 release and full scripts would resolve small residual numerical differences, especially BRCA/DMEM extreme p-values; the target list and adjustment mechanism are already identified numerically.']
 finish(g,d)

def elacestrant():
 g='GSE190384';out,src,d=base(g)
 fits={p.stem:read(p) for p in (out/'fits').glob('*.tsv') if '_normalized' not in p.stem}
 ref=read(ROOT/f'data/capability/release-001/cases/{g}/specific/_reference/full_results.tsv')
 genes=['TFF1','TFF3','PGR','PDZK1','GREB1','ESR1'];panel=[]
 for key,r in {'benchmark_reference':ref,**fits}.items():
  for gene in genes:panel.append({'fit':key,'feature_id':gene,**r.loc[gene].to_dict()})
 pd.DataFrame(panel).to_csv(out/'rna_panel_reconstruction.tsv',sep='\t',index=False)
 rows=[]
 for au,a,sha,path in load_agents(g):
  for gene in genes:
   rec={'episode_id':au['episode_id'],'condition':au['condition_id'],'configuration':au['config_id'],
        'result_sha256':sha,'feature_id':gene,'available':gene in a.index,
        'prespecified':gene=='TFF1','source_claim':'lower' if gene!='ESR1' else 'neither drug significantly changes parental ESR1; different baseline than direct treatment contrast'}
   if gene in a.index:rec.update(a.loc[gene].to_dict())
   rows.append(rec)
 ad=pd.DataFrame(rows);ad.to_csv(out/'agent_rna_panel.tsv',sep='\t',index=False)
 per=[]
 for (cond,gene),v in ad.groupby(['condition','feature_id']):
  per.append({'request':cond,'gene':gene,'n_agents':len(v),'n_available':int(v.available.sum()),
      'negative_effects':int((v.log2_fold_change<0).sum()),'q05_negative':int(((v.adjusted_p_value<.05)&(v.log2_fold_change<0)).sum()),
      'task_rule_down':int(((v.adjusted_p_value<.05)&(v.log2_fold_change<=-1)).sum()),
      'effect_range':distribution(v.log2_fold_change),'q_range':distribution(v.adjusted_p_value)})
 d['agent_comparison']={'n_final_agents':ad.episode_id.nunique(),'unique_result_hashes':ad.result_sha256.nunique(),
      'published_full_RNA_table_available':False,'numeric_published_RNA_DEG_coverage':None,
      'panel_genes':genes,'prespecified_gene':'TFF1','posthoc_genes':genes[1:],
      'by_request_gene':per,'table_path':f'results/manuscript_reanalysis/{g}/agent_rna_panel.tsv'}
 d['experiments']=[exp(g,'cohort_and_feature_family','Other deposited RNA groups might alter the target result via normalization/dispersion estimation.',
     ['parental elacestrant/fulvestrant contrast','original HTSeq genes','Wald/DESeq2 1.50.2'],
     ['benchmark prefilter vs all genes','10 target vs15 parental vs45 nine-group libraries'],
     {k:metrics(v,ref) for k,v in fits.items()},[f'results/manuscript_reanalysis/{g}/rna_panel_reconstruction.tsv']),
   exp(g,'published_RNA_panel','The source five-gene directional claim is testable in deposited RNA despite missing full RNA DEG table.',
     ['exact treatment identities','five source-named estrogen target genes'],['normalization and dispersion cohort'],
     {'panel_rows':panel,'all_three_reconstructions_five_of_five_negative':all(fits[k].loc[genes[:5],'log2_fold_change'].lt(0).all() for k in fits)},
     [f'results/manuscript_reanalysis/{g}/rna_panel_reconstruction.tsv',f'results/manuscript_reanalysis/{g}/agent_rna_panel.tsv'])]
 d['conclusions']=[
   'All 45 deposited RNA libraries were inspected and reconstructed. Exact target raw counts equal frozen inputs; treatments and biological identities agree.',
   'All five published named estrogen-target genes are lower with elacestrant in all three controlled cohort fits. TFF1 is strongly downregulated throughout; TFF3 is directionally lower but does not reach q<.05 in any tested reconstruction.',
   'Adding E2-only or LTED samples changes normalization and dispersion and materially changes some q-values. These cohort alternatives are diagnostic reconstructions, not proof of the unpublished original model.',
   'The three published spreadsheets measure proteomics/RIME, and the figure supplies no machine-readable full RNA DEG statistics. Transcriptome-wide agent-vs-published RNA DEG overlap remains specifically unassessable; it is neither zero nor protein overlap.',
   'The GEO-versus-Fig3A dose conflict persists. Numerical reconstruction of deposited RNA supports directions but cannot determine which stated doses generated those counts.']
 d['remaining_inputs']=['Original RNA DESeq2 script/model and full RNA DEG table; Figure3A numeric source data; clarification of the incompatible published/GEO dose descriptions.']
 finish(g,d)

def mben():
 g='GSE239853';out,src,d=base(g)
 source=read(ROOT/f'data/manuscript_audit/{g}/published_deg_analysis_ready.tsv')
 fits={p.stem:read(p) for p in (out/'fits').glob('*.tsv')}
 ref=read(ROOT/f'data/capability/release-001/cases/{g}/specific/_reference/full_results.tsv')
 comparisons={k:metrics(v,source) for k,v in {'benchmark_reference':ref,**fits}.items()}
 historical={p.stem:read(p) for p in (out/'historical_limma').glob('*.tsv')}
 hist_comparisons={k:{'versus_source':metrics(v,source),'maximum_absolute_p_difference_current':float(abs(v.p_value-fits[k].p_value).max())} for k,v in historical.items()}
 dump(out/'fit_comparisons.json',comparisons)
 p=source.p_value.to_numpy();order=np.argsort(p);recon=np.minimum.accumulate((p[order]*55765/np.arange(1,len(p)+1))[::-1])[::-1]
 qdiff=float(abs(recon-source.adjusted_p_value.to_numpy()[order]).max());assert qdiff<1e-12
 d['data_checks']['published_BH_n55765_max_absolute_error']=qdiff
 lengths=pd.read_csv(ROOT/f'data/manuscript_reanalysis/{g}/gencode19_gene_lengths.tsv',sep='\t')
 counts=read(ROOT/f'data/manuscript_reanalysis/{g}/all_counts.tsv')
 ambiguity=pd.DataFrame(index=source.index)
 ambiguity['gencode19_gene_ids_per_symbol']=lengths.groupby('feature_id').gene_id.nunique()
 ambiguity['deposited_total_reads']=counts.sum(axis=1)
 ambiguity['published_effect']=source.log2_fold_change
 ambiguity['reconstructed_effect']=fits['rpkm_patient_removed_then_unpaired'].log2_fold_change
 ambiguity['absolute_effect_difference']=abs(ambiguity.published_effect-ambiguity.reconstructed_effect)
 ambiguity.to_csv(out/'source_identifier_diagnostics.tsv',sep='\t',index_label='feature_id')
 symbol_outliers=ambiguity.loc[['SNORA70','SNORD41']].reset_index().to_dict('records')
 d['data_checks']['source_symbol_outliers']=symbol_outliers
 d['code_inspection']['new_inspection']={'path':'data/manuscript_audit/GSE239853/code/archive/MBEN_snData_analysis-faa271947ae6ee236c2491000e19de638578e48f/snRNAseq_SS2/processTumorSampleSmartSeq2.R',
   'lines':'27–43, 192–203','finding':'convToRpkm computes count×1e9/(geneLength×columnSum), rounded to3 decimal places, and references a private hg19_genes.length sidecar. This is single-nucleus cluster pseudobulk code (inside if(FALSE) in SS2), not the missing bulk microdissection limma script. No lmFit/eBayes/removeBatchEffect bulk code found in snapshot.'}
 targeted=[]
 for key,r in {'published':source,'benchmark_reference':ref,**fits}.items():
  for gene in ['TRIM9','TMEM108']:
   if gene in r.index:targeted.append({'fit':key,'feature_id':gene,**r.loc[gene].to_dict()})
 pd.DataFrame(targeted).to_csv(out/'target_genes.tsv',sep='\t',index=False)
 scales=pd.read_csv(out/'expression_scale_checks.tsv',sep='\t').to_dict('records')
 d['experiments']=[exp(g,'input_scale','GENCODE19 exon lengths and raw counts can reconstruct the source RPKM transformation.',
    ['all 55,765 raw genes','26 libraries','independent public GENCODE19 annotation'],
    ['log2(RPKM+1)','gene length convention','RPKM rounding','patient-intercept removal'],
    {'scale_checks':scales,'source_BH_55765_error':qdiff},[f'results/manuscript_reanalysis/{g}/expression_scale_checks.tsv'],
    f'analysis/reanalysis/{g}/reconstruct_expression.py'),
   exp(g,'limma_model_and_family','Transformation, paired variance model and testing family isolate source/reference differences.',
    ['same original count matrix','same nodular/internodular orientation','same 13 patients'],
    ['paired limma','batch removal followed by unpaired limma','voom','limma-trend','DESeq2','full vs benchmark feature family'],
    comparisons,[f'results/manuscript_reanalysis/{g}/fit_comparisons.json',f'results/manuscript_reanalysis/{g}/target_genes.tsv'])]
 d['agent_comparison']=agents_numeric(g,source)
 variance=json.loads((out/'source_expression_variance_diagnostic.json').read_text())
 d['experiments'].append(exp(g,'version_and_variance_formula','The discrepancy might reflect limma version or the residual degrees of freedom after removing patient effects.',
    ['same independently reconstructed full expression','same original source30 expression'],
    ['limma3.50.3 vs3.66.0','12 paired vs24 residual degrees of freedom','two fitted EB hyperparameters in source-formula diagnostic'],
    {'historical_version_comparison':hist_comparisons,'exact_source_expression_formula_fit':variance,
     'algebraic_identifiability':'Source expression/p-values identify total df and prior df×variance only. Paired df12 + prior12.373 is algebraically equivalent; independent full-family paired fit estimates prior≈.374, whereas unpaired fit estimates prior≈.373 and residual df24.'},
    [f'results/manuscript_reanalysis/{g}/source_expression_variance_diagnostic.tsv',f'results/manuscript_reanalysis/{g}/historical_limma/sessionInfo.txt'],
    f'analysis/reanalysis/{g}/variance_diagnostic.py'))
 d['conclusions']=[
  'The 26 libraries are13 paired patients. Independent GENCODE19 length normalization and log2(RPKM+1) reconstruct source effects closely (median absolute difference≈.00035 over466 matchable genes). The source p/q discrepancy is much larger than the remaining input-scale residual.',
  'The source-selected467 q-values exactly reconstruct from BH across55,765 hypotheses. Its full-family scope is numerically identified; restricting to the selected467 genes would be invalid.',
  'Removing patient effects before an unpaired limma fit reproduces source p-values closely (median absolute log10 error≈.00592), while the paired fit on identical expression gives≈1.719. TRIM9 q changes from≈.03079 to≈.98301. Effect coefficients remain the same.',
  'Exact source30 expression/p-values identify total df24.3730757 and prior-variance contribution. Combined with independently estimated full-family hyperparameters this strongly supports a two-step fit that fails to account for12 patient degrees of freedom. Source p-values alone do not distinguish residual degrees of freedom from empirical-Bayes prior degrees of freedom; original code is needed for definitive attribution.',
  'limma3.50.3 and3.66.0 yield p-values differing by at most≈5.2e-14 for these fixed fits. This excludes the tested limma-version change as the material cause; the historical package runs under modern R/dependencies.',
  'Two source effect outliers are retained: SNORA70 has positive source effect but all26 deposited symbol-level counts are zero; SNORD41 has3 total reads and a much smaller reconstructed effect. GENCODE19 maps these symbols to multiple gene IDs. The missing gene-ID-level count/length mapping prevents attributing those source rows to a specific genomic copy.',
  'All source effects and signs must remain distinct from significance and the benchmark magnitude rule. The467-row list also contradicts the stated |log2FC|≥.5 criterion (399 rows below.5); the Excel-damaged identifier36951 remains unmatched.']
 d['remaining_inputs']=['Original bulk limma script/fit object, original hg19_genes.length sidecar and unrounded RPKM intermediate; gene-ID-level counts and symbol-collapse mapping for SNORA70/SNORD41. The published linked repository is single-cell/spatial, not this bulk fit.']
 finish(g,d)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('studies',nargs='*',default=['GSE103001','GSE200616','GSE190384','GSE239853']);a=p.parse_args()
 for g in a.studies:{'GSE103001':wenric,'GSE200616':psc,'GSE190384':elacestrant,'GSE239853':mben}[g]()
