"""Computational reference admission, explicitly separate from human approval."""
import csv
import json
import math
from pathlib import Path
import re

import numpy as np

from .artifacts import digest, safe_path, sha256_file
from .scenarios import read_results
from .studies import files_by_role, packet_digest, reference_computation_kind, validate_packet


def read_dcf(path):
    fields = {}
    for line in Path(path).read_text().splitlines():
        if not line.strip():
            continue
        key, sep, value = line.partition(':')
        if not sep or key in fields:
            raise ValueError('Invalid or duplicate DCF field')
        fields[key] = value.strip()
    return fields


def _original_fit_evidence(path, packet, roles):
    """Read retained fitting receipts; never regenerate historical hashes at admission."""
    origin = path.parent.parent
    records = {}
    def record(name):
        file = safe_path(origin, name)
        records[name] = sha256_file(file)
        return json.loads(file.read_text())
    try:
        status = record('status.json')
        sources = record('source_hashes.json')
        if (status.get('status') != 'candidate_ready_for_independent_review' or
                status.get('packet_sha256') != sha256_file(path) or status.get('study_id') != packet['study_id']):
            raise ValueError('Candidate differs from the packet recorded when its computations completed')
        if sources.get('packet', sources.get('study_packet')) != packet.get('source_packet_sha256'):
            raise ValueError('Original fitting source-packet identity differs')
        for role, name in [('counts','counts.tsv'),('samples','samples.tsv'),('reference_spec','analysis.dcf')]:
            if sources['inputs'].get(name) != sha256_file(roles[role]):
                raise ValueError('Reference input differs from pre-execution provenance: '+role)
        check_stage = 'checks' if (origin/'logs/checks').is_dir() else 'computational_checks'
        for stage, role in [('reference_fit','reference_script'),('starter_fit','starter_script'),
                            (check_stage,'computational_check_script')]:
            request = record(f'logs/{stage}/request.json')
            response = record(f'logs/{stage}/response.json')
            code_name = Path(request['path']).name
            script_hash = sources['scripts'][code_name]
            script = roles.get(role, safe_path(origin, request['path']))
            if (request.get('action') != 'run_code' or sha256_file(script) != script_hash or
                    type(response.get('returncode')) is not int or response['returncode'] != 0 or
                    response.get('infrastructure_error') or response.get('code_path') != request['path'] or
                    response.get('code_sha256') != script_hash):
                raise ValueError('Original computation script or successful execution receipt differs: '+stage)
        return {'record_directory': str(origin), 'records': records,
                'binding': 'Retained pre-execution input/script hashes and completion-time packet hash; not retroactively generated evidence.'}
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError('Missing or malformed original fitting evidence: '+str(exc)) from exc


def validate_computational_reference(packet_path):
    path = Path(packet_path).resolve()
    packet = validate_packet(path, require_review=False)
    roles = files_by_role(packet, path.parent)
    required = {'counts','samples','analysis_contract','reference_spec','reference_results',
                'computational_checks','starter_comparison','source_review','reference_script','starter_script'}
    if not required <= roles.keys():
        raise ValueError('Computational reference lacks required data, source notes or checks')
    if reference_computation_kind(packet, path.parent) != 'fitted_reference':
        raise ValueError('Primary capability cases require a fitted reference')
    origin = _original_fit_evidence(path, packet, roles)
    checks = json.loads(roles['computational_checks'].read_text())
    for key in ('sample_order_verified','filter_verified','BH_verified_for_adjusted_family',
                'reverse_contrast_sign_and_p_values_verified'):
        if checks.get(key) is not True:
            raise ValueError('Reference check is missing or failed: '+key)
    comparison = json.loads(roles['starter_comparison'].read_text())
    if (comparison.get('reference_sha256') != sha256_file(roles['reference_results']) or
            any(comparison.get(k) for k in ('missing_ids','extra_ids','mismatches'))):
        raise ValueError('Starter agreement is stale or contains discrepancies')
    contract = json.loads(roles['analysis_contract'].read_text())
    dcf = read_dcf(roles['reference_spec'])
    design = dcf.get('Design', '')
    if not re.fullmatch(r'~\s*[A-Za-z_][A-Za-z_0-9]*(?:\s*\+\s*[A-Za-z_][A-Za-z_0-9]*)*', design):
        raise ValueError('Primary admission supports explicit additive design terms only')
    if contract.get('design', design) != design:
        raise ValueError('Contract and executed reference design differ')
    for label, key in (('ConditionA','condition_a'),('ConditionB','condition_b')):
        if dcf.get(label) != packet[key] or contract.get(key) != packet[key]:
            raise ValueError('Reference comparison labels differ')
    contract = {k:v for k,v in contract.items() if k != 'status'}
    contract['design'] = design
    paired_value = dcf.get('PairedBy', contract.get('paired_by'))
    contract['paired_by'] = None if paired_value in (None,'','none') else paired_value
    if (contract.get('engine') != 'DESeq2' or contract.get('alpha') != .05 or
            contract.get('min_abs_log2_fold_change') != 1 or
            contract.get('filter') != 'count >= 10 in at least the smaller comparison group sample count'):
        raise ValueError('Unexpected reference method/filter/reporting contract')
    with roles['samples'].open(newline='') as stream:
        samples = list(csv.DictReader(stream, delimiter='\t'))
    ids = [s.get('sample_id') for s in samples]
    if not ids or any(not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError('Sample IDs must be unique and nonempty')
    groups = {packet['condition_a'],packet['condition_b']}
    if {s.get('condition') for s in samples} != groups:
        raise ValueError('Exactly the requested comparison groups are required')
    group_sizes = {g:sum(s['condition']==g for s in samples) for g in groups}
    if min(group_sizes.values()) < 2:
        raise ValueError('Primary references require at least two samples per group')
    terms = [t.strip() for t in design[1:].split('+')]
    if 'condition' not in terms or len(terms) != len(set(terms)):
        raise ValueError('Design needs a unique condition term')
    categorical = {x.strip() for x in dcf.get('Categorical','condition').split(',') if x.strip()}
    # R read.delim retains nonnumeric columns as character; model.matrix factors them.
    for term in terms:
        try:[float(s.get(term, '')) for s in samples]
        except (TypeError,ValueError):categorical.add(term)
    if 'PairedBy' not in dcf and packet.get('n_pairs') and 'patient' in terms:
        contract['paired_by'] = 'patient'
    contract['covariates'] = [{'name':t,'kind':'categorical' if t in categorical else 'numeric'} for t in terms]
    columns = [np.ones(len(samples))]
    for term in terms:
        values = [s.get(term) for s in samples]
        if any(v is None or v == '' for v in values):
            raise ValueError('Missing design variable: '+term)
        if term in categorical:
            levels = sorted(set(values))
            if len(levels) < 2:
                raise ValueError('Design variable has one level: '+term)
            columns.extend(np.asarray([float(v==level) for v in values]) for level in levels[1:])
        else:
            column = np.asarray(values, dtype=float)
            if not np.isfinite(column).all():
                raise ValueError('Nonfinite design variable')
            columns.append(column)
    matrix = np.column_stack(columns)
    rank = int(np.linalg.matrix_rank(matrix))
    if rank != matrix.shape[1] or len(samples) <= rank:
        raise ValueError('Design is nonestimable or lacks residual degrees of freedom')
    paired = contract['paired_by']
    if paired:
        pairs = {}
        for sample in samples:
            key = sample.get(paired)
            if not key:
                raise ValueError('Missing pairing variable')
            pairs.setdefault(key, []).append(sample['condition'])
        if any(len(v)!=2 or set(v)!=groups for v in pairs.values()):
            raise ValueError('Primary paired comparison requires complete unique pairs')
    retained, raw_ids = set(), set()
    with roles['counts'].open(newline='') as stream:
        reader = csv.reader(stream, delimiter='\t')
        header = next(reader)
        if len(header)!=len(ids)+1 or set(header[1:])!=set(ids):
            raise ValueError('Count columns and sample IDs differ')
        for row in reader:
            if len(row)!=len(header) or not row[0] or row[0] in raw_ids:
                raise ValueError('Malformed count row or duplicate feature ID')
            values = [float(v) for v in row[1:]]
            if any(not math.isfinite(v) or v<0 or not v.is_integer() for v in values):
                raise ValueError('Raw counts must be finite nonnegative integers')
            raw_ids.add(row[0])
            if sum(v>=10 for v in values) >= min(group_sizes.values()):
                retained.add(row[0])
    rows = read_results(roles['reference_results'])
    if retained != {r['feature_id'] for r in rows}:
        raise ValueError('Reference tested family differs from the declared raw-count filter')
    for key, value in (('n_samples',len(ids)),('n_raw_features',len(raw_ids)),('n_tested_features',len(rows))):
        if checks.get(key) != value:
            raise ValueError('Saved computational check count differs: '+key)
    report = {'schema_version':1,'status':'computationally_verified','study_id':packet['study_id'],
        'packet_hash':packet_digest(packet),'reference_sha256':sha256_file(roles['reference_results']),
        'n_samples':len(ids),'n_raw_features':len(raw_ids),'n_tested_features':len(rows),
        'design_rank':rank,'design_columns':matrix.shape[1],'contract':contract,
        'independent_human_approval':False,'original_review_status':packet.get('review',{}).get('status'),
        'source_notes_sha256':sha256_file(roles['source_review']),
        'original_computation_evidence':origin,
        'evidence':{k:sha256_file(roles[k]) for k in sorted(required)},
        'scope':'Computational consistency under the declared workflow; source curation is author-prepared, not independently adjudicated.'}
    report['validation_hash'] = digest(report)
    return report
