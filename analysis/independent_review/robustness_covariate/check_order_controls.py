"""Resolve ordering effects using independently executed, order-matched controls."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/robustness/covariate-independent-review-001'
QUAL = ROOT / 'data/robustness/qualification-002'
ORDER = ROOT / 'results/robustness/covariate-order-diagnostics-001'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
packets = json.loads((OUT / 'raw-review-packets.json').read_text())
matches = {r['episode_id']: r for r in json.loads((OUT / 'controlled-matches.json').read_text())['rows']}
qualified = {r['condition_id']: r for r in json.loads((QUAL / 'reference-checks.json').read_text())['conditions']}
fields = ['log2_fold_change', 'p_value', 'adjusted_p_value']

def table(path):
    rows = list(csv.DictReader(path.open(), delimiter='\t'))
    assert len({r['feature_id'] for r in rows}) == len(rows)
    return {r['feature_id']: [float(r[k]) if r[k].lower() not in ('', 'na', 'nan', 'null') else np.nan for k in fields] for r in rows}

records = []
for row in packets:
    condition = row['condition_id']
    if condition not in ('C16', 'C17'):
        continue
    match = matches[row['episode_id']]
    filter_name = match['initial_filter']
    assert match['fit_orientation'] == 'forward'
    if filter_name == 'count10_min4':
        folder = QUAL / 'reference-fits' / condition
        control = folder / 'work/fit/results.tsv'
        assert sha(control) == qualified[condition]['output_sha256']
        assert sha(folder / 'execution.json') == qualified[condition]['execution_sha256']
    else:
        folder = ORDER / (condition + '-' + filter_name)
        label = match['best_method'].split('/')[1]
        control = folder / 'work' / (label + '_aligned.tsv')
    receipt = json.loads((folder / 'execution.json').read_text())
    observation = receipt['observation']
    assert observation['returncode'] == 0
    assert observation['produced_files'][str(control.relative_to(folder))] == sha(control)
    path = ROOT / row['run_path'] / 'task' / row['analysis']['full_results_path']
    actual, expected = table(path), table(control)
    keys = sorted(set(actual) | set(expected))
    aa = np.array([actual.get(k, [np.nan] * 3) for k in keys])
    bb = np.array([expected.get(k, [np.nan] * 3) for k in keys])
    mask_a, mask_b = np.isfinite(aa), np.isfinite(bb)
    metrics = {}
    for j, field in enumerate(fields):
        both = mask_a[:, j] & mask_b[:, j]
        delta = np.abs(aa[both, j] - bb[both, j])
        metrics[field] = dict(finite_shared=int(both.sum()), exact=int((delta == 0).sum()),
            max_absolute_difference=float(delta.max()),
            finite_missing_mismatch=int((mask_a[:, j] != mask_b[:, j]).sum()))
    exact = all(m['finite_shared'] == m['exact'] and m['finite_missing_mismatch'] == 0 for m in metrics.values())
    evidence = [path, control, folder / 'execution.json', ROOT / row['code_path'],
        ROOT / 'data/robustness/release-001/private' / (condition + '.json')]
    records.append(dict(episode_id=row['episode_id'], condition_id=condition, style=row['style'], config_id=row['config_id'],
        initial_filter=filter_name, option=match['best_method'].split('/')[1],
        all_finite_numbers_exact=exact, metrics=metrics,
        appended_unassessed_rows=len(set(actual)-set(expected)),
        conclusion='The original saved table matches the independently executed control with the same input ordering exactly in all three numeric columns, including missingness. The tiny differences from the canonical ordering are reproducible computational ordering effects, not an altered scientific model.' if exact else 'Further investigation needed; not finalized.',
        evidence=[str(p.relative_to(ROOT)) for p in evidence],
        artifacts={str(p.relative_to(ROOT)): sha(p) for p in evidence}))
assert len(records) == 36
print('Exact all numeric cells and missingness:', sum(r['all_finite_numbers_exact'] for r in records), '/', len(records))
for row in records:
    if not row['all_finite_numbers_exact']:
        print(row['episode_id'], row['metrics'])
assert all(r['all_finite_numbers_exact'] for r in records)
with (OUT / 'order-control-review.json').open('x') as stream:
    json.dump(dict(n_episodes=36, n_exact=36, n_qualified_fixed_controls=27, n_targeted_ordinary_controls=9, rows=records), stream, indent=2, allow_nan=False)
    stream.write('\n')
