"""Use exact published expression, independently of count transformation, to infer variance model.

Fit two shared empirical-Bayes hyperparameters against 30 source p-values; this is
a diagnostic of the test formula, not a reproduction of preprocessing or a new DEG fit.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.stats import t
from scipy.optimize import least_squares
root=Path(__file__).resolve().parents[3];out=root/'results/manuscript_reanalysis/GSE239853'
s=pd.read_csv(root/'data/manuscript_audit/GSE239853/fig5_expression_source.tsv',sep='\t',index_col=0)
p=pd.read_csv(root/'data/manuscript_audit/GSE239853/published_deg_analysis_ready.tsv',sep='\t',index_col=0)
x=s.to_numpy();dif=x[:,:13]-x[:,13:];lfc=dif.mean(1);ss=((dif-lfc[:,None])**2).sum(1)/2
pp=p.loc[s.index,'p_value'].to_numpy();checks=[];rows=[]
for dfres in [12,24]:
 def pred(par):
  prior_df=np.exp(par[0]);prior_var=np.exp(par[1]);post=(ss+prior_df*prior_var)/(dfres+prior_df)
  tt=abs(lfc)/np.sqrt(post*2/13)
  return 2*t.sf(tt,dfres+prior_df)
 fit=least_squares(lambda par:np.log10(pred(par))-np.log10(pp),np.log([.373,1e-5]),
                   bounds=(np.log([1e-6,1e-12]),np.log([10000,1000])),xtol=1e-14,ftol=1e-14,gtol=1e-14,max_nfev=10000)
 pr=pred(fit.x);err=abs(np.log10(pr)-np.log10(pp))
 checks.append({'residual_df':dfres,'estimated_prior_df':float(np.exp(fit.x[0])),
    'estimated_prior_variance':float(np.exp(fit.x[1])),'median_absolute_log10_p_error':float(np.median(err)),
    'maximum_absolute_log10_p_error':float(err.max()),'rmse_log10_p':float(np.sqrt(np.mean(err**2))),
    'n_source_genes':len(pp),'scope':'Two hyperparameters fitted to exact source-expression/p pairs; diagnostic inference, not author code.'})
 for gene,pub,pr_,err_ in zip(s.index,pp,pr,err):rows.append({'feature_id':gene,'residual_df':dfres,'published_p':pub,'reconstructed_p':pr_,'absolute_log10_error':err_})
pd.DataFrame(rows).to_csv(out/'source_expression_variance_diagnostic.tsv',sep='\t',index=False)
(out/'source_expression_variance_diagnostic.json').write_text(json.dumps(checks,indent=2)+'\n')
print(json.dumps(checks,indent=2))
