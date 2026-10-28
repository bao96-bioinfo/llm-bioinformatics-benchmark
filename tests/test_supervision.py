import json
import shutil
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai4de.artifacts import tree_hash
from test_runtime_integration import episode_fixture
from test_review_workflow import roster


class SupervisionTests(unittest.TestCase):
    def test_supplementary_cli_executes_both_saved_self_review_checkpoints(self):
        from ai4de.cli import main
        from ai4de.challenges import challenge_protocol
        from ai4de.protocol import build_schedule
        from ai4de.artifacts import digest
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);_,case,runtime=episode_fixture(root)
            protocol=challenge_protocol(runtime['protocol'])
            metadata=json.loads((case/'case.json').read_text())
            metadata.update({'condition_id':'unchanged','module':'A','protocol_hash':digest(protocol)})
            (case/'case.json').write_text(json.dumps(metadata))
            rows=build_schedule(protocol,[{'study_id':metadata['study_id'],'domain':'oncology','role':'development',
                'cases':[{'condition_id':'unchanged','case_path':str(case),'case_hash':tree_hash(case)}]}],1)
            row=rows[0];runtime['protocol']=protocol
            runtime['preflight']={'protocol_hash':digest(protocol),'records':[{'status':'ready','configuration_hash':digest(row['configuration'])}]}
            for name,data in [('protocol',protocol),('schedule',[row]),('runtime',runtime),('preflight',runtime['preflight'])]:
                (root/(name+'.json')).write_text(json.dumps(data))
            argv=['--protocol',str(root/'protocol.json'),'run','--schedule',str(root/'schedule.json'),
                  '--runtime',str(root/'runtime.json'),'--preflight',str(root/'preflight.json'),'--output',str(root/'runs'),'--execute']
            with patch('ai4de.runner.call_model',side_effect=self.provider) as core,patch('ai4de.supervision.call_model',side_effect=self.provider) as staged:
                self.assertEqual(main(argv),0)
                self.assertEqual(staged.call_count,4)
                core.assert_not_called()
                self.assertEqual(main(argv),0);self.assertEqual(staged.call_count,4)
            saved=root/'runs/.trajectories'/row['episode_id']
            self.assertTrue((saved/'arms/self_review/design_revision/result.json').is_file())
            self.assertTrue((saved/'arms/self_review/final/result.json').is_file())
            self.assertFalse((saved/'arms/expert').exists())
            view=json.loads((root/'runs'/row['episode_id']/'episode.json').read_text())
            self.assertEqual(view['episode_id'],row['episode_id'])
            self.assertEqual(view['block_id'],row['block_id'])

    def test_intact_stages_from_another_pair_cannot_resume_or_be_relabelled(self):
        from ai4de.supervision import advance_pair,materialize_arm,checkpoint_task
        for whole_chain in (False,True):
            with self.subTest(whole_chain=whole_chain),tempfile.TemporaryDirectory() as d,patch('ai4de.supervision.call_model',side_effect=self.provider):
                root=Path(d);a=root/'a';b=root/'b';a.mkdir();b.mkdir()
                ar,aa,_=self.setup_pair(a);br,ba,_=self.setup_pair(b)
                for _ in range(3 if whole_chain else 1):advance_pair(a/'pair','self_review',ar,aa,[],execute=True)
                if whole_chain:
                    shutil.rmtree(b/'pair/shared');shutil.copytree(a/'pair/shared',b/'pair/shared')
                shutil.copytree(a/'pair/arms',b/'pair/arms')
                with patch('ai4de.supervision.call_model',side_effect=self.provider) as provider:
                    with self.assertRaises(ValueError):advance_pair(b/'pair','self_review',br,ba,[],execute=True)
                    provider.assert_not_called()
                with self.assertRaises(ValueError):checkpoint_task(b/'pair','expert','design')
                if whole_chain:
                    with self.assertRaises(ValueError):materialize_arm(b/'pair','self_review',root/'false-view')

    def test_provider_outage_does_not_resolve_either_supervision_arm(self):
        from ai4de.supervision_analysis import collect_supervision,summarize_supervision
        from ai4de.artifacts import digest
        with tempfile.TemporaryDirectory() as d,patch('ai4de.supervision.call_model',return_value={'ok':False,'error_kind':'provider_error'}):
            root=Path(d);self.setup_pair(root)
            pair=json.loads((root/'pair/pair.json').read_text());pid=pair['pair_id']
            (root/'runs').mkdir();(root/'pair').rename(root/'runs'/pid)
            schedule=[{**pair['episode'],'pair_id':pid,'supervision_protocol_hash':digest(pair['supervision_protocol'])}]
            records=collect_supervision(schedule,root/'runs',root/'views')
            for arm in ('self_review','expert'):self.assertIsNone(records[0][arm]['task_pass'])
            result=summarize_supervision(schedule,records)
            self.assertIsNone(result['estimates'][0]['mean_difference'])
            self.assertEqual(result['estimates'][0]['n_resolved_pairs'],0)

    def test_collector_retains_waiting_pairs_without_duplicating_shared_calls(self):
        from ai4de.supervision_analysis import collect_supervision
        from ai4de.artifacts import digest
        with tempfile.TemporaryDirectory() as d,patch('ai4de.supervision.call_model',side_effect=self.provider):
            root=Path(d);runtime,assignments,_=self.setup_pair(root)
            pair=json.loads((root/'pair/pair.json').read_text());pid=pair['pair_id']
            (root/'runs').mkdir();(root/'pair').rename(root/'runs'/pid)
            schedule=[{**pair['episode'],'pair_id':pid,'supervision_protocol_hash':digest(pair['supervision_protocol'])}]
            records=collect_supervision(schedule,root/'runs',root/'views')
            self.assertEqual(records[0]['shared_model_calls'],1)
            self.assertIsNone(records[0]['expert']['task_pass']);self.assertIsNone(records[0]['self_review']['task_pass'])
            self.assertIsNone(records[0]['expert']['active_seconds'])
            self.assertFalse((root/'views').exists())

    def test_schedule_and_replay_connect_without_running_hidden_expert_arm(self):
        from ai4de.supervision import advance_pair,build_supervision_schedule,materialize_arm
        from ai4de.artifacts import digest
        with tempfile.TemporaryDirectory() as d,patch('ai4de.supervision.call_model',side_effect=self.provider):
            root=Path(d);runtime,assignments,_=self.setup_pair(root)
            for expected in ('design_revision','draft','final'):
                result=advance_pair(root/'pair','self_review',runtime,assignments,[],execute=True)
                self.assertEqual(result['stage'],expected)
            view=materialize_arm(root/'pair','self_review',root/'view')
            self.assertTrue((view/'episode.json').exists());self.assertTrue((view/'result.json').exists())
            self.assertFalse((root/'pair/arms/expert').exists())
            replay=json.loads((view/'result.json').read_text())
            self.assertEqual(replay['status'],'completed')
            with self.assertRaises(FileExistsError):materialize_arm(root/'pair','self_review',root/'view')
            pair=json.loads((root/'pair/pair.json').read_text());episode=pair['episode']
            eligibility={'study_id':episode['study_id'],'domain':'oncology','role':'pilot_new','cases':[
                {'condition_id':'b_neutral','case_path':episode['case_path'],'case_hash':episode['case_hash']}]}
            schedule=build_supervision_schedule(runtime['protocol'],[eligibility],pair['supervision_protocol'],condition_id='b_neutral')
            self.assertEqual(len(schedule),12)
            self.assertEqual({r['repeat'] for r in schedule},{1,2})

    def setup_pair(self,root):
        from ai4de.supervision import start_pair
        episode,case,runtime=episode_fixture(root)
        config=json.loads((Path(__file__).resolve().parents[1]/'configs/supervision_pilot.json').read_text())
        result=start_pair(episode,case,root/'pair',runtime,config,execute=True)
        assignments=[{**r,'study_id':episode['study_id']} for r in roster()]
        return runtime,assignments,result

    @staticmethod
    def provider(config,prompt,out,timeout):
        out.mkdir(parents=True)
        return {'ok':True,'text':json.dumps({'action':'finish','report':{'design':'software fixture','claims':[]}})}

    def test_shared_proposal_branching_waits_for_hash_bound_feedback(self):
        from ai4de.supervision import advance_pair, checkpoint_task
        with tempfile.TemporaryDirectory() as d,patch('ai4de.supervision.call_model',side_effect=self.provider):
            root=Path(d);runtime,assignments,_=self.setup_pair(root)
            # Self arm runs independently, expert waits without consuming a model turn.
            with patch('ai4de.supervision.call_model') as call:
                wait=advance_pair(root/'pair','expert',runtime,assignments,[],execute=True)
                self.assertEqual(wait['status'],'awaiting_feedback');call.assert_not_called()
            task=checkpoint_task(root/'pair','expert','design')
            feedback={'schema_version':1,'kind':'supervision','study_id':task['study_id'],'task_id':task['task_id'],
                      'artifact_hash':task['artifact_hash'],'checkpoint':'design','reviewer_id':'expert',
                      'signed_at':'2026-10-27T12:00:00+00:00','active_seconds':120,'decision':'accept',
                      'notes':'Fixture review only.','checks':{},'feedback':'Proceed with the declared design.',
                      'source_citations':['checkpoint/report.json'],'takeover':False,'contains_computed_results':False}
            bad={**feedback,'artifact_hash':'f'*64}
            with self.assertRaises(ValueError):advance_pair(root/'pair','expert',runtime,assignments,[],bad,execute=True)
            expert=advance_pair(root/'pair','expert',runtime,assignments,[],feedback,execute=True)
            own=advance_pair(root/'pair','self_review',runtime,assignments,[],execute=True)
            self.assertEqual(expert['stage'],'design_revision');self.assertEqual(own['stage'],'design_revision')
            a=json.loads((root/'pair/arms/expert/design_revision/result.json').read_text())
            b=json.loads((root/'pair/arms/self_review/design_revision/result.json').read_text())
            self.assertEqual(a['parent_hash'],b['parent_hash'])
            # A stale design response cannot be silently applied to a later stage.
            with self.assertRaises(ValueError):advance_pair(root/'pair','expert',runtime,assignments,[],feedback,execute=True)
            advance_pair(root/'pair','expert',runtime,assignments,[],execute=True)
            draft=checkpoint_task(root/'pair','expert','draft')
            changed={**feedback,'checkpoint':'draft','task_id':draft['task_id'],'artifact_hash':draft['artifact_hash'],'reviewer_id':'replacement'}
            assignments.append({'study_id':task['study_id'],'person_id':'replacement','roles':['supervision']})
            with self.assertRaises(ValueError):advance_pair(root/'pair','expert',runtime,assignments,[],changed,execute=True)
            self.assertFalse((root/'pair/arms/expert/final').exists())

    def test_shared_prefix_tampering_and_unreviewed_runtime_prevent_continuation(self):
        from ai4de.supervision import advance_pair
        with tempfile.TemporaryDirectory() as d,patch('ai4de.supervision.call_model',side_effect=self.provider):
            root=Path(d);runtime,assignments,_=self.setup_pair(root)
            (root/'pair/shared/report.json').write_text('{}')
            with self.assertRaises(ValueError):advance_pair(root/'pair','self_review',runtime,assignments,[],execute=True)

    def test_a_new_valid_runtime_cannot_change_between_paired_arms(self):
        from ai4de.supervision import advance_pair
        from ai4de.artifacts import sha256_file
        with tempfile.TemporaryDirectory() as d,patch('ai4de.supervision.call_model',side_effect=self.provider):
            root=Path(d);runtime,assignments,_=self.setup_pair(root)
            runtime['container_image']='sha256:'+'b'*64
            probe=json.loads(Path(runtime['runtime_probe']['path']).read_text());probe['container_image']=runtime['container_image']
            (root/'changed_probe.json').write_text(json.dumps(probe))
            runtime['runtime_probe'].update({'path':str(root/'changed_probe.json'),'sha256':sha256_file(root/'changed_probe.json')})
            with self.assertRaises(ValueError):advance_pair(root/'pair','self_review',runtime,assignments,[],execute=True)

    def test_design_stage_cannot_fit_data_before_expert_design_checkpoint(self):
        def attempt(config,prompt,out,timeout):
            out.mkdir(parents=True)
            return {'ok':True,'text':'{"action":"run_code","path":"work/fit.R"}'}
        with tempfile.TemporaryDirectory() as d,patch('ai4de.supervision.call_model',side_effect=attempt),patch('ai4de.supervision.TaskTools.dispatch') as dispatch:
            root=Path(d);_,_,result=self.setup_pair(root)
            self.assertEqual(result['status'],'protocol_deviation');dispatch.assert_not_called()


if __name__=='__main__':unittest.main()
