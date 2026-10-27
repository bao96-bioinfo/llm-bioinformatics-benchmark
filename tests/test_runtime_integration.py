"""Software-only integration checks; provider and Docker calls are mocked."""
import json
import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from ai4de.artifacts import digest, sha256_file, tree_hash
from ai4de.protocol import load_protocol, build_schedule
from ai4de.runner import run_episode
from ai4de.scoring import score_episode
from ai4de.analysis import summarize
from ai4de.tools import TaskTools
from test_scenarios import make_packet

ROOT=Path(__file__).resolve().parents[1]


def episode_fixture(root):
    protocol=load_protocol(ROOT/'configs/clean_rerun.json')
    case=root/'case'; (case/'input').mkdir(parents=True)
    # This temporary test record exercises the production gate with all I/O mocked.
    metadata={'data_kind':'observed_study','study_id':'runtime_gate_fixture',
              'condition_id':'b_neutral','module':'B','protocol_hash':digest(protocol)}
    (case/'case.json').write_text(json.dumps(metadata)); (case/'prompt.txt').write_text('Software test only')
    schedule=build_schedule(protocol,[{'study_id':metadata['study_id'],'domain':'oncology','role':'development',
        'cases':[{'condition_id':'b_neutral','case_path':str(case),'case_hash':tree_hash(case)}]}],1)
    episode=schedule[0]
    image='sha256:'+'a'*64
    probe={'R':'4.5.2','DESeq2':'1.50.2','Bioconductor':'3.22','functional_fit':True,
           'uid':502,'up_network_interfaces':['lo'],'nonloopback_routes':[],
           'input_write_denied':True,'root_write_denied':True,'work_write_succeeded':True,
           'hidden_reference_visible':False,'installed_packages':[{'Package':'software_fixture'}],
           'container_image':image}
    probe_path=root/'probe.json';probe_path.write_text(json.dumps(probe))
    runtime={'protocol':protocol,'container_image':image,
             'runtime_probe':{'status':'passed','path':str(probe_path),'sha256':sha256_file(probe_path)},
             'preflight':{'protocol_hash':digest(protocol),'records':[
                 {'configuration_hash':digest(episode['configuration']),'status':'ready'}]},
             'isolation_review':{'status':'approved','reviewer':'software_fixture_only'}}
    return episode,case,runtime


class RuntimeIntegrationTests(unittest.TestCase):
    def test_cleanup_failure_preserves_primary_execution_and_timeout_streams(self):
        for timed_out in (False,True):
            for cleanup_kind in ('timeout','launch_error','daemon_failure'):
                with self.subTest(timed_out=timed_out,cleanup=cleanup_kind), tempfile.TemporaryDirectory() as directory:
                    root=Path(directory);(root/'input').mkdir();(root/'work').mkdir()
                    (root/'work/fit.R').write_text('stop("fixture")')
                    primary=(subprocess.TimeoutExpired('docker run',1,output=b'fit stdout',stderr=b'fit stderr') if timed_out
                             else subprocess.CompletedProcess(['docker','run'],1,'fit stdout','fit stderr'))
                    cleanup={'timeout':subprocess.TimeoutExpired('docker rm',15),
                             'launch_error':OSError('Docker unavailable'),
                             'daemon_failure':subprocess.CompletedProcess(['docker','rm'],1,'','daemon unavailable')}[cleanup_kind]
                    with patch('ai4de.tools.subprocess.run',side_effect=[primary,cleanup]):
                        result=TaskTools(root/'input',root/'work',{'container_image':'sha256:'+'a'*64}).dispatch(
                            {'action':'run_code','path':'work/fit.R'})
                    self.assertEqual(result['stdout'],'fit stdout');self.assertEqual(result['stderr'],'fit stderr')
                    self.assertEqual(result['returncode'],None if timed_out else 1)
                    self.assertEqual(result['infrastructure_error'],'container_cleanup_failed')
                    self.assertEqual(result['cleanup']['status'],'failed')

    def test_auto_removed_container_does_not_become_cleanup_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'input').mkdir();(root/'work').mkdir()
            (root/'work/fit.R').write_text('print(1)')
            def fake_run(command,**kwargs):
                if command[1]=='run': return subprocess.CompletedProcess(command,0,'fit output','')
                return subprocess.CompletedProcess(command,1,'','Error response from daemon: No such container: '+command[-1])
            with patch('ai4de.tools.subprocess.run',side_effect=fake_run):
                result=TaskTools(root/'input',root/'work',{'container_image':'sha256:'+'a'*64}).dispatch(
                    {'action':'run_code','path':'work/fit.R'})
            self.assertEqual(result['returncode'],0)
            self.assertNotIn('infrastructure_error',result)
            self.assertEqual(result['cleanup']['status'],'already_absent')

    def test_reference_preparation_keeps_fit_logs_when_cleanup_fails(self):
        spec=importlib.util.spec_from_file_location('reference_preparation_test',ROOT/'scripts/prepare_wenric_reference.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);_,_,runtime=episode_fixture(root)
            study=root/'data/studies/GSE103001';packet_path=make_packet(study)
            (study/'analysis.dcf').write_text('software fixture')
            packet=json.loads(packet_path.read_text());packet['files'].append(
                {'role':'reference_spec','path':'analysis.dcf','sha256':sha256_file(study/'analysis.dcf')})
            packet_path.write_text(json.dumps(packet))
            annotation=root/'data/annotation/GSE103001-ensembl75-v1';annotation.mkdir(parents=True)
            shutil.copyfile(study/'annotation.tsv',annotation/'annotation.tsv')
            (annotation/'annotation_provenance.json').write_text(json.dumps(
                {'counts_sha256':sha256_file(study/'counts.tsv'),'annotation_sha256':sha256_file(annotation/'annotation.tsv')}))
            (root/'scripts').mkdir()
            for name in ('reference_deseq2.R','starter_wenric.R','check_reference.R'):
                shutil.copyfile(ROOT/'scripts'/name,root/'scripts'/name)
            runtime_path=root/'runtime.json';runtime_path.write_text(json.dumps(runtime))
            with patch.object(module,'ROOT',root),patch('ai4de.tools.subprocess.run',side_effect=[
                subprocess.CompletedProcess(['docker','run'],0,'fit stdout','fit stderr'),
                subprocess.TimeoutExpired('docker rm',15)]):
                report=module.prepare(runtime_path,root/'candidate',execute=True)
            self.assertEqual(report['status'],'failed')
            log=root/'candidate/logs/reference_fit'
            self.assertEqual((log/'stdout.txt').read_text(),'fit stdout')
            self.assertEqual((log/'stderr.txt').read_text(),'fit stderr')
            self.assertEqual(json.loads((log/'response.json').read_text())['cleanup']['status'],'failed')
            self.assertFalse((root/'candidate/packet/packet.json').exists())

    def test_cleanup_failure_stops_episode_and_stays_out_of_model_failure_rate(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);episode,case,runtime=episode_fixture(root)
            def provider(configuration,prompt,output,timeout):
                output.mkdir(parents=True)
                action=({'action':'run_code','path':'work/fit.R'} if output.name=='001'
                        else {'action':'finish','report':{}})
                return {'ok':True,'text':json.dumps(action)}
            observation={'returncode':0,'stdout':'fit stdout','stderr':'fit stderr',
                         'infrastructure_error':'container_cleanup_failed','cleanup':{'status':'failed'}}
            with patch('ai4de.runner.call_model',side_effect=provider) as call,patch('ai4de.runner.TaskTools.dispatch',return_value=observation):
                result=run_episode(episode,case,root/'runs',runtime)
            self.assertEqual(result['status'],'infrastructure_failure')
            call.assert_called_once()
            run=root/'runs'/episode['episode_id']
            self.assertEqual(json.loads((run/'trace.json').read_text())[0]['observation']['stdout'],'fit stdout')
            score=score_episode(run,case)
            self.assertIsNone(score['objective_pass']);self.assertIsNone(score['task_pass'])
            summary=summarize([episode],[score]);cell=summary['study_metrics'][0]
            self.assertEqual(cell['n_infrastructure_failures'],1)
            self.assertEqual(cell['n_pending_review'],0)
            self.assertIsNone(cell['objective_rate']);self.assertIsNone(cell['task_rate'])
            self.assertIsNone(summary['estimates'][0]['mean_task_rate'])

    def test_scientific_launcher_rejects_unverified_runtime_before_model_call(self):
        for corruption in ('swapped_image','mutable_image','missing_probe','changed_probe','wrong_version'):
            with self.subTest(corruption=corruption), tempfile.TemporaryDirectory() as directory:
                root=Path(directory); episode,case,runtime=episode_fixture(root)
                probe=Path(runtime['runtime_probe']['path'])
                if corruption=='swapped_image': runtime['container_image']='sha256:'+'b'*64
                elif corruption=='mutable_image': runtime['container_image']='image:latest'
                elif corruption=='missing_probe': probe.unlink()
                elif corruption=='changed_probe': probe.write_text('{}')
                else:
                    data=json.loads(probe.read_text());data['DESeq2']='0.0.0';probe.write_text(json.dumps(data))
                    runtime['runtime_probe']['sha256']=sha256_file(probe)
                with patch('ai4de.runner.call_model',return_value={'ok':True,'text':'{"action":"finish","report":{}}'}) as call:
                    with self.assertRaises((ValueError,OSError)):
                        run_episode(episode,case,root/'runs',runtime)
                    call.assert_not_called()
                self.assertFalse((root/'runs').exists())

    def test_verified_runtime_reaches_only_the_mocked_provider(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);episode,case,runtime=episode_fixture(root)
            with patch('ai4de.runner.call_model',return_value={'ok':True,'text':'{"action":"finish","report":{}}'}) as call:
                result=run_episode(episode,case,root/'runs',runtime)
                self.assertEqual(result['status'],'completed')
                call.assert_called_once()


if __name__=='__main__': unittest.main()
