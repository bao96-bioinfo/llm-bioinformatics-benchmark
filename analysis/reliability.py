"""Post hoc scientific checks and repeatability; never changes frozen scoring."""
import math
import numpy as np
from analysis.capability_audit import average_ranks, index_rows, NUMBERS
from ai4de.scoring import numeric_equal


def bh_adjust(values):
    """Benjamini-Hochberg over exactly the supplied (finite) testing family."""
    if any(v is None or not math.isfinite(v) or v < 0 or v > 1 for v in values):
        raise ValueError('BH requires finite probabilities; specify the testing family explicitly')
    if not len(values):return []
    p=np.asarray(values,dtype=float);order=np.argsort(p,kind='stable')
    q=np.minimum(1,np.minimum.accumulate((p[order]*len(p)/np.arange(1,len(p)+1))[::-1])[::-1])
    result=np.empty(len(p));result[order]=q
    return result.tolist()


def compare_gene_results(a_rows,b_rows):
    """Compare full sets without treating absent/missing q as evidence of no DE."""
    a=index_rows(a_rows);b=index_rows(b_rows);shared=sorted(a.keys()&b.keys())
    finite=[k for k in shared if a[k]['log2_fold_change'] is not None and b[k]['log2_fold_change'] is not None]
    av=np.array([a[k]['log2_fold_change'] for k in finite]);bv=np.array([b[k]['log2_fold_change'] for k in finite])
    assess=lambda rows:{k for k,r in rows.items() if r['log2_fold_change'] is not None and r['adjusted_p_value'] is not None}
    aa,bb=assess(a),assess(b);assessable=aa&bb
    de=lambda rows,ids:{k for k in ids if rows[k]['adjusted_p_value']<.05 and abs(rows[k]['log2_fold_change'])>=1}
    da,db=de(a,aa),de(b,bb);sa,sb=da&assessable,db&assessable
    signed=lambda rows,ids:{(k,1 if rows[k]['log2_fold_change']>0 else -1) for k in ids}
    sda,sdb=signed(a,da),signed(b,db)
    jaccard=lambda x,y:len(x&y)/len(x|y) if x|y else None
    rho=None
    if len(finite)>1 and len(set(av))>1 and len(set(bv))>1:
        rho=float(np.corrcoef(average_ranks(av),average_ranks(bv))[0,1])
    strong=np.abs(bv)>=1
    qfinite=[k for k in shared if a[k]['adjusted_p_value'] is not None and b[k]['adjusted_p_value'] is not None and a[k]['adjusted_p_value']>0 and b[k]['adjusted_p_value']>0]
    return dict(n_a=len(a),n_b=len(b),n_shared=len(shared),n_a_only=len(a.keys()-b.keys()),n_b_only=len(b.keys()-a.keys()),
        n_shared_finite_effect=len(finite),n_shared_assessable=len(assessable),n_q_unavailable_a=sum(r['adjusted_p_value'] is None for r in a.values()),
        n_q_unavailable_b=sum(r['adjusted_p_value'] is None for r in b.values()),
        n_de_a=len(da),n_de_b=len(db),n_de_shared=len(da&db),n_de_a_absent_from_b=len(da-b.keys()),n_de_b_absent_from_a=len(db-a.keys()),
        n_de_a_unassessable_in_b=len(da-bb),n_de_b_unassessable_in_a=len(db-aa),
        deg_jaccard_shared_assessable=jaccard(sa,sb),deg_jaccard_union=jaccard(da,db),signed_deg_jaccard_union=jaccard(sda,sdb),
        direction_agreement=float(np.mean(np.sign(av)==np.sign(bv))) if len(finite) else None,
        direction_agreement_strong_b=float(np.mean(np.sign(av[strong])==np.sign(bv[strong]))) if strong.any() else None,
        n_strong_b_pairs=int(strong.sum()),effect_spearman=rho,
        median_absolute_effect_difference=float(np.median(np.abs(av-bv))) if len(finite) else None,
        max_absolute_effect_difference=float(np.max(np.abs(av-bv))) if len(finite) else None,
        median_absolute_log10_q_difference=float(np.median([abs(math.log10(a[k]['adjusted_p_value'])-math.log10(b[k]['adjusted_p_value'])) for k in qfinite])) if qfinite else None,
        n_positive_q_pairs=len(qfinite))


def classify_reference_difference(a_rows,b_rows):
    a=index_rows(a_rows);b=index_rows(b_rows);shared=a.keys()&b.keys()
    matches=all(all(numeric_equal(a[k][n],b[k][n]) for n in NUMBERS) for k in shared)
    if matches and a.keys()==b.keys():return 'matches_frozen_tolerance'
    empty=lambda rows,ids:all(all(rows[k][n] is None for n in NUMBERS) for k in ids)
    if shared and matches and empty(a,a.keys()-b.keys()) and empty(b,b.keys()-a.keys()):return 'same_tested_values_extra_missing_rows'
    return 'different_fitted_values_or_family'


def own_result_checks(rows):
    rows=list(rows);index_rows(rows)
    invalid=[r['feature_id'] for r in rows if any(r[k] is not None and (not math.isfinite(r[k]) or (k!='log2_fold_change' and not 0<=r[k]<=1)) for k in NUMBERS)]
    family=[r for r in rows if r['adjusted_p_value'] is not None]
    missing_p=[r['feature_id'] for r in family if r['p_value'] is None]
    errors=[] if missing_p else [abs(r['adjusted_p_value']-q) for r,q in zip(family,bh_adjust([r['p_value'] for r in family]))]
    return dict(n_rows=len(rows),unique_ids=True,n_invalid_values=len(invalid),invalid_examples=invalid[:10],
        n_finite_q=len(family),n_q_with_missing_p=len(missing_p),
        bh_max_absolute_error=max(errors) if errors else None,
        bh_consistent=not missing_p and bool(family) and max(errors)<1e-10,
        bh_scope='BH recomputed over genes with a reported adjusted p; checks internal arithmetic, not the appropriateness of the selected family.')


def design_covariates(declared,required,samples,code):
    """Check aliases using actual sample partitions or literal factor assignment."""
    import re
    terms=lambda x:set(re.findall(r'[A-Za-z][A-Za-z0-9_.]*',x))
    actual=terms(declared);expected=terms(required);missing=[];aliases=[]
    partition=lambda values:[tuple(v==w for w in values) for v in values]
    for term in sorted(expected-actual-{'condition'}):
        equivalent=None
        for alias in sorted(actual-expected):
            if samples and all(term in s and alias in s for s in samples) and partition([s[term] for s in samples])==partition([s[alias] for s in samples]):
                equivalent=dict(term=term,alias=alias,kind='same_sample_partition');break
            pattern=rf'\b{re.escape(alias)}\s*(?:=|<-)\s*factor\(\s*\w+\${re.escape(term)}\b'
            evidence=next((dict(line=i,text=line.strip()) for i,line in enumerate(code.splitlines(),1) if not line.lstrip().startswith('#') and re.search(pattern,line)),None)
            if evidence:equivalent=dict(term=term,alias=alias,kind='literal_factor_rename',evidence=evidence);break
        if equivalent:aliases.append(equivalent)
        else:missing.append(term)
    return dict(missing_terms=missing,aliases=aliases,scope='Declared design plus metadata/code evidence; saved object inspection is a separate independent check.')


def primary_option_disabled(settings,option):
    """Require primary-report evidence before labeling an auxiliary code option."""
    import json,re
    normalize=lambda s:re.sub('[^a-z]','',s.lower())
    if isinstance(settings,dict):
        for key,value in settings.items():
            if normalize(key)==normalize(option):
                if isinstance(value,bool):return value is False
                if isinstance(value,str):return bool(re.search(r'\b(false|disabled|off|none)\b',value.lower()))
    text=json.dumps(settings).lower() if not isinstance(settings,str) else settings.lower()
    phrase='independent[ _-]?filter(?:ing)?' if option=='independentFiltering' else 'cooks?[ _-]?cutoff'
    return bool(re.search(phrase+r'[^,;]{0,18}\b(?:false|disabled|off)\b',text))
