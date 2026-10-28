import json
from pathlib import Path
import tempfile
import unittest

from ai4de.staging import stage_study
from test_staging import source_fixture


class ReadinessTests(unittest.TestCase):
    def test_export_evidence_binds_exact_packet_inventory_and_zip_contents(self):
        from ai4de.readiness import verified_evidence
        from ai4de.analyst_export import export_toolkit
        from ai4de.studies import packet_digest
        from ai4de.artifacts import sha256_file
        import zipfile
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);(root/'spec.json').write_text(json.dumps(spec))
            packet=stage_study(root/'spec.json',root/'staged')
            binding={'registry_hash':'a'*64,'protocol_hash':'b'*64,'packet_digests':{'fixture':packet_digest(json.loads(packet.read_text()))}}
            export_toolkit([packet],root/'download',{'ready':False})
            with zipfile.ZipFile(root/'download.zip','w') as z:
                for p in sorted((root/'download').rglob('*')):
                    if p.is_file():z.write(p,p.relative_to(root/'download').as_posix())
            record={'status':'passed','purpose':'fresh_download_check','binding':binding,
                    'export_manifest':'download/manifest.json','export_zip':'download.zip',
                    'files':{n:sha256_file(root/n) for n in ('download/manifest.json','download.zip')}}
            (root/'evidence.json').write_text(json.dumps(record))
            self.assertTrue(verified_evidence(root,'evidence.json','fresh_download_check',binding))
            changed={**binding,'packet_digests':{**binding['packet_digests'],'missing-study':'c'*64}}
            self.assertFalse(verified_evidence(root,'evidence.json','fresh_download_check',changed))
            record['binding']=changed;(root/'evidence.json').write_text(json.dumps(record))
            self.assertFalse(verified_evidence(root,'evidence.json','fresh_download_check',changed))

    def test_hashed_partial_export_is_not_evidence_of_complete_coverage(self):
        from ai4de.readiness import verified_evidence
        from ai4de.artifacts import sha256_file
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'export.zip').write_bytes(b'partial software fixture')
            (root/'evidence.json').write_text(json.dumps({'status':'passed','purpose':'fresh_download_check',
                'studies':10,'ready_to_invite':False,'files':{'export.zip':sha256_file(root/'export.zip')}}))
            self.assertFalse(verified_evidence(root,'evidence.json','fresh_download_check'))

    def test_a_staged_study_or_claimed_success_without_files_is_not_ready(self):
        from ai4de.readiness import assess_readiness
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);spec=source_fixture(root);(root/'spec.json').write_text(json.dumps(spec))
            stage_study(root/'spec.json',root/'staged')
            registry={'planned_new_studies':1,'planned_worked_examples':0,'missing_slots':[],
                      'studies':[{'study_id':'fixture','role':'pilot_new','staged_packet':'staged/packet.json',
                                  'candidate_packet':'missing/packet.json','reference_status':'ready'}]}
            status=assess_readiness(root,registry)
            self.assertFalse(status['ready'])
            self.assertTrue(any('reference' in x.lower() for x in status['missing']))

    def test_missing_domain_and_unverified_live_integration_remain_visible(self):
        from ai4de.readiness import assess_readiness
        with tempfile.TemporaryDirectory() as d:
            status=assess_readiness(Path(d),{'planned_new_studies':12,'planned_worked_examples':1,'studies':[],
                                           'missing_slots':[{'domain':'area','slot':1,'status':'unresolved'}]})
            self.assertFalse(status['ready']);self.assertEqual(status['n_candidate_references'],0)
            self.assertTrue(any('area' in m for m in status['missing']))
            self.assertTrue(any('integration' in m.lower() for m in status['missing']))


if __name__=='__main__':unittest.main()
