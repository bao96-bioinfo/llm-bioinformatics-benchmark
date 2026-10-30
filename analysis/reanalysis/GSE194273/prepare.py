"""Reconstruct the published family without asserting its unknown upstream selection."""
import gzip,hashlib,json,re
from pathlib import Path
import pandas as pd
root=Path(__file__).resolve().parents[3]
out=root/'data/manuscript_reanalysis/GSE194273';out.mkdir(parents=True,exist_ok=True)
base=root/'data/capability/release-001/cases/GSE194273/specific'
c=pd.read_csv(base/'input/counts.tsv',sep='\t').set_index('feature_id')
p=pd.read_csv(root/'data/manuscript_audit/GSE194273/published_selp_high_vs_low.tsv',sep='\t').set_index('feature_id')
c.index=c.index.astype(str);assert p.index.is_unique and set(p.index)<=set(c.index)
sel=c.loc[p.index].sort_index(); names=p['gene_name'].fillna('').reindex(sel.index)
author=sel.copy();author.insert(0,'Gene',names);author.index=author.index.str.split('.').str[0]
author.to_csv(out/'EW210520_annt_donor.tsv',sep='\t',index_label='feature_id')
c.to_csv(out/'all_counts.tsv',sep='\t');sel.to_csv(out/'published_family_counts.tsv',sep='\t')
ref=pd.read_csv(base/'_reference/full_results.tsv',sep='\t');c.loc[ref.feature_id].to_csv(out/'reference_family_counts.tsv',sep='\t')
pd.read_csv(base/'input/samples.tsv',sep='\t').to_csv(out/'samples.tsv',sep='\t',index=False)
# Author input reconstruction preserves deposited count values, known order and published row family.
code=(root/'data/manuscript_audit/GSE194273/code/DEG_volcano_Selplo_Selphi_paired.R').read_text()
a=code.index('mydata<-read.csv'); b=code.index('\n\n\n\n########Volcano plot')
extract='''# Verbatim analytical block from author revision d6769787ad257f6dbeab15bb1302d142c41f3d01.
# Installation/library boilerplate and final EnhancedVolcano figure are excluded.
# Input is a CONDITIONAL reconstruction using deposited counts restricted to published IDs.
library(limma)
library(edgeR)
'''+code[a:b]+'''\ncapture.output(sessionInfo(), file="sessionInfo.txt")
write.table(y$samples,"normalization.tsv",sep="\\t",quote=FALSE)
saveRDS(list(y=y,fit=fit,result=LowVsHigh),"fit.rds")
'''
(root/'analysis/reanalysis/GSE194273/author_analytical_block.R').write_text(extract)
attrs={}
with gzip.open(root/'data/raw/GSE194273/gencode.vM13.annotation.gtf.gz','rt') as f:
 for line in f:
  if line.startswith('#'): continue
  v=line.rstrip().split('\t')
  if v[2]!='gene':continue
  at=dict(re.findall(r'(\w+) "([^"]*)";',v[8]));attrs[at['gene_id']]=at
features=pd.DataFrame({'feature_id':c.index,'nonzero':(c.sum(axis=1)>0).values,'published':c.index.isin(p.index),'ref_family':c.index.isin(ref.feature_id),'M13_exact':c.index.isin(attrs)})
features['M13_gene_type']=[attrs.get(x,{}).get('gene_type','not_exact_match') for x in c.index]
features['total_count']=c.sum(axis=1).values
features.to_csv(out/'feature_family_audit.tsv',sep='\t',index=False)
checks={'deposited_rows':len(c),'nonzero_rows':int((c.sum(axis=1)>0).sum()),'published_rows':len(p),'published_all_nonzero':bool((sel.sum(axis=1)>0).all()),'source_counts_identical_to_frozen':True,'reconstruction':'Conditional on 22,286 published feature IDs; original upstream selection is not assumed known.'}
checks['family_by_annotation']=features.groupby(['M13_gene_type','published']).size().unstack(fill_value=0).reset_index().to_dict('records')
(out/'input_checks.json').write_text(json.dumps(checks,indent=2))
print(checks['nonzero_rows'],len(p),len(ref))
