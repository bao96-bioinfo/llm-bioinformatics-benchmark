import copy
import sys
from pathlib import Path
import unittest
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
try:
    from robustness import design
except ImportError:
    design = None


def fixture():
    return dict(ids=['E1.1','E2.1','E3.1','E4.1','E5.1','E6.1','E7.1'],
        names={'E1.1':'A','E2.1':'Cebpb','E3.1':'B','E4.1':'D','E5.1':'D','E6.1':'F','E7.1':None},
        counts=[[str(i),str(i+10),str(i+20),str(i+30)] for i in range(7)],
        samples=[dict(sample_id=s, condition=g, pair=m, biological_unit=m, original_title='Study '+s)
                 for s,g,m in [('S1','low','M1'),('S2','low','M2'),('S3','high','M1'),('S4','high','M2')]],
        requested=['E1.1','E2.1','E7.1'], condition_a='low',condition_b='high',
        contract={'condition_a':'low','condition_b':'high','positive_effect_means':'high','design':'~ pair + condition'})


class DesignTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(design, 'New robustness transformations have not been implemented')

    def test_all_transformations_recover_exact_counts_and_requested_rows(self):
        source=fixture()
        for condition in [f'C{i:02}' for i in range(22)]:
            with self.subTest(condition=condition):
                transformed,maps=design.transform_inputs(source,condition,128)
                restored=design.decode_inputs(transformed,maps)
                self.assertEqual(restored['counts'],source['counts'])
                self.assertEqual(restored['requested'],source['requested'])
                self.assertEqual(restored['samples'],source['samples'])
                self.assertEqual(len(set(transformed['ids'])),7)

    def test_normal_ids_unchanged_and_hidden_ids_names_both_removed(self):
        source=fixture()
        for c in ['C00','C01','C07','C16','C17','C21']:
            value,_=design.transform_inputs(source,c,128)
            self.assertEqual(set(value['ids']),set(source['ids']))
        for c in ['C08','C18']:
            value,_=design.transform_inputs(source,c,128)
            self.assertFalse(set(value['ids']) & set(source['ids']))
            self.assertEqual(set(value['names'].values()),{None})

    def test_shuffle_moves_id_name_pair_but_keeps_measurement_row(self):
        source=fixture()
        value,maps=design.transform_inputs(source,'C09',128)
        self.assertEqual(value['counts'],source['counts'])
        for old,new in zip(source['ids'],value['ids']):
            self.assertEqual(value['names'][new],source['names'][new])
            self.assertEqual(maps['id_to_original'][new],old)
            if source['names'][old] is not None:
                self.assertNotEqual(new,old)
                self.assertNotEqual(value['names'][new],source['names'][old])
        self.assertEqual(set(value['requested']),set(source['requested']))
        for c in ['C19','C20']:
            combined,combined_maps=design.transform_inputs(source,c,128)
            self.assertEqual(combined['ids'],value['ids'])
            self.assertEqual(combined_maps['id_to_original'],maps['id_to_original'])

    def test_neutral_metadata_retains_pairs_and_reversal_is_consistent(self):
        source=fixture()
        value,_=design.transform_inputs(source,'C07',128)
        self.assertEqual(value['samples'][0]['pair'],value['samples'][2]['pair'])
        self.assertNotEqual(value['samples'][0]['pair'],value['samples'][1]['pair'])
        self.assertFalse(set(s['sample_id'] for s in value['samples']) & {'S1','S2','S3','S4'})
        reverse,_=design.transform_inputs(source,'C21',128)
        self.assertEqual((reverse['condition_a'],reverse['condition_b']),('high','low'))
        self.assertEqual(reverse['contract']['positive_effect_means'],'low')

    def test_unsupported_shuffle_with_single_known_target_rejects(self):
        source=fixture();source['requested']=['E1.1']
        with self.assertRaises(ValueError):
            design.transform_inputs(source,'C09',128)

    def test_schedule_append_keeps_old_ids_and_complete_cross(self):
        protocol={'seed':128,'configurations':[{'id':str(i)} for i in range(6)]}
        first=design.schedule_block(protocol,1)
        fifth=design.schedule_block(protocol,5)
        self.assertEqual(len(first),264)
        self.assertEqual(len({r['episode_id'] for r in first+fifth}),528)
        self.assertEqual(design.schedule_block(protocol,1),first)
        self.assertEqual(len({(r['condition_id'],r['style'],r['config_id']) for r in first}),264)
        with self.assertRaises(ValueError):design.schedule_block(protocol,0)

    def test_duplicate_original_ids_rejected_before_mapping(self):
        source=fixture();source['ids'][1]=source['ids'][0]
        with self.assertRaises(ValueError):design.transform_inputs(source,'C00',128)

    def test_public_case_and_schedule_tampering_are_rejected(self):
        from robustness import release
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            release.prepare_release(root/'release',source=fixture())
            block=release.append_schedule(root/'release',1,root/'repeat-1.json')
            self.assertEqual(len(block['episodes']),264)
            old=(root/'repeat-1.json').read_bytes()
            release.append_schedule(root/'release',2,root/'repeat-2.json')
            self.assertEqual((root/'repeat-1.json').read_bytes(),old)
            with self.assertRaises(FileExistsError):release.append_schedule(root/'release',1,root/'repeat-1.json')
            (root/'release/cases/C00/ordinary/input/counts.tsv').write_text('changed')
            with self.assertRaises(ValueError):release.load_release(root/'release')


if __name__=='__main__':unittest.main()
