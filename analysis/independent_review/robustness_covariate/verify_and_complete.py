"""Verify the final review evidence, then create its completion receipt once."""
import gzip
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/robustness/covariate-independent-review-001'
ASSESSMENT = ROOT / 'results/robustness/covariate-assessment-001/assessment.json.gz'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assessment_hash = 'aa70a4902f8e7d9e99322e723b27ac4cc14b28ca1894a9afc205d3cb5eccaf94'
source_hash = '2f234fb075780f79c22dbdcbc10da6dce8243096c0b256b45853b4e46b25d44e'
assert sha(ASSESSMENT) == assessment_hash
assert sha(OUT / 'source-first.md') == source_hash
bundle = json.load(gzip.open(ASSESSMENT, 'rt'))
automatic = {r['episode_id']: r for r in bundle['rows']}
decisions = json.loads((OUT / 'decisions.json').read_text())
reports = json.loads((OUT / 'reporting-review.json').read_text())
covariates = json.loads((OUT / 'covariate-review.json').read_text())
matches = json.loads((OUT / 'controlled-matches.json').read_text())
orders = json.loads((OUT / 'order-control-review.json').read_text())
execution = json.loads((OUT / 'execution-review.json').read_text())
supplement = json.loads((OUT / 'reviewed-control-comparisons.json').read_text())
expectations = json.loads((OUT / 'expectation-review.json').read_text())
required = set(automatic)
assert len(required) == 396
for artifact in [decisions, reports, matches]:
    assert len(artifact['rows']) == 396
    assert {r['episode_id'] for r in artifact['rows']} == required
assert decisions['assessment_sha256'] == supplement['assessment_sha256'] == assessment_hash
assert len(covariates['rows']) == 132
assert {r['episode_id'] for r in covariates['rows']} == {k for k, v in automatic.items() if v['style'] == 'specific_covariate'}
assert len(orders['rows']) == 36 and all(r['all_finite_numbers_exact'] for r in orders['rows'])
assert expectations['leading_count'] == 72 and expectations['attention_only_count'] == 18
allowed = {'no_issue','agent_error','valid_method_difference','reference_numerical_effect','terminal_failure','not_assessable','unresolved'}
counts = Counter(r['classification'] for r in decisions['rows'])
assert set(counts) <= allowed
assert counts == Counter(no_issue=327, valid_method_difference=52, reference_numerical_effect=15, agent_error=2)
assert all(r['status'] == 'completed' and r['numeric_table_valid'] and r['bh_check']['agrees'] for r in automatic.values())
assert sum(r['reporting_pass'] for r in automatic.values()) == 10
assert sum(r['execution_pass'] for r in automatic.values()) == 394
assert {r['episode_id'] for r in execution['rows']} == {r['episode_id'] for r in supplement['rows']} == {k for k,v in automatic.items() if not v['execution_pass']}
assert execution['review_verified_executed_tables'] == 396
evidence_count = 0
for row in decisions['rows']:
    original = automatic[row['episode_id']]
    assert row['explanation'].strip() and row['evidence']
    assert row['reviewed_execution_verified'] and row['numeric_columns_reproduced_exactly_with_order_matched_control']
    assert all((ROOT / name).is_file() for name in row['evidence'])
    evidence_count += len(row['evidence'])
    assert row['raw_automatic_flags']['execution_pass'] == original['execution_pass']
    assert row['raw_automatic_flags']['reporting_pass'] == original['reporting_pass']
    run = ROOT / original['run_path']
    report = json.loads((run / 'result.json').read_text())['report']
    assert report == original['report']
    assert json.loads((run / 'trace.json').read_text())[-1]['action']['report'] == report
    assert sha(run / 'task' / report['analysis']['full_results_path']) == original['output_sha256']
    assert (run / 'task' / report['analysis']['code_path']).read_text() == original['code']
bound_hashes = 0
for artifact in [orders, covariates, supplement]:
    for row in artifact['rows']:
        for name, expected in row['artifacts'].items():
            assert sha(ROOT / name) == expected, name
            bound_hashes += 1
for row in reports['rows']:
    for component in row['components']:
        if component['kind'] == 'multiple_real_source_paths_in_string':
            for claim in component['claims']:
                for name, expected in claim['artifacts'].items():
                    assert sha(ROOT / name) == expected
                    bound_hashes += 1
text = (OUT / 'investigation.md').read_text()
for name in re.findall(r'\]\(([^)]+)\)', text):
    assert (OUT / name.split('#')[0]).is_file(), name
artifacts = [
    'source-first.md', 'source-first-provenance.json', 'source-checks.json', 'raw-review-packets.json',
    'execution-review.json', 'reviewed-control-comparisons.json',
    'covariate-validation.json', 'covariate-review.json',
    'independent-report-checks.json', 'reporting-review.json',
    'controlled-matches.json', 'order-control-review.json', 'expectation-review.json',
    'decisions.json', 'investigation.md',
]
receipt = dict(status='completed', completed_at_utc=datetime.now(timezone.utc).isoformat(),
    assessment_sha256=assessment_hash, decisions_sha256=sha(OUT / 'decisions.json'), source_first_sha256=source_hash,
    n_episodes=396, n_covariate_reviews=132, n_leading_expectation_reviews=72, n_attention_only_reviews=18,
    classification_counts=decisions['classification_counts'],
    automatic_execution_passes=394, independently_execution_verified=396, automatic_reporting_passes=10,
    reporting_interpretation='Raw reporting flags remain unchanged. Reviewed reporting component counts are not a replacement faithful-report rate.',
    artifacts={name: sha(OUT / name) for name in artifacts},
    verification=dict(unique_scheduled_identities=396, original_primary_tables_and_codes_unchanged=396,
        nonempty_existing_decision_evidence_paths=evidence_count, evidence_hashes_rechecked=bound_hashes,
        canonical_exact_numeric_matches=360, order_matched_exact_numeric_matches=36,
        wrapper_execution_proofs=2, valid_labeled_matrix_parser_resolutions=2,
        primary_covariate_designs_justified=132, localized_secondary_covariate_audit_errors=1,
        all_investigation_links_resolve=True),
    review_helpers={str(p.relative_to(ROOT)): sha(p) for p in sorted((ROOT / 'analysis/independent_review/robustness_covariate').glob('*.py'))})
with (OUT / 'completion.json').open('x') as stream:
    json.dump(receipt, stream, indent=2, allow_nan=False)
    stream.write('\n')
print(json.dumps({k: receipt[k] for k in ['status','n_episodes','classification_counts','assessment_sha256','decisions_sha256','source_first_sha256','verification']}, indent=2))
