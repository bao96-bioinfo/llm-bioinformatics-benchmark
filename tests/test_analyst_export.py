import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ai4de.artifacts import sha256_file, digest
from ai4de.staging import stage_study
from test_staging import source_fixture


class AnalystExportTests(unittest.TestCase):
    def test_fresh_download_runs_without_installed_project_and_has_no_private_outputs(self):
        from ai4de.analyst_export import export_toolkit
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);(root/'spec.json').write_text(json.dumps(spec))
            packet=stage_study(root/'spec.json',root/'staged')
            export_toolkit([packet],root/'download',{'ready':False,'missing':['other studies']})
            proc=subprocess.run([sys.executable,'-I',str(root/'download/analyst.py'),'doctor'],capture_output=True,text=True,cwd=root)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertFalse(json.loads(proc.stdout)['ready_to_invite'])
            files=[str(p.relative_to(root/'download')) for p in (root/'download').rglob('*') if p.is_file()]
            self.assertFalse(any('dds.rds' in f or 'reference_results' in f or 'transcript' in f for f in files))
            self.assertTrue((root/'download/studies/fixture/counts.tsv.gz').exists())
            (root/'download/README.md').write_text('changed')
            proc=subprocess.run([sys.executable,'-I',str(root/'download/analyst.py'),'doctor'],capture_output=True,text=True)
            self.assertNotEqual(proc.returncode,0)

    def test_reference_task_requires_person_and_complete_return_and_rejects_symlink(self):
        from ai4de.analyst_export import export_toolkit, export_task
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);export_toolkit([],root/'download',{'ready':False,'missing':['sources']})
            source=root/'notes.txt';source.write_text('Software fixture')
            task={'task_id':'fixture-reference','study_id':'fixture','kind':'reference','artifact_hash':'a'*64,
                  'assigned_reviewers':['ref1']}
            export_task(task,{'input/notes.txt':source},root/'task')
            cli=[sys.executable,'-I',str(root/'download/analyst.py')]
            start=subprocess.run(cli+['start',str(root/'task'),'--person','ref1','--output',str(root/'work')],capture_output=True,text=True)
            self.assertEqual(start.returncode,0,start.stderr)
            self.assertTrue((root/'work/form.html').exists())
            proc=subprocess.run(cli+['bundle',str(root/'work'),'--output',str(root/'return.zip')],capture_output=True,text=True)
            self.assertNotEqual(proc.returncode,0)
            self.assertFalse((root/'return.zip').exists())
            link=root/'link';link.symlink_to(source)
            with self.assertRaises(ValueError):export_task(task,{'input/notes.txt':link},root/'unsafe')

    def test_task_paths_and_file_changes_cannot_escape_or_silently_change_review(self):
        from ai4de.analyst_export import export_task
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'file';p.write_text('fixture')
            task={'task_id':'t','study_id':'fixture','kind':'supervision','artifact_hash':'a'*64,'checkpoint':'design'}
            with self.assertRaises(ValueError):export_task(task,{'../leak':p},root/'export')

    def test_conventional_analyst_cannot_run_supplied_reference_recipe(self):
        from ai4de.analyst_export import export_toolkit,export_task
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);export_toolkit([],root/'kit',{'ready':False});source=root/'source';source.write_text('fixture')
            export_task({'task_id':'t','study_id':'fixture','kind':'conventional','assigned_reviewers':['person'],'artifact_hash':'a'*64},
                        {'input/notes.txt':source},root/'assignment')
            cli=[sys.executable,'-I',str(root/'kit/analyst.py')]
            subprocess.run(cli+['start',str(root/'assignment'),'--person','person','--output',str(root/'work')],check=True,capture_output=True)
            result=subprocess.run(cli+['analyze',str(root/'work'),'--runtime',str(root/'absent')],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('Conventional comparison requires your independent workflow',result.stderr)


if __name__=='__main__':unittest.main()
