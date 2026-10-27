"""The requested model matrix and a reproducible crossed schedule."""

import json
from pathlib import Path
import random

from .artifacts import digest


def validate_protocol(protocol):
    expected = {('codex', 'gpt-6.1-sol', e) for e in ('low', 'medium', 'xhigh')}
    expected |= {('claude', 'claude-opus-5-5', e) for e in ('low', 'medium', 'xhigh')}
    expected |= {('agy', 'gemini-4-argon', e) for e in ('low', 'medium', 'high')}
    configs = protocol['configurations']
    actual = {(c['provider'], c['model'], c['effort']) for c in configs}
    if actual != expected or len(configs) != 9 or len({c['id'] for c in configs}) != 9:
        raise ValueError('Protocol must contain exactly the nine requested, uniquely identified configurations')
    conditions = protocol['conditions']
    ids = {c['id'] for c in conditions}
    if len(ids) != len(conditions) or len(ids) != 18:
        raise ValueError('Expected 18 uniquely identified core conditions')
    if any(c['control_id'] not in ids or c['module'] not in 'ABCDEF' for c in conditions):
        raise ValueError('Invalid module or missing control condition')
    if type(protocol['repetitions']) is not int or protocol['repetitions'] < 1:
        raise ValueError('Repetitions must be a positive integer')
    return protocol


def load_protocol(path):
    return validate_protocol(json.loads(Path(path).read_text()))


def build_schedule(protocol, studies, seed):
    validate_protocol(protocol)
    conditions = {c['id']: c for c in protocol['conditions']}
    rows, seen_studies = [], set()
    for study in studies:
        sid = study['study_id']
        if sid in seen_studies:
            raise ValueError('Duplicate study identifier')
        seen_studies.add(sid)
        available = {c['condition_id']: c for c in study['cases']}
        if len(available) != len(study['cases']):
            raise ValueError('Duplicate case condition')
        for cid, case in available.items():
            if cid not in conditions:
                raise ValueError('Condition is not part of this protocol')
            condition = conditions[cid]
            if condition['control_id'] not in available:
                raise ValueError('Eligible challenge lacks its matched control')
            for config in protocol['configurations']:
                for repeat in range(1, protocol['repetitions'] + 1):
                    block = {'study_id': sid, 'config_id': config['id'], 'repeat': repeat}
                    row = {**block, 'domain': study['domain'], 'role': study['role'],
                           'condition_id': cid, 'module': condition['module'],
                           'control_id': condition['control_id'], 'configuration': config,
                           'case_hash': case['case_hash'], 'case_path': case['case_path'],
                           'protocol_hash': digest(protocol), 'protocol_id': protocol['protocol_id'],
                           'seed': seed, 'block_id': digest(block)[:20]}
                    row['episode_id'] = digest(row)[:24]
                    rows.append(row)
    random.Random(seed).shuffle(rows)
    return [{**row, 'order': i + 1} for i, row in enumerate(rows)]
