"""Reviewer arithmetic only: BH on the reported nonmissing source-q family."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from reviewlib import paths, ROOT, new_json, sha, rel, now, comparisons, read_table

study,control_path=sys.argv[1:3];p=paths(study);control=ROOT/control_path
source=pd.read_csv(p['private']/'publication.tsv',sep='\t',index_col=0)
source.index=source.index.astype(str)
family=source.index[source.adjusted_p_value.notna()]
table=pd.read_csv(control,sep='\t',index_col=0);table.index=table.index.astype(str)
if not set(family)<=set(table.index):raise ValueError('Source family has unavailable control rows; do not fill them')
z=table.loc[family].copy();pv=z.p_value.to_numpy()
if not np.isfinite(pv).all():raise ValueError('Source family has unavailable control p-values')
order=np.argsort(pv);adjusted=np.minimum(1,np.minimum.accumulate((pv[order]*len(pv)/np.arange(1,len(pv)+1))[::-1])[::-1])
q=np.empty(len(pv));q[order]=adjusted;z['adjusted_p_value']=q
out=p['output']/'control_prior_author_BH_family.tsv'
if out.exists():
    old=pd.read_csv(out,sep='\t',index_col=0);old.index=old.index.astype(str)
    assert old.index.equals(z.index)
    assert np.allclose(old.adjusted_p_value,z.adjusted_p_value,rtol=1e-12,atol=0,equal_nan=True)
    print('Existing source-family arithmetic verified:',rel(out))
else:
    z.to_csv(out,sep='\t',na_rep='NA')
    new_json(p['output']/'author_family_bh_comparison.json',comparisons(study,read_table(out)))
    new_json(p['output']/'source_family_bh_provenance.json',dict(created_utc=now(),role='Reviewer arithmetic, not a fitted analysis',
        control_path=rel(control),control_sha256=sha(control),source_path=rel(p['private']/'publication.tsv'),
        source_sha256=sha(p['private']/'publication.tsv'),script_sha256=sha(__file__),family_size=len(family),
        missing_source_rows_not_imputed=len(source)-len(family),output_sha256=sha(out)))
    print(rel(out),len(z))
