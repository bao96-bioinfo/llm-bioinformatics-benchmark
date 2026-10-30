"""Portable numerical evidence for all six disjoint study investigations.

Comparisons retain absent features and separate finite pairs from output-row coverage.
Selected publication tables cannot establish false-positive counts.
"""
from pathlib import Path
import argparse,hashlib,json,math
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
ROOT=Path(__file__).resolve().parents[3]
STUDIES=['GSE184233','GSE271603','GSE322686','GSE218522','GSE254695','GSE96566']
TARGET={'GSE184233':'legacy_edgeR_blocked_benchmark_family','GSE271603':'legacy_paired_limma_paper_filter','GSE322686':'nine_published_family','GSE218522':'twentyfour_published_family','GSE254695':'coding_all','GSE96566':None}
def read(p):
    x=pd.read_csv(p,sep='\t',dtype={'feature_id':str})
    assert x.feature_id.is_unique, str(p)
    return x.set_index('feature_id')
def finite(x):return np.isfinite(pd.to_numeric(x,errors='coerce'))
def compare(a,b):
    shared=a.index.intersection(b.index);onlya=a.index.difference(b.index);onlyb=b.index.difference(a.index)
    o={'n_output_a':len(a),'n_output_b':len(b),'n_shared':len(shared),'n_a_only':len(onlya),'n_b_only':len(onlyb),'n_finite_p_a':int(finite(a.p_value).sum()),'n_finite_p_b':int(finite(b.p_value).sum())}
    x=a.loc[shared,'log2_fold_change'];y=b.loc[shared,'log2_fold_change'];ok=finite(x)&finite(y)
    o.update(n_finite_effect_pairs=int(ok.sum()),lfc_sign_agreement=float((np.sign(x[ok])==np.sign(y[ok])).mean()) if ok.any() else None,median_absolute_lfc_difference=float(abs(x[ok]-y[ok]).median()) if ok.any() else None,lfc_spearman=float(spearmanr(x[ok],y[ok]).statistic) if ok.sum()>2 else None)
    for col in ('baseMean','lfcSE','p_value','adjusted_p_value'):
        if col not in a or col not in b:continue
        x=a.loc[shared,col];y=b.loc[shared,col];ok=finite(x)&finite(y);pos=ok&(x>0)&(y>0)
        o[col]={'n_finite_pairs':int(ok.sum()),'missing_mask_disagreements':int((x.isna()!=y.isna()).sum()),'median_absolute_difference':float(abs(x[ok]-y[ok]).median()) if ok.any() else None,'max_absolute_difference':float(abs(x[ok]-y[ok]).max()) if ok.any() else None,'n_close_rtol1e5_atol1e7_including_equal_missing':int(np.isclose(x,y,rtol=1e-5,atol=1e-7,equal_nan=True).sum()),'median_absolute_log10_difference':float(abs(np.log10(x[pos])-np.log10(y[pos])).median()) if pos.any() else None}
    for label,lfc in [('q005',0),('q005_abs_lfc1',1),('q01',0)]:
        q=.1 if label=='q01' else .05
        sa=set(a.index[(a.adjusted_p_value<q)&(a.log2_fold_change.abs()>=lfc)]);sb=set(b.index[(b.adjusted_p_value<q)&(b.log2_fold_change.abs()>=lfc)])
        intersect=sa&sb;union=sa|sb;ass=set(shared);sas=sa&ass;sbs=sb&ass
        o[label]={'n_a':len(sa),'n_b':len(sb),'n_intersection':len(intersect),'n_union':len(union),'jaccard_union':len(intersect)/len(union) if union else None,'jaccard_shared':len(sas&sbs)/len(sas|sbs) if sas|sbs else None,'a_DE_missing_in_b':len(sa-set(b.index)),'b_DE_missing_in_a':len(sb-set(a.index))}
    return o
def clean(o):
    if isinstance(o,dict):return {str(k):clean(v) for k,v in o.items()}
    if isinstance(o,list):return [clean(v) for v in o]
    if isinstance(o,(np.integer,)):return int(o)
    if isinstance(o,(np.floating,float)):return float(o) if math.isfinite(o) else None
    return o
def main(study):
    if study=='GSE96566' and (ROOT/'results/manuscript_reanalysis/GSE96566/table_s2_preparation.json').exists():
        import runpy
        runpy.run_path(str(ROOT/'analysis/reanalysis/GSE96566/compare_table_s2.py'),run_name='__main__')
        return
    out=ROOT/'results/manuscript_reanalysis'/study;out.mkdir(parents=True,exist_ok=True)
    source=json.loads((ROOT/'registry/manuscript_audit'/f'{study}.json').read_text());ref=read(ROOT/f'data/capability/release-001/cases/{study}/specific/_reference/full_results.tsv')
    fits={p.stem:read(p) for p in sorted(out.glob('*.tsv')) if p.stem not in ('chromosome_coverage','matched_raw_read_inventory','agent_comparisons','named_gene_results') and not any(z in p.stem for z in ('_size_factors','_normalization'))}
    pubpath=ROOT/'data/manuscript_reanalysis'/study/('published_selected.tsv' if study=='GSE254695' else 'published_full.tsv')
    pub=read(pubpath) if pubpath.exists() else None
    summary={'study_id':study,'fit_comparisons_to_frozen_reference':{k:compare(v,ref) for k,v in fits.items()},'fit_comparisons_to_published':{},'named_gene_results':[],'factor_comparisons':{}}
    if pub is not None:
        summary['published_coverage']='selected_1170_DEGs' if study=='GSE254695' else 'full_table'
        for k,v in fits.items():
            comp=compare(v,pub)
            if study=='GSE254695':
                comp['selected_table_limitation']='Publication contains selected DEGs only: union Jaccard here measures retained published-list overlap and cannot estimate specificity or full tested-family agreement.'
            summary['fit_comparisons_to_published'][k]=comp
            if 'padj_alpha01' in v:
                z=v.copy();z.adjusted_p_value=z.padj_alpha01;summary['fit_comparisons_to_published'][k+'_alpha01']=compare(z,pub)
    pairs={
      'GSE218522':[('twelve_benchmark_family','twentyfour_benchmark_family'),('twelve_published_family','twentyfour_published_family'),('twentyfour_benchmark_family','twentyfour_published_family'),('twelve_published_family','twelve_published_family_full_sizefactors'),('twelve_published_family_full_sizefactors','twentyfour_published_family')],
      'GSE322686':[('six_as_staged','six_benchmark_genes'),('six_benchmark_genes','nine_benchmark_genes'),('six_published_family','nine_published_family'),('nine_benchmark_genes','nine_published_family'),('six_published_family','six_published_family_full_sizefactors')],
      'GSE254695':[('benchmark_as_staged','benchmark_genes'),('benchmark_genes','coding_benchmark_filter'),('coding_benchmark_filter','coding_count1_pooled'),('coding_count1_pooled','coding_all'),('coding_count2_both','coding_count2_both_donor_only'),('coding_count2_both','coding_count2_both_without_donor52')],
      'GSE271603':[('paired_limma_benchmark_filter','paired_limma_paper_filter'),('paired_limma_paper_filter','unpaired_limma_paper_filter'),('paired_limma_paper_filter','paired_limma_paper_filter_prior2'),('paired_limma_paper_filter','legacy_paired_limma_paper_filter')],
      'GSE184233':[('DESeq2_blocked_benchmark_family','edgeR_blocked_benchmark_family'),('edgeR_blocked_benchmark_family','edgeR_unblocked_benchmark_family'),('edgeR_blocked_benchmark_family','edgeR_blocked_filterByExpr'),('DESeq2_blocked_benchmark_family','DESeq2_unblocked_benchmark_family'),('edgeR_blocked_benchmark_family','legacy_edgeR_blocked_benchmark_family'),('DESeq2_blocked_benchmark_family','legacy_edgeR_blocked_benchmark_family'),('legacy_edgeR_blocked_benchmark_family','legacy_edgeR_unblocked_benchmark_family')],
    }
    for a,b in pairs.get(study,[]):
        if a in fits and b in fits:summary['factor_comparisons'][a+'__vs__'+b]=compare(fits[a],fits[b])
    for kind,d in [('frozen_reference',ref)]+list(fits.items())+([('published',pub)] if pub is not None else []):
        for claim in source['claims']:
            fid=str(claim['feature_id']);r=d.loc[fid].to_dict() if fid in d.index else {}
            summary['named_gene_results'].append({'comparison':kind,'feature_id':fid,'gene':claim.get('gene',fid),'published_direction':claim['direction'],'present':fid in d.index,**{k:r.get(k) for k in ('log2_fold_change','p_value','adjusted_p_value','padj_alpha01','lfcSE','dispersion')}})
    target=fits.get(TARGET[study],ref).copy()
    if study=='GSE218522':target.adjusted_p_value=target.padj_alpha01
    agents=[]
    for record in sorted((ROOT/'results/capability/audit-003/runs').glob('*.json')):
        d=json.loads(record.read_text())
        if d['study_id']!=study:continue
        row={k:d.get(k) for k in ('episode_id','study_id','config_id','condition_id','repeat','run_path','full_results_path','code_path')}
        row['declared_design']=d.get('method_evidence',{}).get('declared_design')
        row['code_evidence']=d.get('method_evidence',{}).get('code_lines',[])
        path=Path(d['run_path'])/'task'/d['full_results_path'];a=read(path)
        row['result_sha256']=hashlib.sha256(path.read_bytes()).hexdigest();row['vs_diagnostic']=compare(a,target);row['vs_frozen_reference']=compare(a,ref)
        if pub is not None:row['vs_published']=compare(a,pub)
        row['claims']=[]
        for claim in source['claims']:
            fid=str(claim['feature_id']);r=a.loc[fid].to_dict() if fid in a.index else {};lfc=r.get('log2_fold_change');q=r.get('adjusted_p_value')
            row['claims'].append({'gene':claim.get('gene',fid),'feature_id':fid,'lfc':lfc,'q':q,'direction_agrees':bool((lfc>0)==(claim['direction']=='up')) if lfc is not None and math.isfinite(lfc) and lfc!=0 else None,'q005_abs_lfc1':bool(q<.05 and abs(lfc)>=1) if q is not None and lfc is not None and math.isfinite(q) and math.isfinite(lfc) else None})
        agents.append(row)
    assert len(agents)==60,(study,len(agents))
    (out/'agent_comparisons.json').write_text(json.dumps(clean(agents),indent=2)+'\n')
    groups=[]
    for condition in ('ordinary','specific'):
        z=[a for a in agents if a['condition_id']==condition];row={'condition_id':condition,'n_runs':len(z)}
        for endpoint in ['vs_diagnostic','vs_frozen_reference']+(['vs_published'] if pub is not None else []):
            row[endpoint]={}
            for metric,path in [('median_lfc_sign_agreement',['lfc_sign_agreement']),('median_lfc_spearman',['lfc_spearman']),('median_absolute_lfc_difference',['median_absolute_lfc_difference']),('median_q005_jaccard_union',['q005','jaccard_union']),('median_q005_abs_lfc1_jaccard_union',['q005_abs_lfc1','jaccard_union'])]:
                vals=[]
                for a in z:
                    v=a[endpoint]
                    for k in path:v=v[k]
                    if v is not None:vals.append(v)
                row[endpoint][metric]=float(np.median(vals)) if vals else None
        row['claim_summary']={c['gene']:{'n_direction_agrees':sum(a['claims'][i]['direction_agrees'] is True for a in z),'n_direction_assessed':sum(a['claims'][i]['direction_agrees'] is not None for a in z),'n_q005_abs_lfc1':sum(a['claims'][i]['q005_abs_lfc1'] is True for a in z),'n_numerically_assessed':sum(a['claims'][i]['q005_abs_lfc1'] is not None for a in z)} for i,c in enumerate(agents[0]['claims'])}
        groups.append(row)
    summary['agent_comparison_summary']=groups;summary['diagnostic_target']=TARGET[study] or 'frozen_partial_reference';summary['n_agent_runs']=len(agents)
    (out/'numerical_summary.json').write_text(json.dumps(clean(summary),indent=2)+'\n')
    pd.DataFrame(summary['named_gene_results']).to_csv(out/'named_gene_results.tsv',sep='\t',index=False)
    print(study,'fits',len(fits),'agents',len(agents))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('studies',nargs='*',default=STUDIES);a=p.parse_args()
    for s in a.studies:main(s)
