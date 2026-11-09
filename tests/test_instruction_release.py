import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class InstructionReleaseTests(unittest.TestCase):
    def module(self):
        self.assertIsNotNone(importlib.util.find_spec('instruction_study.release'), 'release implementation not available')
        from instruction_study import release
        return release

    def test_release_has_270_unique_matched_episodes_and_private_evidence(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'release'; m.prepare_release(root)
            release=m.load_release(root); rows=release['schedule']
            self.assertEqual(len(rows),270)
            self.assertEqual(len({r['episode_id'] for r in rows}),270)
            self.assertEqual(sum(r['condition_id']=='specific_covariate' for r in rows),90)
            for study in m.STUDIES:
                cases=[c for c in release['manifest']['cases'] if c['study_id']==study]
                self.assertEqual(len({c['input_hash'] for c in cases}),1)
                self.assertEqual(len(cases),3)
                prompt=(root/cases[0]['path']/'prompt.txt').read_text()
                self.assertNotIn('edgeR',prompt)
                self.assertNotIn('published_selp',prompt)
            self.assertTrue((root/'private/design_ledger.json').is_file())
            case=release['manifest']['cases'][0]
            with (root/case['path']/'prompt.txt').open('a') as f:f.write('changed')
            with self.assertRaisesRegex(ValueError,'changed'):m.load_release(root)

    def test_specific_recipe_is_shared_but_primary_design_can_change(self):
        m=self.module()
        general=m.build_prompt('GSE194273','general')
        specific=m.build_prompt('GSE194273','specific')
        cov=m.build_prompt('GSE194273','specific_covariate')
        recipe=m.numerical_recipe('GSE194273')
        encoded=json.dumps(recipe,indent=2)
        self.assertNotIn(encoded,general)
        self.assertIn(encoded,specific);self.assertIn(encoded,cov)
        self.assertIn('may revise the PRIMARY design',cov)
        self.assertNotIn('may revise the PRIMARY design',specific)
        for text in (general,specific,cov):
            self.assertIn('DESeq2',text)
            self.assertIn('primary_fit.rds',text)
            self.assertIn('every supplied sample',text)

    def test_schedule_rejects_unknown_repeats_and_configuration(self):
        m=self.module();protocol=m.read_json(ROOT/'configs/instruction_study.json')
        self.assertEqual(protocol['suite'],'capability')  # Activate artifact execution receipts.
        rows=m.make_schedule(protocol,{(s,a):{'path':s+'/'+a,'case_hash':'hash'} for s in m.STUDIES for a in m.ARMS})
        self.assertEqual({r['repeat'] for r in rows},{1,2,3,4,5})
        self.assertEqual({r['configuration']['provider'] for r in rows},{'codex','claude'})
        protocol['repetitions']=0
        with self.assertRaises(ValueError):m.make_schedule(protocol,{})
