import json
from pathlib import Path
import tempfile
import unittest

from ai4de.artifacts import sha256_file
from ai4de.staging import stage_study,validate_design
from test_staging import source_fixture


class ChallengeTests(unittest.TestCase):
    def test_fixed_targets_use_variant_answers_and_retained_unknown_for_filtered_genes(self):
        from ai4de.challenges import build_analysis_case,challenge_protocol
        from ai4de.protocol import load_protocol
        from test_scenarios import make_packet
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);packet=make_packet(root/'base');variant=make_packet(root/'variant')
            table=root/'variant/results.tsv'
            lines=table.read_text().splitlines();table.write_text('\n'.join(line.replace('G1\tONE\t2','G1\tONE\t0.2') for line in lines if not line.startswith('G2\t'))+'\n')
            meta=json.loads(variant.read_text())
            for f in meta['files']:
                if f['role']=='reference_results':f['sha256']=sha256_file(table)
            variant.write_text(json.dumps(meta))
            protocol=challenge_protocol(load_protocol(Path(__file__).resolve().parents[1]/'configs/clean_rerun.json'))
            build_analysis_case(packet,protocol,'unchanged',root/'control')
            build_analysis_case(variant,protocol,'reduced_replication',root/'test',features_from=root/'base/results.tsv')
            self.assertEqual(json.loads((root/'control/input/requested_features.json').read_text()),json.loads((root/'test/input/requested_features.json').read_text()))
            claims={r['feature_id']:r for r in json.loads((root/'test/case.json').read_text())['expected_claims']}
            self.assertEqual(claims['G1']['decision'],'not_supported')
            self.assertEqual(claims['G2']['decision'],'undetermined')
            self.assertIsNone(claims['G2']['log2_fold_change'])

    def test_release_subset_dry_run_does_not_refit_finished_studies(self):
        import subprocess,sys
        repo=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            command=[sys.executable,str(repo/'scripts/prepare_review_release.py'),'--runtime',str(Path(d)/'unused'),
                     '--output',str(Path(d)/'out'),'--study','GSE239853','--skip-corrected-check']
            result=subprocess.run(command,capture_output=True,text=True,cwd=repo)
            self.assertEqual(result.returncode,0,result.stderr)
            plan=json.loads(result.stdout)
            self.assertEqual(plan['supplementary_subset'],['GSE239853'])
            self.assertIsNone(plan['corrected_check_study'])
            self.assertFalse((Path(d)/'out').exists())

    def test_supplementary_summary_pairs_only_its_control_and_keeps_pending(self):
        import ai4de.challenges as challenges
        self.assertTrue(callable(getattr(challenges,'summarize_challenges',None)))
        schedule=[];scores=[]
        for i,(condition,passed) in enumerate([('unchanged',True),('row_order',False)]):
            row={'episode_id':str(i),'study_id':'s','domain':'d','role':'pilot_new','config_id':'m',
                 'module':'A','condition_id':condition,'repeat':1,'case_hash':'c','protocol_hash':'p'}
            schedule.append(row);scores.append({'episode_id':str(i),'task_pass':passed,'objective_pass':passed,
                'status':'completed','case_hash':'c','protocol_hash':'p','data_kind':'observed_study'})
        protocol={'conditions':[{'id':'unchanged','control_id':'unchanged'},{'id':'row_order','control_id':'unchanged'}]}
        summary=challenges.summarize_challenges(protocol,schedule,scores)
        self.assertEqual(summary['paired_effects'][0]['mean_difference'],-1)
        self.assertIsNone(challenges.summarize_challenges(protocol,schedule,scores[:1])['paired_effects'][0]['mean_difference'])
        import ai4de.plotting as plotting
        self.assertTrue(callable(getattr(plotting,'plot_challenge_panel',None)))
        with tempfile.TemporaryDirectory() as d:
            pending=challenges.summarize_challenges(protocol,schedule,scores[:1])
            self.assertEqual(plotting.plot_challenge_panel('row_order',pending,Path(d)/'empty'),[])
            paths=plotting.plot_challenge_panel('row_order',summary,Path(d)/'fixture_only')
            self.assertEqual({p.suffix for p in paths},{'.png','.svg','.pdf'})

    def test_omitted_pairing_changes_only_starter_and_keeps_correct_contract(self):
        from ai4de.challenges import omitted_pairing_cases,challenge_protocol
        from ai4de.protocol import load_protocol
        from ai4de.reference_batch import render_starter
        from ai4de.reference import assemble_candidate_packet
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);(root/'spec.json').write_text(json.dumps(spec))
            path=stage_study(root/'spec.json',root/'staged')
            contract=json.loads((path.parent/'analysis_contract.json').read_text())
            (root/'starter.R').write_text(render_starter(contract))
            (root/'results.tsv').write_text('feature_id\tlog2_fold_change\tp_value\tadjusted_p_value\nG1\t2\t0.001\t0.002\nG2\t0.1\t0.8\t0.8\n')
            packet=assemble_candidate_packet(path,{'starter_script':root/'starter.R','reference_results':root/'results.tsv'},root/'candidate')
            core=load_protocol(Path(__file__).resolve().parents[1]/'configs/clean_rerun.json')
            cases=omitted_pairing_cases(packet,challenge_protocol(core,True),root/'cases',preview=True)
            self.assertEqual(len(cases),2)
            a=root/'cases/pairing_correct/input';b=root/'cases/pairing_omitted/input'
            self.assertEqual((a/'counts.tsv').read_bytes(),(b/'counts.tsv').read_bytes())
            self.assertEqual((a/'analysis_contract.json').read_bytes(),(b/'analysis_contract.json').read_bytes())
            self.assertIn('design_formula <- ~ condition',(b/'starter.R').read_text())
            self.assertIn('~ pair + condition',(b/'analysis_contract.json').read_text())

    def test_transformations_preserve_counts_and_expose_nonidentifiability(self):
        from ai4de.challenges import challenge_inputs
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);(root/'spec.json').write_text(json.dumps(spec))
            packet=stage_study(root/'spec.json',root/'staged')
            variants=challenge_inputs(packet,root/'variants')
            original=(root/'staged/counts.tsv').read_text().splitlines()
            reversed_rows=(root/'variants/row_order/counts.tsv').read_text().splitlines()
            self.assertEqual(reversed_rows,[original[0]]+list(reversed(original[1:])))
            reverse=json.loads((root/'variants/contrast_reversal/analysis_contract.json').read_text())
            self.assertEqual(reverse['condition_b'],'control')
            self.assertEqual(variants['missing_group']['reference_kind'],'structural_nonidentifiability')
            self.assertEqual(variants['complete_confounding']['reference_kind'],'structural_nonidentifiability')
            reduced=json.loads((root/'variants/reduced_replication/variant.json').read_text())
            self.assertEqual(reduced['n_samples'],4)
            self.assertEqual(reduced['reference_kind'],'fresh_fit_required')
            self.assertEqual(reduced['expected_refusal'],False)

    def test_supplementary_protocol_has_separate_conditions_and_repeats(self):
        from ai4de.challenges import challenge_protocol
        from ai4de.protocol import load_protocol,validate_protocol
        core=load_protocol(Path(__file__).resolve().parents[1]/'configs/clean_rerun.json')
        protocol=challenge_protocol(core)
        validate_protocol(protocol)
        self.assertEqual(len(protocol['conditions']),6)
        self.assertEqual(protocol['repetitions'],2)
        self.assertEqual(protocol['configurations'],core['configurations'])
        self.assertEqual(len(core['conditions']),18)


if __name__=='__main__':unittest.main()
