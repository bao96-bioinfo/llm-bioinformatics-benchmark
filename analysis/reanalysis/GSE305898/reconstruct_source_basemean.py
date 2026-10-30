"""Identify which deposited columns could generate published baseMean as a positive linear combination.
This is a diagnostic of numerical provenance, not a fitted DE model and not a selected biological result.
"""
from pathlib import Path
import numpy as np,pandas as pd
from scipy.optimize import lsq_linear,least_squares
root=Path(__file__).resolve().parents[3];out=root/'results/manuscript_reanalysis/GSE305898';dat=root/'data/manuscript_reanalysis/GSE305898'
p=pd.read_csv(dat/'published_earlylate_unique_id_mapping.tsv',sep='\t').dropna(subset=['feature_id']).set_index('feature_id');c=pd.read_csv(dat/'all_counts.tsv',sep='\t').set_index('feature_id').loc[p.index];s=pd.read_csv(dat/'samples.tsv',sep='\t').set_index('sample_id').loc[c.columns]
y=p.source_base_mean.to_numpy();X=c.to_numpy();scale=np.maximum(y,10);Xs=X/scale[:,None];ys=y/scale
w=lsq_linear(Xs,ys,bounds=(0,np.inf)).x
fit=least_squares(lambda z:Xs@z-ys,w,bounds=(0,np.inf),loss='soft_l1',f_scale=.005,gtol=1e-12,xtol=1e-12,ftol=1e-12,max_nfev=300)
w=fit.x;pred=X@w
pd.DataFrame({'sample_id':c.columns,'source_title':s.title,'source_group':s.group,'linear_weight':w}).to_csv(out/'published_baseMean_column_weights.tsv',sep='\t',index=False)
r=pd.DataFrame({'feature_id':p.index,'gene_name':p.source_gene_name,'published_baseMean':y,'reconstructed_baseMean':pred,'absolute_error':abs(y-pred),'relative_error':abs(y-pred)/np.maximum(y,1e-12)})
r.to_csv(out/'published_baseMean_reconstruction.tsv',sep='\t',index=False)
print(pd.DataFrame({'title':s.title,'weight':w}).to_string(index=False));print('relative errors',np.quantile(r.relative_error,[0,.1,.5,.9,.95,.99,1]));print('absolute<1e-6',sum(r.absolute_error<1e-6),'relative<1e-4',sum(r.relative_error<1e-4));print(r.sort_values('relative_error',ascending=False).head(20).to_string(index=False))
