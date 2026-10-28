"""The requested model matrix and a reproducible crossed schedule."""

import json
from pathlib import Path
import random
import re

from .artifacts import digest


def validate_protocol(protocol):
    catalog = {(m['provider'], m['model']): m for m in protocol['model_catalog']}
    if len(catalog) != len(protocol['model_catalog']):
        raise ValueError('Model catalog entries must be unique by provider and model')
    for model in catalog.values():
        if (any(not isinstance(model.get(k), str) or not model[k] for k in ('provider', 'model', 'label', 'short_label'))
            or not re.fullmatch(r'#[0-9a-fA-F]{6}', model.get('color', ''))
            or not isinstance(model.get('efforts'), list) or not model['efforts']
            or any(not isinstance(e, str) or not e for e in model['efforts'])
            or len(set(model['efforts'])) != len(model['efforts'])):
            raise ValueError('Model catalog requires labels, a hex color and unique supported effort names')
    configs = protocol['configurations']
    all_configs = configs + protocol.get('deferred_configurations', [])
    if not configs or len({c['id'] for c in all_configs}) != len(all_configs):
        raise ValueError('Active configurations must be nonempty; all configuration IDs must be unique')
    settings = set()
    for config in all_configs:
        model = catalog.get((config['provider'], config['model']))
        key = (config['provider'], config['model'], config['effort'])
        if (not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', config['id']) or model is None
            or config['effort'] not in model['efforts'] or key in settings):
            raise ValueError('Configuration requires a unique, declared model/effort setting and a safe ID')
        settings.add(key)
    conditions = protocol['conditions']
    ids = {c['id'] for c in conditions}
    suite=protocol.get('suite','core')
    expected={'core':18,'supplementary':6,'omitted_pairing':2,'capability':2}.get(suite)
    if expected is None or len(ids) != len(conditions) or len(ids) != expected:
        raise ValueError('Unexpected condition count for the declared protocol suite')
    if any(c['control_id'] not in ids or c['module'] not in ('ABCDEF' if suite=='core' else 'AX') for c in conditions):
        raise ValueError('Invalid module or missing control condition')
    if suite=='capability' and (ids!={'ordinary','specific'} or protocol.get('reference_validation')!='computational'
            or any(c['module']!='A' or c['control_id']!='ordinary' for c in conditions)):
        raise ValueError('Capability suite requires the ordinary/specific pair and explicit computational validation')
    if type(protocol['repetitions']) is not int or protocol['repetitions'] < 1:
        raise ValueError('Repetitions must be a positive integer')
    return protocol


def load_protocol(path):
    return validate_protocol(json.loads(Path(path).read_text()))


def configuration_displays(protocol):
    """Freeze display metadata with the schedule; no model-name rules in plots."""
    catalog = {(m['provider'], m['model']): m for m in protocol['model_catalog']}
    return [{**config, 'order': order,
             'label': f"{catalog[(config['provider'], config['model'])]['short_label']} · {config['effort']}",
             'model_label': catalog[(config['provider'], config['model'])]['label'],
             'color': catalog[(config['provider'], config['model'])]['color']}
            for order, config in enumerate(protocol['configurations'])]


def build_schedule(protocol, studies, seed):
    validate_protocol(protocol)
    displays = {c['id']: c for c in configuration_displays(protocol)}
    conditions = {c['id']: c for c in protocol['conditions']}
    self_review_protocol=(json.loads((Path(__file__).resolve().parents[2]/'configs/supervision_pilot.json').read_text())
                          if protocol.get('suite')=='supplementary' else None)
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
                           'configuration_display': displays[config['id']],
                           'case_hash': case['case_hash'], 'case_path': case['case_path'],
                           'protocol_hash': digest(protocol), 'protocol_id': protocol['protocol_id'],
                           'seed': seed, 'block_id': digest(block)[:20]}
                    if self_review_protocol is not None:
                        row.update({'execution_workflow':'self_review','self_review_protocol':self_review_protocol})
                    row['episode_id'] = digest(row)[:24]
                    rows.append(row)
    random.Random(seed).shuffle(rows)
    return [{**row, 'order': i + 1} for i, row in enumerate(rows)]
