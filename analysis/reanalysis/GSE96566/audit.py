"""Quantify why the deposited partial matrix cannot test the original TAC claims."""
from pathlib import Path
import hashlib,json,re
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[3];STUDY='GSE96566'
out=ROOT/'results/manuscript_reanalysis'/STUDY;out.mkdir(parents=True,exist_ok=True)
raw=ROOT/'data/raw'/STUDY;src=raw/'GSE96561_MI_TAC_raw_counts.txt.gz';fresh=ROOT/'data/manuscript_audit/GSE96566/GSE96561_MI_TAC_raw_counts.fresh.txt.gz'
c=pd.read_csv(src,sep='\t');sham=pd.read_csv(raw/'GSE96561_Sham_raw_counts.txt.gz',sep='\t')
mat=c.iloc[:,3:];c['chromosome']=c.locus.str.split(':').str[0];c['nonzero_any']=(mat>0).any(axis=1)
columns=[]
for col in mat:
    z=mat[col]>0
    columns.append({'sample':col,'total_counts':int(mat[col].sum()),'nonzero_features':int(z.sum()),'nonzero_chromosomes':sorted(c.loc[z,'chromosome'].unique())})
bychrom=c.groupby('chromosome',sort=True).agg(n_raw_features=('gene_id','size'),n_nonzero=('nonzero_any','sum')).reset_index()
bychrom.to_csv(out/'chromosome_coverage.tsv',sep='\t',index=False)
frozen=pd.read_csv(ROOT/f'data/capability/release-001/cases/{STUDY}/specific/input/counts.tsv',sep='\t',index_col=0)
s=pd.read_csv(ROOT/f'data/capability/release-001/cases/{STUDY}/specific/input/samples.tsv',sep='\t')
rawindexed=c.set_index('gene_id');assert np.array_equal(rawindexed.loc[frozen.index,s.original_title],frozen)
ref=pd.read_csv(ROOT/f'data/capability/release-001/cases/{STUDY}/specific/_reference/full_results.tsv',sep='\t').set_index('feature_id')
refchrom=rawindexed.loc[ref.index,'chromosome'].value_counts().to_dict()
named=[]
for gene in ['Nppb','Ctgf','Acta1']:
    for _,r in c.loc[c.gene.str.split(',').apply(lambda v:gene in v)].iterrows():
        same=sham.loc[sham.locus==r.locus]
        named.append({'gene':gene,'gene_id':r.gene_id,'locus':r.locus,'all15_counts':[int(r[x]) for x in mat.columns],'tac6_counts':[int(r[x]) for x in s.original_title],'in_frozen_reference':r.gene_id in ref.index,'same_locus_in_separate_sham':same[['gene_id','gene','locus']+list(sham.columns[3:])].to_dict('records')})
# Identify the same animals' raw-read alternatives, not substitute sham animals.
records=[];cur=None
for line in (raw/f'{STUDY}_family.soft.txt').read_text().splitlines():
    if line.startswith('^SAMPLE = '):cur={'sample_id':line.split(' = ',1)[1]};records.append(cur)
    elif cur is not None and line.startswith('!Sample_title = '):cur['title']=line.split(' = ',1)[1]
    elif cur is not None and line.startswith('!Sample_relation = SRA:'):cur['experiment_accession']=line.rsplit('=',1)[1]
meta=pd.DataFrame(records);ena=pd.read_csv(ROOT/f'data/manuscript_reanalysis/{STUDY}/sra_filereport.tsv',sep='\t')
matched=meta.loc[meta.sample_id.isin(s.sample_id)].merge(ena,on='experiment_accession',how='left',validate='one_to_one')
assert len(matched)==6 and matched.run_accession.notna().all()
matched['compressed_fastq_bytes']=matched.fastq_bytes.map(lambda v:sum(int(x) for x in v.split(';')))
matched.to_csv(out/'matched_raw_read_inventory.tsv',sep='\t',index=False)
summary={'source_bytes_identical_to_fresh':src.read_bytes()==fresh.read_bytes(),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'n_raw_features':len(c),'n_nonzero_any_of15':int(c.nonzero_any.sum()),'nonzero_chromosomes':sorted(c.loc[c.nonzero_any,'chromosome'].unique()),'n_all_zero_outside_chr8':int(((c.chromosome!='chr8')&~c.nonzero_any).sum()),'n_raw_chromosomes':c.chromosome.nunique(),'n_frozen_features':len(frozen),'frozen_source_mismatches':0,'n_reference_features':len(ref),'reference_chromosomes':refchrom,'reference_q005':int((ref.adjusted_p_value<.05).sum()),'reference_q005_abs_lfc1':int(((ref.adjusted_p_value<.05)&(ref.log2_fold_change.abs()>=1)).sum()),'sample_coverage':columns,'named_genes':named,'matched_tac_raw_runs':len(matched),'matched_tac_raw_compressed_bytes':int(matched.compressed_fastq_bytes.sum()),'matched_tac_raw_read_count':int(matched.read_count.sum()),'raw_recount_status':'Public raw reads exist for the same six animals; no realignment or re-counting has been executed. A corrected full processed matrix or Table S2 remains the immediate missing input.','supplement_download_status':'Exact Table S2 link confirmed by current PMC web page; web click returns Preparing to download HTML, requests returns403; in-app browser host unavailable. GEO live supplement inventory lists only the two already audited files, both dated2017-03-13.'}
uploaded=ROOT/'data/manuscript_audit/GSE96566/aah5084_Table S2.xlsx'
if uploaded.exists():
    summary['supplement_download_status']='Historical public-download attempts failed; the user subsequently supplied the original Table S2. Its bytes and every row are inspected in table_s2_preparation.json.'
    summary['raw_recount_status']='The source-table comparison is complete using uploaded Table S2. A full-genome refit would still require complete sample-level counts or a same-animal raw-read recount; no group means were treated as replicates.'
(out/'coverage_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print({k:v for k,v in summary.items() if k not in ('sample_coverage','named_genes')})
