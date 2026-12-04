"""Exercise real Git only in disposable checkouts and a local bare remote."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient
from server.app import create_app
from orchestrator.git_repository import GitRepository
from orchestrator.planning import locked


class GitTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'checkout'
        self.root.mkdir()
        self.remote = Path(temp.name) / 'remote.git'
        self.git('init', '-b', 'main')
        self.git('config', 'user.name', 'Test Author')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'commit.gpgsign', 'false')
        self.git('config', 'core.hooksPath', '.git/hooks')
        (self.root/'.gitignore').write_text('artifacts/\ncache/\n.env\n')
        (self.root/'story.txt').write_text('original\n')
        (self.root/'remove.txt').write_text('remove\n')
        self.git('add', '.')
        self.git('commit', '-m', 'Initial')
        self.git('init', '--bare', str(self.remote))
        self.git('remote', 'add', 'origin', str(self.remote))
        self.git('push', '-u', 'origin', 'main')
        self.client = self.enterContext(TestClient(create_app(self.root, {}), base_url='http://127.0.0.1:8770'))

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.root, check=True, capture_output=True).stdout.decode().strip()

    def state(self):
        r = self.client.get('/git/state')
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def test_diff_commit_and_push_real_local_remote(self):
        (self.root/'story.txt').write_text('changed\n')
        self.git('add', 'story.txt')
        (self.root/'story.txt').write_text('changed again\n')
        (self.root/'new <file>.txt').write_text('new line\n')
        (self.root/'remove.txt').unlink()
        (self.root/'.env').write_text('secret')
        state = self.state()
        self.assertEqual(len(state['files']), 3)
        diff = self.client.get('/git/diff', params={'revision': state['revision'], 'path': 'story.txt'})
        self.assertEqual(diff.status_code, 200, diff.text)
        self.assertIn('+changed again', diff.json()['diff'])
        new = self.client.get('/git/diff', params={'revision': state['revision'], 'path': 'new <file>.txt'})
        self.assertIn('+new line', new.json()['diff'])
        response = self.client.post('/git/commit', json={'revision': state['revision'], 'message': 'Reviewed changes'})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.git('log', '-1', '--format=%s'), 'Reviewed changes')
        state = self.state()
        self.assertEqual(state['files'], [])
        self.assertEqual(state['ahead'], 1)
        self.assertTrue(state['can_push'])
        response = self.client.post('/git/push', json={'revision': state['revision']})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.git('--git-dir', str(self.remote), 'rev-parse', 'main'), self.git('rev-parse', 'HEAD'))
        self.assertFalse(self.state()['can_push'])

    def test_stale_content_including_binary_rejects_before_staging(self):
        (self.root/'image.bin').write_bytes(b'\x00one')
        state = self.state()
        (self.root/'image.bin').write_bytes(b'\x00two')
        before = self.git('rev-parse', 'HEAD')
        response = self.client.post('/git/commit', json={'revision': state['revision'], 'message': 'Stale'})
        self.assertEqual(response.status_code, 409, response.text)
        self.assertEqual(self.git('diff', '--cached'), '')
        self.assertEqual(before, self.git('rev-parse', 'HEAD'))
        self.assertEqual(self.client.get('/git/diff', params={'revision': state['revision'], 'path': 'image.bin'}).status_code, 409)

    def test_index_change_and_push_destination_change_invalidate_revision(self):
        (self.root/'story.txt').write_text('change\n')
        state = self.state()
        self.git('add', '.')
        self.assertEqual(self.client.post('/git/commit', json={'revision': state['revision'], 'message': 'Stale'}).status_code, 409)
        self.git('commit', '-m', 'Local')
        state = self.state()
        self.git('config', 'branch.main.merge', 'refs/heads/other')
        self.assertEqual(self.client.post('/git/push', json={'revision': state['revision']}).status_code, 409)

    def test_hook_failure_preserves_head_and_reports_reason(self):
        hook = self.root/'.git/hooks/pre-commit'
        hook.write_text('#!/bin/sh\necho "Print gate rejected" >&2\nexit 1\n')
        hook.chmod(0o755)
        (self.root/'story.txt').write_text('change\n')
        head = self.git('rev-parse', 'HEAD')
        response = self.client.post('/git/commit', json={'revision': self.state()['revision'], 'message': 'Rejected'})
        self.assertEqual(response.status_code, 422, response.text)
        self.assertIn('Print gate rejected', response.text)
        self.assertEqual(self.git('rev-parse', 'HEAD'), head)
        self.assertIn('change', self.git('diff', '--cached'))

    def test_non_fast_forward_push_is_never_forced(self):
        original = self.git('rev-parse', 'HEAD')
        (self.root/'story.txt').write_text('remote change\n')
        self.git('commit', '-am', 'Remote change')
        self.git('push', 'origin', 'main')
        remote_head = self.git('rev-parse', 'HEAD')
        self.git('reset', '--hard', original)
        (self.root/'story.txt').write_text('local change\n')
        self.git('commit', '-am', 'Local change')
        # Simulate stale remote tracking, as on a laptop before fetch.
        self.git('update-ref', 'refs/remotes/origin/main', original)
        state = self.state()
        self.assertTrue(state['can_push'])
        response = self.client.post('/git/push', json={'revision': state['revision']})
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(remote_head, self.git('--git-dir', str(self.remote), 'rev-parse', 'main'))

    def test_boundaries_and_busy_lock(self):
        self.assertEqual(self.client.get('/git').status_code, 200)
        for name in ('git.js', 'git.css'):
            self.assertEqual(self.client.get('/assets/' + name).status_code, 200)
        state = self.state()
        self.assertEqual(self.client.get('/git/diff', params={'revision': state['revision'], 'path': '../secret'}).status_code, 404)
        self.assertEqual(self.client.post('/git/push', json={'revision': state['revision'], 'force': True}).status_code, 400)
        self.assertEqual(self.client.post('/git/commit', json={'revision': state['revision'], 'message': 'x'}, headers={'Origin': 'https://evil.test'}).status_code, 403)
        self.assertEqual(self.client.get('/git/state', headers={'Host': 'evil.test'}).status_code, 403)
        with locked(self.root):
            self.assertEqual(self.client.get('/git/state').status_code, 409)

    def test_change_during_staging_does_not_commit(self):
        (self.root/'story.txt').write_text('reviewed\n')
        repo = GitRepository(self.root)
        revision = repo.state()['revision']
        run = repo.run
        def changing(*args, **kwargs):
            if args[:1] == ('add',):
                (self.root/'story.txt').write_text('not reviewed\n')
            return run(*args, **kwargs)
        with patch.object(repo, 'run', side_effect=changing):
            with self.assertRaisesRegex(Exception, 'Obsah se změnil'):
                repo.commit(revision, 'Race')
        self.assertEqual(self.git('log', '-1', '--format=%s'), 'Initial')

    def test_detached_head_is_blocked_and_rename_has_both_paths(self):
        self.git('mv', 'story.txt', 'renamed.txt')
        self.assertEqual({f['path'] for f in self.state()['files']}, {'story.txt', 'renamed.txt'})
        self.git('checkout', '--detach')
        state = self.state()
        self.assertTrue(state['commit_blocked'])
        response = self.client.post('/git/commit', json={'revision': state['revision'], 'message': 'Detached'})
        self.assertEqual(response.status_code, 422)
