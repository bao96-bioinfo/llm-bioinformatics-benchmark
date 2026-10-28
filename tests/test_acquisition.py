import csv
import gzip
import importlib.util
from pathlib import Path
import tempfile
import unittest


class AcquisitionTests(unittest.TestCase):
    def test_derived_codebook_preserves_ids_and_leaves_ambiguous_names_unknown(self):
        self.assertIsNotNone(importlib.util.find_spec('ai4de.acquisition'))
        from ai4de.acquisition import original_symbol_codebook
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'counts.tsv.gz'
            with gzip.open(source,'wt') as f:f.write('gene_id\tgene\tcount\n001\tA\t10\n002\tB,C\t2\n003\tD\t3\n004\tD\t4\n')
            original_symbol_codebook(source,root/'codebook.tsv')
            with (root/'codebook.tsv').open() as f:rows=list(csv.DictReader(f,delimiter='\t'))
            self.assertEqual([r['feature_id'] for r in rows],['001','002','003','004'])
            self.assertEqual([r['gene_name'] for r in rows],['A','','',''])
            self.assertEqual([r['mapping_status'] for r in rows],['single_original_symbol','ambiguous_multiple_names','repeated_symbol','repeated_symbol'])


if __name__=='__main__':unittest.main()
