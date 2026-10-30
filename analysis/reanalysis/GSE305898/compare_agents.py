"""Quantify the 60 actual saved claims and the cause of four ordinary CD44 decision changes."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'GSE194273'))
from metrics import *
out=ROOT/'results/manuscript_reanalysis/GSE305898';cl='ENSG00000026508.21';rows=[]
ref=read(ROOT/'data/capability/release-001/cases/GSE305898/specific/_reference/full_results.tsv')
for p in sorted((ROOT/'results/capability/audit-003/runs').glob('*.json')):
 a=json.loads(p.read_text())
 if a['study_id']!='GSE305898':continue
 original=read(Path(a['run_path'])/'task'/a['full_results_path']);r=original.loc[cl];lfc=float(r.log2_fold_change);q=float(r.adjusted_p_value)
 if abs(lfc-2.39798580817463)<1e-10:model='dox_3pairs_reference';IF=True
 elif abs(lfc-2.39777997126916)<1e-10:model='dox_3pairs_sum10';IF=q<.05
 elif abs(lfc-2.39797864997055)<1e-10:model='dox_3pairs_allnonzero' if abs(q-.0495871938214845)<1e-10 else 'dox_3pairs_noprefilter';IF=q<.05
 else:raise ValueError((a['episode_id'],lfc,q))
 reconstructed=read(out/model/'results.tsv')
 if not IF:reconstructed['adjusted_p_value']=bh(reconstructed.p_value)
 assert abs(reconstructed.loc[cl,'log2_fold_change']-lfc)<1e-10
 assert abs(reconstructed.loc[cl,'adjusted_p_value']-q)<1e-10
 co=compare(original,ref);co.pop('rule');rows.append({'episode_id':a['episode_id'],'config_id':a['config_id'],'condition_id':a['condition_id'],'repeat':a['repeat'],'lfc':lfc,'p_value':float(r.p_value),'adjusted_p_value':q,'combined_rule_pass':bool(q<.05 and abs(lfc)>=1),'reconstructed_workflow':model,'independent_filtering':IF,'claim_q_reconstruction_absolute_error':float(abs(reconstructed.loc[cl,'adjusted_p_value']-q)),'original_table':str((Path(a['run_path'])/'task'/a['full_results_path']).relative_to(ROOT)),**co})
assert len(rows)==60
pd.DataFrame(rows).to_csv(out/'all60_agent_reference_and_causal_comparison.tsv',sep='\t',index=False)
s={'n_agents':60,'all_CD44_effects_positive':all(r['lfc']>0 for r in rows),'specific_passes':sum(r['condition_id']=='specific' and r['combined_rule_pass'] for r in rows),'ordinary_passes':sum(r['condition_id']=='ordinary' and r['combined_rule_pass'] for r in rows),'ordinary_total':sum(r['condition_id']=='ordinary' for r in rows),'ordinary_threshold_failures':[r for r in rows if r['condition_id']=='ordinary' and not r['combined_rule_pass']],'all60_claims_reconstructed_to_tolerance':1e-10,'workflows':pd.DataFrame(rows).groupby(['reconstructed_workflow','independent_filtering']).agg(n_agents=('episode_id','size'),CD44_lfc=('lfc','first'),CD44_q=('adjusted_p_value','first')).reset_index().to_dict('records'),'interpretation':'The four ordinary not-supported calls arise from explicit no-independent-filtering BH over a wider family. Same effect direction and essentially same raw p; this is threshold sensitivity, not four biological reversals.'}
dump(s,out/'agent_comparison_summary.json')
# Figure4d visible labelled genes are selected by the source figure, not fitted significance.
genes='ALDH1A1 SETBP1 HMGB1 HMGB2 STMN1 CENPF BUB1 CCNB2 CENPK BIRC5 AURKB CDC20 CDK1 LMNB1 TOP2A MKI67 KIF22 TP53I3 LAMP1 RTN4 CDKN1A GDF15 AHNAK2 ANGPTL4 CXCL8 CD44 PLAU CD59'.split()
a=pd.read_csv(ROOT/'data/manuscript_reanalysis/GSE305898/annotation.tsv',sep='\t');a=a[a.gene_name.isin(genes)].set_index('gene_name');assert a.index.is_unique
n=pd.read_csv(out/'HUVEC15_joint_unpaired/normalized_counts.tsv',sep='\t').set_index('feature_id');n=n.loc[a.loc[genes,'feature_id']];n.index=genes
n.to_csv(out/'Fig4d_labelled_genes_reconstructed_normalized_counts.tsv',sep='\t',index_label='gene_name');samp=pd.read_csv(ROOT/'data/manuscript_reanalysis/GSE305898/samples.tsv',sep='\t').set_index('sample_id')
means=n.T.join(samp[['condition']]).groupby('condition').mean().T;means['late_vs_early_log2_mean_ratio']=np.log2(means['late']/means['early']);means['dox_vs_early_log2_mean_ratio']=np.log2(means['early_dox']/means['early']);means.to_csv(out/'Fig4d_labelled_genes_group_means.tsv',sep='\t',index_label='gene_name')
print('claims',s['specific_passes'],s['ordinary_passes'],'ordinaryfailures',len(s['ordinary_threshold_failures']));print(means.loc[['CD44','GDF15','CDKN1A','MKI67']].to_string())
