"""Compare all 60 saved agents with corrected-input fits; no agent is rerun or rescored."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'GSE194273'))
from metrics import *
out=ROOT/'results/manuscript_reanalysis/GSE240483';claim='ENSMUSG00000041616';rows=[]
for p in sorted((ROOT/'results/capability/audit-003/runs').glob('*.json')):
 a=json.loads(p.read_text())
 if a['study_id']!='GSE240483':continue
 original=read(Path(a['run_path'])/'task'/a['full_results_path']);lfc=float(original.loc[claim,'log2_fold_change']);q=float(original.loc[claim,'adjusted_p_value'])
 if abs(lfc-(-.903000115446913))<1e-10:model='declared_norm_ZT10_reference_rule';disable_IF=False
 elif abs(lfc-(-.905961323375714))<1e-10:model='declared_norm_ZT10_sum10';disable_IF=False
 elif abs(lfc-(-.90613311068809))<1e-10:model='declared_norm_ZT10_noprefilter';disable_IF=abs(q-1.56433141775755e-7)<1e-15
 else:raise ValueError(('unclassified original workflow',a['episode_id'],lfc,q))
 corrected=read(out/model/'results.tsv')
 if disable_IF:corrected['adjusted_p_value']=bh(corrected.p_value)
 co=compare(original,corrected);co.pop('rule');r={'episode_id':a['episode_id'],'condition_id':a['condition_id'],'config_id':a['config_id'],'repeat':a['repeat'],'original_table':str((Path(a['run_path'])/'task'/a['full_results_path']).relative_to(ROOT)),'original_table_sha256':sha(Path(a['run_path'])/'task'/a['full_results_path']),'corrected_input_model':model,'independent_filtering':not disable_IF,'original_Nppa_lfc':lfc,'original_Nppa_q':q,'corrected_Nppa_lfc':float(corrected.loc[claim,'log2_fold_change']),'corrected_Nppa_q':float(corrected.loc[claim,'adjusted_p_value']),**co};rows.append(r)
assert len(rows)==60
pd.DataFrame(rows).to_csv(out/'all60_agent_corrected_input_comparison.tsv',sep='\t',index=False)
summary={'n_saved_agents':60,'n_specific':sum(r['condition_id']=='specific' for r in rows),'n_ordinary':sum(r['condition_id']=='ordinary' for r in rows),'all_Nppa_negative_original_and_corrected':all(r['original_Nppa_lfc']<0 and r['corrected_Nppa_lfc']<0 for r in rows),'all_Nppa_fail_abs_lfc1_original_and_corrected':all(abs(r['original_Nppa_lfc'])<1 and abs(r['corrected_Nppa_lfc'])<1 for r in rows),'range_effect_spearman':[min(r['effect_spearman'] for r in rows),max(r['effect_spearman'] for r in rows)],'range_DE_jaccard_union':[min(r['DE_jaccard_union'] for r in rows),max(r['DE_jaccard_union'] for r in rows)],'workflows':pd.DataFrame(rows).groupby(['corrected_input_model','independent_filtering'],dropna=False).agg(n_agents=('episode_id','size'),n_DE_original=('n_DE_a','first'),n_DE_corrected=('n_DE_b','first'),n_DE_intersection=('n_DE_intersection','first'),DE_jaccard_union=('DE_jaccard_union','first'),Nppa_lfc=('corrected_Nppa_lfc','first'),Nppa_q=('corrected_Nppa_q','first')).reset_index().to_dict('records'),'scope':'Diagnostic same-workflow reconstructions on the normalization-supported unnormalized deposit. Published method/version not claimed replicated; no frozen agent score changed.'}
dump(summary,out/'agent_corrected_input_summary.json')
# Single-factor input change holds the 14,022 original reference rows fixed.
fixed=compare(read(ROOT/'data/capability/release-001/cases/GSE240483/specific/_reference/full_results.tsv'),read(out/'declared_norm_ZT10_fixed_reference_family/results.tsv'))
dump(fixed,out/'fixed_family_input_change.json');print(json.dumps(clean(summary),indent=2));print('fixed family',fixed)
