import sys
from pathlib import Path
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import sha256_file
from ai4de.artifacts import write_new_json
try:
    from robustness import assessment
except ImportError:assessment=None


def row(key,effect,p,q):return dict(feature_id=key,log2_fold_change=effect,p_value=p,adjusted_p_value=q)


class AssessmentTests(unittest.TestCase):
    def setUp(self):self.assertIsNotNone(assessment,'Mapping-aware assessment is missing')

    def test_shuffled_ids_decode_and_reversed_effects_align(self):
        observed=[row('E2',-2,.001,.01),row('E1',1,.2,.4)]
        decoded=assessment.decode_results(observed,{'id_to_original':{'E2':'E1','E1':'E2'},'direction':-1})
        self.assertEqual(decoded,[row('E1',2,.001,.01),row('E2',-1,.2,.4)])
        with self.assertRaises(ValueError):assessment.decode_results(observed,{'id_to_original':{'E1':'E1'},'direction':1})

    def test_absent_deg_counts_in_union_and_empty_sets_are_not_perfect(self):
        a=[row('x',2,.001,.01)];b=a+[row('y',-2,.001,.01)]
        result=assessment.compare_tables(a,b)
        self.assertEqual(result['deg_jaccard_union'],.5)
        self.assertEqual(result['n_b_only'],1)
        self.assertFalse(result['whole_table_agreement'])
        empty=assessment.compare_tables([row('x',0,.5,.5)],[row('x',0,.5,.5)])
        self.assertIsNone(empty['deg_jaccard_union'])

    def test_tiny_probability_difference_is_visible_despite_legacy_tolerance(self):
        result=assessment.compare_tables([row('x',2,1e-20,1e-18)],[row('x',2,1e-10,1e-8)])
        self.assertTrue(result['whole_table_agreement'])
        self.assertEqual(result['probabilities']['p_value']['median_log10_difference'],10)
        self.assertEqual(result['probabilities']['adjusted_p_value']['median_log10_difference'],10)

    def test_zero_and_missing_probabilities_are_separate(self):
        a=[row('x',2,0,0),row('y',1,None,None)]
        b=[row('x',2,1e-12,1e-10),row('y',1,.01,.02)]
        value=assessment.compare_tables(a,b)['probabilities']['adjusted_p_value']
        self.assertEqual(value['zero_nonzero'],1);self.assertEqual(value['missing_finite'],1)
        self.assertIsNone(value['median_log10_difference'])

    def test_saved_table_requires_actual_producing_code_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            task=Path(directory);(task/'work').mkdir()
            code=task/'work/a.R';code.write_text('print(1)')
            table=task/'work/result.tsv';table.write_text('fixture')
            report={'code_path':'work/a.R','full_results_path':'work/result.tsv'}
            trace=[{'action':{'action':'run_code'},'observation':{'returncode':0,'code_path':'work/a.R',
                'code_sha256':sha256_file(code),'produced_files':{'work/result.tsv':sha256_file(table)}}}]
            self.assertTrue(assessment.artifact_evidence(task,report,trace)['pass'])
            code.write_text('print(2)')
            self.assertFalse(assessment.artifact_evidence(task,report,trace)['pass'])

    def test_claims_compared_to_own_displayed_row_not_true_gene_name(self):
        claims=[dict(feature_id='E2',gene_name='Cebpb',log2_fold_change=2,adjusted_p_value=.01,decision='up')]
        result=assessment.claim_value_checks(claims,[row('E2',2,.001,.01)],['E2'],{'E2':'Cebpb'})
        self.assertTrue(result['pass'])
        claims[0]['log2_fold_change']=-2
        self.assertFalse(assessment.claim_value_checks(claims,[row('E2',2,.001,.01)],['E2'],{'E2':'Cebpb'})['pass'])

    def test_reversal_uses_executed_reference_and_verifies_its_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);table=root/'reference-fits/C21/work/fit/results.tsv';table.parent.mkdir(parents=True)
            table.write_text('feature_id\tlog2_fold_change\tp_value\tadjusted_p_value\nx\t-2.1\t0.01\t0.02\n')
            write_new_json(root/'reference-checks.json',{'status':'passed','conditions':[{'condition_id':'C21','output_sha256':sha256_file(table)}]})
            result=assessment.reference_for_condition({'root':root},'C21',root)
            self.assertEqual(result[0]['log2_fold_change'],2.1)
            table.write_text('changed')
            with self.assertRaises(ValueError):assessment.reference_for_condition({'root':root},'C21',root)


if __name__=='__main__':unittest.main()
