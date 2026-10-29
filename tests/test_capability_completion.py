"""Recovery must preserve evidence and never select a better-scoring retry."""
import contextlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT/'scripts/complete_capability_evaluation.py'


def module():
    if not SCRIPT.exists():
        raise AssertionError('Missing append-only capability completion supervisor')
    spec = importlib.util.spec_from_file_location('capability_completion', SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def row():
    return {'episode_id':'example', 'order':1, 'case_hash':'case-hash',
            'protocol_hash':'protocol-hash', 'case_path':'unused-fixture-path'}


def write_run(path, status, episode=None):
    episode = episode or row()
    path.mkdir(parents=True)
    (path/'episode.json').write_text(json.dumps(episode))
    if status is not None:
        (path/'result.json').write_text(json.dumps({k:episode[k] for k in
            ('episode_id','case_hash','protocol_hash')} | {'status':status}))


class CompletionTests(unittest.TestCase):
    def test_completed_and_format_failure_are_terminal_without_retries(self):
        mod=module()
        for status in ('completed','format_failure','turn_limit'):
            with self.subTest(status=status),tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp);primary=p/'primary';recovery=p/'recovery'
                write_run(primary/'example',status)
                job=mod.inspect_job(row(),primary,recovery)
                self.assertEqual(job['selected']['status'],status)
                with self.assertRaisesRegex(ValueError,'terminal'):
                    mod.reserve_recovery(job,recovery,10)
                self.assertFalse(recovery.exists())

    def test_missing_and_interrupted_records_remain_unresolved(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);primary=p/'primary';recovery=p/'recovery'
            self.assertEqual(mod.inspect_job(row(),primary,recovery)['attempts'],[])
            (primary/'example').mkdir(parents=True)
            (primary/'example/episode.json').write_text('{')
            job=mod.inspect_job(row(),primary,recovery)
            self.assertIsNone(job['selected'])
            self.assertEqual(job['attempts'][0]['status'],'interrupted')

    def test_first_terminal_recovery_selected_and_prior_attempt_unchanged(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);primary=p/'primary';recovery=p/'recovery'
            write_run(primary/'example','transport_failure')
            before=(primary/'example/result.json').read_bytes()
            job=mod.inspect_job(row(),primary,recovery)
            attempt=mod.reserve_recovery(job,recovery,10)
            self.assertEqual(attempt.name,'0001')
            write_run(attempt/'example','format_failure')
            resolved=mod.inspect_job(row(),primary,recovery)
            self.assertEqual(resolved['selected']['path'],str(attempt/'example'))
            self.assertEqual(resolved['selected']['status'],'format_failure')
            self.assertEqual((primary/'example/result.json').read_bytes(),before)
            with self.assertRaisesRegex(ValueError,'terminal'):
                mod.reserve_recovery(resolved,recovery,10)

    def test_prior_file_mutation_invalidates_recovery_lineage(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);primary=p/'primary';recovery=p/'recovery'
            write_run(primary/'example','transport_failure')
            attempt=mod.reserve_recovery(mod.inspect_job(row(),primary,recovery),recovery,10)
            write_run(attempt/'example','completed')
            (primary/'example/new-file.txt').write_text('changed after recovery')
            with self.assertRaisesRegex(ValueError,'changed'):
                mod.inspect_job(row(),primary,recovery)

    def test_completed_corruption_and_identity_mismatch_are_not_retried(self):
        mod=module()
        for corruption in ('bad_json','wrong_identity','unknown_status'):
            with self.subTest(corruption=corruption),tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp);primary=p/'primary';recovery=p/'recovery'
                write_run(primary/'example','completed')
                target=primary/'example/result.json'
                data=json.loads(target.read_text())
                if corruption=='bad_json':target.write_text('{')
                elif corruption=='wrong_identity':
                    data['episode_id']='different';target.write_text(json.dumps(data))
                else:
                    data['status']='unrecognized';target.write_text(json.dumps(data))
                with self.assertRaises(ValueError):mod.inspect_job(row(),primary,recovery)
                self.assertFalse(recovery.exists())

    def test_recovery_ceiling_leaves_interruption_unresolved(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);primary=p/'primary';recovery=p/'recovery'
            write_run(primary/'example','transport_failure')
            a=mod.reserve_recovery(mod.inspect_job(row(),primary,recovery),recovery,1)
            write_run(a/'example','infrastructure_failure')
            job=mod.inspect_job(row(),primary,recovery)
            self.assertIsNone(job['selected'])
            with self.assertRaisesRegex(RuntimeError,'ceiling'):
                mod.reserve_recovery(job,recovery,1)

    def test_lock_prevents_second_writer_and_releases_after_exit(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'completion.lock'
            with mod.exclusive_lock(path):
                with self.assertRaisesRegex(RuntimeError,'already'):
                    with mod.exclusive_lock(path):pass
            with mod.exclusive_lock(path):pass

    def test_live_worker_under_run_tree_is_detected(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            process=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'],cwd=tmp)
            try:
                self.assertIn(process.pid,[p['pid'] for p in mod.active_writers([Path(tmp)])])
                self.assertNotIn(process.pid,[p['pid'] for p in mod.active_writers([Path(tmp)],exclude={process.pid})])
            finally:
                process.terminate();process.wait(timeout=5)

    def test_selection_preserves_all_schedule_rows_and_rejects_unresolved(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);primary=p/'primary';recovery=p/'recovery'
            jobs=[mod.inspect_job(row(),primary,recovery)]
            with self.assertRaisesRegex(ValueError,'unresolved'):mod.selected_manifest(jobs)
            write_run(primary/'example','format_failure')
            manifest=mod.selected_manifest([mod.inspect_job(row(),primary,recovery)])
            self.assertEqual(len(manifest),1)
            self.assertEqual(manifest[0]['episode_id'],'example')
            self.assertEqual(manifest[0]['status'],'format_failure')
            self.assertEqual(manifest[0]['recovery_index'],0)

    def test_second_supervisor_cannot_overwrite_active_status(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);primary=root/'primary';recovery=root/'recovery'
            batch=root/'batch';batch.mkdir();(batch/'manifest.json').write_text('{}')
            runtime=root/'runtime.json';runtime.write_text('{}')
            recovery.mkdir();status=recovery/'status.json'
            status.write_text('{"status":"running"}')
            args=['--batch',str(batch),'--runtime',str(runtime),'--primary',str(primary),
                  '--recovery',str(recovery),'--output',str(root/'output'),'--execute']
            with mod.exclusive_lock(primary/'.completion.lock'), \
                 patch.object(mod,'load_release',return_value={'schedule':[row()],'protocol':{}}), \
                 patch.object(mod,'load_verified_runtime',return_value={}):
                self.assertEqual(mod.main(args),2)
            self.assertEqual(json.loads(status.read_text()),{'status':'running'})

    def test_failed_export_can_restart_without_relaunching_or_overwriting_results(self):
        from test_capability_analysis import records
        mod=module();schedule,scores=records()
        for index,episode in enumerate(schedule,1):
            episode.update(order=index,case_path='unused-fixture')
        by_id={s['episode_id']:s for s in scores}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);primary=root/'primary';recovery=root/'recovery';output=root/'output'
            recovery.mkdir();(recovery/'policy.json').write_text('{}')
            for episode in schedule:write_run(primary/episode['episode_id'],'completed',episode)
            jobs=[mod.inspect_job(e,primary,recovery) for e in schedule]
            def score(path,case,scheduled_episode):return by_id[scheduled_episode['episode_id']]
            with patch.object(mod,'score_capability_episode',side_effect=score), \
                 patch.object(mod,'plot_capability_overview',side_effect=RuntimeError('plot interrupted')):
                with self.assertRaisesRegex(RuntimeError,'plot interrupted'):
                    mod.export_results({'schedule':schedule},primary,recovery,output,jobs)
            self.assertFalse((output/'completion.json').exists())
            with patch.object(mod,'score_capability_episode',side_effect=score), \
                 patch.object(mod,'plot_capability_overview',return_value=[]):
                result=mod.export_results({'schedule':schedule},primary,recovery,output,jobs)
            self.assertEqual(result['n_terminal_outcomes'],6)
            self.assertEqual(result['summaries']['recovered']['n_missing'],0)
            self.assertEqual(json.loads((output/'completion.json').read_text())['status'],'complete_terminal_outcomes')
            self.assertTrue(all((primary/e['episode_id']/'result.json').exists() for e in schedule))


if __name__=='__main__':unittest.main()
