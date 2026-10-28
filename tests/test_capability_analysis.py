import copy
import importlib
import unittest


def records():
    rows=[];scores=[]
    for study,domain in [('one','domain_a'),('two','domain_a'),('three','domain_b')]:
        for condition in ('ordinary','specific'):
            eid=study+'-'+condition
            rows.append({'episode_id':eid,'study_id':study,'domain':domain,'role':'pilot_new','module':'A',
                'condition_id':condition,'control_id':'ordinary','config_id':'fixture','repeat':1,
                'configuration_display':{'id':'fixture','label':'Fixture','color':'#555555','order':0},
                'case_hash':eid,'protocol_hash':'protocol'})
            passed=condition=='specific' or study=='three'
            scores.append({'episode_id':eid,'case_hash':eid,'protocol_hash':'protocol','data_kind':'observed_study',
                'status':'completed','assessment_basis':'computational_protocol','execution_pass':True,
                'reporting_pass':True,'reference_agreement':passed,'workflow_conformance':passed,
                'elapsed_seconds':60,'paper_comparison':None})
    return rows,scores


class CapabilityAnalysisTests(unittest.TestCase):
    def summarizer(self):
        try:return importlib.import_module('ai4de.capability_analysis').summarize_capability
        except ModuleNotFoundError:self.fail('Missing capability summarizer')

    def test_equal_domain_weights_and_paired_instruction_effect(self):
        summary=self.summarizer()(*records())
        estimate=next(e for e in summary['estimates'] if e['endpoint']=='reference_agreement' and e['condition_id']=='ordinary')
        self.assertEqual(estimate['mean'],.5)
        effect=next(e for e in summary['instruction_effects'] if e['endpoint']=='reference_agreement')
        self.assertEqual(effect['mean_difference'],.5)
        self.assertIsNone(effect['ci'])

    def test_partial_batch_and_outage_are_visible_and_suppress_estimates(self):
        summarize=self.summarizer();schedule,scores=records()
        summary=summarize(schedule,scores[:-1]);self.assertEqual(summary['n_missing'],1)
        estimate=next(e for e in summary['estimates'] if e['endpoint']=='workflow_conformance' and e['condition_id']=='specific')
        self.assertIsNone(estimate['mean'])
        scores[-1].update(status='transport_failure',execution_pass=None,reporting_pass=None,reference_agreement=None,workflow_conformance=None)
        summary=summarize(schedule,scores);self.assertEqual(summary['n_execution_holds'],1)
        self.assertIsNone(next(e for e in summary['instruction_effects'] if e['endpoint']=='reference_agreement')['mean_difference'])

    def test_duplicate_or_stale_scores_rejected(self):
        summarize=self.summarizer();schedule,scores=records()
        with self.assertRaises(ValueError):summarize(schedule,scores+[scores[0]])
        scores[0]['case_hash']='wrong'
        with self.assertRaises(ValueError):summarize(schedule,scores)


if __name__=='__main__':unittest.main()
