from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess
import json

from ai4de.runtime import restricted_command, validate_image_reference, validate_probe, prepare_runtime, load_verified_runtime
from ai4de.artifacts import sha256_file


class RuntimeTests(unittest.TestCase):
    def test_inactive_kernel_interfaces_do_not_imply_network_access(self):
        probe={'R':'4.5.2','DESeq2':'1.50.2','Bioconductor':'3.22','functional_fit':True,
               'uid':502,'network_interfaces':['gre0','lo','sit0'],'up_network_interfaces':['lo'],
               'nonloopback_routes':[], 'input_write_denied':True,'root_write_denied':True,
               'work_write_succeeded':True,'hidden_reference_visible':False,
               'installed_packages':[{'Package':'DESeq2','Version':'1.50.2'}]}
        validate_probe(probe)
        with self.assertRaises(ValueError): validate_probe({**probe,'up_network_interfaces':['gre0','lo']})
        with self.assertRaises(ValueError): validate_probe({**probe,'nonloopback_routes':['gre0']})

    def test_changed_image_cannot_reuse_another_images_probe(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            probe=root/'probe.json';probe.write_text(json.dumps({'container_image':'sha256:'+'a'*64}))
            manifest=root/'runtime.json';manifest.write_text(json.dumps({'container_image':'sha256:'+'b'*64,
                'runtime_probe':{'status':'passed','path':str(probe),'sha256':sha256_file(probe)}}))
            with self.assertRaisesRegex(ValueError,'image'): load_verified_runtime(manifest)

    def test_unavailable_engine_preserves_failure_and_never_creates_ready_manifest(self):
        def unavailable(command, **kwargs):
            kwargs['stderr'].write('Docker engine unavailable\n')
            return subprocess.CompletedProcess(command,1)
        with tempfile.TemporaryDirectory() as directory, patch('ai4de.runtime.subprocess.run',side_effect=unavailable):
            root=Path(directory)/'runtime'
            report=prepare_runtime(root,execute=True)
            self.assertEqual(report['status'],'failed')
            self.assertEqual(report['failed_stage'],'docker_version')
            self.assertFalse((root/'runtime.json').exists())
            self.assertIn('Docker engine unavailable',(root/'logs/docker_version/stderr.txt').read_text())

    def test_only_immutable_image_identities_are_accepted(self):
        for image in ('sha256:'+'a'*64, 'repository/image@sha256:'+'b'*64):
            self.assertEqual(validate_image_reference(image), image)
        for image in ('repository:latest', 'sha256:123', '', 'image@sha256:'+'a'*63, None):
            with self.assertRaises(ValueError): validate_image_reference(image)

    def test_container_boundary_is_unprivileged_and_mounts_only_task_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); (root/'input').mkdir(); (root/'work').mkdir()
            command=restricted_command('sha256:'+'a'*64,root/'input',root/'work','ai4de-test',['Rscript','/work/analysis.R'])
            self.assertEqual(command[command.index('--network')+1], 'none')
            self.assertNotEqual(command[command.index('--user')+1].split(':')[0], '0')
            self.assertIn('--read-only', command)
            self.assertIn('ALL', command)
            mounts=[command[i+1] for i,c in enumerate(command) if c=='--mount']
            self.assertEqual(len(mounts),2)
            self.assertIn('target=/input,readonly', mounts[0])
            self.assertIn('target=/work', mounts[1])
            self.assertEqual(command[-3:], ['sha256:'+'a'*64,'Rscript','/work/analysis.R'])

    def test_failed_runtime_probe_cannot_become_ready(self):
        good={'R':'4.5.2','DESeq2':'1.50.2','Bioconductor':'3.22','functional_fit':True,
              'uid':502,'network_interfaces':['lo'],'up_network_interfaces':['lo'], 'nonloopback_routes':[], 'input_write_denied':True,
              'root_write_denied':True,'work_write_succeeded':True,'hidden_reference_visible':False,
              'installed_packages':[{'Package':'DESeq2','Version':'1.50.2'}]}
        validate_probe(good)
        for key,value in [('R','4.6.0'),('DESeq2','1.52.0'),('uid',0),('input_write_denied',False),
                          ('up_network_interfaces',['eth0','lo']),('functional_fit',False),('hidden_reference_visible',True)]:
            with self.subTest(key=key), self.assertRaises(ValueError): validate_probe({**good,key:value})


if __name__=='__main__': unittest.main()
