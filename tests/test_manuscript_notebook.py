"""Scientific presentation checks against saved evidence; no model calls."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts')]
from manuscript_notebook import load_evidence



class ManuscriptEvidenceTests(unittest.TestCase):
    def test_fixed_publication_selection_preserves_every_paper_and_failure(self):
        evidence = load_evidence(ROOT)
        assert len(evidence['all_publication_records']) == 187
        assert len(evidence['publication_records']) == 100
        assert len({r['doi'].lower() for r in evidence['publication_records']}) == 100
        assert all(r['config_id'] == 'opus-xhigh' and r['repeat'] == 1 for r in evidence['publication_records'])
        assert len(evidence['instructions']) == 270
        assert len(evidence['robustness']['rows']) == 396
        assert sum(r['checks'].get('target_effect') is False for r in evidence['instructions']) == 2
        nested = next(r for r in evidence['publication_records'] if r['study_id'] == 'GSE266132')
        assert nested['checks']['target_agreement'] is None
        assert nested['checks']['replay_agreement'] is None
    
    
    def test_case_counts_are_read_from_actual_published_and_agent_comparisons(self):
        evidence = load_evidence(ROOT)
        cases = evidence['cases']
        assert len(cases) == 13
        assert {c['study_id'] for c in cases} == set(evidence['receipt']['confirmed_issue_studies'])
        records = {r['study_id']: r for r in evidence['publication_records']}
        for case in cases:
            rule = records[case['study_id']]['publication_comparison']['standard_rule']
            assert case['publication_DEGs'] == rule['first_DEGs']
            assert case['agent_DEGs'] == rule['second_DEGs']
            assert all((ROOT / p).is_file() for p in case['evidence'])
        assert next(c for c in cases if c['study_id'] == 'GSE159984_ROY2025')['agent_adjusted_issue'] is False
        assert sum(c['agent_adjusted_issue'] for c in cases) == 12

    def test_numerical_details_keep_subsets_missingness_and_tolerance_denominators(self):
        from manuscript_notebook import numerical_detail_rows
        evidence = load_evidence(ROOT)
        record = next(r for r in evidence['publication_records'] if r['study_id'] == 'GSE95243')
        details = numerical_detail_rows([record])
        assert any(row['Compared genes'] == 'Publication DEGs under the common rule' for row in details['coverage'])
        coverage = next(row for row in details['coverage'] if row['Compared genes'] == 'All shared genes' and row['Quantity'] == 'Adjusted p-value')
        expected = record['publication_comparison']['adjusted_p_value']
        assert coverage['Shared rows lacking agent value'] == expected['missing_second']
        assert coverage['Zero in both tables'] == expected['both_zero']
        assert coverage['Zero in only one table'] == expected['one_zero']
        tolerance = next(row for row in details['tolerances'] if row['Compared genes'] == 'All shared genes' and row['Quantity'] == 'Adjusted p-value' and row['Allowed difference'] == 'larger/smaller ≤ 2')
        assert tolerance['Eligible gene pairs'] == expected['ratios']['n']
        assert tolerance['Gene pairs within tolerance'] == expected['ratios']['within_factor']['2']
