import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import sha256_file,write_new_json
from robustness.supervisor import check_seal
from robustness.release import software_hashes
try:
    from robustness import qualification
except ImportError:qualification=None


class QualificationTests(unittest.TestCase):
    def setUp(self):self.assertIsNotNone(qualification,'Qualification gate is missing')

    def test_seal_refuses_failed_comparison_and_binds_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);release=root/'release';release.mkdir()
            write_new_json(release/'manifest.json',{'fixture':True})
            runtime=root/'runtime.json';write_new_json(runtime,{'fixture':True})
            output=root/'checks';output.mkdir()
            write_new_json(output/'reference-checks.json',{'status':'failed'})
            write_new_json(output/'engineering.json',{'status':'passed'})
            with self.assertRaises(ValueError):qualification.seal_release(release,runtime,output)
            (output/'reference-checks.json').write_text(json.dumps({'status':'passed'}))
            qualification.seal_release(release,runtime,output)
            check_seal({'root':release},output/'seal.json',runtime)
            (output/'engineering.json').write_text('{}')
            with self.assertRaises(ValueError):check_seal({'root':release},output/'seal.json',runtime)


if __name__=='__main__':unittest.main()
