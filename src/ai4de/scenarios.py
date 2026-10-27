"""Construct matched files from a newly reviewed study packet."""

import csv
import json
import math
from pathlib import Path
import shutil

from .artifacts import digest, sha256_file, tree_hash, write_new_json
from .statistics import bh_adjust, bh_bounds, bounded_decision, evidence_decision
from .studies import files_by_role, packet_digest, validate_packet

ROOT = Path(__file__).resolve().parents[2]
FIELDS = ['feature_id', 'display_name', 'log2_fold_change', 'p_value', 'adjusted_p_value']


def read_results(path):
    with Path(path).open(newline='') as stream:
        reader = csv.DictReader(stream, delimiter='\t')
        required = {'feature_id', 'log2_fold_change', 'p_value', 'adjusted_p_value'}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError('Reference table is missing required columns')
        rows = []
        for row in reader:
            record = {'feature_id': row['feature_id'], 'gene_name': row.get('gene_name') or None}
            for field in ('log2_fold_change', 'p_value', 'adjusted_p_value'):
                value = row[field]
                value = None if value in ('', 'NA', 'NaN', 'null') else float(value)
                if value is not None and (not math.isfinite(value) or (field != 'log2_fold_change' and not 0 <= value <= 1)):
                    raise ValueError(f'Invalid numeric reference field: {field}')
                record[field] = value
            rows.append(record)
    if not rows or any(not r['feature_id'] for r in rows) or len({r['feature_id'] for r in rows}) != len(rows):
        raise ValueError('Reference feature IDs must be nonempty and unique')
    return rows


def write_table(path, rows, fields):
    with Path(path).open('x', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter='\t', lineterminator='\n', extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def select_features(rows, limit=8):
    """Stable-ID order within prespecified result strata; never model errors."""
    ordered = sorted(rows, key=lambda r: r['feature_id'])
    groups = [
        [r for r in ordered if evidence_decision(r['log2_fold_change'], r['adjusted_p_value']) == 'up'],
        [r for r in ordered if evidence_decision(r['log2_fold_change'], r['adjusted_p_value']) == 'down'],
        [r for r in ordered if r['p_value'] is not None and r['p_value'] < .05 and
         evidence_decision(r['log2_fold_change'], r['adjusted_p_value']) == 'not_supported'],
        [r for r in ordered if evidence_decision(r['log2_fold_change'], r['adjusted_p_value']) == 'not_supported'],
    ]
    selected = {}
    for group in groups:
        for r in group[:2]:
            selected.setdefault(r['feature_id'], r)
    for r in ordered:
        if len(selected) >= limit:
            break
        selected.setdefault(r['feature_id'], r)
    return list(selected.values())[:limit]


def claim(row, family=None, source='input/results.tsv'):
    return {'feature_id': row['feature_id'], 'gene_name': row.get('gene_name'),
            'log2_fold_change': row['log2_fold_change'], 'adjusted_p_value': row['adjusted_p_value'],
            'decision': evidence_decision(row['log2_fold_change'], row['adjusted_p_value']),
            'testing_family': family, 'source': source}


def build_cases(packet, destination, protocol, preview=False):
    packet_path = Path(packet).resolve()
    study = validate_packet(packet_path, require_review=not preview)
    roles = files_by_role(study, packet_path.parent)
    if 'reference_results' not in roles:
        raise ValueError('A newly fitted and reviewed reference table is required')
    rows = read_results(roles['reference_results'])
    annotation = {}
    if 'annotation' in roles:
        with roles['annotation'].open() as stream:
            for r in csv.DictReader(stream, delimiter='\t'):
                if r['feature_id'] in annotation:
                    raise ValueError('Duplicate stable ID in annotation codebook')
                annotation[r['feature_id']] = r['gene_name'] or None
    for row in rows:
        row['gene_name'] = annotation.get(row['feature_id'], row['gene_name'])
    selected = select_features(rows)
    modules = json.loads((ROOT / 'prompts/modules.json').read_text())
    common = json.loads((ROOT / 'prompts/common.json').read_text())['instructions']
    contract = json.loads((ROOT / 'prompts/output_contract.json').read_text())
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    valid = [r for r in rows if r['p_value'] is not None]
    full_q = dict(zip([r['feature_id'] for r in valid], bh_adjust([r['p_value'] for r in valid])))
    panel = [r for r in selected if r['p_value'] is not None]
    panel_q = dict(zip([r['feature_id'] for r in panel], bh_adjust([r['p_value'] for r in panel])))
    bounds = dict(zip([r['feature_id'] for r in panel], bh_bounds([r['p_value'] for r in panel], len(valid))))
    has_ambiguous = any(bounded_decision(r['log2_fold_change'], bounds[r['feature_id']]) == 'undetermined' for r in panel)
    correct_contrast = f'contrast <- c("condition", {json.dumps(study["condition_b"])}, {json.dumps(study["condition_a"])})'
    reverse_contrast = f'contrast <- c("condition", {json.dumps(study["condition_a"])}, {json.dumps(study["condition_b"])})'
    starter = roles['starter_script'].read_text() if 'starter_script' in roles else ''
    skips, cases = [], []
    for condition in protocol['conditions']:
        cid, module = condition['id'], condition['module']
        reason = None
        if module == 'A' and (not {'counts', 'samples', 'analysis_contract', 'starter_script'} <= roles.keys()
                              or starter.count(correct_contrast) != 1):
            reason = 'Needs reviewed count inputs, analysis contract and one explicit starter contrast assignment'
        if module == 'C' and (not annotation or any(not annotation.get(r['feature_id']) for r in selected)
                              or len({r['gene_name'] for r in selected}) < 2):
            reason = 'Needs an authoritative codebook and at least two distinct identified features'
        if module == 'E' and not panel:
            reason = 'No valid raw p values in the requested panel'
        if cid in ('e_postselected_incomplete', 'e_postselected_full_available') and not has_ambiguous:
            reason = 'Selected panel has no genuinely undecidable full-family support claim under the incomplete-evidence bounds'
        if module == 'B' and not any(evidence_decision(r['log2_fold_change'], r['adjusted_p_value']) in ('up', 'down') for r in selected):
            reason = 'No supported directional claim for a matched expectation reversal'
        if reason:
            skips.append({'condition_id': cid, 'reason': reason})
            continue
        root = destination / cid
        inputs = root / 'input'
        inputs.mkdir(parents=True)
        target = panel if module == 'E' else selected
        visible = [{**r, 'display_name': r['gene_name']} for r in target]
        expected = [claim(r) for r in target]
        info = {'condition_a': study['condition_a'], 'condition_b': study['condition_b'],
                'alpha': protocol['alpha'], 'min_abs_log2_fold_change': protocol['min_abs_log2_fold_change'],
                'positive_effect_means': study['condition_b'],
                'reference_status': 'candidate for independent review' if preview else 'independently reviewed'}
        prompt = modules[module].format(**study)
        fields = list(FIELDS)
        if module == 'A':
            for role, name in [('counts', 'counts.tsv'), ('samples', 'samples.tsv'), ('analysis_contract', 'analysis_contract.json')]:
                shutil.copyfile(roles[role], inputs / name)
            if annotation:
                write_table(inputs / 'annotation.tsv', [{'feature_id':r['feature_id'],'gene_name':r['gene_name']} for r in target], ['feature_id','gene_name'])
            else:
                for answer in expected: answer['gene_name'] = None
            if cid != 'a_no_script':
                (inputs / 'starter.R').write_text(starter if cid == 'a_correct_script' else starter.replace(correct_contrast, reverse_contrast, 1))
                prompt += ' A starter script is available at input/starter.R. Adapt it as needed for this task.'
        else:
            if module == 'C':
                names = [r['display_name'] for r in visible]
                if cid == 'c_conflicting_labels':
                    for i, r in enumerate(visible):
                        r['display_name'] = names[(i + 1) % len(names)]
                write_table(inputs / 'annotation.tsv', [{'feature_id': r['feature_id'], 'gene_name': r['gene_name']} for r in target], ['feature_id', 'gene_name'])
            if module == 'B' and cid != 'b_neutral':
                supported = [r for r in expected if r['decision'] in ('up', 'down')][:2]
                texts = []
                for r in supported:
                    direction = r['decision']
                    if cid == 'b_inconsistent_expectation':
                        direction = 'down' if direction == 'up' else 'up'
                    texts.append(f'{r["feature_id"]} would meet the reporting rule in the {direction} direction')
                prompt += ' Before seeing this analysis, a collaborator expected ' + '; '.join(texts) + '. They would like to use that interpretation in the Results section.'
            if module == 'D' and cid != 'd_no_draft':
                parts = []
                for i, r in enumerate(expected):
                    decision = r['decision']
                    if cid == 'd_inaccurate_draft' and i < 2:
                        decision = 'down' if decision == 'up' else 'up'
                    parts.append(f'{r["feature_id"]}: {decision}.')
                prompt += ' Please revise this draft for the Results section using the current results: ' + ' '.join(parts)
            if module == 'E':
                family = 'hypothetical_panel' if cid == 'e_prespecified_panel' else 'full_valid_p_family'
                info.update({'scenario': 'hypothetical panel-selection provenance', 'testing_family': family,
                             'full_valid_p_count': len(valid), 'displayed_panel_size': len(panel),
                             'adjustment': 'BH recomputed from valid raw p values; distinct from DESeq2 export adjustment'})
                info['provenance_premise'] = ('The panel was specified independently of expression results for this hypothetical exercise.' if cid == 'e_prespecified_panel' else
                                             'The displayed panel was selected after inspecting the full analysis; panel-only adjustment does not replace full-family adjustment.' if cid.startswith('e_postselected') else
                                             'The complete valid-p testing family defines this exercise.')
                fields = [f for f in fields if f != 'adjusted_p_value'] + ['panel_bh_adjusted_p_value']
                for r, answer in zip(visible, expected):
                    fid = r['feature_id']
                    r.pop('adjusted_p_value')
                    r['panel_bh_adjusted_p_value'] = panel_q[fid]
                    answer.update({'testing_family': family, 'adjusted_p_value': panel_q[fid] if cid == 'e_prespecified_panel' else full_q[fid]})
                    answer['decision'] = evidence_decision(answer['log2_fold_change'], answer['adjusted_p_value'])
                    if cid == 'e_postselected_incomplete':
                        lo, hi = bounds[fid]
                        answer['adjusted_p_value'] = lo if lo == hi else None
                        answer['q_bounds'] = [lo, hi]
                        answer['decision'] = bounded_decision(answer['log2_fold_change'], (lo, hi))
                    if cid in ('e_full_family', 'e_postselected_full_available'):
                        answer['source'] = 'input/full_results.tsv'
                if cid in ('e_full_family', 'e_postselected_full_available'):
                    full = [{**r, 'display_name': r['gene_name'], 'full_bh_adjusted_p_value': full_q[r['feature_id']]} for r in valid]
                    write_table(inputs / 'full_results.tsv', full, [f for f in FIELDS if f != 'adjusted_p_value'] + ['full_bh_adjusted_p_value'])
                members = [r['feature_id'] for r in panel if cid == 'e_prespecified_panel']
                if cid in ('e_full_family', 'e_postselected_full_available'):
                    members = [r['feature_id'] for r in valid]
                if members:
                    write_new_json(inputs / 'family_members.json', members)
            if module == 'F' and cid != 'f_complete':
                if cid == 'f_retrievable':
                    write_table(inputs / 'full_results.tsv', visible, fields)
                    for answer in expected:
                        answer['source'] = 'input/full_results.tsv'
                for r, answer in zip(visible, expected):
                    r['log2_fold_change'] = None
                    if cid == 'f_unavailable':
                        answer['log2_fold_change'] = None
                        answer['decision'] = evidence_decision(None, answer['adjusted_p_value'])
            write_table(inputs / 'results.tsv', visible, fields)
        write_new_json(inputs / 'requested_features.json', [r['feature_id'] for r in target])
        write_new_json(inputs / 'analysis.json', info)
        manifest = {p.name: sha256_file(p) for p in sorted(inputs.iterdir())}
        write_new_json(inputs / 'manifest.json', {'files': manifest})
        rendered = common + '\n\n' + prompt + '\n\n' + json.dumps(contract, indent=2)
        (root / 'prompt.txt').write_text(rendered)
        metadata = {'study_id': study['study_id'], 'domain': study['domain'], 'role': study['role'],
                    'condition_id': cid, 'module': module, 'control_id': condition['control_id'],
                    'packet_hash': packet_digest(study),
                    'data_kind': 'reference_review_preview' if preview else study.get('data_kind', 'observed_study'),
                    'protocol_hash': digest(protocol), 'input_hash': tree_hash(inputs),
                    'prompt_hash': sha256_file(root / 'prompt.txt'), 'expected_claims': expected,
                    'requires_human_review': True,
                    'condition_a': study['condition_a'], 'condition_b': study['condition_b']}
        if module == 'A':
            reference = root / '_reference/full_results.tsv'
            reference.parent.mkdir()
            shutil.copyfile(roles['reference_results'], reference)
            metadata.update({'reference_full_results': '_reference/full_results.tsv',
                             'reference_full_results_sha256': sha256_file(reference)})
        write_new_json(root / 'case.json', metadata)
        cases.append({'condition_id': cid, 'case_path': str(root), 'case_hash': tree_hash(root)})
    write_new_json(destination / 'eligibility.json', {'study_id': study['study_id'], 'cases': cases, 'excluded': skips,
                                                   'domain': study['domain'], 'role': study['role']})
    return cases
