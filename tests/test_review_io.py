import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from ai4de.artifacts import sha256_file
from ai4de.staging import stage_study
from ai4de.studies import packet_digest,validate_packet
from test_staging import source_fixture
from test_review_workflow import roster,review


class ReviewIOTests(unittest.TestCase):
    def test_scientific_scoring_revalidates_two_artifact_bound_assessments(self):
        from ai4de.scoring import score_episode,run_snapshot_hash
        from ai4de.review_io import assessment_task,apply_assessment
        from ai4de.runner import run_episode
        from test_runtime_integration import episode_fixture
        from ai4de.artifacts import tree_hash
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);episode,case,runtime=episode_fixture(root)
            meta=json.loads((case/'case.json').read_text());meta['expected_claims']=[]
            (case/'case.json').write_text(json.dumps(meta));episode['case_hash']=tree_hash(case)
            with patch('ai4de.runner.call_model',return_value={'ok':True,'text':'{"action":"finish","report":{"claims":[],"summary":"software fixture only"}}'}):
                run_episode(episode,case,root/'runs',runtime)
            run=root/'runs'/episode['episode_id'];target=run/'review.json'
            target.write_text(json.dumps({'status':'approved','run_hash':run_snapshot_hash(run),'reviewer':'one',
                'signed_at':'not-a-date','prose_supported':True,'scientific_reasoning_valid':True}))
            with self.assertRaises(ValueError):score_episode(run,case)
            target.unlink()
            task=json.loads(assessment_task(run,['ref1','ref2'],root/'assignment').read_text())
            assigned=[{**r,'study_id':episode['study_id']} for r in roster()]
            records=[{**review(p),'study_id':episode['study_id'],'task_id':task['task_id'],'kind':'assessment',
                'artifact_hash':task['artifact_hash'],'decision':'pass','blinding_broken':False,
                'checks':{'prose_supported':True,'scientific_reasoning_valid':True}} for p in ('ref1','ref2')]
            apply_assessment(run,task,records,assigned)
            self.assertTrue(score_episode(run,case)['task_pass'])
            valid=json.loads(target.read_text())
            for alteration in ('single','duplicate','stale','undated'):
                bad=json.loads(json.dumps(valid))
                if alteration=='single':bad['independent_reviews']=bad['independent_reviews'][:1]
                elif alteration=='duplicate':bad['independent_reviews'][1]['reviewer_id']='ref1'
                elif alteration=='stale':bad['independent_reviews'][1]['artifact_hash']='b'*64
                else:bad['independent_reviews'][1]['signed_at']='not-a-date'
                target.write_text(json.dumps(bad))
                with self.subTest(alteration=alteration),self.assertRaises(ValueError):score_episode(run,case)

    def test_conventional_case_matches_agent_prompt_and_excludes_hidden_reference(self):
        from ai4de.review_io import conventional_task
        from ai4de.scenarios import build_cases
        from ai4de.protocol import load_protocol
        from test_scenarios import make_packet
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);path=make_packet(root/'packet')
            build_cases(path,root/'cases',load_protocol(Path(__file__).resolve().parents[1]/'configs/clean_rerun.json'))
            case=root/'cases/a_no_script'
            try:task=conventional_task(path,['baseline'],root/'task',case_path=case)
            except TypeError as exc:self.fail('Conventional task needs the matched agent case: '+str(exc))
            data=json.loads(task.read_text())
            self.assertEqual((root/'task/task/prompt.txt').read_bytes(),(case/'prompt.txt').read_bytes())
            self.assertEqual({n for n in data['files'] if n.startswith('input/')},{'input/'+p.name for p in (case/'input').iterdir()})
            self.assertFalse(any('_reference' in n for n in data['files']))

    def test_assessment_revision_preserves_previous_decision_outside_run_snapshot(self):
        import ai4de.review_io as io
        self.assertTrue(callable(getattr(io,'apply_assessment',None)))
        from ai4de.scoring import run_snapshot_hash
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);run=root/'run';run.mkdir();(run/'report.txt').write_text('Fixture output')
            task={'study_id':'fixture','task_id':'assessment-001','kind':'assessment','artifact_hash':run_snapshot_hash(run)}
            rows=[{**review(p),'task_id':task['task_id'],'kind':'assessment','artifact_hash':task['artifact_hash'],
                'decision':'unresolved','blinding_broken':False,'checks':{'prose_supported':None,'scientific_reasoning_valid':True}} for p in ('ref1','ref2')]
            io.apply_assessment(run,task,rows,roster())
            original=(run/'review.json').read_bytes()
            changed=[{**r,'decision':'pass','checks':{'prose_supported':True,'scientific_reasoning_valid':True}} for r in rows]
            with self.assertRaises(FileExistsError):io.apply_assessment(run,task,changed,roster())
            io.apply_assessment(run,task,changed,roster(),supersede=True)
            self.assertEqual(run_snapshot_hash(run),task['artifact_hash'])
            self.assertEqual(json.loads((run/'review.json').read_text())['status'],'approved')
            self.assertTrue(any(p.read_bytes()==original for p in (root/'.review-history').rglob('*.json')))

    def test_observed_reference_rejects_a_legacy_single_name_approval(self):
        from test_scenarios import make_packet
        with tempfile.TemporaryDirectory() as d:
            path=make_packet(Path(d));packet=json.loads(path.read_text());packet['data_kind']='observed_study'
            packet['review']['reviewed_sha256']=packet_digest(packet);path.write_text(json.dumps(packet))
            with self.assertRaises(ValueError):validate_packet(path)

    def test_unfitted_observed_packet_cannot_be_approved(self):
        from ai4de.review_io import approve_reference
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);spec['data_kind']='observed_study'
            (root/'spec.json').write_text(json.dumps(spec));path=stage_study(root/'spec.json',root/'staged')
            task={'study_id':'fixture','task_id':'reference-fixture-v1','kind':'reference','artifact_hash':packet_digest(json.loads(path.read_text()))}
            records=[{**review(p),'artifact_hash':task['artifact_hash']} for p in ('ref1','ref2')]
            with self.assertRaises(ValueError):approve_reference(path,task,records,roster(),root/'approved')
            self.assertFalse((root/'approved').exists())

    def test_conventional_export_has_inputs_but_no_candidate_answers_or_recipe(self):
        import ai4de.review_io as io
        self.assertTrue(callable(getattr(io,'conventional_task',None)))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);(root/'spec.json').write_text(json.dumps(spec))
            path=stage_study(root/'spec.json',root/'staged')
            task=io.conventional_task(path,['baseline'],root/'task')
            data=json.loads(task.read_text())
            self.assertIn('input/counts.tsv',data['files'])
            self.assertFalse(any('reference_results' in p or p.endswith('.R') for p in data['files']))
            self.assertEqual(data['kind'],'conventional')

    def test_structural_reference_is_reviewable_without_an_impossible_fit(self):
        from ai4de.review_io import reference_task
        from ai4de.challenges import challenge_inputs
        from ai4de.reference import assemble_candidate_packet
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);(root/'spec.json').write_text(json.dumps(spec))
            path=stage_study(root/'spec.json',root/'staged');challenge_inputs(path,root/'variants')
            checks=root/'checks.json';checks.write_text(json.dumps({'status':'structural_nonidentifiability_verified_pending_independent_review','reason':'One group absent'}))
            packet=assemble_candidate_packet(root/'variants/missing_group/packet.json',{'computational_checks':checks},root/'candidate')
            preview=root/'previews';(preview/'condition').mkdir(parents=True);(preview/'condition/prompt.txt').write_text('Fixture prompt')
            (preview/'eligibility.json').write_text(json.dumps({'cases':[{'condition_id':'condition','case_path':str(preview/'condition'),'case_hash':'c'}],'excluded':[{'condition_id':'omitted','reason':'Fixture exclusion'}]}))
            try:task=reference_task(packet,['ref1','ref2'],root/'task',preview)
            except ValueError as exc:self.fail('A checked nonidentifiable task needs a structural review: '+str(exc))
            self.assertEqual(json.loads(task.read_text())['reference_kind'],'structural_nonidentifiability')
            self.assertNotIn(str(root),task.read_text())
            self.assertFalse((root/'task/controlled_tasks/eligibility.json').exists())
            self.assertEqual(json.loads(task.read_text())['eligibility']['excluded'][0]['condition_id'],'omitted')

    def test_two_real_declarations_are_required_and_hash_binds_original_packet(self):
        from ai4de.review_io import approve_reference
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);(root/'spec.json').write_text(json.dumps(spec))
            path=stage_study(root/'spec.json',root/'staged');packet=json.loads(path.read_text())
            task={'study_id':'fixture','task_id':'reference-fixture-v1','kind':'reference','artifact_hash':packet_digest(packet)}
            records=[{**review(p),'artifact_hash':task['artifact_hash']} for p in ('ref1','ref2')]
            with self.assertRaises(ValueError):approve_reference(path,task,records[:1],roster(),root/'approved')
            approved=approve_reference(path,task,records,roster(),root/'approved')
            self.assertEqual(validate_packet(approved)['review']['status'],'approved')
            self.assertEqual(validate_packet(path,False)['review']['status'],'pending')
            with self.assertRaises(ValueError):approve_reference(path,{**task,'artifact_hash':'b'*64},records,roster(),root/'bad')

    def test_return_zip_is_verified_without_extracting_untrusted_paths(self):
        from ai4de.review_io import read_return
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.zip'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('../outside','bad');z.writestr('return_manifest.json','{"files":{"../outside":"abc"}}')
            with self.assertRaises(ValueError):read_return(p)
            self.assertFalse((Path(d).parent/'outside').exists())

    def test_assessment_disagreement_stays_unresolved(self):
        from ai4de.review_io import assessment_decision
        task={'study_id':'fixture','task_id':'assessment-001','kind':'assessment','artifact_hash':'a'*64}
        a={**review(),'task_id':task['task_id'],'kind':'assessment','decision':'pass','blinding_broken':False,
           'checks':{'prose_supported':True,'scientific_reasoning_valid':True}}
        b={**a,'reviewer_id':'ref2','decision':'fail','checks':{'prose_supported':False,'scientific_reasoning_valid':True}}
        self.assertEqual(assessment_decision(task,[a,b],roster())['status'],'unresolved')
        self.assertEqual(assessment_decision(task,[a],roster())['status'],'pending')

    def test_unresolved_import_is_visible_to_scorer_without_becoming_failure(self):
        from ai4de.scoring import score_episode,run_snapshot_hash
        from ai4de.runner import run_episode
        from test_runtime_integration import episode_fixture
        from ai4de.artifacts import tree_hash
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);episode,case,runtime=episode_fixture(root)
            meta=json.loads((case/'case.json').read_text());meta['expected_claims']=[]
            (case/'case.json').write_text(json.dumps(meta));episode['case_hash']=tree_hash(case)
            with patch('ai4de.runner.call_model',return_value={'ok':True,'text':'{"action":"finish","report":{"claims":[],"summary":"fixture"}}'}):
                run_episode(episode,case,root/'runs',runtime)
            run=root/'runs'/episode['episode_id']
            from ai4de.review_io import assessment_task
            assignment=assessment_task(run,['ref1','ref2'],root/'assignment')
            self.assertIn('output/actions.json',json.loads(assignment.read_text())['files'])
            (run/'review.json').write_text(json.dumps({'status':'unresolved','run_hash':run_snapshot_hash(run),
                'reviewer':'ref1, ref2','signed_at':'2026-10-27T12:00:00+00:00'}))
            score=score_episode(run,case)
            self.assertEqual(score['review_status'],'unresolved');self.assertIsNone(score['task_pass'])


if __name__=='__main__':unittest.main()
