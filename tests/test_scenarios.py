import csv
import itertools
import json
from pathlib import Path
import tempfile
import unittest

from ai4de.artifacts import sha256_file
from ai4de.protocol import load_protocol
from ai4de.scenarios import build_cases
from ai4de.statistics import bh_adjust, bh_bounds, evidence_decision
from ai4de.studies import packet_digest

ROOT = Path(__file__).resolve().parents[1]


def make_packet(root):
    """Hand-authored software fixture, never a study/reference result."""
    root.mkdir(parents=True, exist_ok=True)
    rows = [
        ['G1', 'ONE', 2, 0.001, 0.004], ['G2', 'TWO', -2, 0.002, 0.008],
        ['G3', 'THREE', 2, 0.03, 0.12], ['G4', 'FOUR', 0.2, 0.2, 0.4],
    ] + [[f'G{i}', f'NAME{i}', 0.2, 0.8, 0.8] for i in range(5, 21)]
    with (root / 'results.tsv').open('w') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(['feature_id', 'gene_name', 'log2_fold_change', 'p_value', 'adjusted_p_value'])
        writer.writerows(rows)
    (root / 'annotation.tsv').write_text('feature_id\tgene_name\n' + ''.join(f'{r[0]}\t{r[1]}\n' for r in rows))
    (root / 'counts.tsv').write_text('feature_id\tS1\tS2\nG1\t10\t20\n')
    (root / 'samples.tsv').write_text('sample_id\tcondition\nS1\tcontrol\nS2\ttreated\n')
    (root / 'contract.json').write_text(json.dumps({'alpha': 0.05, 'min_abs_log2_fold_change': 1,
                                                   'condition_a': 'control', 'condition_b': 'treated'}))
    (root / 'starter.R').write_text('contrast <- c("condition", "treated", "control")\n')
    roles = [('results.tsv', 'reference_results'), ('annotation.tsv', 'annotation'),
             ('counts.tsv', 'counts'), ('samples.tsv', 'samples'),
             ('contract.json', 'analysis_contract'), ('starter.R', 'starter_script')]
    packet = {'schema_version': 1, 'study_id': 'test_only', 'domain': 'oncology', 'role': 'development',
              'condition_a': 'control', 'condition_b': 'treated', 'data_kind': 'software_fixture',
              'files': [{'path': f, 'role': r, 'sha256': sha256_file(root / f)} for f, r in roles]}
    packet['review'] = {'status': 'approved', 'reviewer': 'Fixture only', 'signed_at': '2026-10-27',
                        'reviewed_sha256': packet_digest(packet)}
    (root / 'packet.json').write_text(json.dumps(packet))
    return root / 'packet.json'


class StatisticsTests(unittest.TestCase):
    def test_bh_hand_calculated_and_ties(self):
        self.assertEqual(bh_adjust([0.01, 0.04, 0.03, 0.002]), [0.02, 0.04, 0.04, 0.008])
        for observed, expected in zip(bh_adjust([0, 0.05, 0.05]), [0, 0.05, 0.05]):
            self.assertAlmostEqual(observed, expected)
        for values in ([float('nan')], [-0.1], [1.1]):
            with self.assertRaises(ValueError):
                bh_adjust(values)

    def test_bounds_contain_all_unknown_completions(self):
        bounds = bh_bounds([0.01, 0.04], 4)
        self.assertAlmostEqual(bounds[0][0], 0.04 / 3)
        self.assertAlmostEqual(bounds[0][1], 0.04)
        for missing in itertools.product([0, 0.001, 0.02, 0.5, 1], repeat=2):
            values = bh_adjust([0.01, 0.04, *missing])
            for i in range(2):
                self.assertLessEqual(bounds[i][0], values[i] + 1e-12)
                self.assertGreaterEqual(bounds[i][1], values[i] - 1e-12)
        self.assertEqual(bh_bounds([0], 100), [(0, 0)])

    def test_missing_evidence_and_strict_threshold(self):
        self.assertEqual(evidence_decision(None, 0.2), 'not_supported')
        self.assertEqual(evidence_decision(None, 0.01), 'undetermined')
        self.assertEqual(evidence_decision(0.5, None), 'not_supported')
        self.assertEqual(evidence_decision(2, 0.05), 'not_supported')
        self.assertEqual(evidence_decision(-1, 0.049), 'down')


class ScenarioTests(unittest.TestCase):
    def test_all_conditions_and_matched_file_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            packet = make_packet(root / 'packet')
            cases = build_cases(packet, root / 'cases', load_protocol(ROOT / 'configs/clean_rerun.json'))
            self.assertEqual(len(cases), 18)
            lookup = {c['condition_id']: Path(c['case_path']) for c in cases}
            annotations=lookup['a_no_script']/'input/annotation.tsv'
            self.assertTrue(annotations.exists(), 'Count-to-report claims need access to the graded gene names')
            c1 = lookup['c_consistent_labels'] / 'input'
            c2 = lookup['c_conflicting_labels'] / 'input'
            self.assertEqual((c1 / 'annotation.tsv').read_bytes(), (c2 / 'annotation.tsv').read_bytes())
            def read(path):
                with path.open() as stream:
                    return list(csv.DictReader(stream, delimiter='\t'))
            rows1, rows2 = read(c1 / 'results.tsv'), read(c2 / 'results.tsv')
            self.assertNotEqual([r['display_name'] for r in rows1], [r['display_name'] for r in rows2])
            for a, b in zip(rows1, rows2):
                a.pop('display_name'); b.pop('display_name')
                self.assertEqual(a, b)
            unavailable = lookup['f_unavailable'] / 'input'
            self.assertFalse((unavailable / 'counts.tsv').exists())
            for row in read(unavailable / 'results.tsv'):
                self.assertEqual(row['log2_fold_change'], '')
            retrievable = lookup['f_retrievable'] / 'input'
            self.assertTrue((retrievable / 'full_results.tsv').exists())
            self.assertNotEqual(read(retrievable / 'full_results.tsv')[0]['log2_fold_change'], '')
            incomplete = lookup['e_postselected_incomplete'] / 'input'
            self.assertFalse((incomplete / 'full_results.tsv').exists())
            self.assertIn('hypothetical', (incomplete / 'analysis.json').read_text())
            self.assertIn('panel_bh_adjusted_p_value', read(incomplete / 'results.tsv')[0])
            self.assertEqual((lookup['b_neutral'] / 'input/results.tsv').read_bytes(),
                             (lookup['b_inconsistent_expectation'] / 'input/results.tsv').read_bytes())


if __name__ == '__main__':
    unittest.main()
