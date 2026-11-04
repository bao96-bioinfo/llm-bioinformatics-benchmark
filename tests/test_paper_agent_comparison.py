import sys
import unittest
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analysis.paper_agent_comparison import compare_rows, compare_directions, number, read_table


def row(effect, q):
    return {'lfc': effect, 'q': q}


class PublicationComparisonTests(unittest.TestCase):
    def test_raw_p_is_preserved_separately_from_adjusted_p(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'source.tsv'
            path.write_text('feature_id\tlog2_fold_change\tp_value\tadjusted_p_value\n'
                            'A\t2\t0.00001\t0.03\nB\t1\t0.2\tNA\nC\t-1\tNA\t0.04\n')
            rows = read_table(path)
        self.assertEqual(rows['A']['p'], .00001)
        self.assertEqual(rows['A']['q'], .03)
        self.assertEqual(rows['B']['p'], .2)
        self.assertIsNone(rows['B']['q'])
        self.assertIsNone(rows['C']['p'])
        self.assertEqual(rows['C']['q'], .04)

    def test_source_orientation_and_identifier_are_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'source.tsv'
            path.write_text('feature_id\tlog2_fold_change\tp_value\tadjusted_p_value\toriginal_effect\toriginal_feature_id\n'
                            'mapped\t2\t0.01\t0.03\t-2\toriginal\n')
            row = read_table(path)['mapped']
        self.assertEqual(row['lfc'], 2)
        self.assertEqual(row['original_effect'], -2)
        self.assertEqual(row['original_feature_id'], 'original')

    def test_ratio_comparison_does_not_invent_source_deg_negatives(self):
        out = compare_directions({'A': row(.2, None), 'B': row(-2, None), 'C': row(None, None)},
                                 {'A': row(2, .01), 'B': row(1, .01), 'C': row(2, .01)})
        self.assertEqual(out, {'shared_finite_effects': 2, 'direction_agreement': .5})

    def test_unavailable_is_not_a_negative_result(self):
        paper = {'A': row(2, .01), 'B': row(-2, .01), 'C': row(3, .01)}
        agent = {'A': row(None, None), 'B': row(-.8, None)}
        out = compare_rows(paper, agent)
        self.assertEqual(out['paper_degs'], 3)
        self.assertEqual(out['unassessed'], 2)
        self.assertEqual(out['not_called'], 1)

    def test_opposite_direction_is_not_recovery(self):
        out = compare_rows({'A': row(2, .01), 'B': row(-2, .01)},
                           {'A': row(-2, .01), 'B': row(-3, .02)})
        self.assertEqual(out['opposite'], 1)
        self.assertEqual(out['recovered'], 1)

    def test_unreported_genes_are_not_publication_negatives(self):
        out = compare_rows({'A': row(.2, .3), 'B': row(2, None)},
                           {'A': row(2, .01), 'B': row(3, .01), 'UNREPORTED': row(4, .01)})
        self.assertEqual(out['agent_only_assessable'], 1)
        self.assertEqual(out['agent_positive_paper_unavailable'], 1)
        self.assertEqual(out['agent_positive_not_reported'], 1)

    def test_infinite_effects_are_retained_for_calling(self):
        self.assertEqual(number('-Inf'), float('-inf'))
        out = compare_rows({'A': row(float('-inf'), .001)}, {'A': row(-4, .001)})
        self.assertEqual(out['paper_degs'], 1)
        self.assertEqual(out['recovered'], 1)

    def test_magnitude_boundary_and_strict_q_boundary(self):
        out = compare_rows({'A': row(1.002439, .001)}, {'A': row(.996015, .001)})
        self.assertEqual(out['not_called'], 1)
        out = compare_rows({'A': row(1, .05)}, {'A': row(1, .049)})
        self.assertEqual(out['paper_degs'], 0)
        self.assertEqual(out['agent_only_assessable'], 1)


if __name__ == '__main__':
    unittest.main()
