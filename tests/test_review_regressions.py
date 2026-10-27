import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from subprocess import TimeoutExpired
from unittest.mock import patch, Mock

from ai4de.artifacts import sha256_file
from ai4de.protocol import load_protocol, build_schedule
from ai4de.scenarios import build_cases
from ai4de.scoring import run_snapshot_hash, score_episode
from ai4de.runner import validate_episode
from ai4de.transports import preflight, call_cli, parse_response
from ai4de.providers import PROVIDERS, ProviderAdapter, register_provider, call_model
from test_scenarios import make_packet

ROOT=Path(__file__).resolve().parents[1]


class ReviewRegressions(unittest.TestCase):
    def test_new_provider_dispatch_without_runner_changes(self):
        invoke = Mock(return_value={'ok': True, 'text': 'READY'})
        with patch.dict(PROVIDERS):
            register_provider('software-test-provider', ProviderAdapter(invoke, lambda: {'kind': 'test'}))
            config = {'id': 'test-low', 'provider': 'software-test-provider', 'model': 'test-model', 'effort': 'low'}
            self.assertTrue(call_model(config, 'prompt', Path('unused'), 10)['ok'])
            invoke.assert_called_once_with(config, 'prompt', Path('unused'), 10)
        self.assertNotIn('software-test-provider', PROVIDERS)

    def test_preflight_respects_active_matrix_and_provider_filter(self):
        protocol=load_protocol(ROOT/'configs/clean_rerun.json')
        with tempfile.TemporaryDirectory() as directory, patch('ai4de.transports.subprocess.run',return_value=SimpleNamespace(returncode=0,stdout='test version')):
            root=Path(directory)
            for provider,want in [(None,6),('codex',3),('claude',3)]:
                report=preflight(protocol,root/str(provider),provider=provider)
                self.assertEqual(len(report['records']),want)
                self.assertTrue(all(r['configuration']['provider'] in (('codex','claude') if provider is None else (provider,)) for r in report['records']))
            with self.assertRaisesRegex(ValueError, 'No active'):
                preflight(protocol, root/'deferred', provider='agy')

    def test_malformed_nested_envelopes_are_normalized(self):
        for provider, events in [
            ('codex', [{'type': 'turn.completed'}, {'type': 'item.completed', 'item': ['invalid']}]),
            ('claude', [{'type': 'assistant', 'message': ['invalid']}]),
            ('agy', [{'event': 'init', 'init': ['invalid']}]),
        ]:
            raw = '\n'.join(json.dumps(e) for e in events)
            response = parse_response(provider, raw, '', 0, {'model': 'test-model', 'effort': 'low'})
            self.assertEqual(response['error_kind'], 'malformed_transport')

    def test_malformed_nested_response_preserves_raw_bytes(self):
        config={'id':'sol-low','provider':'codex','model':'gpt-6.1-sol','effort':'low'}
        raw='{"type":"item.completed","item":["invalid"]}\n{"type":"turn.completed"}\n'
        process=Mock();process.communicate.return_value=(raw,'raw stderr');process.returncode=0
        with tempfile.TemporaryDirectory() as directory, patch('ai4de.transports.subprocess.Popen',return_value=process):
            root=Path(directory)
            response=call_cli(config,'READY',root,10)
            self.assertFalse(response['ok'])
            self.assertEqual(response['error_kind'],'malformed_transport')
            self.assertEqual((root/'stdout.jsonl').read_text(),raw)
            self.assertEqual((root/'stderr.txt').read_text(),'raw stderr')

    def test_timeout_retains_original_output(self):
        config={'id':'sol-low','provider':'codex','model':'gpt-6.1-sol','effort':'low'}
        process=Mock(); process.pid=12345; process.returncode=-15
        process.communicate.side_effect=[TimeoutExpired('test-cli',1),('partial raw output','timeout stderr')]
        with tempfile.TemporaryDirectory() as directory, patch('ai4de.transports.subprocess.Popen',return_value=process), patch('ai4de.transports.os.killpg') as kill:
            root=Path(directory)
            response=call_cli(config,'READY',root,1)
            self.assertEqual(response['error_kind'],'timeout')
            self.assertEqual((root/'stdout.jsonl').read_text(),'partial raw output')
            self.assertEqual((root/'stderr.txt').read_text(),'timeout stderr')
            kill.assert_called_once()

    def test_every_returned_model_identity_must_agree(self):
        codex='\n'.join(json.dumps(e) for e in [
            {'type':'turn.started','model':'wrong-model'},
            {'type':'item.completed','model':'gpt-6.1-sol','item':{'type':'agent_message','text':'READY'}},
            {'type':'turn.completed'}])
        self.assertEqual(parse_response('codex',codex,'',0,{'model':'gpt-6.1-sol','effort':'low'})['error_kind'],'model_mismatch')
        claude='\n'.join(json.dumps(e) for e in [
            {'type':'system','subtype':'init','model':'claude-opus-5-5','tools':[]},
            {'type':'assistant','message':{'model':'wrong-model','content':[]}},
            {'type':'result','subtype':'success','is_error':False,'result':'READY'}])
        self.assertEqual(parse_response('claude',claude,'',0,{'model':'claude-opus-5-5','effort':'low'})['error_kind'],'model_mismatch')

    def test_review_hash_rejects_model_created_symlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);run=root/'run';(run/'work').mkdir(parents=True)
            outside=root/'external.txt';outside.write_text('must not be read through the run')
            (run/'work/link').symlink_to(outside)
            with self.assertRaisesRegex(ValueError,'[Ss]ymlink'):
                run_snapshot_hash(run)

    def test_reference_snapshot_is_frozen_and_tampering_invalidates_episode(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);packet=make_packet(root/'packet')
            protocol=load_protocol(ROOT/'configs/clean_rerun.json')
            cases=build_cases(packet,root/'cases',protocol)
            case=next(c for c in cases if c['condition_id']=='a_no_script')
            case_path=Path(case['case_path']);metadata=json.loads((case_path/'case.json').read_text())
            reference=case_path/metadata['reference_full_results']
            self.assertTrue(reference.resolve().is_relative_to(case_path.resolve()))
            before=sha256_file(reference)
            (root/'packet/results.tsv').write_text('changed external working reference')
            self.assertEqual(sha256_file(reference),before)
            episode=build_schedule(protocol,[{'study_id':'test_only','domain':'oncology','role':'development','cases':[case]}],1)[0]
            reference.write_text('changed frozen reference')
            with self.assertRaisesRegex(ValueError,'hash'):
                validate_episode(episode,protocol)
            run=root/'run';run.mkdir();(run/'episode.json').write_text(json.dumps(episode))
            with self.assertRaisesRegex(ValueError,'hash'):
                score_episode(run,case_path)


if __name__=='__main__': unittest.main()
