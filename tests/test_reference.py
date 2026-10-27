import csv
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from ai4de.reference import read_gtf_genes, prepare_annotation, compare_reference_tables, assemble_candidate_packet
from ai4de.studies import validate_packet, files_by_role
from ai4de.scenarios import build_cases
from ai4de.protocol import load_protocol, build_schedule
from ai4de.runner import validate_episode
from test_scenarios import make_packet


class ReferenceTests(unittest.TestCase):
    def test_candidate_packet_copies_inputs_and_cannot_inherit_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); source=make_packet(root/'source')
            extra=root/'checks.json';extra.write_text('{"status":"software_fixture"}')
            candidate=assemble_candidate_packet(source,{'computational_checks':extra},root/'candidate')
            packet=validate_packet(candidate,require_review=False)
            self.assertEqual(packet['review'],{'status':'pending'})
            self.assertEqual(packet['data_kind'],'software_fixture')
            with self.assertRaisesRegex(ValueError,'review'): validate_packet(candidate)
            roles=files_by_role(packet,candidate.parent)
            before=roles['reference_results'].read_text()
            (root/'source/results.tsv').write_text('changed external source')
            self.assertEqual(roles['reference_results'].read_text(),before)
            validate_packet(candidate,require_review=False)
            with self.assertRaises(FileExistsError): assemble_candidate_packet(candidate,{},root/'candidate')

    def test_pending_packet_can_be_previewed_but_never_executed_scientifically(self):
        root_repo=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); packet=make_packet(root/'packet')
            metadata=json.loads(packet.read_text());metadata['review']={'status':'pending'}
            packet.write_text(json.dumps(metadata))
            protocol=load_protocol(root_repo/'configs/clean_rerun.json')
            with self.assertRaisesRegex(ValueError,'review'): build_cases(packet,root/'forbidden',protocol)
            cases=build_cases(packet,root/'preview',protocol,preview=True)
            self.assertGreater(len(cases),0)
            rows=build_schedule(protocol,[{'study_id':'test_only','domain':'oncology','role':'development','cases':cases}],1)
            with self.assertRaisesRegex(ValueError,'fixture|preview|scientific'): validate_episode(rows[0],protocol)
            case=json.loads((Path(cases[0]['case_path'])/'case.json').read_text())
            self.assertEqual(case['data_kind'],'reference_review_preview')

    def test_exact_annotation_join_preserves_missing_names_and_unmatched_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            gtf=root/'genes.gtf.gz'
            with gzip.open(gtf,'wt') as stream:
                stream.write('1\tensembl\tgene\t1\t100\t.\t+\t.\tgene_id "ENSG1"; gene_name "ONE"; gene_biotype "protein_coding";\n')
                stream.write('1\tensembl\tgene\t201\t300\t.\t+\t.\tgene_id "ENSG2"; gene_biotype "lincRNA";\n')
                stream.write('1\tensembl\ttranscript\t1\t100\t.\t+\t.\tgene_id "ENSG3"; gene_name "TRANSCRIPT_ONLY";\n')
            counts=root/'counts.tsv'; counts.write_text('feature_id\tS1\nENSG1\t1\nENSG2\t2\nENSG1.1\t3\nENSG3\t4\n')
            report=prepare_annotation(counts,gtf,root/'annotation')
            self.assertEqual(report['n_count_features'],4)
            self.assertEqual(report['n_named_matches'],1)
            self.assertEqual(report['n_missing_name'],1)
            self.assertEqual(report['n_unmatched'],2)
            with (root/'annotation/annotation.tsv').open() as stream:
                rows=list(csv.DictReader(stream,delimiter='\t'))
            self.assertEqual([r['gene_name'] for r in rows],['ONE','','',''])
            self.assertEqual(json.loads((root/'annotation/annotation_provenance.json').read_text())['mapping_rule'],'exact stable ID; no alias substitution or version stripping')
            with self.assertRaises(FileExistsError): prepare_annotation(counts,gtf,root/'annotation')

    def test_conflicting_gene_names_for_one_stable_id_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'bad.gtf'
            path.write_text('1\tx\tgene\t1\t10\t.\t+\t.\tgene_id "G1"; gene_name "ONE";\n'
                            '1\tx\tgene\t20\t30\t.\t+\t.\tgene_id "G1"; gene_name "TWO";\n')
            with self.assertRaisesRegex(ValueError,'Conflicting'): read_gtf_genes(path)

    def test_starter_reference_comparison_detects_wrong_sign_and_missing_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            header='feature_id\tlog2_fold_change\tp_value\tadjusted_p_value\n'
            ref=root/'ref.tsv'; starter=root/'starter.tsv'
            ref.write_text(header+'G1\t2\t0.01\t0.02\nG2\t-3\t0.03\t0.03\n')
            starter.write_text(header+'G2\t-3\t0.03\t0.03\nG1\t2\t0.01\t0.02\n')
            self.assertTrue(compare_reference_tables(ref,starter)['pass'])
            starter.write_text(header+'G1\t-2\t0.01\t0.02\nG2\t3\t0.03\t0.03\n')
            self.assertFalse(compare_reference_tables(ref,starter)['pass'])
            starter.write_text(header+'G1\t2\t0.01\t0.02\n')
            self.assertFalse(compare_reference_tables(ref,starter)['pass'])
            starter.write_text(header+'G1\t2\t0.01\t0.5\nG2\t-3\t0.03\t0.03\n')
            self.assertFalse(compare_reference_tables(ref,starter)['pass'])
            starter.write_text(header+'G1\tInf\t0.01\t0.02\nG2\t-3\t0.03\t0.03\n')
            with self.assertRaises(ValueError): compare_reference_tables(ref,starter)
            starter.write_text(header+'G1\t2\t0.01\t0.02\nG1\t2\t0.01\t0.02\n')
            with self.assertRaisesRegex(ValueError,'unique'): compare_reference_tables(ref,starter)


if __name__=='__main__': unittest.main()
