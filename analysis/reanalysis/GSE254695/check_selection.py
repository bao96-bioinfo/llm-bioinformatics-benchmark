"""Test published BH denominator and filter-order hypotheses without inventing a family."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[3];STUDY='GSE254695';out=ROOT/'results/manuscript_reanalysis'/STUDY
pub=pd.read_csv(ROOT/f'data/manuscript_reanalysis/{STUDY}/published_selected.tsv',sep='\t').set_index('feature_id')
full=pd.read_csv(out/'coding_all.tsv',sep='\t').set_index('feature_id').loc[pub.index]
def conditional_bh(p,n):
    order=np.argsort(p);ps=np.asarray(p)[order];qs=np.minimum.accumulate((ps*n/np.arange(1,len(ps)+1))[::-1])[::-1]
    ans=np.empty(len(p));ans[order]=np.minimum(1,qs);return ans
rows=[]
for source,p in [('published_rounded_p',pub.p_value),('reconstructed_all_coding_p',full.p_value)]:
    q=conditional_bh(p,12938)
    rows.append({'p_source':source,'total_family_assumed':12938,'selected_rows':len(pub),'n_remaining_below005':int((q<.05).sum()),'median_abs_log10_q_error':float(np.median(abs(np.log10(q)-np.log10(pub.adjusted_p_value)))),'CPT1A_q':float(q[list(pub.index).index('ENSG00000110090')])})
agent=[]
for f in (ROOT/'results/capability/audit-003/runs').glob('*.json'):
    d=json.loads(f.read_text())
    if d['study_id']!=STUDY:continue
    code=(Path(d['run_path'])/'task'/d['code_path']).read_text()
    formula=d.get('method_evidence',{}).get('declared_design')
    agent.append({'episode_id':d['episode_id'],'condition_id':d['condition_id'],'declared_design':formula,'source_code':str((Path(d['run_path'])/'task'/d['code_path']).relative_to(ROOT))})
summary={'purpose':'Conditional BH check and actual code-design inventory; not a recovered original filtering algorithm.','conditional_BH_on_complete_published_DEG_list':rows,'assumption':'The selected publication table contains all q<.05 discoveries, and omitted members of the declared12938 family have p values too large to change these discoveries. This does not identify those omitted genes or prove the upstream filter.','paper_abs_lfc_at_least1':int((pub.log2_fold_change.abs()>=1).sum()),'paper_abs_lfc_below1':int((pub.log2_fold_change.abs()<1).sum()),'published_DEGs_allcoding_IF05_missing_q':full.index[full.adjusted_p_value.isna()].tolist(),'published_DEGs_allcoding_IF05_not_significant':full.index[(full.adjusted_p_value>=.05)|full.adjusted_p_value.isna()].tolist(),'reconstructed_full_coding_P_median_log10_error':float(np.median(abs(np.log10(full.p_value)-np.log10(pub.p_value)))),'reconstructed_full_coding_LFC_median_absolute_error':float(np.median(abs(full.log2_fold_change-pub.log2_fold_change))),'actual_agent_designs':agent}
(out/'selection_diagnostics.json').write_text(json.dumps(summary,indent=2)+'\n');print({k:v for k,v in summary.items() if k!='actual_agent_designs'})
