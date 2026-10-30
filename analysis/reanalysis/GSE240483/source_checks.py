"""Reconstruct Fig. 2H ANOVA and audit the two deposited scaling conventions."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import f as fdist
root=Path(__file__).resolve().parents[3];out=root/'results/manuscript_reanalysis/GSE240483';dat=root/'data/manuscript_reanalysis/GSE240483'
v=pd.read_csv(root/'data/manuscript_audit/GSE240483/fig2h_source_normalized_counts.tsv',sep='\t')
rows=[]
for gene,d in v.groupby('gene_name',sort=False):
 for value in ['source_count_labelled_normalized','GEO_normalized_count']:
  for model in ['time_plus_treatment','time_treatment_interaction','ZT10_treatment','ZT22_treatment']:
   s=d.copy() if not model.startswith('ZT') else d[d.time==model.split('_')[0]].copy()
   t=(s.time=='ZT22').astype(int).to_numpy();x=(s.condition=='NR').astype(int).to_numpy(); y=s[value].to_numpy()
   X=np.column_stack([np.ones(len(s)),t,x]) if model=='time_plus_treatment' else np.column_stack([np.ones(len(s)),t,x,t*x]) if model=='time_treatment_interaction' else np.column_stack([np.ones(len(s)),x])
   b=np.linalg.lstsq(X,y,rcond=None)[0];rss=float(np.sum((y-X@b)**2));df=len(y)-np.linalg.matrix_rank(X)
   for k in range(1,X.shape[1]):
    Z=np.delete(X,k,axis=1);bz=np.linalg.lstsq(Z,y,rcond=None)[0];ss=float(np.sum((y-Z@bz)**2)-rss);F=ss/(rss/df);p=fdist.sf(F,1,df)
    term=(['time','treatment'] if model=='time_plus_treatment' else ['time','treatment_at_ZT10','interaction'] if model=='time_treatment_interaction' else ['treatment'])[k-1]
    rows.append(dict(gene=gene,value_source=value,model=model,term=term,n=len(y),residual_df=df,SS=ss,residual_SS=rss,F=F,p_value=p,coefficient=b[k]))
pd.DataFrame(rows).to_csv(out/'reconstructed_ANOVA.tsv',sep='\t',index=False)
r=pd.read_csv(dat/'declared_raw_counts.tsv',sep='\t').set_index('feature_id');n=pd.read_csv(dat/'declared_norm_counts.tsv',sep='\t').set_index('feature_id').loc[r.index,r.columns]
sfr=pd.read_csv(out/'raw_all18_size_factors.tsv',sep='\t').set_index('sample_id');sfn=pd.read_csv(out/'norm_all18_size_factors.tsv',sep='\t').set_index('sample_id')
sc=[]
for sample in r.columns:
 a=r[sample].to_numpy();b=n[sample].to_numpy();mask=(a>100)&(b>100);slope=float(np.dot(a[mask],b[mask])/np.dot(a[mask],a[mask]));inv=float(np.dot(a[mask],b[mask])/np.dot(b[mask],b[mask]))
 sc.append(dict(sample_id=sample,n_genes=len(a),fraction_identical=float(np.mean(a==b)),norm_per_raw_slope=slope,fraction_norm_equal_round_scaled_raw=float(np.mean(b==np.rint(a*slope))),median_absolute_relative_error_scaling_highcounts=float(np.median(abs(b[mask]-a[mask]*slope)/b[mask])),DESeq2_size_factor_declared_raw=float(sfr.loc[sample,'size_factor']),DESeq2_size_factor_declared_norm=float(sfn.loc[sample,'size_factor']),ratio_slope_to_expected_norm_from_raw=slope*float(sfr.loc[sample,'size_factor']),fraction_raw_equal_round_DESeq2_normalized_norm=float(np.mean(a==np.rint(b/float(sfn.loc[sample,'size_factor'])))),fraction_norm_equal_round_DESeq2_normalized_raw=float(np.mean(b==np.rint(a/float(sfr.loc[sample,'size_factor']))))))
pd.DataFrame(sc).to_csv(out/'deposit_scaling_diagnostics.tsv',sep='\t',index=False)
checks={'raw_norm_shape':list(r.shape),'raw_norm_identical_cells':int((r==n).sum().sum()),'raw_norm_total_cells':int(r.size),'raw_DESeq2_size_factor_range':[float(sfr.size_factor.min()),float(sfr.size_factor.max())],'norm_DESeq2_size_factor_range':[float(sfn.size_factor.min()),float(sfn.size_factor.max())],'source_marker_values_match_declared_raw':int((v.source_count_labelled_normalized==v.GEO_raw_count).sum()),'source_marker_values_match_declared_normalized':int((v.source_count_labelled_normalized==v.GEO_normalized_count).sum()),'pairing':'Separate destructively collected mouse hearts, not repeated measurements of the same animals. Additive time adjustment is not animal pairing.'}
(out/'source_checks.json').write_text(json.dumps(checks,indent=2));print(pd.DataFrame(rows).query("value_source=='source_count_labelled_normalized'").to_string(index=False));print(pd.DataFrame(sc).to_string(index=False));print(checks)
