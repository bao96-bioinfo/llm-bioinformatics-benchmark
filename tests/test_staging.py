import copy
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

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
    def test_star_explicit_unstranded_column_does_not_merge_strand_counts(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);spec['sources']=[];spec['drop_features']=['N_unmapped']
            spec['count_format']={'kind':'per_sample','delimiter':'\t','width':4,'feature_index':0,'count_index':1}
            for i,sample in enumerate(spec['samples']):
                path=root/(sample['source_column']+'.tsv');path.write_text(f'N_unmapped\t1\t2\t3\nG1\t{10+i}\t100\t200\n')
                spec['sources'].append({'path':path.name,'role':'counts','column':sample['source_column'],'sha256':sha256_file(path),'url':'https://example.invalid/fixture'})
            try:path=self.stage(root,spec)
            except ValueError as exc:self.fail('Explicit STAR count column should be supported: '+str(exc))
            self.assertEqual((path.parent/'counts.tsv').read_text().splitlines()[1],'G1\t10\t11\t12\t13\t14\t15')

    def test_annotation_uses_explicit_source_columns_in_gzip_without_id_normalization(self):
        import gzip
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);path=root/'annot.tsv.gz'
            with gzip.open(path,'wt') as f:f.write('original_id\tsymbol\ttype\nG1\tONE\tcoding\nG2.1\tOTHER_VERSION\tcoding\n')
            spec['sources'].append({'path':path.name,'role':'annotation','sha256':sha256_file(path),'url':'https://example.invalid/fixture'})
            spec['annotation']={'kind':'table','source_path':path.name,'feature_column':'original_id','name_column':'symbol','biotype_column':'type'}
            try:packet=self.stage(root,spec)
            except (ValueError,KeyError,UnicodeError) as exc:self.fail('Explicit annotation column mapping should be supported: '+str(exc))
            text=(packet.parent/'annotation.tsv').read_text()
            self.assertIn('G1\tONE\tcoding',text);self.assertNotIn('OTHER_VERSION',text)

    def test_explicit_excel_sheet_range_preserves_sparse_cell_positions(self):
        from ai4de.staging import read_rows
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'raw.xlsx'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('xl/worksheets/sheet1.xml','''<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>
                <row r="2"><c r="A2" t="inlineStr"><is><t>gene</t></is></c><c r="B2"><v>82</v></c><c r="C2"><v>80</v></c></row>
                <row r="3"><c r="A3" t="inlineStr"><is><t>G1</t></is></c><c r="C3"><v>12</v></c></row></sheetData></worksheet>''')
            rows=read_rows(p,{'container':'xlsx','sheet_member':'xl/worksheets/sheet1.xml','first_row':2,'last_row':3,'width':3})
            self.assertEqual(rows,[['gene','82','80'],['G1','','12']])
            with self.assertRaises(ValueError):
                read_rows(p,{'container':'xlsx','sheet_member':'xl/worksheets/sheet1.xml','first_row':2,'last_row':4,'width':3})

    def stage(self,root,spec):
        from ai4de.staging import stage_study
        (root/'spec.json').write_text(json.dumps(spec))
        return stage_study(root/'spec.json',root/'staged')

    def test_stages_explicit_columns_and_preserves_provenance_and_unapproved_status(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root)
            (root/'metadata.txt').write_text('Original metadata fixture')
            spec['sources'].append({'role':'metadata','path':'metadata.txt','sha256':sha256_file(root/'metadata.txt'),'url':'https://example.invalid/metadata'})
            path=self.stage(root,spec)
            packet=validate_packet(path,require_review=False);roles=files_by_role(packet,path.parent)
            self.assertEqual(packet['n_pairs'],3);self.assertEqual(packet['n_raw_features'],2)
            self.assertEqual(roles['counts'].read_text().splitlines()[0],'feature_id\ts1\ts2\ts3\ts4\ts5\ts6')
            self.assertIn('~ pair + condition',roles['reference_spec'].read_text())
            self.assertEqual(roles['original_metadata'].read_text(),'Original metadata fixture')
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
