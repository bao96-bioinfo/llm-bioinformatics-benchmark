#!/usr/bin/env python3
"""Independently verify final publication metrics using CSV, NumPy and SciPy.

This reads saved results only. It imports no benchmark metric implementation,
changes no scientific artifacts, and makes no model or container calls.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import pearsonr, spearmanr

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ('log2_fold_change', 'p_value', 'adjusted_p_value')


def read_table(path):
    rows = {}
    with path.open(newline='') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            key = row['feature_id']
            if key in rows:
                raise ValueError(f'Duplicate gene: {path}: {key}')
            values = {}
            for field in FIELDS:
                raw = row[field]
                value = None if raw.strip().lower() in ('', 'na', 'nan', 'null', 'none') else float(raw)
                if value is not None and not math.isfinite(value):
                    raise ValueError(f'Nonfinite value: {path}: {key}: {field}')
                values[field] = value
            rows[key] = values
    return rows


def verify(root=ROOT):
    assessment = root / 'results/instruction-study/assessment-001'
    records = json.loads((assessment / 'records.json').read_text())
    schedule = json.loads((root / 'data/instruction-study/release-002/schedule.json').read_text())['episodes']
    expected = {r['episode_id'] for r in schedule}
    assert len(records) == len(expected) == 270
    assert {r['episode_id'] for r in records} == expected
    selected = [r for r in records if r['condition_id'] == 'specific_covariate']
    assert len(selected) == 90
    papers = {s: read_table(root / f'data/instruction-study/release-002/private/{s}/publication.tsv')
              for s in {r['study_id'] for r in selected}}
    checks = []
    for record in selected:
        paper = papers[record['study_id']]
        agent = read_table(root / record['table_path'])
        shared = sorted(paper.keys() & agent.keys())
        saved = record['publication_comparison']
        assert (saved['first_rows'], saved['second_rows'], saved['shared_rows']) == (len(paper), len(agent), len(shared))
        for field in FIELDS:
            pairs = [(paper[k][field], agent[k][field]) for k in shared
                     if paper[k][field] is not None and agent[k][field] is not None]
            original = np.asarray(pairs, dtype=float)
            for scale in ('original',) if field == 'log2_fold_change' else ('original', 'negative_log10'):
                values = original
                if scale == 'negative_log10':
                    values = -np.log10(values[(values > 0).all(axis=1)])
                assert len(values) >= 2
                x, y = values[:, 0], values[:, 1]
                independent = dict(n=len(values), mse=float(np.mean((x-y)**2)),
                                   pearson_r=float(pearsonr(x, y).statistic),
                                   spearman_rho=float(spearmanr(x, y).statistic),
                                   exact=int(np.sum(x == y)))
                observed = saved[field][scale]
                for key, value in independent.items():
                    if key in ('n', 'exact'):
                        assert observed[key] == value, (record['episode_id'], field, scale, key)
                    else:
                        assert math.isclose(observed[key], value, rel_tol=1e-10,
                                            abs_tol=0 if key == 'mse' else 1e-12), (
                                                record['episode_id'], field, scale, key, observed[key], value)
                checks.append(dict(episode=record['episode_id'], field=field, scale=scale,
                                   n=len(values), verified=True))
    return dict(status='verified', scope='All 90 original covariate-arm tables versus original publication tables',
                episodes=90, metric_combinations=len(checks), quantities_per_combination=['n','MSE','Pearson r','Spearman rho','exact'],
                assessment_manifest_sha256=hashlib.sha256((assessment/'manifest.json').read_bytes()).hexdigest(),
                checks=checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default='build/instruction-study-final-numeric-verification.json')
    args = parser.parse_args()
    result = verify()
    path = (ROOT / args.output).resolve()
    path.relative_to(ROOT)
    path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'checks'}, indent=2))


if __name__ == '__main__':
    main()
