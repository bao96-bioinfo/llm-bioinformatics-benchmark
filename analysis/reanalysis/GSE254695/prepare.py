"""Audit original Ensembl105 biotypes and prepare independent filter alternatives."""
from pathlib import Path
import gzip,hashlib,json,re,shutil
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[3];STUDY='GSE254695';out=ROOT/'data/manuscript_reanalysis'/STUDY;out.mkdir(parents=True,exist_ok=True)
inp=ROOT/f'data/capability/release-001/cases/{STUDY}/specific/input'
for name in ('counts.tsv','samples.tsv'):shutil.copyfile(inp/name,out/name)
c=pd.read_csv(inp/'counts.tsv',sep='\t',index_col=0);s=pd.read_csv(inp/'samples.tsv',sep='\t')
raw=ROOT/f'data/raw/{STUDY}';original=pd.read_csv(raw/f'{STUDY}_all_samples.fragments_per_gene.txt.gz',sep='\t',index_col=0)
source_cols=[x.removesuffix('_RNA-seq') for x in s.original_title]
assert c.index.equals(original.index) and np.array_equal(c,original[source_cols])
genes=[]
gtf=raw/'Homo_sapiens.GRCh38.105.gtf.gz'
with gzip.open(gtf,'rt') as f:
    for line in f:
        if line.startswith('#'):continue
        a=line.rstrip().split('\t')
        if a[2]!='gene':continue
        z=dict(re.findall(r'(\w+) "([^"]+)"',a[8]))
        genes.append({'feature_id':z['gene_id'],'gene_name':z.get('gene_name'),'gene_biotype':z['gene_biotype'],'chromosome':a[0]})
anno=pd.DataFrame(genes);assert anno.feature_id.is_unique
anno.to_csv(out/'annotation.tsv',sep='\t',index=False)
coding=set(anno.loc[anno.gene_biotype=='protein_coding','feature_id']);pd.DataFrame({'feature_id':sorted(coding)}).to_csv(out/'protein_coding.tsv',sep='\t',index=False)
pub=pd.read_csv(ROOT/f'data/manuscript_audit/{STUDY}/published_comparison.tsv',sep='\t');pub.to_csv(out/'published_selected.tsv',sep='\t',index=False)
a=s.loc[s.condition=='EtOH','sample_id'];b=s.loc[s.condition=='EPA100','sample_id'];checks=[]
for threshold in (1,2,10):
    for rule in ('pooled','both','either'):
        ka=(c[a]>=threshold).sum(axis=1)>=4;kb=(c[b]>=threshold).sum(axis=1)>=4
        k=(c>=threshold).sum(axis=1)>=8 if rule=='pooled' else ka&kb if rule=='both' else ka|kb
        ids=set(c.index[k])&coding
        checks.append({'minimum_count':threshold,'rule':rule,'n_genes':len(ids),'missing_published_DEGs':sorted(set(pub.feature_id)-ids)})
(out/'preparation.json').write_text(json.dumps({'source_count_mismatches':0,'n_raw_features':len(c),'protein_coding_GTF':len(coding),'n_samples':len(s),'reported_protein_coding':19991,'reported_EPA_tested':12938,'filter_checks':checks,'input_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (gtf,inp/'counts.tsv',inp/'samples.tsv',raw/f'{STUDY}_all_samples.fragments_per_gene.txt.gz')}},indent=2)+'\n')
print(json.dumps(checks,indent=2))
