import unittest
from analysis.reliability import bh_adjust, compare_gene_results, classify_reference_difference, design_covariates, primary_option_disabled

def row(gene, effect, p, q):
    return dict(feature_id=gene,log2_fold_change=effect,p_value=p,adjusted_p_value=q)

class ReliabilityTests(unittest.TestCase):
    def test_bh_uses_only_provided_finite_family(self):
        self.assertEqual(bh_adjust([.01,.04,.03]),[.03,.04,.04])
        with self.assertRaises(ValueError):bh_adjust([.01,None])

    def test_union_overlap_does_not_hide_unshared_degs(self):
        a=[row('a',2,.001,.002),row('b',2,.001,.002)]
        b=[row('a',2,.001,.002)]
        r=compare_gene_results(a,b)
        self.assertEqual(r['deg_jaccard_shared_assessable'],1)
        self.assertEqual(r['deg_jaccard_union'],.5)
        self.assertEqual(r['n_de_a_absent_from_b'],1)

    def test_missing_q_is_not_a_negative_call(self):
        r=compare_gene_results([row('a',2,.01,None)],[row('a',2,.01,.02)])
        self.assertEqual(r['n_shared_assessable'],0)
        self.assertIsNone(r['deg_jaccard_shared_assessable'])
        self.assertEqual(r['n_q_unavailable_a'],1)

    def test_reversed_effect_can_share_deg_set_but_fail_signed_overlap(self):
        r=compare_gene_results([row('a',2,.01,.02)],[row('a',-2,.01,.02)])
        self.assertEqual(r['deg_jaccard_union'],1)
        self.assertEqual(r['signed_deg_jaccard_union'],0)
        self.assertEqual(r['direction_agreement'],0)

    def test_filtered_rows_are_representation_not_new_tests(self):
        a=[row('a',2,.01,.02),row('b',None,None,None)]
        b=[row('a',2,.01,.02)]
        self.assertEqual(classify_reference_difference(a,b),'same_tested_values_extra_missing_rows')

    def test_tolerance_matching_does_not_claim_exact_identity(self):
        a=[row('a',2.001,.01,.02)];b=[row('a',2,.01,.02)]
        self.assertEqual(classify_reference_difference(a,b),'matches_frozen_tolerance')
        self.assertNotEqual(compare_gene_results(a,b)['max_absolute_effect_difference'],0)

    def test_empty_deg_sets_have_undefined_jaccard(self):
        r=compare_gene_results([row('a',.1,.5,.5)],[row('a',.1,.5,.5)])
        self.assertIsNone(r['deg_jaccard_union'])

class DesignEvidenceTests(unittest.TestCase):
    def test_equivalent_biological_pair_column_is_not_omitted_pairing(self):
        samples=[{'pair':'p1','biological_unit':'mouse1'},{'pair':'p1','biological_unit':'mouse1'},{'pair':'p2','biological_unit':'mouse2'},{'pair':'p2','biological_unit':'mouse2'}]
        result=design_covariates('~ biological_unit + condition','~ pair + condition',samples,'')
        self.assertEqual(result['missing_terms'],[])
        self.assertEqual(result['aliases'][0]['kind'],'same_sample_partition')

    def test_literal_factor_rename_requires_code_evidence(self):
        result=design_covariates('~ zt + condition','~ zeitgeber_time + condition',[{'zeitgeber_time':'ZT0'}],"zt = factor(samples$zeitgeber_time)")
        self.assertEqual(result['missing_terms'],[])
        result=design_covariates('~ zt + condition','~ zeitgeber_time + condition',[{'zeitgeber_time':'ZT0'}],'')
        self.assertEqual(result['missing_terms'],['zeitgeber_time'])

class PrimaryOptionTests(unittest.TestCase):
    def test_sensitivity_setting_is_not_called_primary(self):
        self.assertFalse(primary_option_disabled({'cooksCutoff':True},'cooksCutoff'))
        self.assertTrue(primary_option_disabled({'cooksCutoff':False},'cooksCutoff'))
        self.assertFalse(primary_option_disabled({'outlier_handling':"Default DESeq2 Cook-distance screening"},'cooksCutoff'))
    def test_explicit_prose_disabled_setting(self):
        self.assertTrue(primary_option_disabled({'multiple_testing':'BH across valid p-values; independent filtering disabled'},'independentFiltering'))
        self.assertFalse(primary_option_disabled({'independent_filtering':'default on'},'independentFiltering'))

if __name__=='__main__':unittest.main()
