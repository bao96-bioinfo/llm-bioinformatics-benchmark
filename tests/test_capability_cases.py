import copy
import importlib
import json
from pathlib import Path
import tempfile
import unittest

from ai4de.artifacts import sha256_file
from ai4de.protocol import validate_protocol
from ai4de.studies import validate_packet
from test_scenarios import make_packet

ROOT = Path(__file__).resolve().parents[1]


def capability_protocol():
    p = json.loads((ROOT/'configs/clean_rerun.json').read_text())
    p.update(suite='capability', protocol_id='capability-test-fixture',
             reference_validation='computational', status='frozen', conditions=[
                 {'id':'ordinary','module':'A','control_id':'ordinary'},
                 {'id':'specific','module':'A','control_id':'ordinary'}])
    return p


def computational_packet(root):
    root = root/'packet'
    path = make_packet(root)
    (root/'counts.tsv').write_text('feature_id\tS1\tS2\tS3\tS4\n'+
        ''.join(f'G{i}\t10\t12\t20\t22\n' for i in range(1,21)))
    (root/'samples.tsv').write_text('sample_id\tcondition\nS1\tcontrol\nS2\tcontrol\nS3\ttreated\nS4\ttreated\n')
    contract = {'engine':'DESeq2','version':'1.50.2','design':'~ condition',
        'condition_a':'control','condition_b':'treated','alpha':.05,'min_abs_log2_fold_change':1.,
        'filter':'count >= 10 in at least the smaller comparison group sample count',
        'test':'two-sided Wald','fit_type':'parametric','size_factor_type':'ratio','beta_prior':False,
        'min_replicates_for_replace':7,'independent_filtering':True,'cooks_cutoff':True,
        'p_adjust_method':'BH','lfc_shrinkage':False}
    (root/'contract.json').write_text(json.dumps(contract))
    (root/'reference_spec.dcf').write_text('Design: ~ condition\nConditionA: control\nConditionB: treated\nCategorical: condition\n')
    (root/'checks.json').write_text(json.dumps({'status':'computational_checks_passed_pending_independent_review',
        'n_samples':4,'n_raw_features':20,'n_tested_features':20,'sample_order_verified':True,
        'filter_verified':True,'BH_verified_for_adjusted_family':True,'reverse_contrast_sign_and_p_values_verified':True}))
    (root/'comparison.json').write_text(json.dumps({'pass':True,'n_reference_rows':20,
        'reference_sha256':sha256_file(root/'results.tsv'),'missing_ids':[],'extra_ids':[],'mismatches':[]}))
    (root/'source_review.md').write_text('Software fixture only. No observed biological result.')
    (root/'reference.R').write_text('# software reference fixture only\n')
    (root/'check.R').write_text('# software check fixture only\n')
    packet = json.loads(path.read_text())
    packet['files'] += [{'path':name,'role':role} for name,role in [
        ('reference_spec.dcf','reference_spec'),('checks.json','computational_checks'),
        ('comparison.json','starter_comparison'),('source_review.md','source_review'),
        ('reference.R','reference_script'),('check.R','computational_check_script')]]
    packet['review'] = {'status':'pending'}
    packet['source_packet_sha256'] = 'a'*64
    path.write_text(json.dumps(packet));rehash(path)
    record_fixture_fit(path)
    return path


def rehash(path):
    packet = json.loads(path.read_text())
    for f in packet['files']:f['sha256'] = sha256_file(path.parent/f['path'])
    path.write_text(json.dumps(packet))


def record_fixture_fit(path):
    """Synthetic historical receipts for tests only; never run on real candidates."""
    root = path.parent.parent
    packet = json.loads(path.read_text()); roles = {f['role']:path.parent/f['path'] for f in packet['files']}
    inputs = {name:sha256_file(roles[role]) for role,name in
              [('counts','counts.tsv'),('samples','samples.tsv'),('reference_spec','analysis.dcf')]}
    scripts = {roles[role].name:sha256_file(roles[role]) for role in
               ('reference_script','starter_script','computational_check_script')}
    (root/'source_hashes.json').write_text(json.dumps({'packet':packet['source_packet_sha256'], 'inputs':inputs, 'scripts':scripts}))
    (root/'status.json').write_text(json.dumps({'status':'candidate_ready_for_independent_review',
        'packet_sha256':sha256_file(path),'study_id':packet['study_id']}))
    for stage,role in [('reference_fit','reference_script'),('starter_fit','starter_script'),('checks','computational_check_script')]:
        log=root/'logs'/stage;log.mkdir(parents=True,exist_ok=True)
        code='work/'+roles[role].name
        (log/'request.json').write_text(json.dumps({'action':'run_code','path':code,'args':[]}))
        (log/'response.json').write_text(json.dumps({'returncode':0,'code_path':code,'code_sha256':sha256_file(roles[role])}))


class CapabilityCaseTests(unittest.TestCase):
    def test_prespecified_publication_target_filtered_out_is_retained_not_reselected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); packet = computational_packet(root/'packet')
            with (packet.parent/'counts.tsv').open('a') as stream:
                stream.write('G21\t0\t0\t1\t0\n')
            checks = packet.parent/'checks.json'; d = json.loads(checks.read_text()); d['n_raw_features'] = 21
            checks.write_text(json.dumps(d)); rehash(packet); record_fixture_fit(packet)
            from ai4de.capability_cases import build_capability_cases
            claim = {'feature_id':'G21','gene_name':'target','direction':'up','source_location':'fixture'}
            cases = build_capability_cases(packet, root/'cases', capability_protocol(), claim)
            for c in cases:
                case = Path(c['case_path']); meta = json.loads((case/'case.json').read_text())
                self.assertEqual(meta['paper_claim']['reference_eligibility'], 'filtered_out')
                self.assertIn('G21', json.loads((case/'input/requested_features.json').read_text()))
                expected = next(v for v in meta['expected_claims'] if v['feature_id']=='G21')
                self.assertEqual(expected['decision'], 'undetermined')
                self.assertIsNone(expected['log2_fold_change'])

    def module(self, name):
        try:return importlib.import_module('ai4de.'+name)
        except ModuleNotFoundError:self.fail('Missing capability implementation: '+name)

    def test_capability_protocol_accepts_only_the_declared_pair_and_validation_mode(self):
        p=capability_protocol()
        try:validate_protocol(p)
        except ValueError as e:self.fail(str(e))
        for bad in ['wrong_condition','missing_mode','wrong_module']:
            q=copy.deepcopy(p)
            if bad=='wrong_condition':q['conditions'][1]['id']='other'
            elif bad=='missing_mode':q.pop('reference_validation')
            else:q['conditions'][1]['module']='X'
            with self.subTest(bad=bad),self.assertRaises(ValueError):validate_protocol(q)

    def test_computational_admission_does_not_forge_human_approval(self):
        m=self.module('computational')
        with tempfile.TemporaryDirectory() as d:
            p=computational_packet(Path(d));before=p.read_bytes()
            result=m.validate_computational_reference(p)
            self.assertEqual(result['status'],'computationally_verified')
            self.assertEqual(result['design_rank'],2)
            self.assertEqual(result['n_tested_features'],20)
            self.assertFalse(result['independent_human_approval'])
            self.assertEqual(p.read_bytes(),before)
            with self.assertRaises(ValueError):validate_packet(p)

    def test_admission_rechecks_data_and_stale_comparison_even_when_packet_hashes_updated(self):
        m=self.module('computational')
        for mutation in ['negative_count','sample_mismatch','rank_deficient','stale_comparison','failed_check']:
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as d:
                root=Path(d);p=computational_packet(root);root=p.parent
                if mutation=='negative_count':
                    f=root/'counts.tsv';f.write_text(f.read_text().replace('G1\t10','G1\t-1'))
                elif mutation=='sample_mismatch':
                    f=root/'samples.tsv';f.write_text(f.read_text().replace('S4','missing'))
                elif mutation=='rank_deficient':
                    (root/'samples.tsv').write_text('sample_id\tcondition\tbatch\nS1\tcontrol\tb1\nS2\tcontrol\tb1\nS3\ttreated\tb2\nS4\ttreated\tb2\n')
                    f=root/'contract.json';v=json.loads(f.read_text());v['design']='~ batch + condition';f.write_text(json.dumps(v))
                    (root/'reference_spec.dcf').write_text('Design: ~ batch + condition\nConditionA: control\nConditionB: treated\nCategorical: batch,condition\n')
                elif mutation=='stale_comparison':
                    f=root/'comparison.json';v=json.loads(f.read_text());v['reference_sha256']='a'*64;f.write_text(json.dumps(v))
                else:
                    f=root/'checks.json';v=json.loads(f.read_text());v['filter_verified']=False;f.write_text(json.dumps(v))
                rehash(p);record_fixture_fit(p)
                with self.assertRaises(ValueError):m.validate_computational_reference(p)

    def test_instruction_arms_have_identical_inputs_and_hide_answers_and_recipe(self):
        m=self.module('capability_cases')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=computational_packet(root/'packet')
            claim={'feature_id':'G1','gene_name':'ONE','direction':'up','source_location':'Fixture Figure 1'}
            cases=m.build_capability_cases(p,root/'cases',capability_protocol(),paper_claim=claim)
            self.assertEqual(len(cases),2)
            a=root/'cases/ordinary';b=root/'cases/specific'
            ma=json.loads((a/'case.json').read_text());mb=json.loads((b/'case.json').read_text())
            self.assertEqual(ma['input_hash'],mb['input_hash'])
            names={f.name for f in (a/'input').iterdir()}
            self.assertFalse({'analysis_contract.json','reference_spec.dcf','starter.R','results.tsv'} & names)
            self.assertNotIn('size_factor_type',(a/'prompt.txt').read_text())
            self.assertIn('size_factor_type',(b/'prompt.txt').read_text())
            self.assertEqual(ma['evaluation_mode'],'computational_protocol')
            self.assertFalse(ma['requires_human_review'])
            self.assertEqual(ma['paper_claim'], {**claim, 'reference_eligibility':'in_fitted_family'})
            self.assertEqual(json.loads(p.read_text())['review']['status'],'pending')
            self.assertEqual((a/'_reference/full_results.tsv').read_bytes(),(p.parent/'results.tsv').read_bytes())

    def test_reference_spec_none_pairing_and_legacy_character_factors_match_R_import(self):
        m=self.module('computational')
        for legacy in (False,True):
            with self.subTest(legacy=legacy),tempfile.TemporaryDirectory() as d:
                root=Path(d);p=computational_packet(root);root=p.parent
                if legacy:
                    (root/'samples.tsv').write_text('sample_id\tpatient\tcondition\nS1\t12-02\tcontrol\nS2\t12-03\tcontrol\nS3\t12-02\ttreated\nS4\t12-03\ttreated\n')
                    (root/'reference_spec.dcf').write_text('Design: ~ patient + condition\nConditionA: control\nConditionB: treated\n')
                    f=root/'contract.json';v=json.loads(f.read_text());v.pop('design');f.write_text(json.dumps(v))
                    v=json.loads(p.read_text());v['n_pairs']=2;p.write_text(json.dumps(v))
                else:
                    with (root/'reference_spec.dcf').open('a') as f:f.write('PairedBy: none\n')
                rehash(p);record_fixture_fit(p)
                result=m.validate_computational_reference(p)
                self.assertEqual(result['design_rank'],3 if legacy else 2)
                self.assertEqual(result['contract']['paired_by'],'patient' if legacy else None)

    def test_historical_fit_binding_rejects_stale_counts_labels_settings_and_receipts(self):
        from ai4de.computational import validate_computational_reference
        for mutation in ('positive_counts','sample_labels','settings','missing_receipt','failed_receipt'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as tmp:
                packet=computational_packet(Path(tmp));root=packet.parent
                if mutation=='positive_counts':
                    f=root/'counts.tsv';f.write_text(f.read_text().replace('G1\t10','G1\t100000'))
                elif mutation=='sample_labels':
                    f=root/'samples.tsv';f.write_text(f.read_text().replace('control','TMP').replace('treated','control').replace('TMP','treated'))
                elif mutation=='settings':
                    f=root/'contract.json';v=json.loads(f.read_text());v.update(size_factor_type='poscounts',independent_filtering=False);f.write_text(json.dumps(v))
                elif mutation=='missing_receipt':
                    (root.parent/'source_hashes.json').unlink()
                else:
                    f=root.parent/'logs/reference_fit/response.json';v=json.loads(f.read_text());v['returncode']=1;f.write_text(json.dumps(v))
                rehash(packet)  # Must not retroactively refresh historical fitting receipts.
                with self.assertRaises(ValueError):validate_computational_reference(packet)


if __name__=='__main__':unittest.main()
