"""Descriptive comparisons of reported values; no outcome-dependent cutoffs."""
import csv
import math
from pathlib import Path

import numpy as np

FIELDS=('log2_fold_change','p_value','adjusted_p_value')
EFFECT_TOLERANCES=(0,1e-6,.001,.01,.05,.1,.5,1)
P_FACTORS=(1,1.01,1.05,1.1,2,10)


def read_table(path):
    rows={}
    with Path(path).open() as stream:
        reader=csv.DictReader(stream,delimiter='\t')
        if not {'feature_id',*FIELDS}<=set(reader.fieldnames or []):raise ValueError('Required table columns missing')
        for row in reader:
            fid=row.get('feature_id')
            if not fid or fid in rows:raise ValueError('Empty or duplicate feature ID')
            values={}
            for k in FIELDS:
                raw=row[k]
                if raw is None:raise ValueError('Truncated table row')
                value=None if raw.strip() in ('NA','NaN','nan','null','') else float(raw)
                if value is not None and (not math.isfinite(value) or k!='log2_fold_change' and not 0<=value<=1):
                    raise ValueError('Invalid numerical value')
                values[k]=value
            rows[fid]=dict(row,**values)
    if not rows:raise ValueError('Empty result table')
    return rows


def ranks(values):
    _,inverse,counts=np.unique(values,return_inverse=True,return_counts=True)
    return (np.cumsum(counts)-(counts-1)/2)[inverse]


def correlation(x,y):
    if len(x)<2 or np.ptp(x)==0 or np.ptp(y)==0:return None
    return float(np.corrcoef(x,y)[0,1])


def vector_metrics(x,y):
    x=np.asarray(x,dtype=float);y=np.asarray(y,dtype=float)
    if x.shape!=y.shape or x.ndim!=1 or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError('Metrics require paired finite one-dimensional values')
    if not len(x):return dict(n=0,mse=None,pearson_r=None,spearman_rho=None,exact=0,median_absolute_difference=None,max_absolute_difference=None)
    diff=np.abs(x-y)
    return dict(n=len(x),mse=float(np.mean(np.square(diff))),pearson_r=correlation(x,y),
        spearman_rho=correlation(ranks(x),ranks(y)),exact=int(np.sum(x==y)),
        median_absolute_difference=float(np.median(diff)),max_absolute_difference=float(np.max(diff)))


def statistic_metrics(first,second,field):
    if len(first)!=len(second):raise ValueError('Unpaired vectors')
    pairs=[(a,b) for a,b in zip(first,second) if a is not None and b is not None]
    x=np.array([a for a,b in pairs]);y=np.array([b for a,b in pairs])
    out=dict(original=vector_metrics(x,y),missing_pairs=len(first)-len(pairs),
        missing_first=sum(a is None for a in first),missing_second=sum(b is None for b in second))
    if field=='log2_fold_change':
        out.update(same_direction=int(np.sum(np.sign(x)==np.sign(y))),
                   within_absolute={str(t):int(np.sum(abs(x-y)<=t)) for t in EFFECT_TOLERANCES})
    else:
        positive=(x>0)&(y>0);a=x[positive];b=y[positive]
        logdiff=np.abs(np.log10(a)-np.log10(b))
        # Direct ratios are distinct from exponentiated log-ratio quantiles.
        with np.errstate(over='ignore'):ratios=np.maximum(a,b)/np.minimum(a,b)
        finite=ratios[np.isfinite(ratios)]
        out.update(negative_log10=vector_metrics(-np.log10(a),-np.log10(b)),
            both_zero=int(np.sum((x==0)&(y==0))),one_zero=int(np.sum((x==0)^(y==0))),
            ratios=dict(n=len(ratios),overflow=int(np.sum(~np.isfinite(ratios))),
                median=float(np.median(ratios)) if len(ratios) and np.isfinite(np.median(ratios)) else None,
                median_log10_difference=float(np.median(logdiff)) if len(logdiff) else None,
                within_factor={str(t):int(np.sum(ratios<=t)) for t in P_FACTORS}))
    return out


def decision(row,q=.05,lfc=1,p_field='adjusted_p_value',strict_effect=False):
    if row is None or row.get('log2_fold_change') is None or row.get(p_field) is None:return 'undetermined'
    effect=row['log2_fold_change'];passed=(abs(effect)>lfc if strict_effect else abs(effect)>=lfc)
    if row[p_field]<q and passed:return 'up' if effect>0 else ('down' if effect<0 else 'not_supported')
    return 'not_supported'


def calls(rows,**rule):return {k for k,r in rows.items() if decision(r,**rule) in ('up','down')}


def compare_tables(first,second,subset=None):
    shared=sorted(set(first)&set(second)&(set(subset) if subset is not None else set(first)))
    out=dict(first_rows=len(first),second_rows=len(second),shared_rows=len(shared),
        first_only_rows=len(set(first)-set(second)),second_only_rows=len(set(second)-set(first)),
        subset_size=None if subset is None else len(subset))
    for field in FIELDS:
        out[field]=statistic_metrics([first[k][field] for k in shared],[second[k][field] for k in shared],field)
    available=[k for k in shared if decision(first[k])!='undetermined' and decision(second[k])!='undetermined']
    out['standard_rule']=dict(comparable=len(available),same_decision=sum(decision(first[k])==decision(second[k]) for k in available),
        first_DEGs=len(calls(first)),second_DEGs=len(calls(second)),overlap=len(calls(first)&calls(second)),
        first_positive_unassessed_in_second=sum(decision(second.get(k))=='undetermined' for k in calls(first)),
        second_positive_unassessed_in_first=sum(decision(first.get(k))=='undetermined' for k in calls(second)))
    return out


def check_bh(rows):
    family=[r for r in rows.values() if r.get('adjusted_p_value') is not None]
    if any(r.get('p_value') is None for r in family):return dict(agrees=False,family_size=len(family),reason='adjusted_without_raw_p')
    if not family:return dict(agrees=None,family_size=0,reason='no_adjusted_values')
    p=np.array([r['p_value'] for r in family]);q=np.array([r['adjusted_p_value'] for r in family]);order=np.argsort(p)
    adjusted=np.minimum(1,np.minimum.accumulate((p[order]*len(p)/np.arange(1,len(p)+1))[::-1])[::-1])
    # Machine precision and TSV decimal export only; tiny values are compared relatively.
    match=np.isclose(q[order],adjusted,rtol=1e-9,atol=0)
    return dict(agrees=bool(match.all()),family_size=len(family),mismatches=int(np.sum(~match)),
        maximum_absolute_difference=float(np.max(abs(q[order]-adjusted))),
        scope='Recompute BH over rows with reported adjusted values; does not establish validity of the filter or model.')
