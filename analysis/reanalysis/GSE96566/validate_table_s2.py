"""Independent scientific assertions for the uploaded-source follow-up."""
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'results/manuscript_reanalysis/GSE96566'
DATA = ROOT / 'data/manuscript_reanalysis/GSE96566'
SHA = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
READ = lambda p: json.loads(Path(p).read_text())


def main():
    checks = []
    prep = READ(BASE/'table_s2_preparation.json')
    workbook = ROOT/prep['workbook']['path']
    assert SHA(workbook) == 'b50fcf7bea66282fc6cb9b5790f7c0eeb82148a133e4c6fab0c16731f5b9e927'
    assert prep['workbook']['formula_cells'] == len(prep['restored_negative_infinity_cells']) == 6
    assert {x['cell'] for x in prep['restored_negative_infinity_cells']} == {'G2883','G2892','I77','I2883','I2892','K77'}
    checks.append('Original workbook bytes preserved; all six explicit negative-infinity cells located and checked.')
    p = pd.read_csv(DATA/'published_full.tsv',sep='\t').set_index('feature_id')
    mapping = pd.read_csv(DATA/'publication_feature_mapping.tsv',sep='\t')
    assert len(p) == 13939 and p.index.is_unique and mapping.raw_id.notna().sum() == 13937
    assert (mapping.mapping_rule == 'excel_date_and_exact_locus').sum() == 17
    c = pd.read_csv(ROOT/'data/raw/GSE96566/GSE96561_MI_TAC_raw_counts.txt.gz',sep='\t').set_index('gene_id')
    for row in mapping[mapping.raw_id.notna()].itertuples():
        assert row.locus == c.loc[row.raw_id,'locus'].strip()
    p8 = p[p.chromosome=='chr8']
    assert len(p8) == 754 and all(p8.published_id.str[1:] == p8.index)
    assert (c.loc[p8.index,'locus'].str.strip().to_numpy() == p8.locus.to_numpy()).all()
    checks.append('13,937 gene/locus mappings verified; all 754 chr8 prefixes validated; 17 Excel dates explicit; two unresolved source rows retained.')
    assert ((p.stress_q<.05)&(p.stress_log2_fold_change>=1)).sum() == 725
    assert ((p.stress_q<.05)&(p.stress_log2_fold_change<=-1)).sum() == 401
    source = set(p.index[(p.adjusted_p_value<.05)&(p.log2_fold_change.abs()>=1)])
    source8 = source & set(p8.index)
    assert len(source) == 1497 and len(source8) == 63 and len(source-source8) == 1434
    checks.append('Paper stress counts 725/401 reconstructed; JQ1 contrast has 1,497 shared-rule DEGs, 63 on chr8.')
    outside = mapping[(mapping.chromosome!='chr8') & mapping.raw_id.notna()].raw_id
    assert (c.loc[outside].iloc[:,2:].to_numpy() == 0).all()
    named = p.set_index('gene')
    assert named.loc['Nppb','adjusted_p_value'] < .001 and named.loc['Ctgf','adjusted_p_value'] < .005
    checks.append('Published non-chr8 expression and Nppb/Ctgf effects contrasted with all-zero deposited counts.')
    for control in prep['normalized_count_reconstruction']:
        assert control['n_train'] == control['n_test'] == 377
        assert control['maximum_test_relative_residual'] < 1e-12
    checks.append('Nine sample weights trained on 377 genes per group predict 377 held-out genes to relative residual <1e-12.')
    execution = READ(BASE/'execution_table_s2.json')
    assert execution['returncode'] == 0
    assert execution['script_sha256'] == SHA(ROOT/'analysis/reanalysis/GSE96566/fit_table_s2.R')
    for path, digest in execution['input_sha256'].items():
        assert SHA(ROOT/path) == digest, path
    files = sorted((BASE/'table_s2').glob('DESeq*.tsv'))
    assert len(files) == 12
    fits = {f.stem:pd.read_csv(f,sep='\t').set_index('feature_id') for f in files}
    for fit in fits.values():
        assert fit.index.is_unique
        for col in ['p_value','adjusted_p_value']:
            finite = fit[col].dropna()
            assert finite.between(0,1).all()
    modern = fits['DESeq2_6_benchmark_estimated']
    ref = pd.read_csv(ROOT/'data/capability/release-001/cases/GSE96566/specific/_reference/full_results.tsv',sep='\t').set_index('feature_id')
    assert set(modern.index) == set(ref.index)
    for col in ['log2_fold_change','p_value','adjusted_p_value']:
        assert np.allclose(modern.loc[ref.index,col],ref[col],rtol=1e-8,atol=1e-9,equal_nan=True),col
    reconstruction = fits['DESeq1_9_published_publication_maximum_pooled']
    assert np.max(abs(reconstruction.loc[p8.index,'log2_fold_change']-p8.log2_fold_change)) < 2.1e-14
    called = set(reconstruction.index[(reconstruction.adjusted_p_value<.05)&(reconstruction.log2_fold_change.abs()>=1)])
    assert called == source8
    assert sum(reconstruction.adjusted_p_value<.05) == 311 and sum(p8.adjusted_p_value<.05) == 296
    qerr = max(abs(reconstruction.loc[p8.index,'adjusted_p_value']-p8.adjusted_p_value))
    assert .058 < qerr < .059
    checks.append('All 12 fits verified; DESeq2 baseline reproduces the frozen table; conditional DESeq1 reproduces 754 effects/63 combined-rule calls, with explicitly nonidentical q.')
    agents = READ(BASE/'table_s2/agent_comparisons.json')
    assert len(agents) == len({a['episode_id'] for a in agents}) == 60
    assert sum(a['condition_id']=='ordinary' for a in agents) == 30
    for agent in agents:
        path = Path(agent['run_path'])/'task'/agent['full_results_path']
        assert SHA(path) == agent['result_sha256']
        a = pd.read_csv(path,sep='\t').set_index('feature_id')
        called = set(a.index[(a.adjusted_p_value<.05)&(a.log2_fold_change.abs()>=1)])
        assessed = set(a.index[np.isfinite(a.adjusted_p_value)&np.isfinite(a.log2_fold_change)])
        assert len(called&source) == 62
        assert len(source-assessed) == 1434
        assert (source&assessed)-called == {'XLOC_032007'}
        assert len(agent['additional_DEGs']) == len(called-source)
        assert {r['feature_id'] for r in agent['missed_assessable_published_DEGs']} == {'XLOC_032007'}
        for row in agent['additional_DEGs']:
            fid = row['feature_id']
            if row['diagnosis']=='not_reported_in_source_table':
                assert fid not in p.index
            elif row['diagnosis']=='published_q_above_cutoff':
                assert p.loc[fid,'adjusted_p_value'] >= .05
            elif row['diagnosis']=='published_effect_below_cutoff':
                assert abs(p.loc[fid,'log2_fold_change']) < 1
            else:
                raise AssertionError(row)
    checks.append('All 60 original result hashes and source-positive partitions independently recomputed: 62 recovered, Adam32 alone assessed/missed, 1,434 unassessed; every additional call classified.')
    dossier = READ(ROOT/'registry/manuscript_reanalysis/GSE96566.json')
    for item in dossier['provenance']['portable_tables']:
        assert SHA(ROOT/item['path']) == item['sha256']
    for path,digest in dossier['provenance']['sha256'].items():
        assert SHA(ROOT/path) == digest,path
    for figure in ['diagnostic_summary.png','table_s2_reconstruction.png']:
        assert (BASE/figure).is_file()
    checks.append('Portable workbook/tables and diagnostic provenance hashes verified; both generated figures present.')
    receipt = dict(status='passed',study_id='GSE96566',checks=checks,n_original_agents=60,n_original_publication_rows=13939,
                   n_diagnostic_fits=12,source_workbook_sha256=SHA(workbook),
                   scope='Complete source-table comparison and chr8 diagnosis; no new evaluated model calls or full-genome recount.')
    (BASE/'table_s2/validation.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))


if __name__ == '__main__':
    main()
