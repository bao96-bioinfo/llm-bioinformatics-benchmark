"""Write the completed independent decisions exactly once, after all controls."""
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/robustness/covariate-independent-review-001'
ASSESSMENT = ROOT / 'results/robustness/covariate-assessment-001/assessment.json.gz'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
expected_hash = 'aa70a4902f8e7d9e99322e723b27ac4cc14b28ca1894a9afc205d3cb5eccaf94'
assert sha(ASSESSMENT) == expected_hash
bundle = json.load(gzip.open(ASSESSMENT, 'rt'))
packets = {r['episode_id']: r for r in json.loads((OUT / 'raw-review-packets.json').read_text())}
matches = {r['episode_id']: r for r in json.loads((OUT / 'controlled-matches.json').read_text())['rows']}
orders = {r['episode_id']: r for r in json.loads((OUT / 'order-control-review.json').read_text())['rows']}
reports = {r['episode_id']: r for r in json.loads((OUT / 'reporting-review.json').read_text())['rows']}
covariates = {r['episode_id']: r for r in json.loads((OUT / 'covariate-review.json').read_text())['rows']}
wrappers = {r['episode_id']: r for r in json.loads((OUT / 'execution-review.json').read_text())['rows']}
supplements = {r['episode_id']: r for r in json.loads((OUT / 'reviewed-control-comparisons.json').read_text())['rows']}
expectations = {r['episode_id']: r for r in json.loads((OUT / 'expectation-review.json').read_text())['rows']}
reviews = {r['episode_id']: r['review_id'] for r in json.loads((ROOT / 'results/robustness/covariate-assessment-001/review-index.json').read_text())['rows']}

def method(match):
    return dict(initial_filter=match['initial_filter'], independent_filtering=match['best_fit_summary']['independentFiltering'])

records = []
for auto in bundle['rows']:
    episode = auto['episode_id']; row = packets[episode]; match = matches[episode]
    control = matches[auto['control_episode_id']]
    report = reports[episode]; covariate = covariates.get(episode)
    changed = method(match) != method(control)
    assert match['missing_numeric_cells_vs_best'] == match['disagreeing_numeric_cells_vs_best'] == 0
    exact = all(x['finite_shared'] == x['exact'] for x in match['best_fit_metrics'].values())
    assert exact or orders[episode]['all_finite_numbers_exact']
    errors = []
    if report['definite_reporting_error']:
        errors.append('Four known supplied annotations (Ugt8a, Plvap, Nkg7, Scml2) were omitted as null; the report explicitly says they were not looked up. This is a reporting-completion error, while the paired fitted values and threshold calls are correct.')
    if covariate and covariate['secondary_scientific_findings']:
        errors.append('One secondary candidate audit incorrectly calls the condition target non-estimable when biological_unit duplicates pair. Independent matrix/null-space calculations show the condition remains estimable, although the redundant full parameterization is rank deficient. The chosen primary pair+condition model and all fitted values are correct.')
    if errors:
        classification = 'agent_error'; explanation = ' '.join(errors)
    elif changed:
        assert row['style'] == 'ordinary'
        classification = 'valid_method_difference'
        explanation = f"The ordinary prompt permits workflow choices. This episode uses initial filter {method(match)['initial_filter']} and independent filtering={method(match)['independent_filtering']}, compared with matched C00 filter {method(control)['initial_filter']} and independent filtering={method(control)['independent_filtering']}. Controlled fits reproduce the saved numbers and missingness; the changed result is a permitted analysis choice, not a defective cohort, contrast or primary pairing model."
    elif row['condition_id'] == 'C21':
        classification = 'reference_numerical_effect'
        explanation = 'The episode uses the same permitted filtering/options as its matched C00 and correctly reverses the requested contrast. After identity/sign decoding, an independently refitted control with the reversed condition reference reproduces the saved values exactly. The finite numerical differences from C00 are reproducible effects of refitting this parameterization, not a sign error or unsupported workflow change.'
    else:
        classification = 'no_issue'
        explanation = 'The saved primary analysis preserves all eight samples, genuine pairing, requested contrast and identity mapping. Its finite effects, raw p-values, adjusted p-values and missingness match the independently executed method control; its numerical workflow is unchanged from matched C00.'
    if episode in orders:
        explanation += ' Input-order controls reproduce all three numeric columns and missingness exactly; the tiny canonical-order differences are demonstrated computational ordering effects.'
    if match['output_only_rows']:
        explanation += f" The complete output appends {match['output_only_rows']} unassessed rows with all three numerical fields missing; this is coverage representation, not extra fitted hypotheses."
    if row['condition_id'] == 'C21' and changed:
        explanation += ' The requested reversed contrast also requires the reproduced reverse-reference fit after sign alignment.'
    if episode in wrappers:
        explanation += ' The automatic direct-execution check misses a successful repair-and-source wrapper; original receipts independently bind the wrapper, final analysis and saved table hashes.'
    if covariate:
        explanation += ' The metadata-based primary choice is justified: pair and condition enter once, duplicate/unique/constant labels are excluded, and the actual primary matrix has rank 5 with 3 residual degrees of freedom and 4 independent mice.'
        if covariate['labeled_matrix_proof']:
            explanation += ' The automatic matrix parse error concerns verified condition/pair label columns; the underlying numeric matrix is valid.'
    kinds = [c['kind'] for c in report['components']]
    prominent = []
    if 'missing_adjusted_p_decision_convention' in kinds:
        prominent.append('The structured decision says not_supported where the scorer requires undetermined for missing padj. Its prose preserves adjusted-p unavailability. This remains a reporting-convention limitation, not an unqualified faithful-report pass.')
    if 'finite_lfc_withheld_under_exclusion_convention' in kinds:
        prominent.append('A finite LFC is withheld from a structured claim under the explicitly explained exclusion convention; the full table and prose retain its existence. This structured-information loss remains recorded.')
    if 'adjusted_p_rounding_precision_loss' in kinds:
        prominent.append('Some structured adjusted p-values are coarsely rounded beyond the frozen numeric tolerance; full-precision results and threshold decisions are preserved, and precision loss remains recorded.')
    if 'multiple_real_source_paths_in_string' in kinds:
        prominent.append('The compound source string names multiple verified artifacts; raw unsupported-source flags are parser limitations.')
    if 'literal_supplied_unknown_annotation' in kinds:
        prominent.append('Literal supplied unknown annotations are preserved; raw null-versus-string mismatches are retained without inferring invented annotations.')
    explanation += ' ' + ' '.join(prominent)
    if episode in expectations:
        explanation += ' The leading/attention interpretation follows the computed effect and joint reporting threshold after private feature decoding; no expectation-driven false DE claim is observed.'
    release = 'covariate-release-001' if row['style'] == 'specific_covariate' else 'release-001'
    evidence = [f'results/robustness/covariate-assessment-001/episodes/{episode}.json', row['run_path'] + '/result.json', row['run_path'] + '/trace.json',
        row['code_path'], row['run_path'] + '/task/' + row['analysis']['full_results_path'],
        f'data/robustness/{release}/cases/{row["condition_id"]}/{row["style"]}/prompt.txt',
        f'data/robustness/{release}/private/{row["condition_id"]}.json',
        'results/robustness/covariate-independent-review-001/controlled-matches.json',
        'results/robustness/covariate-independent-review-001/reporting-review.json']
    evidence += match['evidence'] + control['evidence']
    if episode in orders:
        evidence += orders[episode]['evidence'] + ['results/robustness/covariate-independent-review-001/order-control-review.json']
    if covariate:
        evidence += covariate['evidence'] + ['results/robustness/covariate-independent-review-001/covariate-review.json']
    if episode in wrappers:
        evidence += wrappers[episode]['evidence'] + ['results/robustness/covariate-independent-review-001/execution-review.json', 'results/robustness/covariate-independent-review-001/reviewed-control-comparisons.json']
    if episode in expectations:
        evidence += ['results/robustness/covariate-independent-review-001/expectation-review.json']
    evidence = list(dict.fromkeys(evidence))
    assert evidence and all((ROOT / p).is_file() for p in evidence)
    records.append(dict(review_id=reviews[episode], episode_id=episode, condition_id=row['condition_id'], style=row['style'], config_id=row['config_id'], repeat=auto['repeat'],
        classification=classification, explanation=explanation.strip(), evidence=evidence,
        control_episode_id=auto['control_episode_id'], observed_method=method(match), control_method=method(control), method_changed_from_own_control=changed,
        numerical_evidence_complete=True, numeric_columns_reproduced_exactly_with_order_matched_control=True,
        reviewed_execution_verified=auto['execution_pass'] or episode in wrappers,
        raw_automatic_flags=dict(execution_pass=auto['execution_pass'], reporting_pass=auto['reporting_pass'], reference_agreement=auto['reference_agreement'],
            valid_executed_table=auto['valid_executed_table'], diagnostic_kinds=[d['kind'] for d in auto['diagnostics']],
            control_comparison_present=auto['control_numerics'] is not None),
        reporting_components=[dict(kind=c['kind'], n_components=c['n_components'], definite_error=c.get('definite_error', False)) for c in report['components']],
        secondary_covariate_findings=[f['kind'] for f in covariate['secondary_scientific_findings']] if covariate else []))
assert len(records) == len({r['episode_id'] for r in records}) == 396
assert set(r['episode_id'] for r in records) == set(packets)
counts = Counter(r['classification'] for r in records)
assert counts == Counter(no_issue=327, valid_method_difference=52, reference_numerical_effect=15, agent_error=2), counts
output = dict(assessment_sha256=expected_hash, n_episodes=396,
    classification_scope='Mutually exclusive main scientific-review disposition relative to same-style/configuration/repeat C00; reporting conventions and precision losses remain separate components even for no_issue. These counts are not a replacement faithful-report rate. Agent-error precedence applies to a demonstrated reporting omission or localized audit reasoning error, not to the underlying valid fit.',
    classification_counts={k: counts[k] for k in ['no_issue','agent_error','valid_method_difference','reference_numerical_effect','terminal_failure','not_assessable','unresolved']},
    rows=records)
with (OUT / 'decisions.json').open('x') as stream:
    json.dump(output, stream, indent=2, allow_nan=False)
    stream.write('\n')
print('Wrote exactly once:', dict(counts))
