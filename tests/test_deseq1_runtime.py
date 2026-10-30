"""A saved diagnostic receipt must not prevent rebuilding a pruned Docker image."""
import subprocess
import unittest
from scripts.prepare_deseq1_runtime import cached_image


class CachedRuntimeTests(unittest.TestCase):
    def test_missing_docker_image_allows_rebuild_despite_receipt(self):
        receipt = {'container_image':'sha256:missing'}
        unavailable = lambda *args, **kwargs: subprocess.CompletedProcess(args, 1)
        self.assertIsNone(cached_image(receipt, unavailable))

    def test_available_image_is_reused(self):
        receipt = {'container_image':'sha256:available'}
        available = lambda *args, **kwargs: subprocess.CompletedProcess(args, 0)
        self.assertEqual(cached_image(receipt, available), 'sha256:available')


if __name__ == '__main__':
    unittest.main()
