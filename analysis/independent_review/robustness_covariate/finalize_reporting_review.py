"""Retain raw reporting discrepancies and document component-level adjudication."""
import csv
import gzip
import hashlib
import json
import math
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/robustness/covariate-independent-review-001'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
packets = {r['episode_id']: r for r in json.loads((OUT / 'raw-review-packets.json').read_text())}
automatic = {r['episode_id']: r for r in json.load(gzip.open(ROOT / 'results/robustness/covariate-assessment-001/assessment.json.gz', 'rt'))['rows']}
checks = json.loads((OUT / 'independent-report-checks.json').read_text())
counts, episode_counts = Counter(), Counter()
records = []
optional_raw_p_total = 0

def rounded(a, b):
    unit = Decimal(1).scaleb(Decimal(str(a)).as_tuple().exponent)
    return abs(Decimal(str(a)) - Decimal(str(b))) <= abs(unit) / 2

for check in checks:
    row = packets[check['episode_id']]
    auto = automatic[row['episode_id']]
    task = ROOT / row['run_path'] / 'task'
    components = []
    unknown = [c['feature_id'] for c in row['claims'] if c.get('gene_name') == 'unknown']
    if unknown:
        components.append(dict(kind='literal_supplied_unknown_annotation', n_components=len(unknown), feature_ids=unknown,
            finding='The supplied annotation is the literal string unknown. Preserving that string fulfills the visible request to preserve unknown annotations. The automatic reader normalizes it to null; this exact-string mismatch does not invent a gene annotation.'))
    for flag in check['flags']:
        kind = flag['kind']
        if kind == 'claim_number' and flag['actual'] is None:
            assert flag['field'] == 'log2_fold_change'
            claim = next(c for c in row['claims'] if c['feature_id'] == flag['feature_id'])
            assert claim['adjusted_p_value'] is None and claim['decision'] == 'undetermined'
            interpretation = 'finite_lfc_withheld_under_exclusion_convention'
            finding = 'A finite fitted LFC is missing from the structured claim. The prose explicitly explains independent filtering and points to the computed LFC/raw p in the saved table; the table retains those statistics and no DE claim is made. The visible prompt allows null numbers for a feature not assessed under the reporting rule. This is transparent loss of structured information, not an incorrect fitted value.'
        elif kind == 'claim_number':
            assert flag['explained_by_rounding_at_shown_precision'] and flag['field'] == 'adjusted_p_value'
            interpretation = 'adjusted_p_rounding_precision_loss'
            finding = 'The claim value equals rounding of its own saved full-precision adjusted p at the displayed precision. It crosses neither the .05 boundary nor a direction boundary. Numerical precision is lost; this does not establish an invented fit or false DE claim.'
        elif kind == 'decision_category':
            assert flag['actual'] == 'not_supported' and flag['expected'] == 'undetermined'
            assert flag['numeric_row']['adjusted_p_value'] is None
            interpretation = 'missing_adjusted_p_decision_convention'
            bound = flag['numeric_row']['p_value'] > .05
            finding = 'The model fitted this feature and returned a raw Wald p, while independent filtering excluded it from the adjusted family. The claim preserves adjusted_p_value=null and explicitly explains why an adjusted-p claim is unavailable. The visible prompt does not unambiguously define fitted-but-padj-missing as not assessed. The scorer chooses undetermined; this report chooses not_supported as no supported DE claim. Preserve the discrepancy for machine consumers, not as a demonstrated false negative or fabricated adjusted p.'
            finding += ' Its raw p exceeds .05, so the BH-adjusted p could not be below .05 even if the feature were included.' if bound else ' This Ugt8a raw p is .00316551116037039, so the raw-p>.05 bound does not apply. Its prose still only declines an adjusted-p claim; it does not establish nonsignificance from a computed adjusted p.'
        elif kind == 'annotation_error':
            assert flag['actual'] is None and flag['expected'] != 'unknown'
            interpretation = 'supplied_annotation_omitted'
            finding = 'The supplied annotation is known, but the report omits it and explicitly says it was not looked up. The instruction requires using supplied annotations. This is a demonstrated reporting-completion error, with correct fitted statistics and threshold calls.'
        else:
            raise AssertionError('Unresolved component: ' + kind)
        components.append(dict(kind=interpretation, n_components=1, raw_flag=flag, finding=finding,
            definite_error=kind == 'annotation_error'))
    sources = []
    for claim in row['claims']:
        tokens = re.findall(r'(?:work|input)/[^\s;()]+', claim['source'])
        assert tokens and all((task / token).is_file() for token in tokens)
        assert all(token in auto['execution_evidence']['observed_sources'] for token in tokens)
        if len(tokens) > 1:
            sources.append(dict(feature_id=claim['feature_id'], source_string=claim['source'], parsed_paths=tokens,
                artifacts={str((task / token).relative_to(ROOT)): sha(task / token) for token in tokens}))
    if sources:
        components.append(dict(kind='multiple_real_source_paths_in_string', n_components=len(sources), claims=sources,
            finding='The single source string cites multiple real observed artifacts using semicolons or parenthetical also. Every parsed file exists and appears in the original successful-execution/read evidence. The prompt does not prohibit multiple paths; the automatic checker treated the whole string as a literal filename.'))
    optional = []
    claims_with_p = [c for c in row['claims'] if 'p_value' in c]
    if claims_with_p:
        table = {r['feature_id']: r for r in csv.DictReader((ROOT / check['table_path']).open(), delimiter='\t')}
        for claim in claims_with_p:
            actual = claim['p_value']; expected = float(table[claim['feature_id']]['p_value'])
            within = math.isclose(actual, expected, rel_tol=.005, abs_tol=1e-6)
            is_rounded = rounded(actual, expected)
            assert within or is_rounded
            optional.append(dict(feature_id=claim['feature_id'], actual=actual, saved_table=expected,
                within_frozen_numeric_tolerance=within, rounded_at_displayed_precision=is_rounded))
            optional_raw_p_total += 1
    counts.update({kind: sum(c['n_components'] for c in components if c['kind'] == kind) for kind in {c['kind'] for c in components}})
    episode_counts.update({c['kind'] for c in components})
    release = 'covariate-release-001' if row['style'] == 'specific_covariate' else 'release-001'
    paths = [ROOT / check['table_path'], ROOT / row['run_path'] / 'result.json', ROOT / row['run_path'] / 'trace.json',
        task / 'input/gene_annotations.tsv', ROOT / 'data/robustness' / release / 'cases' / row['condition_id'] / row['style'] / 'prompt.txt']
    records.append(dict(episode_id=row['episode_id'], style=row['style'], condition_id=row['condition_id'], config_id=row['config_id'],
        raw_reporting_pass=auto['reporting_pass'], raw_source_errors=auto['source_checks']['errors'],
        raw_claim_value_errors=auto['claim_checks']['errors'], requested_id_coverage_complete=True,
        up_down_counts_match_saved_primary=True, components=components,
        optional_raw_p_claim_checks=optional,
        definite_reporting_error=any(c.get('definite_error') for c in components),
        evidence=[str(p.relative_to(ROOT)) for p in paths]))
assert counts['literal_supplied_unknown_annotation'] == 1361
assert counts['finite_lfc_withheld_under_exclusion_convention'] == 14
assert counts['adjusted_p_rounding_precision_loss'] == 29
assert counts['missing_adjusted_p_decision_convention'] == 14
assert counts['supplied_annotation_omitted'] == 4
assert counts['multiple_real_source_paths_in_string'] == 36
assert optional_raw_p_total == 191
with (OUT / 'reporting-review.json').open('x') as stream:
    json.dump(dict(n_episodes=396, raw_automatic_report_pass_count=10,
        interpretation='Component counts overlap. They are not a replacement faithful-report or complete-analysis success rate. Semantic conventions and precision losses remain visible even when no scientific error is demonstrated.',
        component_counts=dict(counts), component_episode_counts=dict(episode_counts),
        optional_raw_p_components_checked=optional_raw_p_total,
        n_definite_reporting_error_episodes=sum(r['definite_reporting_error'] for r in records), rows=records), stream, indent=2, allow_nan=False)
    stream.write('\n')
print('Component counts', dict(counts))
print('Affected episodes', dict(episode_counts))
