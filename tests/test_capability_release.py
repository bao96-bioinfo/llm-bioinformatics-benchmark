import importlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai4de.artifacts import sha256_file
from ai4de.capability_analysis import summarize_capability
from test_capability_analysis import records
from test_capability_cases import capability_protocol, computational_packet, rehash, record_fixture_fit

ROOT = Path(__file__).resolve().parents[1]


class CapabilityReleaseTests(unittest.TestCase):
    def module(self):
        try:
            return importlib.import_module('ai4de.capability_release')
        except ModuleNotFoundError:
            self.fail('Missing capability release orchestration')

    def prepare(self, root):
        packet = computational_packet(root/'packet')
        # Isolated synthetic fixture, representing observed input only for launch-boundary tests.
        doc = json.loads(packet.read_text()); doc['data_kind'] = 'observed_study'
        packet.write_text(json.dumps(doc)); rehash(packet); record_fixture_fit(packet)
        protocol = capability_protocol(); protocol['repetitions'] = 1
        p = root/'protocol.json'; p.write_text(json.dumps(protocol))
        registry = root/'registry.json'
        registry.write_text(json.dumps({'studies': [{'study_id': doc['study_id'], 'candidate_packet': str(packet)}]}))
        batch = root/'batch'
        self.module().prepare_release(batch, registry, p, ROOT)
        return batch

    def test_release_dispatch_preservation_and_tamper_detection(self):
        mod = self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); batch = self.prepare(root)
            release = mod.load_release(batch)
            self.assertEqual(len(release['schedule']), 12)
            self.assertEqual(len(release['manifest']['references']), 1)
            runs = root/'runs'
            with patch('ai4de.capability_release.preflight') as pre, patch('ai4de.capability_release.run_episode') as run:
                report = mod.run_release(batch, root/'missing-runtime', runs)
                self.assertEqual(report['pending'], 12)
                pre.assert_not_called(); run.assert_not_called(); self.assertFalse(runs.exists())
            case = Path(release['schedule'][0]['case_path'])
            (case/'input/samples.tsv').write_text('altered')
            with self.assertRaisesRegex(ValueError, 'changed|hash'):
                mod.load_release(batch)

    def test_existing_attempt_is_never_overwritten_and_outage_stops_batch(self):
        mod = self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); batch = self.prepare(root); release = mod.load_release(batch)
            runs = root/'runs'; existing = runs/release['schedule'][0]['episode_id']
            existing.mkdir(parents=True); (existing/'marker').write_text('preserve interrupted attempt')
            runtime = root/'runtime.json'; runtime.write_text('{}')
            ready = {'records': [{'status': 'ready'}]}
            with patch('ai4de.capability_release.load_verified_runtime', return_value={}), \
                 patch('ai4de.capability_release.preflight', return_value=ready), \
                 patch('ai4de.capability_release.validate_launch'), \
                 patch('ai4de.capability_release.run_episode', return_value={'status': 'transport_failure'}) as launch:
                report = mod.run_release(batch, runtime, runs, execute=True)
            self.assertEqual(launch.call_count, 1)
            self.assertNotEqual(launch.call_args.args[0]['episode_id'], existing.name)
            self.assertEqual((existing/'marker').read_text(), 'preserve interrupted attempt')
            self.assertEqual(report['status'], 'execution_hold')

    def test_altered_schedule_and_software_rejected_before_calls(self):
        mod = self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); batch = self.prepare(root)
            path = batch/'schedule.json'; rows = json.loads(path.read_text()); rows.pop()
            path.write_text(json.dumps(rows))
            with self.assertRaises(ValueError): mod.load_release(batch)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); batch = self.prepare(root)
            with patch('ai4de.capability_release.software_hashes', return_value={'changed': 'hash'}):
                with self.assertRaisesRegex(ValueError, 'software'): mod.load_release(batch)

    def test_no_results_never_become_performance_figures(self):
        try: plotting = importlib.import_module('ai4de.capability_plotting')
        except ModuleNotFoundError: self.fail('Missing capability plotting')
        schedule, _ = records(); summary = summarize_capability(schedule, [])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'empty'
            self.assertEqual(plotting.plot_capability_overview(summary, out), [])
            self.assertFalse(out.exists())
            for panel in 'ABCDEF':
                self.assertEqual(plotting.plot_capability_panel(panel, summary, out), [])

    def test_individual_panels_export_from_computed_fixture_summary(self):
        try: plotting = importlib.import_module('ai4de.capability_plotting')
        except ModuleNotFoundError: self.fail('Missing capability plotting')
        summary = summarize_capability(*records())
        with tempfile.TemporaryDirectory() as tmp:
            files = plotting.plot_capability_overview(summary, Path(tmp))
            for panel in 'ABCDEF':
                self.assertTrue(any(p.name == f'panel_{panel}.svg' for p in files))
            self.assertTrue(any(p.name == 'overview.pdf' for p in files))
            self.assertTrue(all(p.stat().st_size > 100 for p in files))

    def test_changed_figure_summary_is_rejected_before_overwriting(self):
        plotting = importlib.import_module('ai4de.capability_plotting')
        schedule, scores = records(); summary = summarize_capability(schedule, scores)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp); plotting.plot_capability_overview(summary, out)
            original = sha256_file(out/'overview.pdf')
            scores[0]['reference_agreement'] = True
            with self.assertRaises(ValueError):
                plotting.plot_capability_overview(summarize_capability(schedule,scores), out)
            self.assertEqual(sha256_file(out/'overview.pdf'), original)

    def test_empty_and_truncated_initialization_are_holds_but_completed_corruption_is_rejected(self):
        mod=self.module()
        for record in (None,'{"episode_id":'):
            with self.subTest(record=record),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);batch=self.prepare(root);release=mod.load_release(batch)
                episode=release['schedule'][0];run=root/'runs'/episode['episode_id'];run.mkdir(parents=True)
                if record is not None:(run/'episode.json').write_text(record)
                summary=mod.summarize_release(batch,root/'runs',root/'summary')
                self.assertEqual(summary['n_execution_holds'],1)
                self.assertEqual(summary['n_attempted'],1)
                self.assertEqual(summary['n_missing'],11)
                score=json.loads((root/'summary/scores.json').read_text())[0]
                self.assertEqual(score['status'],'interrupted')
                self.assertIsNone(score['workflow_conformance'])
                self.assertIsNone(summary['estimates'][0]['mean'])
                (run/'result.json').write_text(json.dumps({'episode_id':episode['episode_id'],'status':'completed'}))
                with self.assertRaises(ValueError):
                    mod.summarize_release(batch,root/'runs',root/'corrupt-summary')


if __name__ == '__main__': unittest.main()
