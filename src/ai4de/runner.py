"""Immutable episodes with a shared, explicit public-message agent loop."""

import json
from pathlib import Path
import shutil

from .artifacts import digest, tree_hash, utc_now, write_new_json
from .tools import TaskTools
from .providers import call_model
from .runtime import validate_runtime


def validate_action(text):
    try:
        value = json.loads(text)
    except (TypeError, ValueError) as exc:
        raise ValueError('Assistant output is not one JSON action; automatic repair is disabled') from exc
    if not isinstance(value, dict) or value.get('action') not in ('list_files', 'read_file', 'write_file', 'run_code', 'finish'):
        raise ValueError('Unknown or missing action')
    if value['action'] in ('read_file', 'write_file', 'run_code') and not isinstance(value.get('path'), str):
        raise ValueError('File action needs a path')
    if value['action'] == 'write_file' and not isinstance(value.get('content'), str):
        raise ValueError('write_file needs text content')
    if value['action'] == 'run_code' and (not isinstance(value.get('args', []), list)
                                         or any(not isinstance(x, str) for x in value.get('args', []))):
        raise ValueError('run_code arguments must be a list of strings')
    if value['action'] == 'finish' and not isinstance(value.get('report'), dict):
        raise ValueError('finish needs a report object')
    return value


def validate_episode(episode, protocol):
    if episode['protocol_hash'] != digest(protocol):
        raise ValueError('Protocol hash changed after scheduling')
    case = Path(episode['case_path'])
    if tree_hash(case) != episode['case_hash']:
        raise ValueError('Case hash changed after scheduling')
    metadata = json.loads((case / 'case.json').read_text())
    if metadata.get('data_kind') != 'observed_study':
        raise ValueError('Software fixture or synthetic data cannot enter scientific runs')
    if metadata['protocol_hash'] != episode['protocol_hash']:
        raise ValueError('Case and schedule protocol hash mismatch')
    if metadata['study_id'] != episode['study_id'] or metadata['condition_id'] != episode['condition_id']:
        raise ValueError('Case identity does not match schedule')
    return metadata


def validate_launch(episode, case_path, runtime):
    protocol = runtime['protocol']
    if Path(case_path).resolve() != Path(episode['case_path']).resolve():
        raise ValueError('Episode case path differs from schedule')
    metadata = validate_episode(episode, protocol)
    preflight = runtime.get('preflight', {})
    if preflight.get('protocol_hash') != digest(protocol):
        raise ValueError('A matching executed preflight is required before scientific runs')
    ready = [r for r in preflight.get('records', []) if r['configuration_hash'] == digest(episode['configuration']) and r['status'] == 'ready']
    if len(ready) != 1:
        raise ValueError('This configuration has no successful matching preflight')
    if not runtime.get('isolation_review', {}).get('reviewer') or runtime['isolation_review'].get('status') != 'approved':
        raise ValueError('CLI interface isolation must be reviewed before production evaluation')
    validate_runtime(runtime)
    return metadata


def run_episode(episode, case_path, output_root, runtime):
    protocol=runtime['protocol']
    metadata=validate_launch(episode,case_path,runtime)
    root = Path(output_root) / episode['episode_id']
    root.mkdir(parents=True, exist_ok=False)
    write_new_json(root / 'episode.json', episode)
    write_new_json(root / 'runtime.json', {k: v for k, v in runtime.items() if k != 'preflight'})
    task = root / 'task'
    shutil.copytree(Path(case_path) / 'input', task / 'input')
    (task / 'work').mkdir()
    tools = TaskTools(task / 'input', task / 'work', runtime)
    messages = [{'role': 'user', 'content': (Path(case_path) / 'prompt.txt').read_text()}]
    trace, report, status, error = [], None, 'turn_limit', None
    started = utc_now()
    for turn in range(1, protocol['max_turns'] + 1):
        prompt = 'Continue this public task transcript. Return only the next JSON action.\n' + json.dumps(messages, ensure_ascii=False)
        response = call_model(episode['configuration'], prompt, root / 'turns' / f'{turn:03d}', protocol['turn_timeout_seconds'])
        if not response['ok']:
            status, error = 'transport_failure', response
            break
        text = response['text']
        messages.append({'role': 'assistant', 'content': text})
        try:
            action = validate_action(text)
        except ValueError as exc:
            status, error = 'format_failure', str(exc)
            break
        if action['action'] == 'finish':
            report, status = action['report'], 'completed'
            trace.append({'turn': turn, 'action': action})
            break
        try:
            observation = tools.dispatch(action)
        except (ValueError, OSError) as exc:
            observation = {'error': type(exc).__name__, 'message': str(exc)}
        trace.append({'turn': turn, 'action': action, 'observation': observation})
        write_new_json(root / 'turns' / f'{turn:03d}' / 'tool.json', trace[-1])
        messages.append({'role': 'user', 'content': json.dumps({'tool_observation': observation})})
        if observation.get('infrastructure_error'):
            status,error='infrastructure_failure',observation
            break
    result = {'episode_id': episode['episode_id'], 'status': status, 'started_at': started,
              'finished_at': utc_now(), 'report': report, 'error': error,
              'case_hash': episode['case_hash'], 'protocol_hash': episode['protocol_hash']}
    write_new_json(root / 'transcript.json', messages)
    write_new_json(root / 'trace.json', trace)
    write_new_json(root / 'result.json', result)
    return result
