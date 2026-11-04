import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analysis.paper_agent_comparison import compare_rows, compare_directions, number


def row(effect, q):
    return {'lfc': effect, 'q': q}


class PublicationComparisonTests(unittest.TestCase):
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
