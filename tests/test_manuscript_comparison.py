import unittest

from analysis.manuscript_comparison import compare_publication, summarize_input


def row(gene, effect, p, q):
    return dict(feature_id=gene, log2_fold_change=effect, p_value=p, adjusted_p_value=q)


class ManuscriptComparisonTests(unittest.TestCase):
    def test_small_q_values_are_not_numerically_agreed_by_absolute_tolerance(self):
        result = compare_publication([row('a', 2, 1e-20, 1e-18)],
                                     [row('a', 2, 1e-10, 1e-8)],
                                     {'compatibility': 'matched', 'coverage': 'complete_tested_table'})
        self.assertAlmostEqual(result['adjusted_p_value']['median_absolute_log10_difference'], 10)
        self.assertNotIn('n_rows_with_equal_numbers', result)

    def test_missing_and_zero_pvalues_have_separate_denominators(self):
        result = compare_publication([row('a', 1, 0, None), row('b', 2, .1, .2)],
                                     [row('a', 1, 1e-300, .1), row('b', 2, .1, .2)],
                                     {'compatibility': 'matched', 'coverage': 'selected_DEGs'})
        self.assertEqual(result['p_value']['n_positive_pairs'], 1)
        self.assertEqual(result['p_value']['n_pairs_with_zero'], 1)
        self.assertEqual(result['adjusted_p_value']['n_missing_pairs'], 1)
        self.assertFalse(result['full_table_comparison'])

    def test_different_estimand_only_allows_descriptive_direction(self):
        published = [{**row('a', None, None, None), 'log2_mean_pairwise_ratio': -2}]
        result = compare_publication([row('a', -1, .001, .002)], published,
                                     {'compatibility': 'same_contrast_different_estimand',
                                      'coverage': 'selected_gene_pairs',
                                      'direction_column': 'log2_mean_pairwise_ratio'})
        self.assertEqual(result['lfc_sign_agreement'], 1)
        self.assertIsNone(result['median_absolute_lfc_difference'])
        self.assertEqual(result['status'], 'direction_only_different_estimand')

    def test_incompatible_contrast_remains_unassessed(self):
        result = compare_publication([row('a', 1, .1, .2)], [row('a', -1, .1, .2)],
                                     {'compatibility': 'different_contrast', 'coverage': 'selected_DEGs'})
        self.assertEqual(result['status'], 'not_comparable')
        self.assertNotIn('lfc_sign_agreement', result)

    def test_input_counters_are_not_counted_as_genes(self):
        rows = [{'feature_id': 'a', 's1': '2', 's2': '0'},
                {'feature_id': 'b', 's1': '0', 's2': '0'},
                {'feature_id': '__no_feature', 's1': '10', 's2': '20'}]
        result = summarize_input(rows, ['s1', 's2'])
        self.assertEqual(result['n_nonzero_gene_rows'], 1)
        self.assertEqual(result['n_summary_counters'], 1)
        self.assertEqual(result['summary_counters'][0]['sum_counts'], 30)


if __name__ == '__main__':
    unittest.main()
