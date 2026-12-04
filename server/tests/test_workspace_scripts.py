"""Run browser-state regression tests without an API key or image generation."""
from pathlib import Path
import shutil
import subprocess
import unittest


@unittest.skipUnless(shutil.which('node'), 'Node.js is needed for workspace script tests')
class WorkspaceScriptsTests(unittest.TestCase):
    def test_loading_and_wash_reconnection(self):
        result = subprocess.run(['node', '--test', str(Path(__file__).with_name('workspace-scripts.test.mjs'))],
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
