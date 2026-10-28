"""A packet is scientific input only after provenance and review checks."""

import json
from pathlib import Path

from .artifacts import digest, safe_path, sha256_file


def packet_digest(packet):
    return digest({k: v for k, v in packet.items() if k != 'review'})


def validate_packet(path, require_review=True):
    path = Path(path).resolve()
    packet = json.loads(path.read_text())
    for key in ('study_id', 'domain', 'role', 'condition_a', 'condition_b'):
        if not isinstance(packet.get(key), str) or not packet[key].strip():
            raise ValueError(f'Missing packet field: {key}')
    if packet['condition_a'] == packet['condition_b']:
        raise ValueError('Comparison groups must differ')
    files = packet.get('files', [])
    if not files or len({f['path'] for f in files}) != len(files):
        raise ValueError('Packet needs uniquely named files')
    for item in files:
        target = safe_path(path.parent, item['path'])
        if not target.is_file() or sha256_file(target) != item['sha256']:
            raise ValueError(f'Input hash mismatch: {item["path"]}')
    review = packet.get('review', {})
    if require_review and (review.get('status') != 'approved'
                           or not review.get('reviewer', '').strip()
                           or not review.get('signed_at')
                           or review.get('reviewed_sha256') != packet_digest(packet)):
        raise ValueError('Independent reference review is missing or its reviewed hash has changed')
    if require_review and packet.get('data_kind')!='software_fixture':
        from .review_workflow import reference_decision,validate_exposures
        task=review.get('task',{});assignments=review.get('assignments',[])
        if task.get('artifact_hash')!=packet_digest(packet) or task.get('study_id')!=packet['study_id']:
            raise ValueError('Two artifact-bound independent reviews are required')
        validate_exposures(assignments,review.get('exposures',[]))
        if reference_decision(task,review.get('independent_reviews',[]),assignments)['status']!='approved':
            raise ValueError('Two independent reference reviews have not approved this packet')
        reference_computation_kind(packet,path.parent)
    return packet


def files_by_role(packet, root):
    roles = {}
    for item in packet['files']:
        if item['role'] in roles:
            raise ValueError(f'Duplicate file role: {item["role"]}')
        roles[item['role']] = safe_path(root, item['path'])
    return roles


def reference_computation_kind(packet, root):
    """A structural impossibility has a checked rationale, not a fabricated fit."""
    roles=files_by_role(packet,root)
    if 'computational_checks' not in roles:raise ValueError('Reference computations must finish before assignment')
    checks=json.loads(roles['computational_checks'].read_text())
    if 'variant_specification' in roles:
        variant=json.loads(roles['variant_specification'].read_text())
        if variant.get('reference_kind')=='structural_nonidentifiability':
            if checks.get('status')!='structural_nonidentifiability_verified_pending_independent_review' or not checks.get('reason'):
                raise ValueError('Structural reference needs checked nonidentifiability evidence')
            return 'structural_nonidentifiability'
    if not {'reference_results','starter_comparison'}<=roles.keys():raise ValueError('Reference computations must finish before assignment')
    if not checks.get('status','').startswith('computational_checks_passed') or json.loads(roles['starter_comparison'].read_text()).get('pass') is not True:
        raise ValueError('Computational reference checks did not pass')
    return 'fitted_reference'
