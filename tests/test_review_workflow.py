import copy
import unittest

from ai4de.review_workflow import validate_roster, validate_review, reference_decision


def roster():
    return [{'study_id':'fixture','person_id':person,'roles':roles}
            for person,roles in [('ref1',['reference','assessment']),('ref2',['reference','assessment']),
                                 ('expert',['supervision']),('baseline',['conventional'])]]


def review(person='ref1'):
    return {'schema_version':1,'kind':'reference','study_id':'fixture','task_id':'reference-fixture-v1',
            'reviewer_id':person,'artifact_hash':'a'*64,'signed_at':'2026-10-27T12:00:00+00:00',
            'active_seconds':3600,'decision':'approved','notes':'Software fixture only.',
            'checks':{'source_cohort_assessed':True,'design_assessed':True,'annotation_assessed':True,
                      'independent_analysis_completed':True,'task_answers_assessed':True}}


class ReviewWorkflowTests(unittest.TestCase):
    def test_failing_assessment_cannot_have_only_passing_checks(self):
        task={'study_id':'fixture','task_id':'assessment-001','kind':'assessment','artifact_hash':'a'*64}
        record={**review(),'task_id':task['task_id'],'kind':'assessment','decision':'fail','blinding_broken':False,
                'checks':{'prose_supported':True,'scientific_reasoning_valid':True}}
        with self.assertRaises(ValueError):validate_review(record,task,roster())

    def test_role_exposure_is_checked_before_creating_an_assignment(self):
        from ai4de.review_workflow import authorize_assignment
        task={'study_id':'fixture','kind':'supervision','assigned_reviewers':['expert']}
        authorize_assignment(task,roster(),[])
        with self.assertRaises(ValueError):authorize_assignment({**task,'assigned_reviewers':['ref1']},roster(),[])
        with self.assertRaises(ValueError):authorize_assignment(task,roster(),[{'study_id':'fixture','person_id':'expert','kind':'reference'}])

    def test_prior_reference_exposure_disqualifies_supervisor_even_after_role_reassignment(self):
        from ai4de.review_workflow import validate_exposures
        for role,person,exposure in [('supervision','expert','reference'),('supervision','expert','model_output'),('conventional','baseline','model_output')]:
            with self.subTest(role=role),self.assertRaises(ValueError):
                validate_exposures(roster(),[{'study_id':'fixture','person_id':person,'kind':exposure}])
        validate_exposures(roster(),[{'study_id':'other','person_id':'expert','kind':'reference'}])

    def test_feedback_cannot_cite_hidden_reference_sources(self):
        task={'study_id':'fixture','task_id':'design-001','kind':'supervision','artifact_hash':'a'*64,
              'checkpoint':'design','allowed_sources':['input/samples.tsv']}
        record={**review('expert'),'kind':'supervision','task_id':'design-001','checkpoint':'design',
                'decision':'revise','checks':{},'feedback':'Use hidden answer.',
                'source_citations':['_reference/results.tsv'],'takeover':False,'contains_computed_results':False}
        with self.assertRaises(ValueError):validate_review(record,task,roster())

    def test_roles_require_independent_people_and_reject_same_study_exposure(self):
        validate_roster(roster(),['fixture'],conventional_studies=['fixture'])
        for conflict in ('reference','assessment','conventional'):
            bad=roster();bad[2]['roles'].append(conflict)
            with self.subTest(conflict=conflict),self.assertRaises(ValueError):
                validate_roster(bad,['fixture'],conventional_studies=['fixture'])
        bad=roster();bad[1]['person_id']=' REF1 '
        with self.assertRaises(ValueError): validate_roster(bad,['fixture'])
        with self.assertRaises(ValueError): validate_roster(roster()[:1],['fixture'])
        validate_roster([],['fixture'],require_complete=False)

    def test_cross_study_rotation_is_allowed_but_same_study_roles_are_not(self):
        rows=roster()+[{**row,'study_id':'other','person_id':{'expert':'ref1','ref1':'expert'}.get(row['person_id'],row['person_id'])} for row in roster()]
        validate_roster(rows,['fixture','other'],conventional_studies=['fixture','other'])

    def test_reviews_bind_person_task_and_exact_artifact_bytes(self):
        task={'study_id':'fixture','task_id':'reference-fixture-v1','kind':'reference','artifact_hash':'a'*64}
        validate_review(review(),task,roster())
        for key,value in [('artifact_hash','b'*64),('task_id','wrong'),('reviewer_id','expert'),
                          ('active_seconds',-1),('signed_at','yesterday'),('notes','')]:
            bad=review();bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError): validate_review(bad,task,roster())
        bad=review();bad['checks']['independent_analysis_completed']=False
        with self.assertRaises(ValueError):validate_review(bad,task,roster())
        bad['decision']='changes_required';validate_review(bad,task,roster())

    def test_one_review_or_unresolved_disagreement_cannot_approve(self):
        task={'study_id':'fixture','task_id':'reference-fixture-v1','kind':'reference','artifact_hash':'a'*64}
        self.assertEqual(reference_decision(task,[review()],roster())['status'],'pending')
        self.assertEqual(reference_decision(task,[review(),review('ref2')],roster())['status'],'approved')
        disputed=review('ref2');disputed['decision']='unresolved';disputed['checks']['design_assessed']=None
        self.assertEqual(reference_decision(task,[review(),disputed],roster())['status'],'unresolved')
        with self.assertRaises(ValueError): reference_decision(task,[review(),review()],roster())

    def test_feedback_records_time_overrun_and_takeover_without_becoming_reference_approval(self):
        task={'study_id':'fixture','task_id':'design-001','kind':'supervision','artifact_hash':'a'*64,'checkpoint':'design'}
        record={**review('expert'),'kind':'supervision','task_id':'design-001','checkpoint':'design',
                'decision':'revise','active_seconds':901,'checks':{},'feedback':'Check the patient column.',
                'source_citations':['input/samples.tsv'],'takeover':False,'contains_computed_results':False}
        validated=validate_review(record,task,roster())
        self.assertTrue(validated['time_allowance_exceeded'])
        bad=copy.deepcopy(record);bad['contains_computed_results']=True
        with self.assertRaises(ValueError):validate_review(bad,task,roster())
        bad.update({'decision':'takeover','takeover':True});validate_review(bad,task,roster())
        bad=copy.deepcopy(record);bad['checkpoint']='draft'
        with self.assertRaises(ValueError):validate_review(bad,task,roster())


if __name__=='__main__':unittest.main()
