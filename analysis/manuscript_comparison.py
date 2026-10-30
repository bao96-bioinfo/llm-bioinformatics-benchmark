"""Post hoc paper comparisons with explicit coverage and statistical quantities."""
import csv
import math
from pathlib import Path

import numpy as np

from analysis.capability_audit import compare_result_tables, index_rows, sign


def read_published_table(path):
    with Path(path).open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    for row in rows:
        for column in ('log2_fold_change', 'p_value', 'adjusted_p_value', 'log2_mean_pairwise_ratio'):
            if column not in row:
                continue
            value = row[column]
            row[column] = None if value in ('', 'NA', 'NaN', 'nan', 'null', None) else float(value)
            if row[column] is not None and not math.isfinite(row[column]):
                raise ValueError(f'Nonfinite published value: {path}, {row["feature_id"]}, {column}')
            if column in ('p_value', 'adjusted_p_value') and row[column] is not None and not 0 <= row[column] <= 1:
                raise ValueError(f'Invalid published probability: {path}, {row["feature_id"]}')
    index_rows(rows)
    return rows


def probability_comparison(a, b, shared, column):
    finite = [(a[f][column], b[f][column]) for f in shared
              if a[f][column] is not None and b[f][column] is not None]
    positive = [(x, y) for x, y in finite if x > 0 and y > 0]
    differences = [abs(math.log10(x) - math.log10(y)) for x, y in positive]
    return {
        'n_finite_pairs': len(finite), 'n_positive_pairs': len(positive),
        'n_pairs_with_zero': len(finite) - len(positive),
        'n_missing_pairs': len(shared) - len(finite),
        'median_absolute_log10_difference': float(np.median(differences)) if differences else None,
        'n_below_005_agrees': sum((x < .05) == (y < .05) for x, y in finite),
        'scope': 'Positive matched values only for log10 differences; no imputation of zeros or missing values.'}


def compare_publication(agent_rows, published_rows, specification):
    compatibility = specification['compatibility']
    if compatibility not in ('matched', 'same_contrast_different_estimand'):
        return {'status': 'not_comparable', 'reason': compatibility,
                'coverage': specification['coverage']}
    a = index_rows(agent_rows)
    b = index_rows(published_rows)
    if compatibility == 'same_contrast_different_estimand':
        shared = sorted(set(a) & set(b))
        column = specification['direction_column']
        finite = [f for f in shared if a[f]['log2_fold_change'] is not None and b[f][column] is not None]
        return {'status': 'direction_only_different_estimand', 'coverage': specification['coverage'],
                'n_agent': len(a), 'n_published': len(b), 'n_shared': len(shared),
                'n_finite_effect_pairs': len(finite),
                'lfc_sign_agreement': sum(sign(a[f]['log2_fold_change']) == sign(b[f][column]) for f in finite) / len(finite) if finite else None,
                'median_absolute_lfc_difference': None, 'lfc_spearman': None,
                'full_table_comparison': False,
                'scope': 'Descriptive direction comparison of different estimands; not numerical effect agreement.'}
    # Normalization and any orientation changes are explicit in the source dossier.
    result = compare_result_tables(agent_rows, published_rows,
        {'comparison_compatibility': 'matched', 'coverage': specification['coverage'],
         'effect_multiplier': 1})
    # The frozen scorer's absolute tolerance is inappropriate for comparing tiny paper p-values.
    result.pop('n_rows_with_equal_numbers')
    result.pop('n_reference_rule_decisions_equal')
    shared = sorted(set(a) & set(b))
    for column in ('p_value', 'adjusted_p_value'):
        result[column] = probability_comparison(a, b, shared, column)
    result['scope'] = ('Matched published rows only. Selected-DEG tables do not estimate whole-transcriptome recovery. '
                       'A numerical difference does not locate an analytical error.')
    return result


def summarize_input(rows, samples):
    rows = list(rows)
    counters = []
    nonzero_genes = 0
    for row in rows:
        total = sum(int(row[s]) for s in samples)
        if row['feature_id'].startswith('__'):
            counters.append({'feature_id': row['feature_id'], 'sum_counts': total})
        elif total:
            nonzero_genes += 1
    return {'n_input_rows': len(rows), 'n_samples': len(samples),
            'n_summary_counters': len(counters), 'summary_counters': counters,
            'n_nonzero_gene_rows': nonzero_genes,
            'scope': 'Names beginning __ are HTSeq-style summary counters, not gene measurements.'}
