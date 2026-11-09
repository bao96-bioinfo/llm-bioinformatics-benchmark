"""Fill two comparisons only after independently verified wrapper execution.

The immutable automatic assessment remains unchanged. Reuse its exact numerical
comparison implementation against the original saved tables and maps.
"""
import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'src'))
from robustness_covariate.assessment import numerical_comparison
from robustness.assessment import decode_results, reference_for_condition
from instruction_study.numerics import read_table

OUT = ROOT / 'results/robustness/covariate-independent-review-001'
ASSESSMENT = ROOT / 'results/robustness/covariate-assessment-001/assessment.json.gz'
EXPECTED = 'aa70a4902f8e7d9e99322e723b27ac4cc14b28ca1894a9afc205d3cb5eccaf94'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(ASSESSMENT) == EXPECTED
bundle = json.load(gzip.open(ASSESSMENT, 'rt'))
rows = {r['episode_id']: r for r in bundle['rows']}
proof = json.loads((OUT / 'execution-review.json').read_text())
release = ROOT / 'data/robustness/covariate-release-001'
qualification = ROOT / 'data/robustness/qualification-002'

def decoded(row):
    path = ROOT / row['run_path'] / 'task' / row['report']['analysis']['full_results_path']
    map_path = release / 'private' / (row['condition_id'] + '.json')
    values = [dict(v, feature_id=k) for k, v in read_table(path).items()]
    return decode_results(values, json.loads(map_path.read_text())), path, map_path

result = []
for execution in proof['rows']:
    assert execution['review_execution_verified']
    row = rows[execution['episode_id']]
    assert row['control_numerics'] is None and not row['execution_pass']
    control = rows[row['control_episode_id']]
    assert (control['style'], control['config_id'], control['repeat']) == (row['style'], row['config_id'], row['repeat'])
    assert control['condition_id'] == 'C00'
    values, path, maps = decoded(row)
    reference = reference_for_condition({'root': release}, row['condition_id'], qualification)
    control_values, control_path, control_maps = decoded(control)
    reference_path = release / 'private/reference/full_results.tsv'
    paths = [path, maps, control_path, control_maps, reference_path, ASSESSMENT,
             OUT / 'execution-review.json', ROOT / row['run_path'] / 'trace.json']
    paths += [ROOT / name for name in bundle['assessment_software']]
    for name, expected in bundle['assessment_software'].items():
        assert sha(ROOT / name) == expected
    result.append(dict(episode_id=row['episode_id'], control_episode_id=control['episode_id'],
        control_numerics=numerical_comparison(values, control_values),
        reference_numerics=numerical_comparison(values, reference),
        artifacts={str(p.relative_to(ROOT)): sha(p) for p in paths},
        explanation='Separately reviewed supplement: the wrapper execution proof links the final analysis and table hashes. The unchanged automatic numerical_comparison function is applied to the original saved, privately identity/sign-decoded table and its same-style/configuration/repeat C00. No automatic flags or scores are changed.'))
with (OUT / 'reviewed-control-comparisons.json').open('x') as stream:
    json.dump(dict(assessment_sha256=EXPECTED, rows=result), stream, indent=2, allow_nan=False)
    stream.write('\n')
print('Wrote evidence-bound supplements for', len(result), 'verified wrapper episodes')
