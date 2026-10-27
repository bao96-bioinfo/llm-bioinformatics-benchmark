import json
from pathlib import Path
import tempfile
import unittest

from ai4de.artifacts import tree_hash
from ai4de.protocol import load_protocol, build_schedule
from ai4de.scenarios import build_cases
from ai4de.tools import TaskTools
from ai4de.transports import build_command, encode_input, parse_response
from ai4de.runner import validate_action, validate_episode
from test_scenarios import make_packet

ROOT = Path(__file__).resolve().parents[1]


class TransportTests(unittest.TestCase):
    def test_agy_input_matches_observed_event_protocol(self):
        payload=json.loads(encode_input('agy', 'Reply READY'))
        self.assertEqual(payload, {'event':'user','message':{'content':'Reply READY'}})

    def test_claude_zero_exit_error_is_not_success(self):
        response = parse_response('claude', json.dumps({'type': 'result', 'is_error': True, 'result': 'Not logged in'}), '', 0, {'model': 'claude-opus-5-5', 'effort': 'low'})
        self.assertFalse(response['ok'])
        self.assertEqual(response['error_kind'], 'provider_error')

    def test_agy_model_and_native_tools_are_verified(self):
        requested = {'model': 'gemini-4-argon', 'effort': 'high'}
        init = {'event': 'init', 'init': {'tools': [], 'model': 'gemini-4-argon', 'agent': 'ai4de-response-only', 'effort': 'high'}}
        result = {'event': 'result', 'result': {'status': 'SUCCESS', 'response': 'READY'}}
        encode = lambda: '\n'.join(json.dumps(e) for e in (init, result))
        self.assertTrue(parse_response('agy', encode(), '', 0, requested)['ok'])
        init['init']['tools'] = ['read_file']
        self.assertEqual(parse_response('agy', encode(), '', 0, requested)['error_kind'], 'native_tools_available')
        init['init']['tools'] = []
        init['init']['model'] = 'another-model'
        self.assertEqual(parse_response('agy', encode(), '', 0, requested)['error_kind'], 'model_mismatch')
        init['init']['model'] = requested['model']
        tool_event = {'event': 'step_update', 'step_update': {'step_type': 'tool_call', 'tool_name': 'shell'}}
        self.assertFalse(parse_response('agy', encode() + '\n' + json.dumps(tool_event), '', 0, requested)['ok'])

    def test_codex_errors_unknown_output_and_command_effort(self):
        requested = {'provider': 'codex', 'model': 'gpt-6.1-sol', 'effort': 'xhigh'}
        self.assertFalse(parse_response('codex', 'garbled', '', 0, requested)['ok'])
        self.assertFalse(parse_response('codex', '', 'startup denied', 1, requested)['ok'])
        payload = '\n'.join(json.dumps(v) for v in [
            {'type': 'item.completed', 'item': {'type': 'agent_message', 'text': 'READY'}},
            {'type': 'turn.completed', 'usage': {'input_tokens': 2, 'output_tokens': 1}},
        ])
        parsed = parse_response('codex', payload, '', 0, requested)
        self.assertTrue(parsed['ok'])
        self.assertFalse(parsed['model_verified'])
        command = build_command(requested, Path('/tmp/test-only'), 10)
        self.assertIn('model_reasoning_effort="xhigh"', command)
        argon = {'provider': 'agy', 'model': 'gemini-4-argon', 'effort': 'high'}
        command = build_command(argon, Path('/tmp/test-only'), 10)
        self.assertEqual(command[command.index('--effort') + 1], 'high')
        self.assertEqual(Path(command[0]).name, 'agy')


class ToolTests(unittest.TestCase):
    def test_traversal_symlink_and_host_execution_are_denied(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inputs, work = root / 'input', root / 'work'
            inputs.mkdir(); work.mkdir()
            (root / 'hidden.txt').write_text('hidden reference')
            (inputs / 'link').symlink_to(root / 'hidden.txt')
            tools = TaskTools(inputs, work, {})
            for path in ('../hidden.txt', 'input/../hidden.txt', 'input/link', '/etc/passwd'):
                with self.assertRaises(ValueError):
                    tools.dispatch({'action': 'read_file', 'path': path})
            with self.assertRaises(ValueError):
                tools.dispatch({'action': 'write_file', 'path': 'input/change', 'content': 'x'})
            tools.dispatch({'action': 'write_file', 'path': 'work/script.R', 'content': 'print(1)'})
            with self.assertRaisesRegex(ValueError, 'digest'):
                tools.dispatch({'action': 'run_code', 'path': 'work/script.R'})

    def test_file_search_and_pagination(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); (root/'input').mkdir(); (root/'work').mkdir()
            (root/'input/results.tsv').write_text('feature_id\tvalue\nG1\t1\nG2\t2\nG3\t3\n')
            tools = TaskTools(root/'input', root/'work', {})
            result = tools.dispatch({'action':'read_file','path':'input/results.tsv','contains':'G2'})
            self.assertIn('G2\t2', result['text'])
            self.assertNotIn('G1\t1', result['text'])
            result = tools.dispatch({'action':'read_file','path':'input/results.tsv','limit':2})
            self.assertEqual(result['next_offset'], 2)


class EpisodeTests(unittest.TestCase):
    def test_action_parser_never_repairs_immutable_first_output(self):
        with self.assertRaises(ValueError):
            validate_action('```json\n{"action":"finish"}\n```')
        with self.assertRaises(ValueError):
            validate_action('{"action":"run_code","path":"work/a.R","args":"shell string"}')
        self.assertEqual(validate_action('{"action":"list_files"}')['action'], 'list_files')

    def test_case_tampering_and_fixture_scientific_exclusion(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            packet = make_packet(root/'packet')
            protocol = load_protocol(ROOT/'configs/clean_rerun.json')
            cases = build_cases(packet, root/'cases', protocol)
            episode = build_schedule(protocol, [{'study_id':'test_only','domain':'oncology','role':'development','cases':cases}], 1)[0]
            with self.assertRaisesRegex(ValueError, 'fixture'):
                validate_episode(episode, protocol)
            (Path(episode['case_path'])/'prompt.txt').write_text('changed')
            with self.assertRaisesRegex(ValueError, 'hash'):
                validate_episode(episode, protocol)


if __name__ == '__main__':
    unittest.main()
