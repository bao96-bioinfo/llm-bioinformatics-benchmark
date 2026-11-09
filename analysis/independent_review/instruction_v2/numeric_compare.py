"""Independent numeric comparison, preserving missingness and exact denominators."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import numpy as np

FIELDS = ['log2_fold_change','p_value','adjusted_p_value']
EFFECT_TOLS = [0,1e-6,.001,.01,.05,.1,.5,1]
P_RATIOS = [1,1.01,1.05,1.1,2,10]


def read_table(path):
    with Path(path).open() as handle:
        rows=list(csv.DictReader(handle,delimiter='\t'))
    out={}
    for row in rows:
        gene=row['feature_id']
        if gene in out:raise ValueError(f'Duplicate gene {gene} in {path}')
        out[gene]={}
        for field in FIELDS:
            try:out[gene][field]=float(row[field])
            except (ValueError,TypeError):out[gene][field]=float('nan')
    return out


def rank(x):
    _,inverse,counts=np.unique(x,return_inverse=True,return_counts=True)
    end=np.cumsum(counts)
    return (end-(counts-1)/2)[inverse]


def correlation(x,y):
    if len(x)<2 or np.std(x)==0 or np.std(y)==0:return None
    return float(np.corrcoef(x,y)[0,1])


def moments(x,y):
    delta=x-y
    return {'n':len(x),'mse':float(np.mean(delta**2)) if len(x) else None,
            'pearson_r':correlation(x,y),'spearman_rho':correlation(rank(x),rank(y)) if len(x) else None,
            'median_absolute_error':float(np.median(abs(delta))) if len(x) else None,
            'maximum_absolute_error':float(np.max(abs(delta))) if len(x) else None,
            'exact_matches':int(np.sum(x==y))}


def compare(a,b,allowed=None,fixed_ids=None):
    shared=sorted(set(a)&set(b)&(set(allowed) if allowed is not None else (set(a)|set(b))))
    result={'a_rows':len(a),'b_rows':len(b),'shared_rows':len(shared),'a_only_rows':len(set(a)-set(b)),'b_only_rows':len(set(b)-set(a)),'statistics':{}}
    for field in FIELDS:
        ids=shared if fixed_ids is None else fixed_ids[field]
        av=np.array([a[g][field] for g in ids]);bv=np.array([b[g][field] for g in ids])
        both=np.isfinite(av)&np.isfinite(bv)
        x,y=av[both],bv[both]
        metrics=moments(x,y)
        metrics.update(a_finite=int(np.isfinite(av).sum()),b_finite=int(np.isfinite(bv).sum()),a_missing_only=int((~np.isfinite(av)&np.isfinite(bv)).sum()),b_missing_only=int((np.isfinite(av)&~np.isfinite(bv)).sum()),both_missing=int((~np.isfinite(av)&~np.isfinite(bv)).sum()))
        if field==FIELDS[0]:
            metrics.update(direction_agreement=int(np.sum(np.sign(x)==np.sign(y))),direction_denominator=len(x),absolute_error_tolerances={str(t):int(np.sum(abs(x-y)<=t)) for t in EFFECT_TOLS})
        else:
            positive=(x>0)&(y>0)
            xp,yp=x[positive],y[positive]
            lx,ly=-np.log10(xp),-np.log10(yp)
            # Use log differences for ratio summaries. Direct bounded-probability
            # comparisons preserve exact tolerance boundaries such as twofold.
            log_ratio=abs(lx-ly)
            metrics['negative_log10_positive_only']=moments(lx,ly)
            metrics['positive_ratio_tolerances']={str(t):int(np.sum(np.maximum(xp,yp)<=t*np.minimum(xp,yp))) for t in P_RATIOS}
            metrics['median_multiplicative_difference']=float(10**np.median(log_ratio)) if len(log_ratio) else None
            metrics['p95_multiplicative_difference']=float(10**np.quantile(log_ratio,.95)) if len(log_ratio) else None
            metrics['both_zero']=int(np.sum((x==0)&(y==0)))
            metrics['a_zero_b_positive']=int(np.sum((x==0)&(y>0)))
            metrics['b_zero_a_positive']=int(np.sum((y==0)&(x>0)))
            metrics['invalid_probability_pairs']=int(np.sum((x<0)|(x>1)|(y<0)|(y>1)))
        result['statistics'][field]=metrics
    return result


def de_genes(table,rule='standard'):
    if rule=='standard':return {g for g,r in table.items() if np.isfinite(r[FIELDS[0]]) and np.isfinite(r[FIELDS[2]]) and r[FIELDS[2]]<.05 and abs(r[FIELDS[0]])>=1}
    if rule=='q01':return {g for g,r in table.items() if np.isfinite(r[FIELDS[2]]) and r[FIELDS[2]]<.01}
    if rule=='q05':return {g for g,r in table.items() if np.isfinite(r[FIELDS[2]]) and r[FIELDS[2]]<.05}
    if rule=='p05_lfc06':return {g for g,r in table.items() if np.isfinite(r[FIELDS[1]]) and r[FIELDS[1]]<.05 and abs(r[FIELDS[0]])>.6}
    raise ValueError(rule)


def call_agreement(a,b,a_rule='standard',b_rule='standard'):
    def assessed(table,rule):
        fields={'standard':[FIELDS[0],FIELDS[2]],'q01':[FIELDS[2]],'q05':[FIELDS[2]],'p05_lfc06':[FIELDS[0],FIELDS[1]]}[rule]
        return {g for g,r in table.items() if all(np.isfinite(r[f]) for f in fields)}
    ap,bp=de_genes(a,a_rule),de_genes(b,b_rule)
    aa,ba=assessed(a,a_rule),assessed(b,b_rule)
    return {'a_rule':a_rule,'b_rule':b_rule,'a_positive':len(ap),'b_positive':len(bp),'both_positive':len(ap&bp),
            'b_positive_a_assessed_negative':len(bp&(aa-ap)),
            'b_positive_a_unassessed':len(bp-aa),
            'a_positive_b_assessed_negative':len(ap&(ba-bp)),
            'a_positive_b_unassessed':len(ap-ba),
            'both_assessed_negative':len((aa-ap)&(ba-bp)),
            'both_positive_opposite_effect_direction':int(sum(np.sign(a[g][FIELDS[0]])!=np.sign(b[g][FIELDS[0]]) for g in ap&bp))}


def call_summary(table):
    calls=de_genes(table)
    return {'rows':len(table),'finite':{f:int(sum(np.isfinite(r[f]) for r in table.values())) for f in FIELDS},'up':sum(table[g][FIELDS[0]]>0 for g in calls),'down':sum(table[g][FIELDS[0]]<0 for g in calls)}


def fixed_shared_sets(tables):
    shared=set.intersection(*(set(t) for t in tables))
    return {f:sorted(g for g in shared if all(np.isfinite(t[g][f]) for t in tables)) for f in FIELDS}


def save_fixed_sets(ids,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    saved={}
    for f,genes in ids.items():
        p=out/(f+'.txt');p.write_text('\n'.join(genes)+'\n')
        saved[f]={'path':str(p),'n':len(genes),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    return saved


def main():
    base=Path('results/instruction-study/independent-review-inputs-001')
    out=Path('results/instruction-study/independent-review-001')
    coverage=json.loads((base/'coverage.json').read_text())
    pubs={s:read_table(Path('data/instruction-study/release-002/private')/s/'publication.tsv') for s in ['GSE194273','GSE322686','GSE218522']}
    original_rules={'GSE194273':'q01','GSE322686':'q05','GSE218522':'p05_lfc06'}
    result={'coverage':coverage,'analysis_role':'Independent direct comparison of frozen blind outputs with original publication values. No episode altered.','cases':{}}
    flat=[]
    for item in coverage['cases']:
        cid=item['review_id'];case=json.loads((base/cid/'case.json').read_text())
        report=case.get('final_report') or {};analysis=report.get('analysis') or {}
        record={**item,'declared_design':analysis.get('design'),'declared_contrast':analysis.get('contrast'),'declared_settings':analysis.get('settings'),'source_result_sha256':case['source_result_sha256']}
        path=analysis.get('full_results_path')
        if path and (base/cid/path).is_file():
            try:table=read_table(base/cid/path)
            except (ValueError,KeyError,UnicodeError) as error:
                record['primary_table_error']=f'{type(error).__name__}: {error}'
                result['cases'][cid]=record
                continue
            pub=pubs[item['study_id']]
            record['table_sha256']=hashlib.sha256((base/cid/path).read_bytes()).hexdigest()
            record['own_table']=call_summary(table)
            record['publication_all_shared']=compare(table,pub)
            original=de_genes(pub,original_rules[item['study_id']])
            record['publication_reported_DEG_subset']=compare(table,pub,allowed=original)
            record['publication_original_rule']=original_rules[item['study_id']]
            record['publication_original_rule_genes']=len(original)
            record['publication_standard_rule_genes']=len(de_genes(pub))
            record['standard_call_agreement']=call_agreement(table,pub)
            record['agent_standard_vs_publication_original_calls']=call_agreement(table,pub,b_rule=original_rules[item['study_id']])
            for scope in ['publication_all_shared','publication_reported_DEG_subset']:
                for field,metrics in record[scope]['statistics'].items():
                    flat.append({**item,'scope':scope,'statistic':field,**{k:v for k,v in metrics.items() if not isinstance(v,dict)}})
        else:record['no_primary_table']='No primary table path exists in the frozen case.'
        result['cases'][cid]=record
    (out/'blind-run-metrics.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    fields=list(dict.fromkeys(k for row in flat for k in row))
    with (out/'blind-run-metrics.tsv').open('w') as handle:
        writer=csv.DictWriter(handle,delimiter='\t',fieldnames=fields);writer.writeheader();writer.writerows(flat)
    print(json.dumps({'available':len(result['cases']),'scheduled':coverage['scheduled'],'tables':sum('own_table' in r for r in result['cases'].values())}))
    for cid,r in result['cases'].items():
        if 'own_table' in r:
            m=r['publication_all_shared']['statistics'];print(cid,r['study_id'],r['instruction'],r['own_table'],'LFC MSE',m[FIELDS[0]]['mse'],'p -log MSE',m[FIELDS[1]]['negative_log10_positive_only']['mse'],'q -log MSE',m[FIELDS[2]]['negative_log10_positive_only']['mse'])


if __name__=='__main__':main()
