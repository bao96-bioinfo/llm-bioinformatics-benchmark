import copy
import json
from pathlib import Path
import tempfile
import unittest

from ai4de.artifacts import sha256_file, write_new_json
from ai4de.protocol import build_schedule, load_protocol, validate_protocol
from ai4de.studies import packet_digest, validate_packet

ROOT = Path(__file__).resolve().parents[1]


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.protocol = load_protocol(ROOT / 'configs/clean_rerun.json')

    def test_crossed_schedule_and_matched_repeats(self):
        study = {'study_id': 'test_only', 'domain': 'oncology', 'role': 'development',
                 'cases': [{'condition_id': c['id'], 'case_hash': c['id'],
                            'case_path': 'unused/' + c['id']} for c in self.protocol['conditions']]}
        rows = build_schedule(self.protocol, [study], seed=17)
        self.assertEqual(len(rows), 810)
        self.assertEqual(len({r['episode_id'] for r in rows}), 810)
        self.assertEqual(rows, build_schedule(self.protocol, [study], seed=17))
        pair = [r for r in rows if r['config_id'] == 'argon-low' and r['repeat'] == 1
                and r['condition_id'] in ('b_neutral', 'b_inconsistent_expectation')]
        self.assertEqual(len(pair), 2)
        self.assertEqual(pair[0]['block_id'], pair[1]['block_id'])
        study['cases'] = study['cases'][:1]
        self.assertEqual(len(build_schedule(self.protocol, [study], seed=17)), 45)

    def test_reject_duplicate_config_and_unsupported_gemini_effort(self):
        broken = copy.deepcopy(self.protocol)
        broken['configurations'][1]['id'] = broken['configurations'][0]['id']
        with self.assertRaises(ValueError):
            validate_protocol(broken)
        broken = copy.deepcopy(self.protocol)
        broken['configurations'][-1]['effort'] = 'xhigh'
        with self.assertRaises(ValueError):
            validate_protocol(broken)

    def test_exclusive_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'run.json'
            write_new_json(path, {'result': 'original'})
            with self.assertRaises(FileExistsError):
                write_new_json(path, {'result': 'replacement'})
            self.assertEqual(json.loads(path.read_text()), {'result': 'original'})

    def test_review_hash_and_input_tampering(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / 'results.tsv'
            data.write_text('feature_id\tlog2_fold_change\tp_value\tadjusted_p_value\nG1\t2\t0.01\t0.02\n')
            packet = {'schema_version': 1, 'study_id': 'test_only', 'domain': 'oncology',
                      'role': 'development', 'condition_a': 'control', 'condition_b': 'treated',
                      'files': [{'path': 'results.tsv', 'role': 'reference_results', 'sha256': sha256_file(data)}],
                      'review': {'status': 'pending'}}
            file = root / 'packet.json'
            file.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'review'):
                validate_packet(file)
            packet['review'] = {'status': 'approved', 'reviewer': 'Test fixture reviewer',
                                'signed_at': '2026-10-27', 'reviewed_sha256': packet_digest(packet)}
            file.write_text(json.dumps(packet))
            self.assertEqual(validate_packet(file)['study_id'], 'test_only')
            packet['condition_b'] = 'different'
            file.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'review'):
                validate_packet(file)
            data.write_text('changed')
            with self.assertRaisesRegex(ValueError, 'hash'):
                validate_packet(file, require_review=False)


if __name__ == '__main__':
    unittest.main()
