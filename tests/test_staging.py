import copy
import json
from pathlib import Path
import tempfile
import unittest

from ai4de.artifacts import sha256_file
from ai4de.studies import validate_packet, files_by_role


def source_fixture(root):
    (root/'raw.tsv').write_text('gene\tx1\tx2\tx3\tx4\tx5\tx6\nG1\t10\t12\t11\t30\t31\t32\nG2\t21\t22\t23\t20\t20\t20\n__no_feature\t1\t1\t1\t1\t1\t1\n')
    spec={'study_id':'fixture','domain':'software_fixture','role':'software_fixture',
          'data_kind':'software_fixture','condition_a':'control','condition_b':'treated',
          'count_kind':'raw_integer','count_format':{'kind':'matrix','delimiter':'\t','feature_column':'gene'},
          'sources':[{'path':'raw.tsv','sha256':sha256_file(root/'raw.tsv'),'url':'https://example.invalid/fixture','role':'counts'}],
          'samples':[{'source_column':f'x{i+1}','sample_id':f's{i+1}','biological_unit':f'u{i%3}',
                      'condition':'control' if i<3 else 'treated','pair':f'u{i%3}'} for i in range(6)],
          'design_terms':[{'name':'pair','kind':'categorical'},{'name':'condition','kind':'categorical'}],
          'paired_by':'pair','drop_features':['__no_feature'],
          'annotation':{'kind':'original_symbols','release':'fixture'},'source_notes':'Software fixture, never scientific data.'}
    return spec


class StagingTests(unittest.TestCase):
    def stage(self,root,spec):
        from ai4de.staging import stage_study
        (root/'spec.json').write_text(json.dumps(spec))
        return stage_study(root/'spec.json',root/'staged')

    def test_stages_explicit_columns_and_preserves_provenance_and_unapproved_status(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);path=self.stage(root,spec)
            packet=validate_packet(path,require_review=False);roles=files_by_role(packet,path.parent)
            self.assertEqual(packet['n_pairs'],3);self.assertEqual(packet['n_raw_features'],2)
            self.assertEqual(roles['counts'].read_text().splitlines()[0],'feature_id\ts1\ts2\ts3\ts4\ts5\ts6')
            self.assertIn('~ pair + condition',roles['reference_spec'].read_text())
            self.assertEqual(json.loads(roles['staging_provenance'].read_text())['dropped_features'],['__no_feature'])
            with self.assertRaises(ValueError):validate_packet(path)

    def test_rejects_source_tampering_estimates_duplicate_ids_and_nonintegers(self):
        for corruption in ('hash','estimated','duplicate','fractional','unknown_drop','missing_sample'):
            with self.subTest(corruption=corruption),tempfile.TemporaryDirectory() as d:
                root=Path(d);spec=source_fixture(root)
                if corruption=='estimated':spec['count_kind']='estimated'
                elif corruption=='unknown_drop':spec['drop_features'].append('absent')
                elif corruption=='missing_sample':spec['samples'][0]['source_column']='absent'
                else:
                    raw=(root/'raw.tsv').read_text()
                    raw=raw.replace('G2','G1') if corruption=='duplicate' else raw.replace('10','10.5')
                    (root/'raw.tsv').write_text(raw)
                    if corruption!='hash':spec['sources'][0]['sha256']=sha256_file(root/'raw.tsv')
                with self.assertRaises(ValueError):self.stage(root,spec)
                self.assertFalse((root/'staged/packet.json').exists())

    def test_rejects_confounded_design_and_incomplete_pairs(self):
        for error in ('confounded','pair','unit'):
            with self.subTest(error=error),tempfile.TemporaryDirectory() as d:
                root=Path(d);spec=source_fixture(root)
                if error=='confounded':
                    spec['design_terms'].insert(1,{'name':'batch','kind':'categorical'})
                    for sample in spec['samples']:sample['batch']=sample['condition']
                elif error=='pair':spec['samples'][0]['pair']='unknown'
                else:spec['samples'][0]['biological_unit']='u1'
                with self.assertRaises(ValueError):self.stage(root,spec)

    def test_per_sample_inputs_require_identical_feature_sets_and_explicit_order(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);spec['sources']=[];spec['drop_features']=[]
            spec['count_format']={'kind':'per_sample','delimiter':'\t','header':False}
            for sample in spec['samples']:
                p=root/(sample['source_column']+'.txt');p.write_text('G2\t20\nG1\t10\n')
                spec['sources'].append({'path':p.name,'sha256':sha256_file(p),'role':'counts','column':sample['source_column'],'url':'https://example.invalid/fixture'})
            path=self.stage(root,spec)
            self.assertEqual((path.parent/'counts.tsv').read_text().splitlines()[1].split('\t')[0],'G2')


if __name__=='__main__':unittest.main()
