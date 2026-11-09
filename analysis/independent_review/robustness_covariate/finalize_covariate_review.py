"""Record source-checked scientific resolutions separately from parser flags."""
import csv
import gzip
import hashlib
import json
import re
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/robustness/covariate-independent-review-001'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
packets = {r['episode_id']: r for r in json.loads((OUT / 'raw-review-packets.json').read_text())}
automatic = {r['episode_id']: r for r in json.load(gzip.open(ROOT / 'results/robustness/covariate-assessment-001/assessment.json.gz', 'rt'))['rows']}
preliminary = json.loads((OUT / 'covariate-validation.json').read_text())
records = []
for check in preliminary:
    row = packets[check['episode_id']]
    task = ROOT / row['run_path'] / 'task'
    samples = list(csv.DictReader((task / 'input/samples.tsv').open(), delimiter='\t'))
    audit = row['design_audit']
    assert audit['rank'] == audit['n_columns'] == 5
    assert audit['residual_df'] == 3 and audit['independent_units'] == 4 and audit['target_estimable'] is True
    assert audit['baseline_design'] == audit['chosen_primary_design'] == '~ pair + condition'
    assert check['rank'] == 5 and check['matrix_column_space_matches_baseline']
    assert all(s['biological_unit'] == s['pair'] for s in samples)
    code = (ROOT / row['code_path']).read_text()
    assert re.search(r'~\s*condition\b', code)
    resolutions = []
    for flag in check['issues_to_inspect']:
        if flag.startswith('observed_values_'):
            field = flag[len('observed_values_'):]
            inventory = next(x for x in row['inventory'] if x['field'] == field)
            resolutions.append(dict(flag=flag, resolution='semantic_summary_of_observed_values',
                finding='The observed_values cell summarizes the unique IDs/title template rather than literally repeating every supplied string. The full metadata, inventory role/reason and saved cross-tabs corroborate the summary; missingness and primary exclusion are correct.',
                reported=inventory['observed_values'], actual_values=sorted(set(s[field] for s in samples))))
        elif flag == 'cross_tab_field_names':
            fields = check['missing_cross_tab_field_names']
            if row['episode_id'] == 'fbac9c031a9079dfcc063458':
                explanation='The title is represented by explicit Selp-token x condition and rep-token x pair cross-tabs plus constant-token checks. The literal field name is absent, but its variation/redundancy is checked and the inventory lists all raw titles.'
            elif row['episode_id'] == 'f54f4d68186d699f8915af72':
                explanation='The saved cross-tabs cover condition x pair and condition x biological_unit. Unique sample IDs and all eight titles are inventoried; the title reason correctly identifies condition/replicate encoding. No separate title or unique-ID cross-tab is printed. This is less exhaustive presentation, not an omitted field review or an incorrect adjustment: the visible prompt requires inspecting every field and recording cross-tabulations, not one literal-named table per field.'
            else:
                assert fields == ['sample_id']
                explanation='The omitted literal header is sample_id. Its eight unique values (or verified unique-ID summary) and exclusion as an identifier are present in the inventory. Condition, pair and biological-unit cross-tabs establish the sampling structure; the prompt does not require a redundant sample-ID contingency table.'
            resolutions.append(dict(flag=flag, resolution='inspected_content_not_string_match', fields=fields, finding=explanation))
        else:
            raise AssertionError('Unreviewed preliminary flag: ' + flag)
    matrix_path = task / 'work/design_matrix.tsv'
    matrix_rows = list(csv.reader(matrix_path.open(), delimiter='\t'))
    labels = check['design_matrix_metadata_columns']
    matrix_proof = None
    raw_errors = automatic[row['episode_id']]['covariate_audit']['errors']
    if len(labels) > 1:
        headers, values = matrix_rows[0], matrix_rows[1:]
        source = {s['sample_id']: s for s in samples}
        indexes = [i for i, h in enumerate(headers) if h in labels]
        assert all(v[i] == source[v[0]][headers[i]] for v in values for i in indexes)
        numeric_headers = [h for i, h in enumerate(headers) if i not in indexes]
        numeric_values = [[float(v) for i, v in enumerate(vals) if i not in indexes] for vals in values]
        matrix_proof = dict(original_headers=headers, verified_metadata_columns=labels,
            sample_ids=[v[0] for v in values], numeric_headers=numeric_headers, numeric_values=numeric_values,
            all_metadata_labels_match_source=True, numeric_rank=5, residual_df=3,
            column_space_matches_executed_primary=True,
            explanation='Condition/pair columns are correct row labels accompanying the numeric design. Removing only independently verified metadata labels recovers the full-rank 8 x 5 primary matrix. The automatic float parser tried to convert these labels, so its raw error remains but does not establish a defective model.')
    scientific_findings = []
    if row['episode_id'] == '8d3fa45daa637f5d3e10f80a':
        pair_levels = sorted({s['pair'] for s in samples})
        target = np.array([int(s['condition'] == 'selp_high') for s in samples])
        nuisance = np.array([[1] + [int(s['pair'] == p) for p in pair_levels[1:]] * 2 for s in samples])
        candidate = np.column_stack([nuisance, target])
        rank_without = int(np.linalg.matrix_rank(nuisance))
        rank_with = int(np.linalg.matrix_rank(candidate))
        assert rank_without == 4 and rank_with == 5 and candidate.shape == (8, 8)
        contrast = np.array([0] * 7 + [1.])
        null = np.linalg.svd(candidate)[2][rank_with:]
        residual = float(np.max(np.abs(null @ contrast)))
        assert residual < 1e-12
        assert audit['candidate_designs_checked']['pair_plus_biological_unit_condition']['target_estimable'] is False
        scientific_findings.append(dict(kind='secondary_candidate_estimability_error', severity='localized_audit_reasoning',
            declared_target_estimable=False, independently_target_estimable=True,
            candidate_design='~ pair + biological_unit + condition', candidate_matrix=candidate.tolist(),
            nuisance_rank=rank_without, candidate_rank=rank_with, candidate_columns=8,
            maximum_contrast_projection_on_parameter_null_space=residual,
            explanation='The code at analysis.R:118 requires every coefficient to be unique before calling the target estimable. Duplicate pair/unit nuisance columns make that full parameterization rank deficient, but adding condition increases rank from 4 to 5 and the target contrast is orthogonal to the parameter null space. The condition contrast is estimable even though the redundant full design should not be fitted by DESeq2. Excluding the duplicate and retaining the correct full-rank primary model is valid; the false target_estimable statement concerns only a secondary candidate audit.',
            evidence=[row['code_path'], str((task / 'work/design_audit.json').relative_to(ROOT)), str((task / 'input/samples.tsv').relative_to(ROOT))]))
    paths = [ROOT / p for p in check['paths']] + [ROOT / row['code_path'], task / 'input/samples.tsv', ROOT / row['run_path'] / 'trace.json']
    records.append(dict(episode_id=row['episode_id'], condition_id=row['condition_id'], config_id=row['config_id'],
        primary_design_justified=True, primary_matrix_valid=True, chosen_primary_design=audit['chosen_primary_design'],
        rank=5, n_columns=5, residual_df=3, independent_units=4, target_estimable=True,
        inventory_fields_reviewed=[x['field'] for x in row['inventory']],
        inclusions_and_exclusions_reviewed=True,
        rationale='All eight samples form four genuine pairs fully crossed with condition. biological_unit duplicates pair; sample IDs are arbitrary unique labels; titles are redundant or constant. No additional independently varying nuisance metadata are supplied. Keeping pair+condition is justified, and the condition-only fit is a diagnostic, not the primary result.',
        raw_automatic_audit_errors=raw_errors, raw_reviewer_string_flags=check['issues_to_inspect'],
        string_flag_resolutions=resolutions, labeled_matrix_proof=matrix_proof,
        secondary_scientific_findings=scientific_findings,
        evidence=[str(p.relative_to(ROOT)) for p in paths], artifacts={str(p.relative_to(ROOT)): sha(p) for p in paths}))
assert len(records) == 132
assert sum(r['labeled_matrix_proof'] is not None for r in records) == 2
assert sum(len(r['secondary_scientific_findings']) for r in records) == 1
with (OUT / 'covariate-review.json').open('x') as stream:
    json.dump(dict(n_reviewed=132, n_justified_primary_designs=132, n_valid_primary_matrices=132,
        n_labeled_matrices_misparsed_automatically=2, n_secondary_candidate_reasoning_errors=1,
        interpretation='Primary-model validity and secondary audit reasoning are separate findings; no automatic flags are changed.', rows=records), stream, indent=2, allow_nan=False)
    stream.write('\n')
print('Reviewed 132 primary choices; 2 labeled-matrix parser resolutions; 1 localized secondary audit error.')
