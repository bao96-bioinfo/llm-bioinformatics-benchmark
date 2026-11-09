import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai4de.artifacts import sha256_file,write_new_json


class InstructionExecutionTests(unittest.TestCase):
    def module(self,name):
        self.assertIsNotNone(importlib.util.find_spec('instruction_study.'+name),name+' not implemented')
        return __import__('instruction_study.'+name,fromlist=[name])

    def test_persistent_schedule_claim_blocks_alternate_output(self):
        m=self.module('supervisor')
        with tempfile.TemporaryDirectory() as tmp, patch.object(m,'ROOT',Path(tmp)):
            rows=[{'episode_id':'one'}]
            with m.claim_schedule(rows,Path(tmp)/'first'):
                with self.assertRaises(RuntimeError):
                    with m.claim_schedule(rows,Path(tmp)/'second'):pass
            with self.assertRaises(ValueError):
                with m.claim_schedule(rows,Path(tmp)/'second'):pass
            with m.claim_schedule(rows,Path(tmp)/'first'):pass

    def test_status_counts_failures_and_rejects_wrong_identity(self):
        m=self.module('supervisor')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);rows=[dict(episode_id=x,case_hash='case',protocol_hash='protocol') for x in ('a','b','c')]
            for name,status in [('a','completed'),('b','turn_limit')]:
                result=dict(episode_id=name,case_hash='case',protocol_hash='protocol',status=status,format_rounds=1)
                for filename in ('result.json','strict.json','finalization.json','transcript.json','trace.json'):
                    write_new_json(root/name/filename,result if filename!='strict.json' else dict(result,status='format_failure'))
            s=m.status_snapshot(rows,root)
            self.assertEqual((s['completed'],s['recovered'],s['turn_limits'],s['remaining']),(1,1,1,1))
            self.assertFalse(s['all_episodes_returned_reports']);self.assertFalse(s['all_terminal'])
            (root/'a/result.json').write_text(json.dumps(dict(result,episode_id='wrong')))
            with self.assertRaises(ValueError):m.status_snapshot(rows,root)

    def test_partial_finalization_is_pending(self):
        m=self.module('supervisor')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);write_new_json(p/'result.json',{'status':'completed'})
            self.assertTrue(m.needs_finalization(p))

    def test_stale_or_modified_qualification_is_rejected(self):
        m=self.module('qualification')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);release=root/'release';release.mkdir();(release/'manifest.json').write_text('{}')
            runtime=root/'runtime.json';runtime.write_text('{}');q=root/'q';q.mkdir();(q/'proof.txt').write_text('original')
            with patch.object(m,'software_hashes',return_value={'code':'one'}):
                binding=m.qualification_binding(release,runtime)
                write_new_json(q/'checks.json',dict(binding,status='passed',artifacts={'proof.txt':sha256_file(q/'proof.txt')}))
                m.seal_release(release,runtime,q)
                self.assertEqual(m.check_seal(release,q/'seal.json',runtime)['status'],'qualified')
                (q/'proof.txt').write_text('changed')
                with self.assertRaisesRegex(ValueError,'artifact'):m.check_seal(release,q/'seal.json',runtime)

    def test_reference_preserves_additional_groups_and_checks_target_and_rank(self):
        # Actual R input validation on a deterministic engineering fixture, no model call.
        script=Path(__file__).resolve().parents[1]/'scripts/instruction_study/reference.R'
        self.assertTrue(script.exists(),'Full-cohort reference not implemented')
        from ai4de.runtime import load_verified_runtime
        from ai4de.tools import TaskTools
        import shutil
        runtime=load_verified_runtime(script.parents[2]/'data/runtime/evaluation-001/runtime.json')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);inputs=root/'input';work=root/'work';inputs.mkdir();work.mkdir()
            (inputs/'counts.tsv').write_text('feature_id\ta1\ta2\tb1\tb2\tc1\tc2\ng1\t20\t22\t30\t31\t40\t41\n')
            (inputs/'samples.tsv').write_text('sample_id\tcondition\tage\na1\ta\t1\na2\ta\t1\nb1\tb\t2\nb2\tb\t2\nc1\tc\t3\nc2\tc\t3\n')
            shutil.copyfile(script,work/'reference.R')
            def run(design,b='b'):
                (work/'spec.dcf').write_text(f'Design: {design}\nCategorical: condition\nConditionA: a\nConditionB: {b}\n')
                return TaskTools(inputs,work,runtime).dispatch(dict(action='run_code',path='work/reference.R',
                    args=['/input/counts.tsv','/input/samples.tsv','/work/spec.dcf','/work/out','validate']))
            good=run('~ condition');self.assertEqual(good['returncode'],0,good.get('stderr'))
            self.assertIn('samples=6 groups=3 minimum=2',good['stdout'])
            self.assertNotEqual(run('~ condition','missing')['returncode'],0)
            self.assertNotEqual(run('~ condition + age')['returncode'],0)
