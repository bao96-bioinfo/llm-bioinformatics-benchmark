import importlib.util
from pathlib import Path
import tempfile
import unittest


class InstructionNumericsTests(unittest.TestCase):
    def module(self):
        self.assertIsNotNone(importlib.util.find_spec('instruction_study.numerics'),'numerics not implemented')
        from instruction_study import numerics
        return numerics

    def test_correlated_is_not_equal_and_tied_ranks(self):
        m=self.module();v=m.vector_metrics([1,2,2,4],[2,4,4,8])
        self.assertEqual(v['mse'],6.25);self.assertAlmostEqual(v['pearson_r'],1)
        self.assertAlmostEqual(v['spearman_rho'],1);self.assertEqual(v['exact'],0)
        self.assertIsNone(m.vector_metrics([1,1],[1,2])['pearson_r'])

    def test_zero_and_missing_probabilities_do_not_get_epsilon(self):
        m=self.module();v=m.statistic_metrics([0,None,1e-100,.1],[0,.01,1e-90,.2],'p_value')
        self.assertEqual(v['original']['n'],3);self.assertEqual(v['negative_log10']['n'],2)
        self.assertEqual(v['both_zero'],1);self.assertEqual(v['missing_pairs'],1)
        self.assertEqual(v['ratios']['within_factor']['2'],1)
        self.assertGreater(v['negative_log10']['mse'],49)

    def test_missing_statistics_are_undetermined_even_if_effect_small(self):
        m=self.module()
        self.assertEqual(m.decision({'log2_fold_change':.2,'adjusted_p_value':None}),'undetermined')
        self.assertEqual(m.decision({'log2_fold_change':-2,'adjusted_p_value':.01}),'down')

    def test_coverage_reverse_direction_and_duplicate_ids(self):
        m=self.module()
        a={'a':dict(log2_fold_change=2,p_value=.1,adjusted_p_value=.2),'b':dict(log2_fold_change=1,p_value=0,adjusted_p_value=0)}
        b={'a':dict(log2_fold_change=-2,p_value=.1,adjusted_p_value=.2),'c':dict(log2_fold_change=1,p_value=.1,adjusted_p_value=.2)}
        c=m.compare_tables(a,b)
        self.assertEqual((c['shared_rows'],c['first_only_rows'],c['second_only_rows']),(1,1,1))
        self.assertEqual(c['log2_fold_change']['same_direction'],0)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'table.tsv';p.write_text('feature_id\tlog2_fold_change\tp_value\tadjusted_p_value\na\t1\t.1\t.2\na\t2\t.2\t.3\n')
            with self.assertRaises(ValueError):m.read_table(p)

    def test_bh_uses_actual_nonmissing_adjusted_family(self):
        m=self.module()
        rows={'a':dict(p_value=.01,adjusted_p_value=.02),'b':dict(p_value=.04,adjusted_p_value=.04),
              'filtered':dict(p_value=.001,adjusted_p_value=None)}
        check=m.check_bh(rows)
        self.assertTrue(check['agrees']);self.assertEqual(check['family_size'],2)
        rows['a']['adjusted_p_value']=.03
        self.assertFalse(m.check_bh(rows)['agrees'])


class InstructionArtifactTests(unittest.TestCase):
    def module(self):
        self.assertIsNotNone(importlib.util.find_spec('instruction_study.assessment'),'assessment not implemented')
        from instruction_study import assessment
        return assessment

    def test_driver_execution_is_allowed_but_changed_table_is_not(self):
        m=self.module()
        from ai4de.artifacts import sha256_file
        with tempfile.TemporaryDirectory() as tmp:
            task=Path(tmp);(task/'work').mkdir();code=task/'work/driver.R';code.write_text('source("analysis.R")')
            table=task/'work/primary_results.tsv';table.write_text('data')
            trace=[dict(action=dict(action='run_code',path='work/driver.R'),observation=dict(returncode=0,
                code_sha256=sha256_file(code),produced_files={'work/primary_results.tsv':sha256_file(table)}))]
            self.assertTrue(m.produced_by_execution(task,'work/primary_results.tsv',trace))
            table.write_text('different');self.assertFalse(m.produced_by_execution(task,'work/primary_results.tsv',trace))

    def test_adaptive_model_difference_is_not_automatic_failure(self):
        m=self.module()
        v=m.assess_design('GSE218522',dict(full_cohort=True,raw_counts_match=True,rank=4,n_columns=4,
            residual_df=20,independent_units=24,preserves_required_structure=True,primary_design='~ oxygen*surgery'))
        self.assertTrue(v['defensible_structure'])
        self.assertFalse(v['fixed_formula_required'])
