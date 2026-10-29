"""Recovery must preserve evidence and never select a better-scoring retry."""
import contextlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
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


@contextlib.contextmanager
def execution_fixture(mod, root, preflight_hook=None):
    primary=root/'primary';recovery=root/'recovery';batch=root/'batch'
    primary.mkdir();batch.mkdir()
    (batch/'manifest.json').write_text('{}')
    runtime=root/'runtime.json';runtime.write_text('{}')
    (primary/'batch.json').write_text(json.dumps({'batch':str(batch),
        'manifest_sha256':mod.sha256_file(batch/'manifest.json'),
        'runtime_sha256':mod.sha256_file(runtime)}))
    episodes=[row() | {'episode_id':name,'order':i} for i,name in enumerate(('held','failure','missing'),1)]
    write_run(primary/'held','transport_failure',episodes[0])
    write_run(primary/'failure','format_failure',episodes[1])
    args=SimpleNamespace(batch=batch,runtime=runtime,primary=primary,recovery=recovery,
        output=root/'output',execute=True,max_recoveries=2,max_preflight_failures=2,retry_seconds=1)
    def run(episode,case,destination,config):
        status='format_failure' if episode['episode_id']=='held' else 'completed'
        write_run(destination/episode['episode_id'],status,episode)
        return {'status':status}
    def access(*a,**kw):
        if preflight_hook:preflight_hook(args)
        return {'records':[{'status':'ready'}]}
    with contextlib.ExitStack() as stack:
        for name,value in [('load_release',{'schedule':episodes,'protocol':{}}),
                           ('load_verified_runtime',{}),('validate_launch',{}),('active_writers',[])]:
            stack.enter_context(patch.object(mod,name,return_value=value))
        if hasattr(mod,'active_containers'):
            stack.enter_context(patch.object(mod,'active_containers',return_value=[]))
        stack.enter_context(patch.object(mod,'preflight',side_effect=access))
        stack.enter_context(patch.object(mod,'run_episode',side_effect=run))
        stack.enter_context(patch.object(mod,'export_results',side_effect=lambda r,p,c,o,j:{'selected':mod.selected_manifest(j)}))
        yield args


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
            primary.mkdir()
            (primary/'batch.json').write_text(json.dumps({'batch':str(batch),
                'manifest_sha256':mod.sha256_file(batch/'manifest.json'),
                'runtime_sha256':mod.sha256_file(runtime)}))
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

    def test_supervisor_runs_missing_and_recovery_jobs_and_preserves_terminal_failures(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp,execution_fixture(mod,Path(tmp)) as args:
            result=mod.complete(args)
            self.assertEqual([(r['episode_id'],r['status'],r['recovery_index']) for r in result['selected']],
                [('held','format_failure',1),('failure','format_failure',0),('missing','completed',0)])
            self.assertEqual(json.loads((args.primary/'held/result.json').read_text())['status'],'transport_failure')
            self.assertFalse((args.recovery/'attempts/failure').exists())

    def test_runtime_different_from_original_batch_is_rejected_before_access(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp,execution_fixture(mod,Path(tmp)) as args:
            args.runtime.write_text('{"code_timeout_seconds":999}')
            with self.assertRaisesRegex(ValueError,'binding|changed'):
                mod.complete(args)
            self.assertFalse(args.recovery.exists())

    def test_runtime_change_during_preflight_is_rejected_before_launch(self):
        mod=module()
        def change(args):args.runtime.write_text('{"code_timeout_seconds":999}')
        with tempfile.TemporaryDirectory() as tmp,execution_fixture(mod,Path(tmp),change) as args:
            with self.assertRaisesRegex(ValueError,'binding|changed'):
                mod.complete(args)
            self.assertFalse((args.recovery/'attempts').exists())

    def test_orphan_docker_client_with_repo_cwd_is_detected_by_mount(self):
        mod=module()
        process=SimpleNamespace(pid=987654,info={'cmdline':['docker','run','--mount',
            'type=bind,source=/project/runs/held/task/work,target=/work'],
            'create_time':100,'status':'running'},cwd=lambda:'/project')
        with patch.object(mod.psutil,'process_iter',return_value=[process]):
            self.assertEqual([p['pid'] for p in mod.active_writers([Path('/project/runs')])],[987654])

    def test_surviving_container_without_host_client_is_detected_by_mount(self):
        mod=module()
        self.assertTrue(hasattr(mod,'active_containers'),'Missing surviving-container check')
        def docker(command,**kwargs):
            if command[:2]==['docker','ps']:
                return subprocess.CompletedProcess(command,0,'container1\n','')
            if command[:3]==['docker','container','inspect']:
                mounts=[{'Type':'bind','Source':'/project/runs/held/task/work','Destination':'/work'}]
                return subprocess.CompletedProcess(command,0,json.dumps(mounts)+'\n','')
            raise AssertionError('Unexpected Docker operation')
        with patch.object(mod.subprocess,'run',side_effect=docker):
            self.assertEqual(mod.active_containers([Path('/project/runs')]),[{'container_id':'container1'}])

    def test_interrupted_reservation_staging_is_preserved_without_blocking_restart(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);primary=root/'primary';recovery=root/'recovery'
            write_run(primary/'example',None)
            staging=recovery/'attempts/example/.reservation-interrupted'
            staging.mkdir(parents=True);(staging/'attempt.json').write_text('{')
            job=mod.inspect_job(row(),primary,recovery)
            attempt=mod.reserve_recovery(job,recovery,10)
            self.assertEqual(attempt.name,'0001')
            self.assertEqual((staging/'attempt.json').read_text(),'{')
            self.assertEqual(json.loads((attempt/'attempt.json').read_text())['recovery_index'],1)


if __name__=='__main__':unittest.main()
