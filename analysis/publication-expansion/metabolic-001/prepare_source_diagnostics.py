"""Source-only diagnostics, with no access to blind model outputs."""
from pathlib import Path
import csv
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts')]
from publication_expansion.staging_metabolic import xlsx_rows
from instruction_study.numerics import read_table, calls, check_bh

BASE = ROOT / 'data/publication-expansion/screening-metabolic-001'
OUT = ROOT / 'results/publication-expansion/gap-review-metabolic-001'
STUDIES = ['GSE138419', 'GSE189600', 'GSE314128', 'CKD_SKELETAL_2026', 'GSE193544']

def tsv(path, columns, rows):
    with path.open('w') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(columns); w.writerows(rows)

def run(study):
    source = BASE / study
    out = OUT / study / 'source_diagnostics'; out.mkdir(exist_ok=True)
    samples = list(csv.DictReader((source / 'samples.tsv').open(), delimiter='\t'))
    names = [s['sample_id'] for s in samples]
    raw = list(csv.DictReader((source / 'counts.tsv').open(), delimiter='\t'))
    ids = [r['feature_id'] for r in raw]
    ix = {k: i for i, k in enumerate(ids)}
    x = np.array([[int(r[k]) for k in names] for r in raw])
    pub = read_table(source / 'publication.tsv')
    spec = json.loads((source / 'spec.json').read_text())
    n = min(sum(s['condition'] == c for s in samples) for c in (spec['condition_a'], spec['condition_b']))
    common = (x >= 10).sum(axis=1) >= n
    srcset = set(pub)
    tsv(out / 'feature_family.tsv', ['feature_id', 'total_count', 'minimum_count', 'samples_ge_10', 'common_filter', 'in_publication', 'source_p_present', 'source_q_present'],
        [[k, int(x[i].sum()), int(x[i].min()), int((x[i] >= 10).sum()), int(common[i]), int(k in pub), int(pub.get(k,{}).get('p_value') is not None), int(pub.get(k,{}).get('adjusted_p_value') is not None)] for i,k in enumerate(ids)])
    summary = dict(raw_rows=len(ids), all_zero_rows=int((x.sum(axis=1)==0).sum()), common_filter_rows=int(common.sum()), publication_rows=len(pub), publication_rows_with_raw=sum(k in ix for k in pub), source_common_DEGs=len(calls(pub)), source_nonmissing={k:sum(r[k] is not None for r in pub.values()) for k in ('log2_fold_change','p_value','adjusted_p_value')}, source_bh=check_bh(pub))
    source_norm = None; source_names = None
    if study == 'CKD_SKELETAL_2026':
        rows = xlsx_rows(source / 'S1_File.xlsx'); h=rows[0]
        source_names=names
        source_norm={r[0]:[r[h.index(k)] for k in names] for r in rows[1:]}
    elif study == 'GSE193544':
        rows=xlsx_rows(source / '41467_2022_29701_MOESM4_ESM.xlsx')
        source_names=['GSM5814005','GSM5814006','GSM5814007','GSM5814008','GSM5814009','GSM5814010']
        source_norm={r[0]:r[9:15] for r in rows[2:]}
    elif study == 'GSE314128':
        rows=xlsx_rows(source / 'BLOOD_BLD-2025-032905-mmc4.xlsx')
        source_names=['source_column_'+str(i) for i in range(2,11)]
        source_norm={r[0]:r[1:10] for r in rows[2:]}
    if source_norm:
        nids=list(source_norm)
        y=np.array([[float(v) for v in source_norm[k]] for k in nids])
        a=x[[ix[k] for k in nids]]
        mapping=[]; diagnostics=[]
        for j,s in enumerate(source_names):
            candidates=[]
            for k,name in enumerate(names):
                keep=(a[:,k]>0)&(y[:,j]>0)
                ratios=a[keep,k]/y[keep,j]
                sf=float(np.median(ratios)); rel=np.abs(ratios/sf-1)
                d=[s,name,sf,int(keep.sum()),float(np.quantile(rel,.50)),float(np.quantile(rel,.99)),float(rel.max())]
                diagnostics.append(d);candidates.append((d[5],k,sf))
            _,best,sf=min(candidates)
            if study != 'GSE314128':
                assert names[best]==s, (study,s,names[best])
            mapping.append((names[best],sf))
        assert len(set(m[0] for m in mapping))==len(names)
        tsv(out/'normalization_column_mapping.tsv',['source_column','raw_sample','median_raw_over_normalized','positive_pairs','median_relative_deviation','p99_relative_deviation','maximum_relative_deviation'],diagnostics)
        tsv(out/'source_size_factors.tsv',['sample_id','size_factor'],mapping)
        tsv(out/'source_normalized_counts.tsv',['feature_id']+[m[0] for m in mapping],[[k]+source_norm[k] for k in nids])
        tsv(out/'source_normalized_feature_ids.tsv',['feature_id'],[[k] for k in nids])
        summary['source_normalized_rows']=len(nids)
        summary['normalization_mapping']=[dict(source_column=source_names[j],sample_id=sample,sf=sf) for j,(sample,sf) in enumerate(mapping)]
        summary['normalization_method']='Each normalized source column is mapped to the unique raw library giving approximately constant raw/normalized ratios. All candidate pairs and deviations are retained; preexisting exact labels are independently asserted. These are source-derived factors, not inferred biological covariates.'
    if study == 'CKD_SKELETAL_2026':
        disease=np.array([s['condition']=='CKD' for s in samples],dtype=int)
        biopsy=np.array([s['biopsy_method']=='micro biopsy' for s in samples],dtype=int)
        X=np.column_stack([np.ones(len(samples)),disease,biopsy])
        tsv(out/'biopsy_confounding_design.tsv',['sample_id','intercept','CKD','micro_biopsy'],[[s['sample_id'],1,int(disease[i]),int(biopsy[i])] for i,s in enumerate(samples)])
        summary['biopsy_confounding']=dict(samples=len(samples),columns=3,rank=int(np.linalg.matrix_rank(X)),condition_equals_biopsy=bool(np.array_equal(disease,biopsy)),pair_ids_available=False)
    excerpts=[]
    for p in source.glob('*.xml'):
        try:
            tree=ET.fromstring(p.read_bytes())
        except ET.ParseError:continue
        for node in tree.iter():
            if node.tag.rsplit('}',1)[-1] in ('p','text'):
                text=' '.join(node.itertext())
                if any(term.lower() in text.lower() for term in ('DESeq','getDiffExpression','biops','matched to','featureCounts','14506','14,506')):
                    excerpts.append(dict(source=str(p.relative_to(ROOT)),text=text))
    (out/'method_excerpts.json').write_text(json.dumps(excerpts,indent=2)+'\n')
    summary['source_hashes']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [source/'counts.tsv',source/'samples.tsv',source/'publication.tsv',source/'spec.json']}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(study,json.dumps({k:v for k,v in summary.items() if k not in ('normalization_mapping','source_hashes','source_bh')}),flush=True)

if __name__=='__main__':
    for study in STUDIES:run(study)
