import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai4de.artifacts import tree_hash
from test_runtime_integration import episode_fixture
from test_review_workflow import roster


class SupervisionTests(unittest.TestCase):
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
