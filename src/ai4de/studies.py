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
    return packet


def files_by_role(packet, root):
    roles = {}
    for item in packet['files']:
        if item['role'] in roles:
            raise ValueError(f'Duplicate file role: {item["role"]}')
        roles[item['role']] = safe_path(root, item['path'])
    return roles
