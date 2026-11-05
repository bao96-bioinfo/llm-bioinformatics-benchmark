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
            binding=dict(release_manifest_sha256=sha256_file(release/'manifest.json'),runtime_sha256=sha256_file(runtime),software=software_hashes())
            write_new_json(output/'reference-checks.json',dict(binding,status='failed',artifacts={}))
            write_new_json(output/'engineering.json',dict(binding,status='passed',artifacts={}))
            with self.assertRaises(ValueError):qualification.seal_release(release,runtime,output)
            (output/'reference-checks.json').write_text(json.dumps(dict(binding,status='passed',artifacts={})))
            qualification.seal_release(release,runtime,output)
            check_seal({'root':release},output/'seal.json',runtime)
            (output/'engineering.json').write_text('{}')
            with self.assertRaises(ValueError):check_seal({'root':release},output/'seal.json',runtime)

    def test_seal_rejects_wrong_release_runtime_or_software_and_changed_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);release=root/'release';release.mkdir()
            write_new_json(release/'manifest.json',{'fixture':True})
            runtime=root/'runtime.json';write_new_json(runtime,{'fixture':True})
            for field in ('release_manifest_sha256','runtime_sha256','software','artifact'):
                with self.subTest(field=field):
                    output=root/field;output.mkdir();artifact=output/'evidence.txt';artifact.write_text('original')
                    binding=dict(status='passed',release_manifest_sha256=sha256_file(release/'manifest.json'),
                                 runtime_sha256=sha256_file(runtime),software=software_hashes(),artifacts={'evidence.txt':sha256_file(artifact)})
                    bad=dict(binding)
                    if field=='artifact':artifact.write_text('changed')
                    else:bad[field]='different'
                    write_new_json(output/'reference-checks.json',bad)
                    write_new_json(output/'engineering.json',binding)
                    with self.assertRaises(ValueError):qualification.seal_release(release,runtime,output)


if __name__=='__main__':unittest.main()
