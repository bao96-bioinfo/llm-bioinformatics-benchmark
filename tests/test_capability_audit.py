"""Independent small examples catch misleading comparisons and lost evidence."""
import json
from pathlib import Path
import tempfile
import unittest

from analysis.capability_audit import (
    artifact_evidence, compare_result_tables, reporting_discrepancies, cumulative_time,
)
from ai4de.artifacts import sha256_file


def row(fid, effect, p=.01, q=.02):
    return {'feature_id':fid,'log2_fold_change':effect,'p_value':p,'adjusted_p_value':q}


class ComparisonTests(unittest.TestCase):
    def test_effect_rank_correlation_uses_average_ranks_for_ties(self):
        result=compare_result_tables([row('a',1),row('b',1),row('c',3)],[row('a',1),row('b',2),row('c',3)],{'comparison_compatibility':'matched'})
        self.assertAlmostEqual(result['lfc_spearman'],.8660254037844386)

    def test_changed_universe_keeps_coverage_separate_from_shared_agreement(self):
        result=compare_result_tables([row('a',2),row('b',-2)],[row('a',2),row('c',-2)],{'comparison_compatibility':'matched'})
        self.assertEqual(result['n_shared'],1)
        self.assertEqual(result['n_agent_only'],1)
        self.assertEqual(result['n_published_only'],1)
        self.assertEqual(result['lfc_sign_agreement'],1)
        self.assertFalse(result['same_feature_universe'])

    def test_reversal_requires_explicit_orientation(self):
        result=compare_result_tables([row('a',2),row('b',-3)],[row('a',-2),row('b',3)],{'comparison_compatibility':'matched','effect_multiplier':-1})
        self.assertEqual(result['n_rows_with_equal_numbers'],2)
        self.assertEqual(result['lfc_sign_agreement'],1)

    def test_missing_values_are_not_zero_or_direction_agreement(self):
        result=compare_result_tables([row('a',None,None,None)],[row('a',0,None,None)],{'comparison_compatibility':'matched'})
        self.assertEqual(result['n_finite_effect_pairs'],0)
        self.assertIsNone(result['lfc_sign_agreement'])
        self.assertEqual(result['n_rows_with_equal_numbers'],0)

    def test_duplicate_ids_are_rejected_instead_of_overwritten(self):
        with self.assertRaises(ValueError):
            compare_result_tables([row('a',1),row('a',2)],[row('a',1)],{'comparison_compatibility':'matched'})

    def test_wrong_contrast_is_unassessed_not_low_agreement(self):
        result=compare_result_tables([row('a',2)],[row('a',-2)],{'comparison_compatibility':'different_contrast'})
        self.assertEqual(result['status'],'not_comparable')
        self.assertNotIn('lfc_sign_agreement',result)

    def test_selected_table_cannot_establish_complete_gene_universe(self):
        result=compare_result_tables([row('a',2)],[row('a',2)],{'comparison_compatibility':'matched','coverage':'selected_DEGs'})
        self.assertFalse(result['full_table_comparison'])
        self.assertEqual(result['n_shared'],1)


class ReportingTests(unittest.TestCase):
    def test_rounding_and_withholding_are_not_labelled_invention(self):
        actual={'a':row('a',2,q=.00163561107430906),'b':row('b',2,q=None)}
        report={'analysis':{'n_up':1,'n_down':0,'settings':{'method':'DESeq2'},'design':'~ condition'},
                'claims':[{'feature_id':'a','log2_fold_change':2,'adjusted_p_value':.0016,'decision':'up'},
                          {'feature_id':'b','log2_fold_change':None,'adjusted_p_value':None,'decision':'undetermined'}]}
        found=reporting_discrepancies(report,actual)
        self.assertEqual({r['category'] for r in found},{'rounding_compatible_difference','withheld_effect_with_unavailable_q'})

    def test_direction_counts_are_checked_separately(self):
        report={'analysis':{'n_up':0,'n_down':1,'settings':{'method':'DESeq2'},'design':'~condition'},
                'claims':[{'feature_id':'a','log2_fold_change':2,'adjusted_p_value':.02,'decision':'up'}]}
        found=reporting_discrepancies(report,{'a':row('a',2)})
        self.assertEqual([r['category'] for r in found],['direction_count_mismatch'])
        self.assertEqual(found[0]['computed'],{'up':1,'down':0})

    def test_conservative_missing_q_decision_is_distinguished(self):
        report={'analysis':{'n_up':0,'n_down':0,'settings':'DESeq2 defaults','design':'~condition'},
                'claims':[{'feature_id':'a','log2_fold_change':.4,'adjusted_p_value':None,'decision':'undetermined'}]}
        found=reporting_discrepancies(report,{'a':row('a',.4,q=None)})
        self.assertEqual({r['category'] for r in found},{'conservative_missing_value_decision','settings_as_text'})


class EvidenceTests(unittest.TestCase):
    def test_driver_must_have_current_code_and_result_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            task=Path(tmp);(task/'work').mkdir()
            (task/'work/analysis.R').write_text('write.table(...)')
            (task/'work/driver.R').write_text("path <- '/work/analysis.R'\nsource(path)\n")
            (task/'work/results.tsv').write_text('actual saved values')
            analysis={'code_path':'work/analysis.R','full_results_path':'work/results.tsv'}
            obs={'code_path':'work/driver.R','code_sha256':sha256_file(task/'work/driver.R'),'returncode':0,
                 'produced_files':{p:sha256_file(task/p) for p in ['work/analysis.R','work/results.tsv']}}
            trace=[{'action':{'action':'run_code'},'observation':obs}]
            found=artifact_evidence(task,analysis,trace)
            self.assertFalse(found['direct_execution'])
            self.assertTrue(found['driver_execution'])
            (task/'work/driver.R').write_text('changed after execution')
            self.assertFalse(artifact_evidence(task,analysis,trace)['driver_execution'])

    def test_timing_deduplicates_paths_and_retains_missing_segments(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths=[Path(tmp)/'a',Path(tmp)/'b']
            for p in paths:p.mkdir()
            (paths[0]/'result.json').write_text(json.dumps({'started_at':'2026-01-01T00:00:00+00:00','finished_at':'2026-01-01T00:01:00+00:00'}))
            result=cumulative_time([paths[0],paths[0],paths[1]])
            self.assertEqual(result['n_segments'],2)
            self.assertEqual(result['known_seconds'],60)
            self.assertIsNone(result['total_seconds'])
            self.assertEqual(result['missing_segments'],1)


if __name__=='__main__':unittest.main()
