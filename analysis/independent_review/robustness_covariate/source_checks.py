"""Read-only source checks, written before examination of evaluation outcomes."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/robustness/covariate-independent-review-001'
OLD = ROOT / 'data/robustness/release-001'
NEW = ROOT / 'data/robustness/covariate-release-001'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def rows(p):
    with p.open() as f:
        return list(csv.DictReader(f, delimiter='\t'))

def counts(p):
    with p.open() as f:
        reader = csv.reader(f, delimiter='\t')
        header = next(reader)
        data = list(reader)
    return header[1:], [r[0] for r in data], np.array([r[1:] for r in data], dtype=np.int64)

base = OLD / 'cases/C00/specific/input'
samples, genes, mat = counts(base / 'counts.tsv')
meta = rows(base / 'samples.tsv')
ann = {r['feature_id']: r['gene_name'] for r in rows(base / 'gene_annotations.tsv')}
requested = json.loads((base / 'requested_features.json').read_text())
design = np.array([[1, int(r['pair']=='M2'), int(r['pair']=='M3'), int(r['pair']=='M4'), int(r['condition']=='selp_high')] for r in meta])
checks=[]
for number in range(22):
    condition=f'C{number:02}'
    folder=OLD / f'cases/{condition}/specific/input'
    private=json.loads((OLD / f'private/{condition}.json').read_text())
    ss,gg,mm=counts(folder/'counts.tsv')
    geneindex={private['id_to_original'][g]:i for i,g in enumerate(gg)}
    sampleindex={private['sample_to_original'][s]:i for i,s in enumerate(ss)}
    decoded=mm[[geneindex[g] for g in genes]][:,[sampleindex[s] for s in samples]]
    actual_requested=json.loads((folder/'requested_features.json').read_text())
    fields=rows(folder/'samples.tsv')
    notes=[]
    for style,release in [('ordinary', OLD),('specific_covariate',NEW)]:
        other=release/f'cases/{condition}/{style}/input'
        notes.append({'style':style,'all_input_files_byte_equal':all(sha(p)==sha(other/p.name) for p in folder.iterdir())})
    checks.append({'condition_id':condition,'decoded_counts_equal':bool(np.array_equal(decoded,mat)),
        'decoded_requested_equal': [private['id_to_original'][g] for g in actual_requested]==requested,
        'gene_map_bijective':len(set(private['id_to_original'].values()))==len(genes),
        'sample_map_bijective':len(set(private['sample_to_original'].values()))==len(samples),
        'direction':private['direction'],'cross_arm_inputs':notes,
        'pair_condition_cells': {p:{c:sum(r['pair']==p and r['condition']==c for r in fields) for c in sorted({r['condition'] for r in fields})} for p in sorted({r['pair'] for r in fields})}})
result={'n_rows':len(genes),'n_samples':len(samples),'unique_genes':len(set(genes)),
    'negative_counts':int((mat<0).sum()),'all_zero_rows':int((mat.sum(axis=1)==0).sum()),
    'contract_initial_filter_rows':int(((mat>=10).sum(axis=1)>=4).sum()),
    'library_totals':dict(zip(samples,map(int,mat.sum(axis=0)))),
    'annotation_known':sum(x!='unknown' for x in ann.values()),'annotation_unknown':sum(x=='unknown' for x in ann.values()),
    'requested':[{'feature_id':g,'gene_name':ann[g],'passes_initial_filter':bool((mat[genes.index(g)]>=10).sum()>=4)} for g in requested],
    'metadata_fields':list(meta[0]),'metadata_missing':{k:sum(not r[k] for r in meta) for k in meta[0]},
    'pair_equals_biological_unit':all(r['pair']==r['biological_unit'] for r in meta),
    'baseline_design_rank':int(np.linalg.matrix_rank(design)),'baseline_design_columns':design.shape[1],
    'baseline_residual_df':design.shape[0]-int(np.linalg.matrix_rank(design)),
    'condition_checks':checks,
    'source_hashes':{str(p.relative_to(ROOT)):sha(p) for p in [base/'counts.tsv',base/'samples.tsv',base/'gene_annotations.tsv',base/'requested_features.json',OLD/'protocol.json',NEW/'protocol.json']}}
target=OUT/'source-checks.json'
with target.open('x') as f:
    json.dump(result,f,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('condition_checks','source_hashes')},indent=2))
print('All condition checks:',all(x['decoded_counts_equal'] and x['decoded_requested_equal'] and x['gene_map_bijective'] and x['sample_map_bijective'] and all(y['all_input_files_byte_equal'] for y in x['cross_arm_inputs']) for x in checks))
