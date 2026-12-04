"""Review and publish this checkout only, using ordinary Git and its hooks."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from .planning import ResourceConflict, locked


def conflict(message):
    raise ResourceConflict('git_changed', message)


class GitRepository:
    def __init__(self, root):
        self.root = Path(root).resolve()

    def run(self, *args, allowed=(0,), timeout=30, limit=262144):
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0',
                   GIT_SSH_COMMAND='ssh -oBatchMode=yes -oConnectTimeout=15')
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            try:
                result = subprocess.run(['git', '--literal-pathspecs', '-c', 'color.ui=false', *args],
                                        cwd=self.root, env=env, stdin=subprocess.DEVNULL,
                                        stdout=out, stderr=err, timeout=timeout)
            except subprocess.TimeoutExpired:
                raise ValueError('Git překročil časový limit. Obnov stav před dalším pokusem.') from None
            out.seek(0); err.seek(0)
            data = out.read(limit + 1)
            if result.returncode not in allowed:
                detail = err.read(12000) or data[:12000]
                raise ValueError('Git operace selhala: ' + detail.decode('utf-8', 'replace'))
            return data

    def text(self, *args, **kwargs):
        return self.run(*args, **kwargs).decode('utf-8', 'replace').strip()

    def _state(self):
        if Path(self.text('rev-parse', '--show-toplevel')).resolve() != self.root:
            raise ValueError('Git musí patřit přesně tomuto projektu.')
        head = self.text('rev-parse', '--verify', 'HEAD')
        branch = self.text('symbolic-ref', '--quiet', '--short', 'HEAD', allowed=(0, 1))
        remote = self.text('config', '--get', f'branch.{branch}.remote', allowed=(0, 1)) if branch else ''
        target = self.text('config', '--get', f'branch.{branch}.merge', allowed=(0, 1)) if branch else ''
        upstream_head = self.text('rev-parse', '--verify', '--quiet', '@{upstream}', allowed=(0, 1, 128))
        upstream = self.text('rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{upstream}') if upstream_head else ''
        raw = self.run('status', '--porcelain=v1', '-z', '--untracked-files=all', '--no-renames', limit=4*1024*1024)
        if len(raw) > 4*1024*1024:
            raise ValueError('Příliš mnoho změněných cest pro webový přehled.')
        digest = hashlib.sha256()
        remote_url = self.text('remote', 'get-url', '--push', remote) if remote and remote != '.' else ''
        digest.update(json.dumps([head, branch, remote, target, remote_url]).encode())
        content_digest = digest.copy()
        digest.update(raw)
        index = Path(self.text('rev-parse', '--git-path', 'index'))
        if not index.is_absolute():
            index = self.root / index
        if index.exists():
            digest.update(index.read_bytes())
        files = []
        for item in sorted(raw.split(b'\0'), key=lambda item: item[3:]):
            if not item:
                continue
            status = item[:2].decode('ascii')
            path = os.fsdecode(item[3:])
            file = self.root / path
            digest.update(item[3:])
            content_digest.update(item[3:])
            file_digest = hashlib.sha256()
            try:
                file_digest.update(str(file.lstat().st_mode).encode())
                if file.is_symlink():
                    file_digest.update(os.fsencode(os.readlink(file)))
                elif file.is_file():
                    with file.open('rb') as stream:
                        for chunk in iter(lambda: stream.read(1024*1024), b''):
                            file_digest.update(chunk)
                elif file.is_dir():
                    # Submodule state cannot be committed as ordinary files here.
                    file_digest.update(b'directory')
            except FileNotFoundError:
                file_digest.update(b'deleted')
            digest.update(file_digest.digest())
            content_digest.update(file_digest.digest())
            files.append({'path': path, 'status': status})
        busy = any((self.root / self.text('rev-parse', '--git-path', name)).exists()
                   for name in ('MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge', 'rebase-apply'))
        conflicted = any('U' in f['status'] or f['status'] in ('AA', 'DD') for f in files)
        directories = any((self.root / f['path']).is_dir() for f in files)
        ahead = behind = 0
        commits = []
        if upstream:
            counts = self.text('rev-list', '--left-right', '--count', 'HEAD...@{upstream}').split()
            ahead, behind = map(int, counts)
            commits = self.text('log', '-30', '--format=%h %s', '@{upstream}..HEAD').splitlines()
        digest.update(json.dumps([busy, conflicted, ahead, behind]).encode())
        reason = ('Probíhá merge/rebase nebo existují konflikty.' if busy or conflicted else
                  'Odpojený HEAD: vyber větev v Gitu.' if not branch else
                  'Změny submodulů zpracuj v Gitu.' if directories else '')
        return {'revision': digest.hexdigest(), 'content_revision': content_digest.hexdigest(), 'head': head, 'branch': branch,
                'upstream': upstream, 'remote': remote, 'target': target,
                'ahead': ahead, 'behind': behind, 'commits': commits, 'files': files,
                'commit_blocked': reason, 'can_push': bool(branch and remote and remote != '.'
                    and target.startswith('refs/heads/') and upstream and not reason and ahead and not behind)}

    def state(self):
        with locked(self.root):
            return self._state()

    def checked(self, revision):
        state = self._state()
        if state['revision'] != revision:
            conflict('Repozitář se změnil. Obnov přehled a znovu zkontroluj diff.')
        return state

    def diff(self, path, revision):
        with locked(self.root):
            state = self.checked(revision)
            file = next((f for f in state['files'] if f['path'] == path), None)
            if file is None:
                raise FileNotFoundError('Soubor není v prohlížených změnách.')
            options = ('--no-ext-diff', '--no-textconv', '--no-color', '--no-renames')
            if file['status'] == '??':
                data = self.run('diff', '--no-index', *options, '--', '/dev/null', path, allowed=(0, 1))
            else:
                data = self.run('diff', *options, 'HEAD', '--', path)
            self.checked(revision)
            return {'path': path, 'diff': data[:262144].decode('utf-8', 'replace'),
                    'truncated': len(data) > 262144}

    def commit(self, revision, message):
        if not isinstance(message, str) or not message.strip() or len(message) > 4000 or '\0' in message:
            raise ValueError('Napiš zprávu commitu (1–4000 znaků).')
        with locked(self.root):
            state = self.checked(revision)
            if state['commit_blocked']:
                raise ValueError(state['commit_blocked'])
            if not state['files']:
                conflict('Nejsou žádné změny k uložení.')
            # All displayed changes, including deletions and untracked files. Hooks stay enabled.
            self.run('add', '--all', '--', '.')
            if self._state()['content_revision'] != state['content_revision']:
                conflict('Obsah se změnil při přípravě commitu. Obnov přehled; soubory zůstaly staged.')
            self.run('diff', '--quiet', '--no-ext-diff', '--no-textconv', '--', '.')
            self.run('commit', '-m', message.strip(), timeout=180)
            return {'message': 'Commit byl vytvořen.', 'head': self.text('rev-parse', 'HEAD')}

    def push(self, revision):
        with locked(self.root):
            state = self.checked(revision)
            if not state['can_push']:
                raise ValueError('Push vyžaduje větev s upstreamem a neodeslanými commity bez známého zpoždění.')
            # Explicit reviewed commit and destination; never force, push tags, or use push.default.
            output = self.text('-c', 'push.followTags=false', 'push', '--porcelain', '--no-force',
                               '--', state['remote'], f"{state['head']}:{state['target']}", timeout=180)
            return {'message': 'Push dokončen.', 'output': output, 'head': state['head']}
