import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai4de.artifacts import tree_hash
from test_runtime_integration import episode_fixture
from test_review_workflow import roster


class SupervisionTests(unittest.TestCase):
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

    def test_shared_prefix_tampering_and_unreviewed_runtime_prevent_continuation(self):
        from ai4de.supervision import advance_pair
        with tempfile.TemporaryDirectory() as d,patch('ai4de.supervision.call_model',side_effect=self.provider):
            root=Path(d);runtime,assignments,_=self.setup_pair(root)
            (root/'pair/shared/report.json').write_text('{}')
            with self.assertRaises(ValueError):advance_pair(root/'pair','self_review',runtime,assignments,[],execute=True)

    def test_design_stage_cannot_fit_data_before_expert_design_checkpoint(self):
        def attempt(config,prompt,out,timeout):
            out.mkdir(parents=True)
            return {'ok':True,'text':'{"action":"run_code","path":"work/fit.R"}'}
        with tempfile.TemporaryDirectory() as d,patch('ai4de.supervision.call_model',side_effect=attempt),patch('ai4de.supervision.TaskTools.dispatch') as dispatch:
            root=Path(d);_,_,result=self.setup_pair(root)
            self.assertEqual(result['status'],'protocol_deviation');dispatch.assert_not_called()


if __name__=='__main__':unittest.main()
