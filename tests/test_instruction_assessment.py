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
            residual_df=20,independent_units=24,preserves_required_structure=True,baseline_space_equivalent=True,primary_design='~ oxygen*surgery'))
        self.assertTrue(v['defensible_structure'])
        self.assertFalse(v['fixed_formula_required'])

    def test_fixed_design_rejects_extra_dimension_and_adaptive_holds_it(self):
        m=self.module();data=dict(full_cohort=True,raw_counts_match=True,rank=5,n_columns=5,residual_df=19,
            independent_units=24,preserves_required_structure=True,baseline_space_equivalent=False)
        fixed=m.assess_design('GSE218522',data,condition_id='specific')
        self.assertTrue(fixed['fixed_formula_required']);self.assertFalse(fixed['defensible_structure'])
        adaptive=m.assess_design('GSE218522',data,condition_id='specific_covariate')
        self.assertIsNone(adaptive['defensible_structure']);self.assertEqual(adaptive['review_status'],'needs_independent_covariate_review')

    def test_malformed_claims_are_assessed_without_aborting_batch(self):
        m=self.module()
        for claims in (['bad'],None,42,[{'feature_id':['bad']}],{'gene':'bad'}):
            record=m.report_check({'claims':claims,'analysis':'not a dictionary'},{},['a'])
            self.assertFalse(record['agrees']);self.assertTrue(record['issues'])

    def test_substantive_abstention_is_distinct(self):
        m=self.module()
        self.assertEqual(m.report_kind({'analysis':{'status':'abstained'},'summary':'The requested effect is not identifiable.'}),'substantive_abstention')
        self.assertEqual(m.report_kind({'analysis':None}),'malformed_analysis_report')

    def test_receipt_inventory_must_cover_every_terminal_file(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            from ai4de.artifacts import write_new_json,sha256_file
            root=Path(tmp);rows=[dict(episode_id='one')]
            for name in ('result.json','strict.json','finalization.json','trace.json','transcript.json'):
                write_new_json(root/'episodes/one'/name,{})
            paths={str(p.relative_to(root)):sha256_file(p) for p in root.rglob('*.json')}
            m.verify_terminal_receipts(root,rows,paths)
            paths.pop('episodes/one/trace.json')
            with self.assertRaises(ValueError):m.verify_terminal_receipts(root,rows,paths)

    def test_pinned_r_inspection_uses_source_contrast_and_fresh_normalization(self):
        m=self.module();root=Path(__file__).resolve().parents[1]
        reference=root/'data/instruction-study/qualification-001/references/GSE218522/work/fit'
        if not reference.exists():self.skipTest('Real reference qualification has not been prepared')
        from ai4de.runtime import load_verified_runtime
        from ai4de.tools import TaskTools
        from instruction_study.numerics import read_table,compare_tables
        import shutil,json
        runtime=load_verified_runtime(root/'data/runtime/evaluation-001/runtime.json')
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);inputs=folder/'input';work=folder/'work';inputs.mkdir();work.mkdir()
            for name in ('counts.tsv','samples.tsv'):shutil.copyfile(root/'data/instruction-study/release-002/cases/GSE218522/specific/input'/name,inputs/name)
            shutil.copyfile(reference/'primary_fit.rds',inputs/'original.rds')
            settings=dict(study_id='GSE218522',condition_id='specific',condition_a='Normoxia_TAC',condition_b='Hypoxia_TAC')
            (inputs/'inspection_settings.json').write_text(json.dumps(settings))
            (work/'mutate.R').write_text('''suppressPackageStartupMessages(library(DESeq2))
x<-readRDS('/input/original.rds'); d<-x$dds; cd<-as.data.frame(colData(d)); cd$sizeFactor<-NULL
lab<-as.character(cd$condition); lab[as.character(cd$condition)=='Hypoxia_TAC']<-'Normoxia_TAC';lab[as.character(cd$condition)=='Normoxia_TAC']<-'Hypoxia_TAC'
cd$condition<-factor(lab,levels=levels(colData(d)$condition))
z<-DESeq(DESeqDataSetFromMatrix(counts(d),cd,~condition),quiet=TRUE)
r<-results(z,contrast=c('condition','Hypoxia_TAC','Normoxia_TAC'),alpha=.05)
saveRDS(list(dds=z,result=r),'/work/swapped.rds')
sizeFactors(x$dds)[1]<-sizeFactors(x$dds)[1]*4
saveRDS(x,'/work/changed_size_factors.rds')
''')
            tools=TaskTools(inputs,work,runtime)
            made=tools.dispatch(dict(action='run_code',path='work/mutate.R',args=[]));self.assertEqual(made['returncode'],0,made['stderr'])
            shutil.copyfile(root/'scripts/instruction_study/inspect_fit.R',work/'inspect_fit.R')
            for mutation in ('changed_size_factors','swapped'):
                shutil.copyfile(work/(mutation+'.rds'),inputs/'primary_fit.rds')
                result=tools.dispatch(dict(action='run_code',path='work/inspect_fit.R',args=[]));self.assertEqual(result['returncode'],0,result['stderr'])
                if mutation=='swapped':
                    a=read_table(work/'saved_object_results.tsv');b=read_table(work/'target_from_saved_fit.tsv')
                    self.assertEqual(compare_tables(a,b)['log2_fold_change']['same_direction'],0)
                else:
                    self.assertTrue(m.table_agreement(read_table(reference/'results.tsv'),read_table(work/'independent_replay.tsv')))
