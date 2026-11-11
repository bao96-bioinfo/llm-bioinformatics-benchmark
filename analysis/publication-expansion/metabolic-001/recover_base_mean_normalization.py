"""Recover source size factors from baseMean, without using effect/p/q values."""
from pathlib import Path
import csv,gzip,json,hashlib,datetime
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
s=ROOT/'data/publication-expansion/screening-metabolic-001/GSE189600'
o=ROOT/'results/publication-expansion/gap-review-metabolic-001/GSE189600/source_diagnostics'
raw=list(csv.DictReader((s/'counts.tsv').open(),delimiter='\t'))
names=[k for k in raw[0] if k!='feature_id'];raw={r['feature_id']:r for r in raw}
mapping={r['original_publication_symbol']:r['staged_feature_id'] for r in csv.DictReader((s/'publication_identifier_mapping.tsv').open(),delimiter='\t')}
with gzip.open(s/'GSE189600_liver_Deseq2_output.csv.gz','rt') as f:rows=list(csv.DictReader(f))
matched=[(mapping[r['']],float(r['baseMean'])) for r in rows if mapping[r['']] in raw]
x=np.array([[int(raw[k][n]) for n in names] for k,v in matched]);y=np.array([v for k,v in matched])
coeff,resid,rank,sing=np.linalg.lstsq(x,y,rcond=None);sf=1/(len(names)*coeff);pred=x@coeff;diff=pred-y
assert rank==len(names) and np.all(sf>0)
record={'recorded_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'purpose':'Recover source normalization from published baseMean and exact raw counts, independent of effect/p/q outcomes','matched_rows':len(matched),'rank':int(rank),'size_factors':dict(zip(names,sf)),'mse':float(np.mean(diff**2)),'max_absolute_residual':float(abs(diff).max()),'median_absolute_residual':float(np.median(abs(diff))),'max_relative_residual':float((abs(diff)/y).max()),'count_rows_residual_gt_1pct':int((abs(diff)>y*.01).sum()),'limitation':'One mapped gene ENSMUSG00000071763 has all-zero raw counts but positive published baseMean; this is a source correspondence inconsistency, not proof identifying which upstream artifact changed. It stays unassessed in the blind common filter. No numerical remapping is performed.','source_hashes':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [s/'counts.tsv',s/'publication_identifier_mapping.tsv',s/'GSE189600_liver_Deseq2_output.csv.gz']}}
(o/'source_base_mean_reconstruction.json').write_text(json.dumps(record,indent=2)+'\n')
with (o/'source_base_mean_reconstruction.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['feature_id','source_baseMean','reconstructed_baseMean','residual']);w.writerows([k,v,float(pr),float(d)] for (k,v),pr,d in zip(matched,pred,diff))
with (o/'source_size_factors.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['sample_id','size_factor']);w.writerows(zip(names,sf))
print('Recovered factors; source inconsistency retained:',record['count_rows_residual_gt_1pct'])
