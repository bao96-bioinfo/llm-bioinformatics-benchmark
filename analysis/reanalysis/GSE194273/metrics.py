"""Numerical summaries with explicit row, finite-value and shared/union coverage."""
from pathlib import Path
import hashlib,json
import numpy as np,pandas as pd
from scipy.stats import spearmanr
ROOT=Path(__file__).resolve().parents[3]
def read(path):
 d=pd.read_csv(path,sep='\t');assert d.feature_id.is_unique;return d.set_index('feature_id')
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def bh(p):
 a=np.asarray(p,dtype=float);r=np.full(a.shape,np.nan);ok=np.isfinite(a);x=a[ok];o=np.argsort(x);v=np.minimum.accumulate((x[o]*len(x)/np.arange(1,len(x)+1))[::-1])[::-1];z=np.empty(len(x));z[o]=np.minimum(v,1);r[ok]=z;return r
def de(d,q=.05,lfc=1):return set(d.index[d.adjusted_p_value.notna()&(d.adjusted_p_value<q)&(d.log2_fold_change.abs()>=lfc)])
def compare(a,b,q=.05,lfc=1):
 sh=a.index.intersection(b.index);z=a.loc[sh,['log2_fold_change','p_value','adjusted_p_value']].join(b.loc[sh,['log2_fold_change','p_value','adjusted_p_value']],lsuffix='_a',rsuffix='_b');f=z[['log2_fold_change_a','log2_fold_change_b']].dropna();da,de_b=de(a,q,lfc),de(b,q,lfc);u=da|de_b;i=da&de_b;das=da&set(sh);dbs=de_b&set(sh)
 r={'n_a_rows':len(a),'n_b_rows':len(b),'n_shared_rows':len(sh),'n_a_only_rows':len(a.index.difference(b.index)),'n_b_only_rows':len(b.index.difference(a.index)),'n_finite_effect_pairs':len(f),'effect_direction_agreement':float(np.mean(np.sign(f.iloc[:,0])==np.sign(f.iloc[:,1]))) if len(f) else None,'effect_spearman':float(spearmanr(f.iloc[:,0],f.iloc[:,1]).statistic) if len(f)>2 else None,'median_abs_lfc_difference':float(np.median(abs(f.iloc[:,0]-f.iloc[:,1]))) if len(f) else None,'max_abs_lfc_difference':float(np.max(abs(f.iloc[:,0]-f.iloc[:,1]))) if len(f) else None,'n_DE_a':len(da),'n_DE_b':len(de_b),'n_DE_intersection':len(i),'n_DE_union':len(u),'DE_jaccard_union':len(i)/len(u) if u else None,'DE_jaccard_shared':len(das&dbs)/len(das|dbs) if das|dbs else None,'n_DE_a_not_assessable_in_b':len(da-set(b.index[b.adjusted_p_value.notna()])),'n_DE_b_not_assessable_in_a':len(de_b-set(a.index[a.adjusted_p_value.notna()])),'rule':{'q_lt':q,'absolute_lfc_gte':lfc}}
 for k in ['p_value','adjusted_p_value']:
  zz=z[[k+'_a',k+'_b']].dropna();pos=zz[(zz>0).all(axis=1)];r[k+'_finite_pairs']=len(zz);r[k+'_median_abs_log10_difference']=float(np.median(abs(np.log10(pos.iloc[:,0])-np.log10(pos.iloc[:,1])))) if len(pos) else None;r[k+'_max_absolute_difference']=float(abs(zz.iloc[:,0]-zz.iloc[:,1]).max()) if len(zz) else None
 return r
def clean(obj):
 if isinstance(obj,dict):return {str(k):clean(v) for k,v in obj.items()}
 if isinstance(obj,(list,tuple)):return [clean(v) for v in obj]
 if isinstance(obj,np.generic):return clean(obj.item())
 if isinstance(obj,float) and not np.isfinite(obj):return None
 return obj
def dump(obj,path):Path(path).write_text(json.dumps(clean(obj),indent=2,allow_nan=False)+'\n')
