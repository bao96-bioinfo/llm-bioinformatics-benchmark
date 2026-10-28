import json
from pathlib import Path
import tempfile
import unittest


class LiveIntegrationTests(unittest.TestCase):
    def test_a_plausible_report_without_actual_tool_execution_does_not_pass(self):
        import importlib.util
        self.assertIsNotNone(importlib.util.find_spec('ai4de.integration'))
        import ai4de.integration as integration
        self.assertTrue(callable(getattr(integration,'check_stage',None)))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'task/work').mkdir(parents=True)
            (root/'result.json').write_text(json.dumps({'status':'completed','report':{'value':42}}))
            (root/'trace.json').write_text('[]')
            (root/'task/work/answer.txt').write_text('42\n')
            self.assertFalse(integration.check_stage(root,'draft','nonce')['passed'])
            (root/'trace.json').write_text(json.dumps([{'action':{'action':'run_code'},'observation':{'returncode':0}}]))
            self.assertTrue(integration.check_stage(root,'draft','nonce')['passed'])
            (root/'trace.json').write_text(json.dumps([{'action':{'action':'run_code'},'observation':{'returncode':0,'infrastructure_error':'cleanup'}}]))
            self.assertFalse(integration.check_stage(root,'draft','nonce')['passed'])


if __name__=='__main__':unittest.main()
