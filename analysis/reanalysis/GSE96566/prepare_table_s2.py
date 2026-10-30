"""Preserve and inspect the supplied workbook; create explicit, checked comparisons.

Run with the documented analysis Python environment. No evaluated input is edited.
The inferred size factors are post hoc reconstructions, validated on held-out genes.
"""
from pathlib import Path
import hashlib
import json
import platform
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd

from mapping import map_rows, restore_declared_infinity

ROOT = Path(__file__).resolve().parents[3]
STUDY = 'GSE96566'
DEST = ROOT / 'data/manuscript_reanalysis' / STUDY
OUT = ROOT / 'results/manuscript_reanalysis' / STUDY
WORKBOOK = ROOT / 'data/manuscript_audit/GSE96566/aah5084_Table S2.xlsx'
if not WORKBOOK.exists():
    WORKBOOK = ROOT / 'registry/manuscript_reanalysis/GSE96566-table-s2.xlsx'
SHEET = 'Table S2 - TAC DESeq all genes'


def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + '\n')


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    pub = pd.read_excel(WORKBOOK, sheet_name=SHEET, header=3)
    assert hashlib.sha256(WORKBOOK.read_bytes()).hexdigest() == 'b50fcf7bea66282fc6cb9b5790f7c0eeb82148a133e4c6fab0c16731f5b9e927'
    assert pub.shape == (13939, 12) and pub.gene_id.is_unique
    # Six negative infinities were stored by the author as Excel formulas (=-Inf)
    # with no cached numeric result. Restore only that explicit token, checking
    # its mathematical meaning against the supplied means; never run formulas.
    restored_formulas = []
    with zipfile.ZipFile(WORKBOOK) as archive:
        xml = ET.fromstring(archive.read('xl/worksheets/sheet1.xml'))
        for cell in xml.findall('.//{*}c'):
            formula = cell.find('{*}f')
            if formula is None:
                continue
            address = cell.attrib['r']
            column, row_text = re.fullmatch(r'([A-Z]+)([0-9]+)', address).groups()
            effect, numerator, denominator = {'G':(6,4,3), 'I':(8,5,3), 'K':(10,5,4)}[column]
            row = int(row_text) - 5
            pub.iat[row,effect] = restore_declared_infinity(formula.text, pub.iat[row,numerator], pub.iat[row,denominator])
            restored_formulas.append(dict(cell=address, formula='='+formula.text, feature_id=pub.iat[row,0],
                                           numerator_mean=float(pub.iat[row,numerator]), denominator_mean=float(pub.iat[row,denominator]),
                                           interpreted_log2_effect='-Infinity'))
    raw_path = ROOT / 'data/raw/GSE96566/GSE96561_MI_TAC_raw_counts.txt.gz'
    raw = pd.read_csv(raw_path, sep='\t')
    pub.locus = pub.locus.str.strip()
    raw.locus = raw.locus.str.strip()
    mappings = pd.DataFrame(map_rows(pub.to_dict('records'), raw.to_dict('records')))
    mapped = mappings.raw_id.notna()
    assert mappings.loc[mapped, 'raw_id'].is_unique
    mappings['feature_id'] = mappings.raw_id.where(mapped, 'published:' + mappings.published_id)
    mappings['excel_row'] = np.arange(5, len(pub) + 5)
    mappings['raw_id_candidates'] = mappings.raw_id_candidates.map(json.dumps)
    mappings.to_csv(DEST / 'publication_feature_mapping.tsv', sep='\t', index=False)
    table = pd.DataFrame(dict(feature_id=mappings.feature_id, published_id=pub.gene_id,
                             gene=mappings.raw_gene.where(mapped, mappings.published_gene),
                             locus=pub.locus, chromosome=mappings.chromosome,
                             log2_fold_change=pub.iloc[:, 10], p_value=np.nan,
                             adjusted_p_value=pub.iloc[:, 11],
                             mean_sham=pub.iloc[:, 3], mean_vehicle=pub.iloc[:, 4],
                             mean_jq1=pub.iloc[:, 5],
                             stress_log2_fold_change=pub.iloc[:, 6], stress_q=pub.iloc[:, 7],
                             jq1_vs_sham_log2_fold_change=pub.iloc[:, 8], jq1_vs_sham_q=pub.iloc[:, 9],
                             excel_row=mappings.excel_row))
    table.to_csv(DEST / 'published_full.tsv', sep='\t', index=False)
    chr8 = table.chromosome == 'chr8'
    assert chr8.sum() == 754 and mapped[chr8].all()
    assert all(table.loc[chr8, 'published_id'].str[1:] == table.loc[chr8, 'feature_id'])
    raw = raw.set_index('gene_id')
    sample_groups = ['sham_veh', 'TAC_veh', 'TAC_JQ1']
    columns = [f'mus_heart_{group}_{i}' for group in sample_groups for i in (1, 2, 3)]
    counts = raw[columns]
    counts = counts.loc[counts.sum(axis=1) > 0]
    counts.index.name = 'feature_id'
    counts.to_csv(DEST / 'counts_nine.tsv', sep='\t')
    pd.DataFrame(dict(sample=columns, condition=np.repeat(sample_groups, 3))).to_csv(
        DEST / 'samples_nine.tsv', sep='\t', index=False)
    table.loc[chr8, ['feature_id']].to_csv(DEST / 'published_chr8_family.tsv', sep='\t', index=False)
    reference = pd.read_csv(ROOT / 'data/capability/release-001/cases/GSE96566/specific/_reference/full_results.tsv', sep='\t')
    reference[['feature_id']].to_csv(DEST / 'benchmark_family.tsv', sep='\t', index=False)

    # Only 3 weights per condition, trained on half of the 754 matched rows.
    # The untouched half tests whether sample scaling explains the whole column.
    ids = table.loc[chr8].sort_values('feature_id').feature_id
    matched_table = table.set_index('feature_id').loc[ids]
    train = np.arange(len(ids)) % 2 == 0
    factors, fits = [], []
    for group, mean_column in zip(sample_groups, ['mean_sham', 'mean_vehicle', 'mean_jq1']):
        cols = [f'mus_heart_{group}_{i}' for i in (1, 2, 3)]
        matrix = counts.loc[ids, cols].to_numpy(dtype=float)
        observed = matched_table[mean_column].to_numpy(dtype=float)
        weights, _, rank, _ = np.linalg.lstsq(matrix[train], observed[train], rcond=None)
        assert rank == 3 and (weights > 0).all()
        predicted = matrix @ weights
        relative = abs(predicted - observed) / np.maximum(abs(observed), 1.)
        assert relative.max() < 1e-12
        factors.extend(dict(sample=col, inferred_size_factor=float(1 / (3 * weight)))
                       for col, weight in zip(cols, weights))
        fits.append(dict(group=group, n_train=int(train.sum()), n_test=int((~train).sum()),
                         rank=int(rank), maximum_test_relative_residual=float(relative[~train].max()),
                         maximum_all_absolute_residual=float(abs(predicted - observed).max()),
                         maximum_all_relative_residual=float(relative.max())))
    pd.DataFrame(factors).to_csv(DEST / 'inferred_publication_size_factors.tsv', sep='\t', index=False)
    identities = []
    for numerator, denominator, effect in [(4, 3, 6), (5, 3, 8), (5, 4, 10)]:
        ok = (pub.iloc[:, numerator] > 0) & (pub.iloc[:, denominator] > 0) & np.isfinite(pub.iloc[:, effect])
        error = abs(np.log2(pub.loc[ok].iloc[:, numerator] / pub.loc[ok].iloc[:, denominator]) - pub.loc[ok].iloc[:, effect])
        identities.append(dict(contrast=pub.columns[effect], n_finite_pairs=int(ok.sum()),
                               maximum_absolute_error=float(error.max())))
    # Preserve both the genome-wide source family and its chromosome-8 subset.
    source_totals = []
    for label, rows in [('all_published', table), ('chr8_published', table[chr8]), ('outside_chr8', table[~chr8])]:
        for comparison, effect, q in [('JQ1_vs_vehicle', 'log2_fold_change', 'adjusted_p_value'),
                                      ('vehicle_vs_sham', 'stress_log2_fold_change', 'stress_q'),
                                      ('JQ1_vs_sham', 'jq1_vs_sham_log2_fold_change', 'jq1_vs_sham_q')]:
            source_totals.append(dict(scope=label, comparison=comparison, n_rows=len(rows),
                                      n_finite_q=int(np.isfinite(rows[q]).sum()),
                                      n_q005=int((rows[q] < .05).sum()),
                                      n_q005_abs_lfc1=int(((rows[q] < .05) & (rows[effect].abs() >= 1)).sum())))
    id_join = pub.merge(raw.reset_index(), on='gene_id', suffixes=('_pub', '_raw'))
    named = table[table.gene.isin(['Nppb', 'Ctgf', 'Acta1'])].copy()
    named.to_csv(DEST / 'published_named_genes.tsv', sep='\t', index=False)
    with zipfile.ZipFile(WORKBOOK) as archive:
        formulas = sum(len(ET.fromstring(archive.read(name)).findall('.//{*}f'))
                       for name in archive.namelist() if name.startswith('xl/worksheets/') and name.endswith('.xml'))
    summary = dict(
        workbook=dict(path=str(WORKBOOK.relative_to(ROOT)), sha256=hashlib.sha256(WORKBOOK.read_bytes()).hexdigest(),
                      bytes=WORKBOOK.stat().st_size, sheet=SHEET, header_row=4, first_data_row=5,
                      last_data_row=13943, n_rows=len(pub), n_columns=len(pub.columns), formula_cells=formulas,
                      provenance='Original supplementary table supplied by the user after blocked public downloads; bytes preserved.',
                      source_url='https://www.science.org/doi/suppl/10.1126/scitranslmed.aah5084/suppl_file/aah5084_table_s2.xlsx',
                      columns=list(pub.columns), raw_p_values_available=False, sample_level_counts_available=False),
        feature_mapping=dict(n_mapped=int(mapped.sum()), n_unmapped=int((~mapped).sum()),
                             n_chr8=754, n_chr8_mapped=int(mapped[chr8].sum()),
                             rules=mappings.mapping_rule.value_counts().to_dict(),
                             n_duplicated_locus_rows=int(pub.locus.duplicated().sum()),
                             naive_id_join_rows=len(id_join),
                             naive_id_join_wrong_locus=int((id_join.locus_pub != id_join.locus_raw).sum()),
                             unresolved=json.loads(mappings.loc[~mapped].to_json(orient='records'))),
        source_totals=source_totals, restored_negative_infinity_cells=restored_formulas,
        manuscript_stress_counts=dict(reported_up=725, reported_down=401,
                                     table_up=int(((table.stress_q<.05)&(table.stress_log2_fold_change>=1)).sum()),
                                     table_down=int(((table.stress_q<.05)&(table.stress_log2_fold_change<=-1)).sum()),
                                     source_location='Results: BET inhibition suppresses transactivation of shared gene regulatory networks; Figure 3B'),
        normalized_count_reconstruction=fits,
        normalization_equation='Published group mean = mean(deposited raw count / inferred sample size factor), validated on held-out genes.',
        normalization_scope='All 754 chromosome-8 genes. This does not establish sample-level counts or normalization for the other chromosomes.',
        inferred_size_factors=factors, published_effect_mean_identities=identities,
        normalized_mean_header_diagnostic='Although labeled FPKM, all 754 chr8 group means are reproduced by sample-scaled counts with no gene-length term. They numerically behave as DESeq normalized count means.',
        named_genes=json.loads(named.to_json(orient='records')),
        python_environment=dict(python=platform.python_version(), executable=sys.executable,
                                numpy=np.__version__, pandas=pd.__version__),
        input_sha256={str(raw_path.relative_to(ROOT)): hashlib.sha256(raw_path.read_bytes()).hexdigest()},
        restrictions='Do not treat group means as independent biological replicates or refit a genome-wide DE test from this workbook.')
    save_json(OUT / 'table_s2_preparation.json', summary)
    save_json(WORKBOOK.with_suffix('.xlsx.provenance.json'), summary['workbook'])
    print(json.dumps(dict(n_rows=len(table), mapping=summary['feature_mapping'], source_totals=source_totals), indent=2))


if __name__ == '__main__':
    main()
