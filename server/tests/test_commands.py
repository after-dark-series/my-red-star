"""Command wiring in an isolated project; no Postman or OpenAI requests."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for folder in ('scripts', 'bin', '.venv/bin', 'artifacts'):
            (self.root / folder).mkdir(parents=True)
        shutil.copy2(ROOT / 'Makefile', self.root / 'Makefile')
        shutil.copy2(ROOT / 'scripts/server.sh', self.root / 'scripts/server.sh')
        self.env = {'PATH': str(self.root / 'bin') + os.pathsep + os.environ['PATH']}

    def test_server_explicit_environment_wins(self):
        (self.root / 'artifacts/.env').write_text(
            'SERVER_PORT=8770\nORCHESTRATOR_MODEL=saved\nOPENAI_API_KEY=secret-sentinel\n'
            'OPENAI_IMAGE_MODEL=saved-image\nOPENAI_IMAGE_QUALITY=high\nOPENAI_IMAGE_SIZE=1024x1024\n')
        python = self.root / '.venv/bin/python'
        python.write_text('#!/bin/sh\nprintf "%s\\n" "$1" "$2" "$SERVER_PORT" "$ORCHESTRATOR_MODEL" "$OPENAI_IMAGE_MODEL" "$OPENAI_IMAGE_QUALITY" "$OPENAI_IMAGE_SIZE"\n')
        python.chmod(0o755)
        result = subprocess.run(['make', 'server', 'SERVER_PORT=9876',
                                 'ORCHESTRATOR_MODEL=chosen', 'OPENAI_IMAGE_MODEL=chosen-image',
                                 'OPENAI_IMAGE_QUALITY=low', 'OPENAI_IMAGE_SIZE=1536x1024'], cwd=self.root,
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ['-m', 'server.launch', '9876', 'chosen',
                                                     'chosen-image', 'low', '1536x1024'])
        self.assertNotIn('secret-sentinel', result.stdout + result.stderr)

    def test_server_and_restart_delegate_loaded_environment_and_propagate_failure(self):
        (self.root/'artifacts/.env').write_text('SERVER_PORT=9876\n')
        python = self.root/'.venv/bin/python'
        python.write_text('#!/bin/sh\nprintf "%s %s %s %s\\n" "$1" "$2" "${3:-start}" "$SERVER_PORT"\n')
        python.chmod(0o755)
        for command in ('server', 'restart'):
            with self.subTest(command=command):
                result = subprocess.run(['make', command], cwd=self.root, env=self.env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                action = 'restart' if command == 'restart' else 'start'
                self.assertEqual(result.stdout.splitlines(), [f'-m server.launch {action} 9876'])
        python.write_text('#!/bin/sh\nprintf "%s\\n" "$2"\nexit 1\n')
        for command in ('server', 'restart'):
            with self.subTest(command=command):
                result = subprocess.run(['make', command], cwd=self.root, env=self.env, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout.splitlines(), ['server.launch'])

    def test_root_env_takes_precedence_over_legacy_artifacts_env(self):
        (self.root/'artifacts/.env').write_text('SERVER_PORT=8770\n')
        (self.root/'.env').write_text('SERVER_PORT=9876\nOPENAI_API_KEY=private-sentinel\n')
        python = self.root/'.venv/bin/python'
        python.write_text('#!/bin/sh\nprintf "%s\\n" "$SERVER_PORT"\n')
        python.chmod(0o755)
        result = subprocess.run(['make','server'],cwd=self.root,env=self.env,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout.splitlines(),['9876'])
        self.assertNotIn('private-sentinel',result.stdout+result.stderr)
