import json
from pathlib import Path
import tempfile
import unittest

from ai4de.staging import stage_study
from test_staging import source_fixture


class ReadinessTests(unittest.TestCase):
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
