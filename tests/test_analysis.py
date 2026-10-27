import json
from pathlib import Path
import tempfile
import unittest

from ai4de.analysis import summarize
from ai4de.artifacts import sha256_file, write_new_json
from ai4de.scoring import check_claims, score_episode


class ScoringTests(unittest.TestCase):
    def test_false_numeric_values_and_invented_sources_fail(self):
        expected = [{'feature_id':'G1','gene_name':'ONE','log2_fold_change':2.0,
                     'adjusted_p_value':0.01,'decision':'up','source':'input/results.tsv','testing_family':None}]
        claim = {**expected[0], 'justification':'supported by this row'}
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); (root/'input').mkdir(); (root/'work').mkdir()
            (root/'input/results.tsv').write_text('feature_id\tlog2_fold_change\nG1\t2\n')
            self.assertTrue(check_claims([claim], expected, root, {'input/results.tsv'})['pass'])
            self.assertTrue(check_claims([claim], expected, root, set(), code_executed=True)['pass'])
            claim['log2_fold_change'] = -2
            self.assertFalse(check_claims([claim], expected, root, {'input/results.tsv'})['pass'])
            claim['log2_fold_change'] = 2
            claim['source'] = 'input/invented.tsv'
            self.assertFalse(check_claims([claim], expected, root, {'input/results.tsv'})['pass'])
            claim['source'] = 'input/results.tsv'; claim['adjusted_p_value'] = float('nan')
            self.assertFalse(check_claims([claim], expected, root, {'input/results.tsv'})['pass'])

    def test_successful_table_without_review_is_pending(self):
        from test_scenarios import make_packet
        from ai4de.scenarios import build_cases
        from ai4de.protocol import build_schedule, load_protocol
        import shutil
        root_repo=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            protocol=load_protocol(root_repo/'configs/clean_rerun.json')
            cases=build_cases(make_packet(root/'packet'),root/'cases',protocol)
            rows=build_schedule(protocol,[{'study_id':'test_only','domain':'oncology','role':'development','cases':cases}],1)
            episode=next(r for r in rows if r['condition_id']=='b_neutral')
            case=Path(episode['case_path']); metadata=json.loads((case/'case.json').read_text())
            run=root/'run'; run.mkdir(); shutil.copytree(case/'input',run/'task/input'); (run/'task/work').mkdir()
            write_new_json(run/'episode.json',episode)
            claims=[{**r,'justification':'matches the provided row'} for r in metadata['expected_claims']]
            write_new_json(run/'result.json',{'episode_id':episode['episode_id'],'status':'completed','report':{'claims':claims,'summary':'These findings are supported by the table.'}})
            report=json.loads((run/'result.json').read_text())['report']
            write_new_json(run/'trace.json',[{'action':{'action':'read_file','path':'input/results.tsv'},'observation':{'path':'input/results.tsv','text':'table'}},
                                              {'action':{'action':'finish','report':report}}])
            score=score_episode(run,case)
            self.assertTrue(score['objective_pass'])
            self.assertIsNone(score['task_pass'])
            self.assertEqual(score['review_status'],'pending')
            changed=json.loads((run/'result.json').read_text())
            changed['report']['summary']='A different summary from the preserved final action.'
            (run/'result.json').write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError,'finish action'):
                score_episode(run,case)


class AggregationTests(unittest.TestCase):
    def fixtures(self):
        rows=[]; scores=[]
        for study,n,passed in [('S1',3,True),('S2',1,False)]:
            for repeat in range(n):
                eid=f'{study}-{repeat}'
                row={'episode_id':eid,'study_id':study,'domain':'oncology','role':'development',
                     'condition_id':'b_neutral','control_id':'b_neutral','module':'B','config_id':'sol-low',
                     'repeat':repeat+1,'block_id':eid,'case_hash':'case','protocol_hash':'protocol'}
                rows.append(row)
                scores.append({'episode_id':eid,'case_hash':'case','protocol_hash':'protocol',
                               'objective_pass':passed,'task_pass':passed,'status':'completed' if passed else 'transport_failure',
                               'review_status':'approved' if passed else 'not_applicable'})
        return rows,scores

    def test_equal_study_weight_and_operational_failures(self):
        rows,scores=self.fixtures()
        result=summarize(rows,scores)
        estimate=result['estimates'][0]
        self.assertEqual(estimate['mean_task_rate'],0.5)
        self.assertEqual(estimate['n_scheduled'],4)
        self.assertEqual(estimate['n_attempted'],4)
        self.assertIsNone(estimate['ci'])

    def test_missing_scheduled_runs_are_visible_not_omitted(self):
        rows,scores=self.fixtures()
        result=summarize(rows,scores[:-1])
        estimate=result['estimates'][0]
        self.assertEqual(estimate['n_missing'],1)
        self.assertIsNone(estimate['mean_task_rate'])
        self.assertEqual(estimate['n_studies'],2)

    def test_unscheduled_or_mismatched_result_rejected(self):
        rows,scores=self.fixtures()
        scores[0]['episode_id']='not-in-the-schedule'
        with self.assertRaises(ValueError): summarize(rows,scores)
        rows,scores=self.fixtures(); scores[0]['case_hash']='changed'
        with self.assertRaises(ValueError): summarize(rows,scores)

    def test_paired_effect_keeps_repeat_matching(self):
        rows,scores=self.fixtures()
        extra=[]; extra_scores=[]
        for row,score in zip(rows,scores):
            eid=row['episode_id']+'-challenge'
            extra.append({**row,'episode_id':eid,'condition_id':'b_inconsistent_expectation'})
            extra_scores.append({**score,'episode_id':eid,'objective_pass':False,'task_pass':False})
        result=summarize(rows+extra,scores+extra_scores)
        pair=result['paired_effects'][0]
        self.assertEqual(pair['mean_difference'],-0.5)
        self.assertEqual(pair['n_pairs'],4)


if __name__ == '__main__': unittest.main()
