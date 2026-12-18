"""Durable local composition jobs, independent of the HTTP connection.

Only a detached worker calls OpenAI. Reads never retry a paid request. The job
record owns review state; canonical artwork and placement still belong to XML.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import uuid

from . import planning
from .composition import atomic_bytes


def write(path, value):
    atomic_bytes(path, json.dumps(value, ensure_ascii=False).encode())


def directory(root):
    return Path(root)/'cache/composition-jobs'


@contextmanager
def locked(root):
    from render.cache import lock_path
    directory(root).mkdir(parents=True, exist_ok=True)
    with lock_path(root, 'composition-jobs.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def records(root):
    for path in sorted(directory(root).glob('*/job.json')):
        yield path, json.loads(path.read_text())


def lease_path(folder):
    from render.cache import lock_path
    folder = Path(folder)
    return lock_path(folder.parents[2], f'composition-{folder.name}.lock')


@contextmanager
def worker_lease(folder):
    # The OS releases this lock if the worker dies, even if its PID is reused.
    if not (folder/'job.json').exists():
        yield
        return
    with lease_path(folder).open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def status(path, job):
    result_path = path.parent/'result.json'
    value = {k: job[k] for k in ('id', 'page', 'window', 'style', 'created', 'previous')}
    value['input_mode'] = job.get('input_mode', 'references')
    if result_path.exists():
        result = json.loads(result_path.read_text())
        if 'error' in result:
            return {**value, 'status': 'failed', 'error': result['error']['message']}
        source = result['result']['output']
        from render import xml
        from render.assets import resolve
        available = resolve(path.parents[3], source).is_file()
        resolved = bool(job.get('decision')) or not available
        return {**value, 'status': 'resolved' if resolved else 'ready', 'image': source,
                'decision': job.get('decision') or (None if available else 'discarded')}
    lease = lease_path(path.parent)
    if lease.exists():
        with lease.open('r') as stream:
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return {**value, 'status': 'running'}
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)
        # The worker may have just published its result before releasing the lease.
        if result_path.exists():
            return status(path, job)
    pid = job.get('pid')
    if pid and not lease.exists():
        try:
            os.kill(pid, 0)
            return {**value, 'status': 'running'}
        except ProcessLookupError:
            pass
        except PermissionError:
            return {**value, 'status': 'running'}
    return {**value, 'status': 'interrupted',
            'error': 'Proces skončil bez potvrzeného výsledku. Volání se automaticky neopakuje; zkontroluj uložené verze a audit.'}


def list_jobs(root, page, window, variants):
    if not directory(root).exists():
        return []
    items = {v['image']: v for group in variants for v in group['items']}
    with locked(root):
        jobs = []
        for path, record in records(root):
            if (record['page'], record['window']) != (page, window):
                continue
            job = status(path, record)
            if job['status'] == 'ready':
                item = items.get(job['image'])
                if not record.get('decision') and (not item or item['layer_key'] is None or item['active']):
                    record['decision'] = 'used' if item and item['active'] else 'discarded'
                    write(path, record)
                if record.get('decision'):
                    job['status'] = 'resolved'
            jobs.append(job)
    return sorted(jobs, key=lambda j: j['created'])


def start(root, env, page, window, body):
    from .layer_editor import load, revision
    from .composition_variants import catalog
    from render.composition import path_style
    root = Path(root).resolve()
    input_mode = 'composition' if 'composition' in body['carousel'] else 'references'
    with locked(root):
        # Duplicate HTTP submissions reconnect to the same work, never spawn twice.
        for path, job in records(root):
            current = status(path, job)
            if current['status'] == 'running':
                if job['page'] == page and job['window'] == window:
                    if job.get('input_mode','references') != input_mode:
                        raise planning.ResourceConflict('planning_busy','Právě běží druhý způsob generování Foglaru. Počkej na jeho dokončení.')
                    if body.get('component_mode'):
                        if job['style'] != 'foglar':
                            raise planning.ResourceConflict('planning_busy','Jiný styl kompozice se právě generuje.')
                        job['component_mode'] = True; write(path,job)
                    return {'status': 'accepted', 'job': current}
                raise planning.ResourceConflict('planning_busy', 'Jiné generování právě probíhá.')
        _, before, doc = load(root, page, window)
        from render.protection import assert_unlocked
        assert_unlocked(doc, f'P{page}W{window}')
        if body['carousel'].get('revision') != revision(before):
            # A retry of the original submission reconnects after completion.
            # A new submission with the current page revision requests a new draft.
            for path, job in records(root):
                if (job['page'], job['window']) != (page, window) or job.get('decision'):
                    continue
                request_path = path.parent/'request.json'
                if not request_path.is_file():
                    continue
                request = json.loads(request_path.read_text())
                if (request.get('carousel') == body['carousel'] and request.get('style') == body.get('style')
                        and status(path, job)['status'] == 'ready'):
                    return {'status':'accepted', 'job':status(path, job)}
            raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov ji před generováním.', [page])
        identifier = f'P{page}W{window}'
        style = body.get('style') or path_style(doc.find(f"windows/window[@id='{identifier}']/generation").get('output')) or 'storyboard'
        variants = catalog(root, doc, identifier)
        group = next(g for g in variants if g['style'] == style)
        job = {'id': uuid.uuid4().hex, 'page': page, 'window': window, 'style': style,
               'created': datetime.now(timezone.utc).isoformat(), 'previous': group['current'], 'input_mode':input_mode}
        if input_mode == 'composition':
            job['input_source'] = body['carousel']['composition']
        if body.get('component_mode'):
            job['component_mode'] = True
        folder = directory(root)/job['id']
        folder.mkdir()
        write(folder/'job.json', job)
        # No credentials in job files. Immutable selected sources/revision aid diagnosis.
        write(folder/'request.json', body)
        child_env = {k: v for k, v in os.environ.items() if not k.startswith(('OPENAI_', 'ORCHESTRATOR_'))}
        child_env.update(env)
        child_env['PYTHONPYCACHEPREFIX'] = str(root/'cache/python')
        child_env.update(OPENAI_COMPOSITION_STYLE=style, OPENAI_CAROUSEL_REQUEST=json.dumps(body['carousel']))
        command = [sys.executable, '-m', 'orchestrator.composition_http', str(root), str(page), str(window), str(folder/'result.json')]
        try:
            with (folder/'worker.log').open('w') as log:
                child = subprocess.Popen(command, cwd=Path(__file__).resolve().parents[1], env=child_env,
                                         stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                         start_new_session=True)
            job['pid'] = child.pid
            write(folder/'job.json', job)
            # Reap completed children without tying their lifetime to this server.
            threading.Thread(target=child.wait, daemon=True).start()
        except OSError:
            write(folder/'result.json', {'error': {'message': 'Generovací proces se nepodařilo spustit.'}})
            raise
        return {'status': 'accepted', 'job': status(folder/'job.json', job)}


def keep(root, page, window, body):
    from .layer_editor import load, revision
    from .composition_variants import find
    if set(body) != {'revision', 'image', 'action'} or body['action'] != 'keep':
        raise ValueError('Neplatné rozhodnutí o návrhu.')
    with planning.locked(Path(root)):
        _, before, doc = load(root, page, window)
        if body['revision'] != revision(before):
            raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov ji.', [page])
        find(root, doc, f'P{page}W{window}', body['image'])
        with locked(root):
            for path, job in records(root):
                if (job['page'], job['window']) == (page, window):
                    current = status(path, job)
                    if current.get('image') == body['image']:
                        job['decision'] = 'kept'
                        write(path, job)
    return {'status': 'kept', 'image': body['image']}


def mark_used(root, page, window, image):
    """Remember explicit selection even if another composition is selected next."""
    if not directory(root).exists():
        return
    with locked(root):
        for path, job in records(root):
            if (job['page'], job['window']) != (page, window) or job.get('decision') not in (None, 'discarded'):
                continue
            if status(path, job).get('image') == image:
                write(path, {**job, 'decision':'used'})
