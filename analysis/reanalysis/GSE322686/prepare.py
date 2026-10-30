"""Prepare all nine bulk libraries and exact published endpoint results."""
from pathlib import Path
import hashlib,json,re
import numpy as np
import pandas as pd
import openpyxl
ROOT=Path(__file__).resolve().parents[3]; STUDY='GSE322686'
out=ROOT/'data/manuscript_reanalysis'/STUDY;out.mkdir(parents=True,exist_ok=True)
raw=ROOT/'data/raw'/STUDY
counts=pd.read_csv(raw/f'{STUDY}_BulkRNA_rawcounts.txt.gz',sep='\t',index_col=0)
counts.index.name='feature_id'
samples=[]
for i,c in enumerate(counts.columns):
    samples.append({'sample_id':f'GSM{9556866+i}','condition':re.search(r'_(\d+)w_',c)[1]+'weeks','source_column':c})
samples=pd.DataFrame(samples)
counts.columns=samples.sample_id
frozen=pd.read_csv(ROOT/f'data/capability/release-001/cases/{STUDY}/specific/input/counts.tsv',sep='\t',index_col=0)
assert counts.index.equals(frozen.index) and np.array_equal(counts[frozen.columns],frozen)
counts.to_csv(out/'counts_all.tsv',sep='\t');samples.to_csv(out/'samples_all.tsv',sep='\t',index=False)
rows=list(openpyxl.load_workbook(raw/f'{STUDY}_DeSeq2_metadata.xlsx',read_only=True,data_only=True).active.values)
pub=pd.DataFrame([{'feature_id':r[0],'baseMean':r[10],'log2_fold_change':r[11],'lfcSE':r[12],'stat':r[13],'p_value':r[14],'adjusted_p_value':r[15]} for r in rows[2:]])
assert len(pub)==17342 and pub.feature_id.is_unique
pub.to_csv(out/'published_full.tsv',sep='\t',index=False);pub[['feature_id']].to_csv(out/'published_family.tsv',sep='\t',index=False)
target=set(pub.feature_id);filters=[]
for threshold in (1,2,5,10,20):
    for n in (1,2,3,4,6):
        kept=set(counts.index[((counts>=threshold).sum(axis=1)>=n)&~counts.index.str.startswith('__')])
        filters.append({'count_at_least':threshold,'samples_at_least':n,'n_retained':len(kept),'missing_published':len(target-kept),'extra_vs_published':len(kept-target)})
for threshold in (1,5,10,20,21,50,100):
    kept=set(counts.index[(counts.sum(axis=1)>=threshold)&~counts.index.str.startswith('__')])
    filters.append({'sum_at_least':threshold,'n_retained':len(kept),'missing_published':len(target-kept),'extra_vs_published':len(kept-target)})
(out/'preparation.json').write_text(json.dumps({'n_samples':len(samples),'n_raw_features':len(counts),'frozen_selected_count_mismatches':0,'published_family':len(pub),'candidate_filters':filters,'input_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [raw/f'{STUDY}_BulkRNA_rawcounts.txt.gz',raw/f'{STUDY}_DeSeq2_metadata.xlsx',out/'counts_all.tsv',out/'samples_all.tsv']}},indent=2)+'\n')
print(STUDY,sorted(filters,key=lambda x:x['missing_published']+x['extra_vs_published'])[:5])
