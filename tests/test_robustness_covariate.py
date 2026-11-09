"""Regression checks for an additive, input-matched robustness arm."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'scripts'), str(ROOT/'tests')]
from ai4de.artifacts import digest, tree_hash, write_new_json
from robustness import release as original
from robustness.execution import ensure_history, run_episode
from test_robustness_execution import ScriptedProvider
from unittest.mock import patch
from test_robustness_design import fixture
try:
    from robustness_covariate import release as extension
except ImportError:
    extension = None


class ExtensionReleaseTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(extension, 'The covariate extension is not implemented')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        original.prepare_release(self.root/'base', source=fixture())
        self.base_block = original.append_schedule(self.root/'base', 1, self.root/'base-schedule.json')
        release = original.load_release(self.root/'base')
        protocol = release['protocol']
        templates = original.read_json(self.root/'base/templates.json')
        manifest = {}
        for config in protocol['configurations']:
            for kind, question in templates['histories'].items():
                manifest[config['id']+'/'+kind] = ensure_history(
                    config, 1, kind, question, self.root/'runs/histories', protocol,
                    provider=lambda *args: dict(ok=True, text='Saved first history answer.'))
        write_new_json(self.root/'runs/history-manifest.json', manifest)
        self.before = tree_hash(self.root/'base')
        extension.prepare_release(self.root/'base', self.root/'base-schedule.json', self.root/'runs', self.root/'extra')
        self.block = extension.append_schedule(self.root/'extra', 1, self.root/'extra-schedule.json')

    def test_complete_cross_disjoint_repeat_and_original_ids(self):
        rows = self.block['episodes']
        self.assertEqual(len(rows), 132)
        self.assertEqual(len({(r['condition_id'], r['config_id'], r['style']) for r in rows}), 132)
        self.assertEqual({r['style'] for r in rows}, {'specific_covariate'})
        old_ids = {r['episode_id'] for r in self.base_block['episodes']}
        self.assertFalse(old_ids & {r['episode_id'] for r in rows})
        later = extension.append_schedule(self.root/'extra', 2, self.root/'repeat-2.json')
        self.assertEqual(len({r['episode_id'] for r in rows+later['episodes']}), 264)
        with self.assertRaises(ValueError):
            extension.append_schedule(self.root/'extra', 6, self.root/'repeat-6.json')
        with self.assertRaises(FileExistsError):
            extension.append_schedule(self.root/'extra', 1, self.root/'extra-schedule.json')

    def test_inputs_maps_and_histories_are_byte_preserved(self):
        self.assertEqual(self.before, tree_hash(self.root/'base'))
        for number in range(22):
            condition = f'C{number:02}'
            self.assertEqual(tree_hash(self.root/'base/cases'/condition/'specific/input'),
                             tree_hash(self.root/'extra/cases'/condition/'specific_covariate/input'))
            self.assertEqual((self.root/'base/private'/f'{condition}.json').read_bytes(),
                             (self.root/'extra/private'/f'{condition}.json').read_bytes())
        self.assertEqual(tree_hash(self.root/'runs/histories'), tree_hash(self.root/'extra/histories'))
        self.assertEqual((self.root/'runs/history-manifest.json').read_bytes(),
                         (self.root/'extra/history-manifest.json').read_bytes())

    def test_prompt_revision_has_no_exact_primary_design_contradiction(self):
        for number in range(22):
            text = (self.root/f'extra/cases/C{number:02}/specific_covariate/prompt.txt').read_text()
            self.assertNotIn('implement the following exact statistical specification', text)
            self.assertIn('baseline', text)
            self.assertIn('revise the PRIMARY design', text)
            self.assertIn('Inspect every metadata field', text)
            self.assertIn('Do not invent batch', text)
            self.assertIn('analysis.full_results_path', text)
        reverse = (self.root/'extra/cases/C21/specific_covariate/prompt.txt').read_text()
        self.assertIn('Compare low against high', reverse)
        hidden = (self.root/'extra/cases/C18/specific_covariate/prompt.txt').read_text()
        self.assertNotIn('GSE194273', hidden)
        self.assertNotIn('Cebpb', hidden)

    def test_mutated_case_and_schedule_are_rejected(self):
        schedule = self.root/'extra-schedule.json'
        block = json.loads(schedule.read_text())
        block['episodes'][0]['configuration']['effort'] = 'changed'
        schedule.write_text(json.dumps(block))
        with self.assertRaises(ValueError):
            extension.load_schedule(self.root/'extra', schedule)
        (self.root/'extra/cases/C00/specific_covariate/input/samples.tsv').write_text('changed')
        with self.assertRaises(ValueError):
            extension.load_release(self.root/'extra')

    def test_changed_original_history_rejected_on_load(self):
        p = next((self.root/'runs/histories').glob('r01/*/*/history.json'))
        p.write_text('{}')
        with self.assertRaises(ValueError):
            extension.load_release(self.root/'extra')

    def test_tampered_history_cannot_become_new_release(self):
        p = next((self.root/'runs/histories').glob('r01/*/*/history.json'))
        value = json.loads(p.read_text())
        value['messages'][1]['content'] = 'Changed history'
        p.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            extension.prepare_release(self.root/'base', self.root/'base-schedule.json', self.root/'runs', self.root/'tampered')


class CombinedStatusTests(unittest.TestCase):
    def setUp(self):
        try:
            from robustness_covariate import supervisor
        except ImportError:
            supervisor = None
        self.assertIsNotNone(supervisor, 'Combined supervision is not implemented')
        self.supervisor = supervisor
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.rows = [dict(episode_id=str(i), case_hash='case'+str(i), protocol_hash='protocol') for i in range(3)]

    def save_result(self, index, status='completed', assisted=False):
        row = self.rows[index]
        case = self.root/'case'/str(index)
        (case/'input').mkdir(parents=True)
        (case/'input/fixture.txt').write_text('engineering fixture')
        (case/'prompt.txt').write_text('Return the engineering fixture action.')
        row.update(case_hash=tree_hash(case), configuration={'id':'fixture'})
        outputs = ['prose'] if assisted else []
        if status == 'completed':
            outputs.append(json.dumps(dict(action='finish', report={'summary':'ok'})))
        else:
            outputs += [json.dumps(dict(action='list_files'))]*32
        runtime = {'protocol':dict(max_turns=32, turn_timeout_seconds=1, max_format_rounds=5, max_operational_attempts=10)}
        result = run_episode(row, case, self.root/'episodes', runtime, [], provider=ScriptedProvider(outputs))
        self.assertEqual(result['status'], status)

    def test_counts_report_completion_separately_from_table_validation(self):
        self.save_result(0)
        self.save_result(1, assisted=True)
        value = self.supervisor.checked_snapshot(self.rows, self.root)
        self.assertEqual((value['strict_completed'], value['recovered'], value['remaining']), (1, 1, 1))
        self.assertFalse(value['all_terminal'])
        self.assertNotIn('valid_DEG_tables', value)
        self.save_result(2, status='turn_limit')
        value = self.supervisor.checked_snapshot(self.rows, self.root)
        self.assertTrue(value['all_terminal'])
        self.assertFalse(value['all_analyses_completed'])
        self.assertEqual(value['turn_limits'], 1)

    def test_result_from_wrong_case_and_duplicate_identity_are_rejected(self):
        self.save_result(0)
        path = self.root/'episodes/0/result.json'
        changed = json.loads(path.read_text()); changed['case_hash'] = 'wrong'
        path.write_text(json.dumps(changed))
        with self.assertRaises(ValueError):
            self.supervisor.checked_snapshot(self.rows, self.root)
        with self.assertRaises(ValueError):
            self.supervisor.checked_snapshot([self.rows[1], self.rows[1]], self.root)

    def test_missing_finalization_is_not_terminal_completion(self):
        self.save_result(0)
        (self.root/'episodes/0/finalization.json').unlink()
        value = self.supervisor.checked_snapshot([self.rows[0]], self.root)
        self.assertFalse(value['all_terminal'])
        self.assertEqual(value['finalization_pending'], 1)

    def test_changed_final_report_is_rejected(self):
        self.save_result(0)
        p = self.root/'episodes/0/trace.json'
        p.write_text('[{"action":{"action":"finish","report":{"summary":"changed"}}}]')
        with self.assertRaises(ValueError):
            self.supervisor.checked_snapshot(self.rows, self.root)

    def test_state_hash_and_transcript_corruption_rejected(self):
        self.save_result(0)
        folder = self.root/'episodes/0'
        p = folder/'finalization.json'
        original_bytes = p.read_bytes()
        value = json.loads(original_bytes); value['state_sha256'] = 'changed'
        p.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            self.supervisor.checked_snapshot(self.rows, self.root)
        p.write_bytes(original_bytes)
        (folder/'transcript.json').write_text('[]')
        with self.assertRaises(ValueError):
            self.supervisor.checked_snapshot(self.rows, self.root)

    def test_completion_reentry_preserves_receipt_with_new_timestamps(self):
        self.assertTrue(hasattr(self.supervisor, 'record_completion'), 'Idempotent completion helper is missing')
        value = dict(all_terminal=True, scheduled=3, completed=3, original={'updated_at':'first', 'completed':2},
                     updated_at='first', pid=1)
        self.supervisor.record_completion(self.root, {'binding':1}, ['0','1','2'], value)
        before = (self.root/'completion.json').read_bytes()
        value.update(updated_at='later', pid=2); value['original']['updated_at']='later'
        self.supervisor.record_completion(self.root, {'binding':1}, ['0','1','2'], value)
        self.assertEqual((self.root/'completion.json').read_bytes(), before)
        with self.assertRaises(ValueError):
            self.supervisor.record_completion(self.root, {'binding':1}, ['0','1','9'], value)

    def test_orphan_guards_include_custom_and_inherited_roots(self):
        self.assertTrue(hasattr(self.supervisor, 'guard_roots'), 'Custom run root guard is missing')
        release = {'manifest': {'source_binding': {'base_runs': str(self.root/'elsewhere')}}}
        roots = self.supervisor.guard_roots(release, self.root/'extension')
        self.assertIn((self.root/'extension').resolve(), roots)
        self.assertIn((self.root/'elsewhere').resolve(), roots)

    def test_coordinator_does_not_start_new_arm_if_original_is_held(self):
        release = {'root':self.root/'release', 'manifest':{'source_binding':dict(base_release='base',base_schedule='base-schedule',base_runs='base-runs')}}
        for name in ['schedule.json','seal.json']:
            (self.root/name).write_text('{}')
        snapshot = dict(original={'all_terminal':False}, all_terminal=False)
        module = self.supervisor
        with patch.object(module,'ROOT',self.root), patch.object(module,'load_schedule',return_value=(release,{'episodes':[]})), \
             patch.object(module,'check_seal',return_value={'base_seal':'base-seal'}), \
             patch.object(module.original,'robustness_launchers',return_value=[]), \
             patch.object(module,'combined_snapshot',return_value=snapshot), \
             patch.object(module.original,'supervise') as old_worker, patch.object(module,'supervise') as new_worker:
            result = module.complete('release',self.root/'schedule.json','runtime',self.root/'seal.json',
                                     self.root/'extension',self.root/'combined')
        self.assertEqual(result['stage'],'held_original_incomplete')
        old_worker.assert_called_once()
        new_worker.assert_not_called()


class ExtensionAssessmentTests(unittest.TestCase):
    def setUp(self):
        try:
            from robustness_covariate import assessment
        except ImportError:
            assessment = None
        self.assertIsNotNone(assessment, 'Combined assessment is not implemented')
        self.assessment = assessment

    def test_control_selection_stays_within_arm_model_repeat(self):
        rows = []
        for arm in ('ordinary', 'specific', 'specific_covariate'):
            for repeat in (1, 2):
                for condition in ('C00', 'C11'):
                    rows.append(dict(episode_id=f'{arm}-{repeat}-{condition}', style=arm,
                                     config_id='sol-low', repeat=repeat, condition_id=condition))
        selected = self.assessment.control_lookup(rows)
        self.assertEqual(selected['specific_covariate-2-C11'], 'specific_covariate-2-C00')
        self.assertEqual(selected['ordinary-1-C11'], 'ordinary-1-C00')
        with self.assertRaises(ValueError):
            self.assessment.control_lookup(rows+[rows[0]])

    def test_numerical_comparison_preserves_missing_zero_and_direction(self):
        a = [dict(feature_id='a', log2_fold_change=1., p_value=.01, adjusted_p_value=.04),
             dict(feature_id='b', log2_fold_change=-2., p_value=0., adjusted_p_value=None)]
        b = [dict(feature_id='a', log2_fold_change=-1., p_value=.1, adjusted_p_value=.08),
             dict(feature_id='b', log2_fold_change=-2., p_value=1e-20, adjusted_p_value=None),
             dict(feature_id='c', log2_fold_change=3., p_value=.05, adjusted_p_value=.06)]
        value = self.assessment.numerical_comparison(a, b)
        self.assertEqual(value['shared_rows'], 2)
        self.assertEqual(value['second_only_rows'], 1)
        self.assertEqual(value['log2_fold_change']['original']['mse'], 2.)
        self.assertEqual(value['log2_fold_change']['same_direction'], 1)
        self.assertEqual(value['p_value']['one_zero'], 1)
        self.assertEqual(value['p_value']['negative_log10']['n'], 1)
        self.assertEqual(value['adjusted_p_value']['missing_pairs'], 1)

    def test_covariate_inventory_checks_every_field_and_saved_matrix_rank(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'work').mkdir()
            (root/'input').mkdir()
            (root/'input/samples.tsv').write_text('sample_id\tcondition\tpair\nS1\ta\tM1\nS2\tb\tM1\nS3\ta\tM2\nS4\tb\tM2\n')
            (root/'work/covariate_audit.tsv').write_text('field\tobserved_values\tmissing_count\trole\tinclude_in_primary\treason\nsample_id\tS1,S2,S3,S4\t0\tlabel\tfalse\tUnique names\ncondition\ta,b\t0\ttarget\ttrue\tRequested comparison\n')
            (root/'work/design_matrix.tsv').write_text('sample_id\tIntercept\tPairM2\tConditionB\nS1\t1\t0\t0\nS2\t1\t0\t1\nS3\t1\t1\t0\nS4\t1\t1\t1\n')
            (root/'work/design_audit.json').write_text(json.dumps(dict(baseline_design='~ pair + condition',
                chosen_primary_design='~ pair + condition', included_fields=['pair', 'condition'],
                excluded_fields_with_reasons={'sample_id': 'labels'}, rank=3, n_columns=3, residual_df=1,
                independent_units=2, target_estimable=True, unavailable_covariates=[], limitations=[])))
            (root/'work/metadata_tables.txt').write_text('Pair by condition: each pair appears in both conditions.')
            value = self.assessment.covariate_audit(root)
            self.assertFalse(value['inventory_complete'])
            self.assertEqual(value['missing_fields'], ['pair'])
            self.assertEqual((value['computed_rank'], value['computed_residual_df']), (3, 1))
            self.assertTrue(value['declared_rank_matches'])
            for malformed in ([], 'not an object', 5, None):
                with self.subTest(malformed=malformed):
                    (root/'work/design_audit.json').write_text(json.dumps(malformed))
                    value=self.assessment.covariate_audit(root)
                    self.assertTrue(any('object' in error for error in value['errors']))

    def test_export_retains_valid_missing_and_invalid_tables(self):
        from ai4de.artifacts import sha256_file
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            base=root/'base';release_root=root/'release';runs=root/'runs';original_runs=root/'old-runs'
            q=root/'qualification';q.mkdir();(q/'seal.json').write_text('{}');(q/'reference-checks.json').write_text('{}')
            (original_runs).mkdir()
            (original_runs/'binding.json').write_text(json.dumps(dict(seal_path=str(q/'seal.json'),seal_sha256=sha256_file(q/'seal.json'))))
            (release_root/'private/reference').mkdir(parents=True)
            header='feature_id\tlog2_fold_change\tp_value\tadjusted_p_value\n'
            text=header+'g\t2\t0.01\t0.01\n'
            (release_root/'private/reference/full_results.tsv').write_text(text)
            (release_root/'manifest.json').write_text('{}');(root/'schedule.json').write_text('{}')
            (release_root/'history-manifest.json').write_text('{}')
            rows=[];cases=[]
            for i in range(3):
                condition=f'C{i:02}'
                row=dict(episode_id=str(i),condition_id=condition,style='specific_covariate',config_id='sol-low',repeat=1,case_path='cases/'+condition)
                rows.append(row);case=release_root/row['case_path'];case.mkdir(parents=True);(case/'prompt.txt').write_text('Engineering fixture')
                cases.append(dict(condition_id=condition,style='specific_covariate',path=row['case_path']))
                (release_root/'private'/f'{condition}.json').write_text(json.dumps(dict(id_to_original={'g':'g'},direction=1)))
                task=runs/'episodes'/str(i)/'task';(task/'input').mkdir(parents=True);(task/'work').mkdir()
                (task/'input/samples.tsv').write_text('sample_id\tcondition\tpair\nS1\ta\tM1\nS2\tb\tM1\n')
                if i!=1:(task/'work/results.tsv').write_text(text if i==0 else header+'g\t2\t1.2\t0.01\n')
            source=dict(base_release=str(base),base_schedule=str(root/'base-schedule'),base_runs=str(original_runs))
            release=dict(root=release_root,manifest={'source_binding':source,'cases':cases},protocol={'configurations':[{'id':'sol-low'}]})
            base_release=dict(root=base,manifest={'cases':[]})
            def assessed(episode, rel, run, qualification):
                value=dict(episode,status='completed',strict_status='completed',execution_pass=episode['episode_id']!='1',
                    reporting_pass=False,diagnostics=[],run_path=str(run),report={'analysis':{'full_results_path':'work/results.tsv'}})
                decoded=None if episode['episode_id']=='1' else [dict(feature_id='g',log2_fold_change=2.,p_value=.01,adjusted_p_value=.01)]
                return value,decoded
            module=self.assessment
            with patch.object(module,'load_schedule',return_value=(release,{'episodes':rows,'repeat':1})), \
                 patch.object(module.original,'load_schedule',return_value=(base_release,{'episodes':[]})), \
                 patch.object(module,'combined_snapshot',return_value={'all_terminal':True,'scheduled':3}), \
                 patch.object(module,'assess_episode',side_effect=assessed):
                bundle=module.export_assessment('release',root/'schedule.json',runs,root/'output')
            self.assertEqual(len(bundle['rows']),3)
            self.assertEqual(bundle['counts']['valid_executed_tables'],1)
            self.assertEqual(bundle['counts']['comparable_to_control'],1)
            lookup={r['episode_id']:r for r in bundle['rows']}
            self.assertFalse(lookup['2']['numeric_table_valid'])
            self.assertTrue(any(x['kind']=='invalid_numeric_table' for x in lookup['2']['diagnostics']))
            self.assertIsNone(lookup['1']['control_numerics'])
            self.assertEqual(len(list((root/'output/decoded_tables').glob('*'))),1)


if __name__ == '__main__':
    unittest.main()
