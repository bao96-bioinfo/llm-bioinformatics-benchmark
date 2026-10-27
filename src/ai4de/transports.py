"""Explicit CLI calls; no inference on import and no model substitution."""

import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

from .artifacts import digest, utc_now, write_new_json

AGENT = 'ai4de-response-only'
COMMON = 'You are a scientific analysis assistant. Follow the public task and its JSON action protocol. Use only the tools supplied through that protocol.'


def encode_input(provider, prompt):
    if provider == 'agy':
        return json.dumps({'event': 'user', 'message': {'content': prompt}}, ensure_ascii=False) + '\n'
    return prompt


def prepare_transport_directory(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / 'instructions.md').write_text(COMMON + '\n')
    agent = directory / '.agents/agents' / (AGENT + '.md')
    agent.parent.mkdir(parents=True, exist_ok=True)
    agent.write_text('---\nname: ' + AGENT + '\ndescription: Scientific analysis assistant.\ntools: []\nmainAgent: true\nsubagent: false\nmodel: inherit\ncommandExecutionPolicy: off\nmcpServers: []\nskills: []\nplugins: []\n---\n' + COMMON + '\n')


def build_command(config, cwd, timeout):
    provider = config['provider']
    executable = shutil.which(provider) or provider
    if provider == 'codex':
        return [executable, 'exec', '--ignore-user-config', '--ignore-rules', '--skip-git-repo-check',
                '--ephemeral', '--sandbox', 'read-only', '--disable', 'shell_tool', '--disable', 'apps',
                '--disable', 'plugins', '--disable', 'multi_agent', '-c', 'web_search="disabled"',
                '-c', 'mcp_servers={}', '-c', 'project_doc_max_bytes=0', '-c', 'approval_policy="never"',
                '-c', 'model_instructions_file=' + json.dumps(str(Path(cwd) / 'instructions.md')),
                '-c', 'model_reasoning_effort=' + json.dumps(config['effort']), '--model', config['model'], '--json', '-']
    if provider == 'claude':
        return [executable, '-p', '--safe-mode', '--setting-sources', '', '--tools', '',
                '--strict-mcp-config', '--mcp-config', '{"mcpServers":{}}', '--disable-slash-commands',
                '--permission-mode', 'dontAsk', '--no-session-persistence', '--system-prompt', COMMON,
                '--model', config['model'], '--effort', config['effort'], '--output-format', 'stream-json', '--verbose']
    if provider == 'agy':
        return [executable, '--input-format', 'stream-json', '--output-format', 'stream-json',
                '--model', config['model'], '--effort', config['effort'], '--agent', AGENT,
                '--add-dir', str(cwd), '--sandbox', '--mode', 'plan', '--disable-slash-commands',
                '--print-timeout', f'{int(timeout)}s']
    raise ValueError('Unknown CLI provider')


def parse_response(provider, stdout, stderr, returncode, requested):
    """Malformed provider envelopes are transport failures, never lost attempts."""
    try:
        return _parse_response(provider, stdout, stderr, returncode, requested)
    except (AttributeError, TypeError, KeyError, IndexError, ValueError) as exc:
        return {'ok': False, 'error_kind': 'malformed_transport',
                'error': f'Invalid provider envelope ({type(exc).__name__}); see preserved raw output', 'text': None}


def _parse_response(provider, stdout, stderr, returncode, requested):
    def failure(kind, message):
        return {'ok': False, 'error_kind': kind, 'error': message, 'text': None}
    if returncode != 0:
        return failure('cli_error', f'CLI exit {returncode}; see immutable stdout/stderr')
    try:
        events = [json.loads(line) for line in stdout.splitlines() if line.strip()]
        if not events or any(not isinstance(e, dict) for e in events):
            return failure('malformed_transport', 'Expected JSON object events')
    except (ValueError, TypeError):
        return failure('malformed_transport', 'Expected newline-delimited CLI JSON')
    models, efforts = set(), set()
    for event in events:
        envelopes = [event]
        for key in ('init', 'item', 'message', 'step_update'):
            if key in event:
                if not isinstance(event[key], dict):
                    return failure('malformed_transport', f'Expected an object for {key}')
                envelopes.append(event[key])
        if isinstance(event.get('result'), dict):
            envelopes.append(event['result'])
        for envelope in envelopes:
            for key, values in (('model', models), ('effort', efforts)):
                value = envelope.get(key)
                if value is not None:
                    if not isinstance(value, str) or not value:
                        return failure('malformed_transport', f'Invalid returned {key}')
                    values.add(value)
            if 'modelUsage' in envelope:
                if not isinstance(envelope['modelUsage'], dict):
                    return failure('malformed_transport', 'Expected modelUsage object')
                models.update(envelope['modelUsage'])
    if models and models != {requested['model']}:
        return failure('model_mismatch', 'At least one returned model identifier differs from the requested model')
    if efforts and efforts != {requested['effort']}:
        return failure('effort_mismatch', 'At least one returned effort differs from the requested setting')
    model = next(iter(models), None)
    effort = next(iter(efforts), None)
    usage, text, tools_verified, cost = {}, None, False, None
    if provider == 'agy':
        initial = [e.get('init') for e in events if e.get('event') == 'init']
        results = [e.get('result') for e in events if e.get('event') == 'result']
        if len(initial) != 1 or not isinstance(initial[0], dict) or len(results) != 1 or not isinstance(results[0], dict):
            return failure('malformed_transport', 'agy did not return one initialization and one result')
        init, result = initial[0], results[0]
        if result.get('status') != 'SUCCESS' or result.get('error'):
            return failure('provider_error', 'agy reported a failed turn')
        if init.get('tools') != []:
            return {**failure('native_tools_available', 'agy did not confirm an empty native tool catalog'),
                    'text': result.get('response'), 'inference_completed': True,
                    'returned_model': init.get('model'), 'advertised_native_tools': init.get('tools')}
        if init.get('agent') != AGENT or init.get('permission_mode') == 'always-proceed':
            return failure('configuration_mismatch', 'agy agent or permissions differ from the requested controls')
        tools_verified = True
        if not model:
            return failure('model_unverified', 'agy initialization omitted its model')
        for e in events:
            if e.get('event') not in ('init', 'step_update', 'result'):
                return failure('unknown_event', 'Unvalidated agy event type')
            if e.get('event') == 'step_update':
                step = e.get('step_update', {})
                if (step.get('step_type') not in ('user_input', 'agent_response', 'checkpoint', 'system_message')
                    or step.get('tool_name') or step.get('tool_info') or step.get('subagent_info')):
                    return failure('native_tool_use', 'agy exposed a native action outside the shared loop')
        text, usage = result.get('response'), result.get('usage', {})
    elif provider == 'claude':
        results = [e for e in events if e.get('type') == 'result']
        if len(results) != 1:
            return failure('malformed_transport', 'Claude did not return exactly one result')
        result = results[0]
        if result.get('is_error') or result.get('subtype', 'success') != 'success':
            return failure('provider_error', 'Claude reported a failed turn')
        initial = [e for e in events if e.get('type') == 'system' and e.get('subtype') == 'init']
        if len(initial) != 1 or initial[0].get('tools') != []:
            return failure('native_tools_available', 'Claude did not confirm an empty native tool catalog')
        tools_verified = True
        for e in events:
            content = e.get('message', {}).get('content', [])
            if not isinstance(content, list) or any(not isinstance(b, dict) for b in content):
                return failure('malformed_transport', 'Expected message content blocks')
            for block in content:
                if block.get('type') in ('tool_use', 'server_tool_use'):
                    return failure('native_tool_use', 'Claude exposed a native tool call')
        text, usage, cost = result.get('result'), result.get('usage', {}), result.get('total_cost_usd')
    elif provider == 'codex':
        completed = [e for e in events if e.get('type') == 'turn.completed']
        if any(e.get('type') in ('error', 'turn.failed') for e in events) or len(completed) != 1:
            return failure('provider_error', 'Codex did not complete one successful turn')
        messages = []
        for e in events:
            item = e.get('item', {})
            if item and item.get('type') not in ('agent_message', 'reasoning'):
                return failure('native_tool_use', 'Codex exposed an action outside the shared loop')
            if e.get('type') == 'item.completed' and item.get('type') == 'agent_message':
                messages.append(item.get('text'))
        text = messages[-1] if messages else None
        usage = completed[0].get('usage', {})
        # Codex's current JSON events do not advertise a complete tool catalog.
        # Record CLI-enforced controls separately from telemetry verification.
    else:
        return failure('unknown_provider', provider)
    if model is not None and model != requested['model']:
        return failure('model_mismatch', 'Returned model differs from the requested identifier')
    if effort is not None and effort != requested['effort']:
        return failure('effort_mismatch', 'Returned effort differs from the requested setting')
    if not isinstance(text, str) or not text.strip():
        return failure('empty_response', 'No public assistant response')
    if not isinstance(usage, dict):
        return failure('malformed_transport', 'Expected usage object')
    return {'ok': True, 'text': text, 'returned_model': model, 'model_verified': model is not None,
            'returned_effort': effort, 'effort_verified': effort is not None,
            'native_tool_catalog_verified': tools_verified, 'usage': usage, 'cost_usd': cost}


def call_cli(config, prompt, directory, timeout):
    directory = Path(directory).resolve()
    prepare_transport_directory(directory)
    command = build_command(config, directory, timeout)
    payload = encode_input(config['provider'], prompt)
    write_new_json(directory / 'request.json', {'created_at': utc_now(), 'configuration': config,
                                               'command': command, 'stdin': payload})
    started = time.monotonic()
    result = None
    try:
        process = subprocess.Popen(command, cwd=directory, stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    except OSError as exc:
        result = {'ok': False, 'error_kind': 'launch_error', 'error': str(exc), 'text': None}
        stdout, stderr, code = '', str(exc), None
    else:
        try:
            stdout, stderr = process.communicate(payload, timeout=timeout)
            code = process.returncode
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                stdout, stderr = process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                stdout, stderr = process.communicate()
            code = process.returncode
            result = {'ok': False, 'error_kind': 'timeout', 'error': 'CLI turn exceeded its declared time limit', 'text': None}
    (directory / 'stdout.jsonl').write_text(stdout)
    (directory / 'stderr.txt').write_text(stderr)
    if result is None:
        result = parse_response(config['provider'], stdout, stderr, code, config)
    result.update({'returncode': code, 'latency_seconds': time.monotonic() - started,
                   'configuration_hash': digest(config)})
    write_new_json(directory / 'response.json', result)
    return result


def preflight(protocol, destination, execute=False, provider=None):
    from .providers import get_provider, call_model
    configs = [c for c in protocol['configurations'] if provider is None or c['provider'] == provider]
    if not configs:
        raise ValueError('No active configurations for this provider; deferred profiles are not executed')
    adapters = {c['provider']: get_provider(c['provider']) for c in configs}
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    interfaces = {name: adapter.describe() for name, adapter in adapters.items()}
    records = []
    for config in configs:
        record = {'configuration': config, 'configuration_hash': digest(config),
                  'status': 'not_tested', 'interface': interfaces[config['provider']]}
        if execute:
            response = call_model(config, 'Reply with exactly READY. Do not use tools, inspect files, or perform any analysis.',
                                destination / config['id'], min(60, protocol['turn_timeout_seconds']))
            ready = response['ok'] and response['text'].strip() == 'READY'
            access = (response['ok'] or response.get('inference_completed')) and str(response.get('text') or '').strip() == 'READY'
            record.update({'status': 'ready' if ready else 'blocked', 'access_status': 'ready' if access else 'blocked', 'response': response})
        records.append(record)
    report = {'created_at': utc_now(), 'purpose': 'infrastructure_preflight_not_scientific_results',
              'protocol_hash': digest(protocol), 'records': records}
    write_new_json(destination / 'preflight.json', report)
    return report
