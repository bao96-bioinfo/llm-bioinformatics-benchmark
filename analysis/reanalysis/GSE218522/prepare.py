"""Stage the complete original 24-library experiment; never alter benchmark inputs."""
from pathlib import Path
import hashlib, json, re
import numpy as np
import pandas as pd
import openpyxl

ROOT = Path(__file__).resolve().parents[3]
STUDY = 'GSE218522'
out = ROOT / 'data/manuscript_reanalysis' / STUDY
out.mkdir(parents=True, exist_ok=True)
raw = ROOT / 'data/raw' / STUDY
samples = []
current = None
for line in (raw / f'{STUDY}_family.soft.txt').read_text().splitlines():
    if line.startswith('^SAMPLE = '):
        current = {'sample_id': line.split(' = ',1)[1]}; samples.append(current)
    elif current is not None and line.startswith('!Sample_title = '):
        title = line.split(' = ',1)[1]
        current['condition'] = re.search(r'(Normoxia|Hypoxia)_(Sham|TAC)',title).group()
    elif current is not None and line.startswith('!Sample_description = '):
        current['library'] = int(line.split(' = ',1)[1])
samples = pd.DataFrame(samples)
assert len(samples)==24 and samples['library'].is_unique
rows = list(openpyxl.load_workbook(raw/f'{STUDY}_RawCountsAnnotated.xlsx',read_only=True,data_only=True).active.values)
counts = pd.DataFrame(rows[2:],columns=['feature_id']+list(rows[1][1:])).set_index('feature_id')
assert counts.index.is_unique and counts.notna().all().all()
counts = counts.rename(columns=dict(zip(samples.library,samples.sample_id)))
samples = samples.set_index('sample_id').loc[counts.columns].reset_index()
frozen = pd.read_csv(ROOT/f'data/capability/release-001/cases/{STUDY}/specific/input/counts.tsv',sep='\t',index_col=0)
assert counts.index.equals(frozen.index) and np.array_equal(counts[frozen.columns],frozen)
counts.to_csv(out/'counts_all.tsv',sep='\t'); samples.to_csv(out/'samples_all.tsv',sep='\t',index=False)
rows = list(openpyxl.load_workbook(raw/'JAH3-13-e033553-s002.xlsx',read_only=True,data_only=True)['All transcripts'].values)
pub = pd.DataFrame([{'feature_id':r[0],'baseMean':r[22],'log2_fold_change':r[23],'lfcSE':r[25],'stat':r[26],'p_value':r[27],'adjusted_p_value':r[28]} for r in rows[2:]])
assert len(pub)==19864 and pub.feature_id.is_unique
pub.to_csv(out/'published_full.tsv',sep='\t',index=False)
pub[['feature_id']].to_csv(out/'published_family.tsv',sep='\t',index=False)
target=set(pub.feature_id); filters=[]
for threshold in (1,2,5,10,20):
    for n in (1,2,3,6,12):
        kept=set(counts.index[(counts>=threshold).sum(axis=1)>=n])
        filters.append({'count_at_least':threshold,'samples_at_least':n,'n_retained':len(kept),'missing_published':len(target-kept),'extra_vs_published':len(kept-target)})
for threshold in (1,5,10,20,21,50,100):
    kept=set(counts.index[counts.sum(axis=1)>=threshold])
    filters.append({'sum_at_least':threshold,'n_retained':len(kept),'missing_published':len(target-kept),'extra_vs_published':len(kept-target)})
checks={'n_samples':len(samples),'n_raw_features':len(counts),'frozen_selected_count_mismatches':0,'published_family':len(pub),'candidate_filters':filters,'input_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [raw/f'{STUDY}_RawCountsAnnotated.xlsx',raw/'JAH3-13-e033553-s002.xlsx',out/'counts_all.tsv',out/'samples_all.tsv']}}
(out/'preparation.json').write_text(json.dumps(checks,indent=2)+'\n')
print(STUDY, sorted(filters,key=lambda x:x['missing_published']+x['extra_vs_published'])[:5])
