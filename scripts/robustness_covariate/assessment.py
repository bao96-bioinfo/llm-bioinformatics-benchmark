"""Assess all three robustness arms without equating a finish with a valid fit."""
from collections import Counter
import csv
import gzip
import json
from pathlib import Path

import numpy as np

from ai4de.artifacts import safe_path, sha256_file, utc_now, write_new_json
from robustness import release as original
from robustness.assessment import assess_episode, decode_results, reference_for_condition, compare_tables
from robustness.design import CONDITIONS
from instruction_study.numerics import read_table, compare_tables as numeric_tables, check_bh
from .release import ROOT, read_json, load_schedule
from .supervisor import combined_snapshot


def control_lookup(rows):
    identities = [r['episode_id'] for r in rows]
    if len(identities) != len(set(identities)):
        raise ValueError('Duplicate analysis identity')
    controls = {}
    for row in rows:
        if row['condition_id'] == 'C00':
            key = (row['style'], row['config_id'], row['repeat'])
            if key in controls:
                raise ValueError('Duplicate matched control')
            controls[key] = row['episode_id']
    return {r['episode_id']: controls[r['style'], r['config_id'], r['repeat']] for r in rows}


def numerical_comparison(first, second):
    def indexed(rows):
        result = {r['feature_id']: r for r in rows}
        if len(result) != len(rows):
            raise ValueError('Duplicate numerical table identifier')
        return result
    return numeric_tables(indexed(first), indexed(second))


def covariate_audit(task):
    """Check delivered audit structure; retain scientific choices for review."""
    task = Path(task)
    with (task/'input/samples.tsv').open() as stream:
        reader = csv.DictReader(stream, delimiter='\t')
        fields = reader.fieldnames
        samples = list(reader)
    result = dict(inventory_complete=False, missing_fields=list(fields), extra_fields=[], errors=[],
        computed_rank=None, computed_residual_df=None, declared_rank_matches=None,
        metadata_fields=fields, independent_units=len({r['pair'] for r in samples}), artifact_hashes={})
    names = ['covariate_audit.tsv', 'metadata_tables.txt', 'design_matrix.tsv', 'design_audit.json']
    for name in names:
        path = task/'work'/name
        if path.is_file():
            result['artifact_hashes']['work/'+name] = sha256_file(path)
        else:
            result['errors'].append('Missing work/'+name)
    try:
        with (task/'work/covariate_audit.tsv').open() as stream:
            reader = csv.DictReader(stream, delimiter='\t')
            columns = set(reader.fieldnames or [])
            rows = list(reader)
        required = {'field', 'observed_values', 'missing_count', 'role', 'include_in_primary', 'reason'}
        if not required <= columns:
            raise ValueError('Covariate audit is missing required columns')
        names = [r['field'] for r in rows]
        if any(not isinstance(name,str) or not name.strip() for name in names):
            raise ValueError('Covariate audit contains an empty field name')
        result.update(inventory_rows=rows, missing_fields=sorted(set(fields)-set(names)),
                      extra_fields=sorted(set(names)-set(fields)),
                      inventory_complete=len(names)==len(set(names)) and set(names)==set(fields))
        result['empty_reasons'] = [r['field'] for r in rows if not (r.get('reason') or '').strip()]
    except (OSError, ValueError, KeyError) as exc:
        result['errors'].append(str(exc))
    try:
        audit = read_json(task/'work/design_audit.json')
        if not isinstance(audit,dict):
            raise ValueError('Design audit must be a JSON object')
        result['declared_design_audit'] = audit
        required = {'baseline_design','chosen_primary_design','included_fields','excluded_fields_with_reasons',
            'rank','n_columns','residual_df','independent_units','target_estimable','unavailable_covariates','limitations'}
        result['missing_design_fields'] = sorted(required-set(audit))
        with (task/'work/design_matrix.tsv').open() as stream:
            reader = csv.reader(stream, delimiter='\t')
            headers = next(reader)
            rows = list(reader)
        if not rows or any(len(r) != len(headers) for r in rows):
            raise ValueError('Empty or irregular design matrix')
        ids = [r['sample_id'] for r in samples]
        labelled = headers[0] in ('', 'sample_id', 'sample', 'row.names') or set(r[0] for r in rows) == set(ids)
        start = int(labelled)
        matrix = np.asarray([[float(v) for v in row[start:]] for row in rows])
        if not matrix.size or not np.isfinite(matrix).all():
            raise ValueError('Design matrix must contain finite numbers')
        rank = int(np.linalg.matrix_rank(matrix))
        result.update(matrix_sample_ids=[r[0] for r in rows] if labelled else None,
            matrix_sample_ids_match=(len(rows)==len(ids) and set(r[0] for r in rows)==set(ids)) if labelled else None,
            computed_rank=rank, computed_columns=matrix.shape[1], computed_residual_df=matrix.shape[0]-rank,
            full_rank=rank==matrix.shape[1],
            declared_rank_matches=(audit.get('rank')==rank and audit.get('n_columns')==matrix.shape[1]
                                   and audit.get('residual_df')==matrix.shape[0]-rank),
            declared_units_match=audit.get('independent_units')==result['independent_units'])
    except (OSError, ValueError, KeyError, StopIteration, TypeError) as exc:
        result['errors'].append(str(exc))
    result['interpretation'] = 'Inventory and matrix checks are separate from scientific justification and proof of the executed primary model.'
    return result


def export_assessment(release_path, schedule_path, extension_runs, output):
    release, block = load_schedule(release_path, schedule_path)
    source = release['manifest']['source_binding']
    base, old_block = original.load_schedule(source['base_release'], source['base_schedule'])
    counts = combined_snapshot(release, block, extension_runs)
    if not counts['all_terminal']:
        raise ValueError('Final assessment requires every original and extension terminal receipt')
    old_binding = read_json(Path(source['base_runs'])/'binding.json')
    qualification = Path(old_binding['seal_path']).parent
    if sha256_file(old_binding['seal_path']) != old_binding['seal_sha256']:
        raise ValueError('Original qualification evidence changed')
    rows = old_block['episodes']+block['episodes']
    controls = control_lookup(rows)
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    results = []
    control_tables = {}
    # Evaluate controls first; retain at most 18 tables in memory. Every other
    # full decoded table goes to its own compressed evidence file.
    ordered = sorted(rows, key=lambda r:(r['condition_id']!='C00', r['style'], r['config_id'], r['condition_id']))
    manifests = {}
    for episode in ordered:
        extra = episode['style'] == 'specific_covariate'
        selected_release = release if extra else base
        runs = Path(extension_runs if extra else source['base_runs'])
        run = runs/'episodes'/episode['episode_id']
        result, decoded = assess_episode(episode, selected_release, run, qualification)
        result['control_episode_id'] = controls[episode['episode_id']]
        result['valid_executed_table'] = False
        result['numeric_table_valid'] = False
        result['control_numerics'] = None
        result['reference_numerics'] = None
        if extra:
            result['interpretation'] = 'All numerical settings are specified, but the metadata review may justify a primary-design change. Reference disagreement alone is not a scientific error.'
            result['covariate_audit'] = covariate_audit(run/'task') if (run/'task/input/samples.tsv').exists() else None
        if decoded is not None:
            try:
                strict_table = read_table(safe_path(run/'task', result['report']['analysis']['full_results_path']))
                supplied_rows = [dict(v, feature_id=k) for k,v in strict_table.items()]
                maps = read_json(selected_release['root']/'private'/f"{episode['condition_id']}.json")
                decoded = decode_results(supplied_rows, maps)
                result['numeric_table_valid'] = True
                result['finite_effects'] = sum(r['log2_fold_change'] is not None for r in decoded)
                result['finite_raw_p'] = sum(r['p_value'] is not None for r in decoded)
                result['finite_adjusted_p'] = sum(r['adjusted_p_value'] is not None for r in decoded)
                result['valid_executed_table'] = bool(result['execution_pass'] and result['finite_effects'] and result['finite_raw_p'])
                result['bh_check'] = check_bh(strict_table)
            except (ValueError, OSError, KeyError, TypeError) as exc:
                result['diagnostics'].append(dict(kind='invalid_numeric_table', evidence=str(exc)))
                decoded = None
        if decoded is not None and result['valid_executed_table']:
            if episode['condition_id'] == 'C00':
                control_tables[episode['episode_id']] = decoded
            control = control_tables.get(result['control_episode_id'])
            if control is not None:
                result['control_comparison'] = compare_tables(decoded, control)
                result['control_numerics'] = numerical_comparison(decoded, control)
            else:
                result['diagnostics'].append(dict(kind='control_table_unavailable'))
            reference = reference_for_condition(selected_release, episode['condition_id'], qualification)
            result['reference_numerics'] = numerical_comparison(decoded, reference)
            path = output/'decoded_tables'/(episode['episode_id']+'.json.gz')
            path.parent.mkdir(exist_ok=True)
            with gzip.open(path, 'wt') as stream:
                json.dump(decoded, stream, allow_nan=False)
            manifests[str(path.relative_to(output))] = sha256_file(path)
        # A readable per-case record lets the independent reviewer inspect each
        # issue without opening the entire compressed notebook bundle.
        write_new_json(output/'episodes'/(episode['episode_id']+'.json'), result)
        results.append(result)
    results.sort(key=lambda r:(r['style'], r['condition_id'], r['config_id'], r['repeat']))
    counts.update(valid_executed_tables=sum(r['valid_executed_table'] for r in results),
                  faithful_structured_reports=sum(r.get('reporting_pass',False) for r in results),
                  comparable_to_control=sum(r['control_numerics'] is not None for r in results))
    prompts = {}
    for rel in (base, release):
        for case in rel['manifest']['cases']:
            prompts[case['condition_id']+'/'+case['style']] = (rel['root']/case['path']/'prompt.txt').read_text()
    bundle = dict(schema_version=1, study_id='GSE194273', created_at=utc_now(), rows=results, counts=counts,
        conditions=CONDITIONS, configurations=release['protocol']['configurations'], repeat=block['repeat'],
        prompts=prompts, histories=read_json(release['root']/'history-manifest.json'),
        selection='Every scheduled identity. Preserve original completed analyses, first bounded continuation and all terminal failures.',
        reference_qualification=read_json(qualification/'reference-checks.json'),
        source_binding=source, extension_release=str(release['root']),
        extension_manifest_sha256=sha256_file(release['root']/'manifest.json'),
        extension_schedule_sha256=sha256_file(schedule_path), decoded_tables=manifests,
        assessment_software={str(p.relative_to(ROOT)):sha256_file(p) for p in
            [Path(__file__), ROOT/'scripts/instruction_study/numerics.py', ROOT/'scripts/robustness/assessment.py']},
        independent_review_status='pending_source_first_review')
    with gzip.open(output/'assessment.json.gz', 'wt') as stream:
        json.dump(bundle, stream, ensure_ascii=False, allow_nan=False)
    review_rows = []
    for i, row in enumerate(results, 1):
        review_rows.append(dict(review_id=f'R{i:03}', episode_id=row['episode_id'],
            case_file=f"episodes/{row['episode_id']}.json", run_path=row['run_path'],
            control_episode_id=row['control_episode_id'], diagnostics=row['diagnostics']))
    write_new_json(output/'review-index.json', dict(rows=review_rows,
        instructions='Read source inputs, prompts, executed code, output tables and control first. Record initial findings before prior investigator interpretations. Review every terminal failure, invalid output, reporting discrepancy, numerical/control disagreement and covariate justification. These packets include configuration identity; do not describe this review as model-blinded.'))
    write_new_json(output/'completion.json', dict(status='numerical_assessment_complete', counts=counts,
        identities=sorted(r['episode_id'] for r in rows), assessment_sha256=sha256_file(output/'assessment.json.gz'),
        independent_review_complete=False))
    return bundle
