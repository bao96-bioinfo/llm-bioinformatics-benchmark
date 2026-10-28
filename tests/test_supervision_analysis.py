import unittest
from pathlib import Path
import tempfile


def scheduled():
    return [{'pair_id':sid+str(rep),'study_id':sid,'domain':'domain1','role':'pilot_new','config_id':'c','repeat':rep,
             'configuration_display':{'id':'c','label':'Configuration','color':'#2166AC','order':0}}
            for sid,n in [('s1',1),('s2',2)] for rep in range(1,n+1)]


class SupervisionAnalysisTests(unittest.TestCase):
    def test_pairs_keep_shared_cost_once_and_studies_have_equal_weight(self):
        from ai4de.supervision_analysis import summarize_supervision
        rows=[]
        for s in scheduled():
            rows.append({'pair_id':s['pair_id'],'data_kind':'observed_study','shared_model_calls':2,
                         'self_review':{'task_pass':False,'model_calls':3,'takeover':False},
                         'expert':{'task_pass':s['study_id']=='s1','active_seconds':120,'model_calls':4,'takeover':False}})
        result=summarize_supervision(scheduled(),rows)
        self.assertAlmostEqual(result['estimates'][0]['mean_difference'],.5)
        self.assertEqual(result['total_model_calls'],27)
        self.assertEqual(result['estimates'][0]['expert_minutes'],2)

    def test_missing_unresolved_and_takeover_do_not_become_agent_success(self):
        from ai4de.supervision_analysis import summarize_supervision
        schedule=scheduled()[:1]
        row={'pair_id':schedule[0]['pair_id'],'data_kind':'observed_study','shared_model_calls':1,
             'self_review':{'task_pass':True,'model_calls':1,'takeover':False},
             'expert':{'task_pass':True,'model_calls':1,'active_seconds':100,'takeover':True}}
        self.assertEqual(summarize_supervision(schedule,[row])['estimates'][0]['mean_difference'],-1)
        row['expert']['task_pass']=None
        self.assertIsNone(summarize_supervision(schedule,[row])['estimates'][0]['mean_difference'])
        self.assertEqual(summarize_supervision(schedule,[])['n_missing'],1)

    def test_empty_scientific_data_does_not_create_empirical_panels(self):
        from ai4de.supervision_analysis import summarize_supervision,plot_supervision_panel
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(plot_supervision_panel('quality',summarize_supervision(scheduled(),[]),Path(d)),[])
            self.assertFalse(list(Path(d).iterdir()))


if __name__=='__main__':unittest.main()
