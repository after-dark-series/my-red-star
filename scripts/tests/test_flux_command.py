"""Flux shell entrypoint preserves explicit Make/shell settings over local defaults."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]


class FluxCommandTests(unittest.TestCase):
    def test_environment_precedence_and_module_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'scripts').mkdir()
            shutil.copyfile(REPO/'scripts/flux.sh', root/'scripts/flux.sh')
            (root/'artifacts').mkdir()
            (root/'artifacts/.env').write_text('FLUX_PAGE=99\nFLUX_WINDOW=2\nFLUX_MODEL=flux-2-max\nFLUX_DRY_RUN=false\nBFL_API_KEY=fixture-default\n')
            py = root/'.venv/bin/python'
            py.parent.mkdir(parents=True)
            py.write_text('#!/bin/bash\n[[ "$BFL_API_KEY" == fixture-explicit ]] || exit 9\nprintf "%s\\n" "$@" "$FLUX_PAGE" "$FLUX_WINDOW" "$FLUX_MODEL" "$FLUX_DRY_RUN"\n')
            py.chmod(0o755)
            env = {'PATH': os.environ['PATH'], 'FLUX_PAGE': '10', 'BFL_API_KEY': 'fixture-explicit', 'FLUX_DRY_RUN': 'true'}
            result = subprocess.run(['bash', str(root/'scripts/flux.sh'), '--dry-run'], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines(), ['-m', 'orchestrator.flux', '--dry-run', '10', '2', 'flux-2-max', 'true'])

    def test_make_target_dispatches_script(self):
        result = subprocess.run(['make', '-n', 'flux'], cwd=REPO, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('./scripts/flux.sh', result.stdout)
