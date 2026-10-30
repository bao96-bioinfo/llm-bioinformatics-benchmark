"""Compute independent GENCODE19 exon-union lengths and test source RPKM scale.

All gene lengths come from the deposited annotation release, not the selected result table.
"""
from pathlib import Path
import gzip,re,json
from collections import defaultdict
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[3]
out=ROOT/'data/manuscript_reanalysis/GSE239853'
exons=defaultdict(list);names={}
with gzip.open(out/'gencode.v19.annotation.gtf.gz','rt') as f:
 for line in f:
  if line.startswith('#'):continue
  r=line.rstrip().split('\t')
  if r[2]!='exon':continue
  gid=re.search(r'gene_id "([^"]+)"',r[8]).group(1)
  name=re.search(r'gene_name "([^"]+)"',r[8]).group(1)
  names[gid]=name;exons[gid].append((r[0],int(r[3]),int(r[4])))
rows=[]
for gid, intervals in exons.items():
 total=0;end=-1;chrom=None;segments=0
 for ch,start,stop in sorted(intervals):
  if ch!=chrom:end=-1;chrom=ch
  if start>end+1:segments+=1
  total+=max(0,stop-max(start-1,end));end=max(end,stop)
 rows.append({'gene_id':gid,'feature_id':names[gid],'exon_union_length':total,
              'union_segments':segments,'end_minus_start_length':total-segments})
lengths=pd.DataFrame(rows)
lengths.to_csv(out/'gencode19_gene_lengths.tsv',sep='\t',index=False)
# Keep duplicate symbols explicit. Test plausible aggregation modes against published values.
c=pd.read_csv(out/'all_counts.tsv',sep='\t',index_col=0)
s=pd.read_csv(ROOT/'data/manuscript_audit/GSE239853/fig5_expression_source.tsv',sep='\t',index_col=0)
meta=pd.read_csv(out/'samples.tsv',sep='\t')
s.columns=[dict(zip(meta.original_title,meta.sample_id))[x.replace('135720.INTER','135720_INTER')] for x in s.columns]
results=[]
for how in ['max','sum','first','end_minus_start']:
 ll=(lengths.groupby('feature_id').end_minus_start_length.max() if how=='end_minus_start' else
     lengths.groupby('feature_id').exon_union_length.agg(how)).reindex(c.index)
 expr=c.div(c.sum(),axis=1)*1e9/ll.to_numpy()[:,None]
 for precision in ['none',2,3,4]:
  v=expr if precision=='none' else expr.round(precision)
  log=np.log2(v+1)
  # remove patient intercepts while preserving condition and overall mean
  pairmean=(log.iloc[:,:13].to_numpy()+log.iloc[:,13:].to_numpy())/2
  adj=log.to_numpy()-np.tile(pairmean,(1,2))+log.mean(axis=1).to_numpy()[:,None]
  adj=pd.DataFrame(adj,index=c.index,columns=c.columns)
  delta=adj.loc[s.index].to_numpy()-s.to_numpy()
  results.append({'gene_length_aggregation':how,'rpkm_round_digits':precision,
      'n_genes_with_length':int(ll.notna().sum()),'source_cells':int(delta.size),
      'source_cell_rmse':float(np.sqrt(np.mean(delta**2))),
      'source_cell_max_absolute_difference':float(abs(delta).max())})
  if how=='max' and precision=='none':
   pd.DataFrame({'feature_id':c.index,'length':ll.values}).to_csv(out/'gene_lengths.tsv',sep='\t',index=False)
   log.to_csv(out/'log2_rpkm_plus1.tsv',sep='\t',index_label='feature_id')
  if how=='max' and precision==2:
   log.to_csv(out/'log2_rounded_rpkm_plus1.tsv',sep='\t',index_label='feature_id')
   adj.loc[s.index].to_csv(ROOT/'results/manuscript_reanalysis/GSE239853/reconstructed_fig5_expression.tsv',sep='\t',index_label='feature_id')
  if how=='end_minus_start' and precision in ['none',2]:
   name='log2_endminusstart_rpkm_plus1.tsv' if precision=='none' else 'log2_rounded_endminusstart_rpkm_plus1.tsv'
   log.to_csv(out/name,sep='\t',index_label='feature_id')
pd.DataFrame(results).to_csv(ROOT/'results/manuscript_reanalysis/GSE239853/expression_scale_checks.tsv',sep='\t',index=False)
print(pd.DataFrame(results).to_string(index=False))
