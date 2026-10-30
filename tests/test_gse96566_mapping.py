"""Prevent false manuscript matches when XLOC identifiers change between files."""
import datetime
import unittest
from analysis.reanalysis.GSE96566.mapping import map_rows, restore_declared_infinity, resolve_query_ids


class MappingTests(unittest.TestCase):
    def test_same_id_different_gene_or_locus_is_not_a_match(self):
        raw = [dict(gene_id='XLOC_1', gene='Wrong', locus='chr1:1-2'),
               dict(gene_id='XLOC_2', gene='Nppb', locus='chr4:3-4')]
        out = map_rows([dict(gene_id='XLOC_1', gene='Nppb', locus='chr4:3-4 ')], raw)
        self.assertEqual(out[0]['raw_id'], 'XLOC_2')

    def test_duplicate_locus_cannot_match_a_different_gene(self):
        raw = [dict(gene_id='a', gene='A', locus='chr1:1-2'),
               dict(gene_id='b', gene='B', locus='chr1:1-2')]
        out = map_rows([dict(gene_id='x', gene='B', locus='chr1:1-2')], raw)
        self.assertEqual(out[0]['raw_id'], 'b')

    def test_ambiguous_gene_and_locus_stays_unmapped(self):
        raw = [dict(gene_id='a', gene='A', locus='chr1:1-2'),
               dict(gene_id='b', gene='A', locus='chr1:1-2')]
        self.assertIsNone(map_rows([dict(gene_id='x', gene='A', locus='chr1:1-2')], raw)[0]['raw_id'])

    def test_date_conversion_requires_matching_locus(self):
        raw = [dict(gene_id='a', gene='1-Mar', locus='chr8:1-2'),
               dict(gene_id='b', gene='1-Mar', locus='chr9:1-2')]
        pub = [dict(gene_id='xa', gene=datetime.datetime(2017, 3, 1), locus='chr8:1-2')]
        out = map_rows(pub, raw)[0]
        self.assertEqual(out['raw_id'], 'a')
        self.assertEqual(out['mapping_rule'], 'excel_date_and_exact_locus')

    def test_multi_gene_order_is_not_a_new_feature(self):
        raw = [dict(gene_id='a', gene='B,A', locus='chrM:1-2')]
        self.assertEqual(map_rows([dict(gene_id='z', gene='A,B', locus='chrM:1-2')], raw)[0]['raw_id'], 'a')

    def test_explicit_negative_infinity_requires_zero_numerator(self):
        self.assertEqual(restore_declared_infinity('-Inf', 0, 596), float('-inf'))
        with self.assertRaises(ValueError):
            restore_declared_infinity('-Inf', 3, 596)
        with self.assertRaises(ValueError):
            restore_declared_infinity('-Inf', 0, 0)

    def test_arbitrary_excel_formula_is_never_evaluated(self):
        with self.assertRaises(ValueError):
            restore_declared_infinity('1+2', 0, 596)

    def test_canonical_identifier_cannot_also_match_a_published_identifier(self):
        source = [dict(feature_id='XLOC_022903',published_id='XLOC_022902',gene='Nppb'),
                  dict(feature_id='XLOC_022904',published_id='XLOC_022903',gene='Nppa')]
        self.assertEqual(resolve_query_ids('XLOC_022903',source,[]), {'XLOC_022903'})
        self.assertEqual(resolve_query_ids('source:XLOC_022903',source,[]), {'XLOC_022904'})

    def test_source_identifier_resolves_fit_rows_by_canonical_identity(self):
        source = [dict(feature_id='XLOC_032615',published_id='xXLOC_032615',gene='Acta1')]
        fits = [dict(feature_id='XLOC_032615',gene='Acta1')]
        self.assertEqual(resolve_query_ids('source:xXLOC_032615',source,fits), {'XLOC_032615'})
        self.assertEqual(resolve_query_ids('Acta1',source,fits), {'XLOC_032615'})
        self.assertEqual(resolve_query_ids('XLOC_999999',source,fits), set())


if __name__ == '__main__':
    unittest.main()
