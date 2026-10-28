import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai4de.staging import stage_study
from ai4de.artifacts import sha256_file
from test_staging import source_fixture
from test_runtime_integration import episode_fixture


class ReferenceBatchTests(unittest.TestCase):
    def test_failed_fit_keeps_logs_and_cannot_be_a_ready_candidate(self):
        from ai4de.reference_batch import prepare_reference
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);(root/'spec.json').write_text(json.dumps(spec))
            packet=stage_study(root/'spec.json',root/'staged')
            _,_,runtime=episode_fixture(root);(root/'runtime.json').write_text(json.dumps(runtime))
            with patch('ai4de.reference_batch.TaskTools.dispatch',return_value={'returncode':0,'stdout':'fit output','stderr':'warning','infrastructure_error':'cleanup_failed'}):
                result=prepare_reference(packet,root/'runtime.json',root/'reference',execute=True)
            self.assertEqual(result['status'],'failed')
            self.assertEqual((root/'reference/logs/reference_fit/stdout.txt').read_text(),'fit output')
            self.assertFalse((root/'reference/packet/packet.json').exists())

    def test_dry_run_is_read_only_and_does_not_consume_runtime_or_make_calls(self):
        from ai4de.reference_batch import prepare_reference
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);(root/'spec.json').write_text(json.dumps(spec))
            packet=stage_study(root/'spec.json',root/'staged')
            with patch('ai4de.reference_batch.TaskTools.dispatch') as call:
                result=prepare_reference(packet,root/'absent-runtime.json',root/'reference')
            self.assertEqual(result['status'],'dry_run');call.assert_not_called()
            self.assertFalse((root/'reference').exists())

    def test_partial_batch_does_not_claim_pilot_readiness(self):
        from ai4de.reference_batch import batch_status
        status=batch_status(['s1','s2'],{'s1':{'status':'candidate_ready_for_independent_review'}})
        self.assertEqual(status['status'],'incomplete')
        self.assertEqual(status['missing'],['s2'])

    def test_runtime_probe_is_relative_to_manifest_not_working_directory(self):
        from ai4de.runtime import load_verified_runtime
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);_,_,runtime=episode_fixture(root)
            runtime['runtime_probe']['path']='probe.json'
            (root/'runtime.json').write_text(json.dumps(runtime))
            result=load_verified_runtime(root/'runtime.json')
            self.assertEqual(Path(result['runtime_probe']['path']),(root/'probe.json').resolve())


if __name__=='__main__':unittest.main()
