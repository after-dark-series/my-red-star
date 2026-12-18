"""Durable lazura state in XML; artifact directories are disposable worker caches.

The JSON paths accepted here are logical record names retained for compatibility
with old local jobs. New writes go only to orchestrator/lazura_jobs.xml.
"""
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET

from render import xml
from .composition import atomic_bytes

REGISTRY = 'orchestrator/lazura_jobs.xml'


def location(path):
    path = Path(path).absolute()
    for folder in (path.parent, *path.parents):
        match = re.fullmatch(r'(ai|python)-([a-f0-9]{32})', folder.name)
        if match and folder.parent.name == 'lazura' and folder.parent.parent.name in ('cache', 'artifacts'):
            return folder.parent.parent.parent, folder, match[1], match[2], path.relative_to(folder).as_posix().removesuffix('.json')
    raise ValueError('Neplatná cesta pracovních dat lazury.')


def document(root):
    path = Path(root) / REGISTRY
    node = xml.read(path) if path.exists() else ET.Element('lazuraJobs', version='1')
    if node.tag != 'lazuraJobs' or node.attrib != {'version': '1'}:
        raise ValueError('Neplatný XML registr úloh lazury.')
    seen = set()
    for job in node:
        xml.check(job, ['id', 'kind'], ['record'])
        if (job.tag != 'job' or not re.fullmatch(r'[a-f0-9]{32}', job.get('id', ''))
                or job.get('kind') not in ('ai', 'python') or job.get('id') in seen):
            raise ValueError('Neplatná nebo duplicitní úloha lazury.')
        seen.add(job.get('id'))
        names = set()
        for record in job:
            if record.get('name') in names:
                raise ValueError('Duplicitní XML záznam úlohy lazury.')
            names.add(record.get('name'))
            xml.read_value(record)
    return node


def normal(value):
    if isinstance(value, dict):
        return {key: normal(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [normal(item) for item in value]
    return value


def write(path, value):
    root, folder, kind, identifier, name = location(path)
    from render.cache import lock_path
    lock = lock_path(root, 'lazura-jobs.lock')
    with lock.open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        doc = document(root)
        job = doc.find(f"job[@id='{identifier}']")
        if job is None:
            job = ET.SubElement(doc, 'job', id=identifier, kind=kind)
        elif job.get('kind') != kind:
            raise ValueError('Identita úlohy neodpovídá druhu lazury.')
        old = job.find(f"record[@name='{name}']")
        if old is not None:
            job.remove(old)
        xml.write_value(job, name, normal(value))
        job[-1].tag = 'record'
        atomic_bytes(root / REGISTRY, xml.serialize(doc).encode())


def read(path):
    root, _, kind, identifier, name = location(path)
    job = document(root).find(f"job[@id='{identifier}']")
    record = job.find(f"record[@name='{name}']") if job is not None and job.get('kind') == kind else None
    if record is not None:
        return xml.read_value(record)
    # Existing archived jobs remain readable; do not fabricate their history.
    return json.loads(Path(path).read_text())


def exists(path):
    try:
        read(path)
        return True
    except FileNotFoundError:
        return False


def records(root):
    root = Path(root)
    seen = set()
    for job in document(root):
        path = root / f'cache/lazura/{job.get("kind")}-{job.get("id")}/job.json'
        state = job.find("record[@name='job']")
        if state is not None:
            seen.add(job.get('id'))
            yield path, xml.read_value(state)
    for parent in (root/'cache/lazura', root/'artifacts/lazura'):
        for path in sorted(parent.glob('*/job.json')):
            job = json.loads(path.read_text())
            if job['id'] not in seen:
                seen.add(job['id'])
                yield path, job


@contextmanager
def worker_lease(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / 'running.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def status(path, job):
    path = Path(path)
    result_path = path.parent / 'result.json'
    value = {key: job[key] for key in ('id', 'page', 'window', 'style', 'created', 'previous')}
    value['input_mode'] = job.get('input_mode', 'references')
    value['wash_type'] = job.get('wash_type', 'soft')
    if exists(result_path):
        result = read(result_path)
        if 'error' in result:
            return {**value, 'status': 'failed', 'error': result['error']['message']}
        return {**value, 'status': 'ready', 'image': result['result']['output'],
                'decision': job.get('decision')}
    lease = path.parent / 'running.lock'
    if lease.exists():
        with lease.open('r') as stream:
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return {**value, 'status': 'running'}
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)
        if exists(result_path):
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
            'error': 'Proces skončil bez potvrzeného výsledku. Placené volání se automaticky neopakuje.'}


def wash_path(root, folder, result=None):
    if result is None:
        for name in ('result.json', 'ai-result.json'):
            if exists(Path(folder) / name):
                result = read(Path(folder) / name).get('result')
                if result:
                    break
    output = (result or {}).get('output', '')
    if output.startswith('03_composition/lazura/'):
        from render.assets import resolve
        return resolve(root, output)
    return Path(folder) / 'wash.png'


def cleanup(root, folder):
    """Only new, finished bitmap jobs own disposable caches; retain old archives."""
    job = read(Path(folder) / 'job.json')
    request = read(Path(folder) / 'inputs/manifest.json')
    if job.get('storage') != 'xml' or request.get('python_method') == 'xml-plan':
        return
    if exists(Path(folder) / 'result.json'):
        shutil.rmtree(folder, ignore_errors=True)
