import csv
import json
from pathlib import Path
import tempfile
import unittest

try:
    from instruction_study import inputs
except ImportError:
    inputs = None


class InstructionInputsTests(unittest.TestCase):
    def api(self):
        self.assertIsNotNone(inputs, 'New source-only input preparation is not implemented')
        return inputs

    def test_complete_source_cohorts_and_target_minimum(self):
        api = self.api()
        for study, samples, groups, minimum in [('GSE194273',8,2,4),('GSE322686',9,3,3),('GSE218522',24,4,6)]:
            with self.subTest(study=study), tempfile.TemporaryDirectory() as tmp:
                result = api.build_inputs(study, Path(tmp)/'input')
                self.assertEqual(result['sample_count'], samples)
                self.assertEqual(result['group_count'], groups)
                self.assertEqual(result['minimum_filter_samples'], minimum)
                self.assertEqual(result['overlapping_legacy_count_mismatches'], 0)
                self.assertGreater(result['feature_count'], 20000)
                self.assertEqual(api.validate_public(Path(tmp)/'input')['status'], 'passed')
                with (Path(tmp)/'input/counts.tsv').open() as f:
                    rows = csv.reader(f, delimiter='\t'); header=next(rows)
                    self.assertEqual(len(header), samples+1)
                    self.assertFalse(any(row[0].startswith('__') or row[0].startswith('N_unmapped') for row in rows))

    def test_metadata_does_not_impute_missing_batch_or_copy_methods(self):
        api=self.api()
        metadata=api.sample_metadata('GSE322686')
        self.assertEqual(len(metadata),9)
        self.assertEqual(sum(r['sequencing_run']!='NA' for r in metadata),1)
        self.assertEqual({r['age_weeks'] for r in metadata},{10,20,30})
        self.assertEqual(len({r['biological_unit'] for r in metadata}),9)
        self.assertFalse(any('data_processing' in k for r in metadata for k in r))

    def test_hypoxia_libraries_join_by_id_not_geo_order(self):
        api=self.api()
        meta={r['sample_id']:r for r in api.sample_metadata('GSE218522')}
        self.assertEqual(meta['GSM6749364']['source_column'],'80')
        self.assertEqual(meta['GSM6749365']['source_column'],'82')
        self.assertEqual(meta['GSM6749364']['condition'],'Hypoxia_TAC')

    def test_panel_is_deterministic_and_input_only(self):
        api=self.api()
        ids=['g'+str(i) for i in range(30)]
        counts=[[0,0]]*5+[[1,2]]*25
        first=api.select_panel('fixture',ids,counts)
        second=api.select_panel('fixture',list(reversed(ids)),list(reversed(counts)))
        self.assertEqual(first,second)
        self.assertEqual(len(first),8)
        self.assertEqual(len(set(first)),8)
        self.assertTrue(set(first)<=set(ids))

    def test_public_packet_rejects_answer_file_and_forbidden_key(self):
        api=self.api()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'input';api.build_inputs('GSE194273',root)
            (root/'published_results.tsv').write_text('secret\n')
            with self.assertRaisesRegex(ValueError,'[Uu]nexpected|[Pp]rohibited'):
                api.validate_public(root)
            (root/'published_results.tsv').unlink()
            p=root/'data_dictionary.json';d=json.loads(p.read_text());d['source_claim']='up'
            p.write_text(json.dumps(d))
            with self.assertRaisesRegex(ValueError,'[Ff]orbidden|[Pp]rohibited'):
                api.validate_public(root)


if __name__=='__main__':unittest.main()
