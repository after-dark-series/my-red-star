"""Persistent, detached PDF preparation; HTTP reads never start or repeat work."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import uuid

from render import xml
from render.cache import lock_path
from render.text import FONTS
from .pdf_export import PdfExport, toolchain
from .planning import ResourceConflict, atomic
from .text_export import TextExport


def directory(root):
    return xml.confined(Path(root).resolve(), 'cache/pdf-jobs')


def folder(root, identifier):
    if not re.fullmatch(r'[0-9a-f]{32}', identifier):
        raise ValueError('Neplatné ID exportu.')
    return xml.confined(Path(root).resolve(), f'cache/pdf-jobs/{identifier}')


def write(path, value):
    atomic(path, (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())


@contextmanager
def locked(root):
    with lock_path(root, 'pdf-jobs.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


@lru_cache(maxsize=4096)
def _digest(path, stamp):
    # Cache content hashes only while the file's full identity remains unchanged.
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def current(root, job, target):
    """Compare saved input hashes without rendering or acquiring the book lock."""
    try:
        manifest = json.loads((target / 'manifest.json').read_text())
        inputs = manifest['inputs']
        # A whole-book request must also notice pages added since the last export.
        pages = [{'number': int(path.stem[4:])}
                 for path in (Path(root) / '02_pages').glob('page*.xml')
                 if re.fullmatch(r'page(?:0|[1-9][0-9]*)\.xml', path.name)]
        pages.sort(key=lambda page: page['number'])
        options = job['request']
        try:
            selected, _, _ = TextExport._selection(pages, options.get('page_from'),
                                                  options.get('page_to'), 'number')
        except ValueError:
            return False
        if {f'02_pages/page{page["number"]}.xml' for page in selected} != {
                name for name in inputs if name.startswith('02_pages/')}:
            return False
        # XML first: most edits can be identified without hashing large artwork.
        for name in sorted(inputs, key=lambda name: not name.startswith('02_pages/')):
            path = (FONTS / Path(name).name if name.startswith('render/fonts/')
                    else xml.confined(Path(root).resolve(), name))
            if not path.is_file():
                if inputs[name] is not None:
                    return False
                continue
            stat = path.stat()
            stamp = stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size, stat.st_ino
            if _digest(path, stamp) != inputs[name]:
                return False
        return manifest['toolchain'] == toolchain()
    except (OSError, ValueError, KeyError, TypeError):
        return None  # Older exports without a manifest have unverified freshness.


def read(root, identifier):
    target = folder(root, identifier)
    if not (target / 'job.json').is_file():
        raise FileNotFoundError('Export nebyl nalezen.')
    job = json.loads((target / 'job.json').read_text())
    result = target / 'result.json'
    if result.is_file():
        outcome = json.loads(result.read_text())
        if outcome['status'] == 'ready' and not (target / 'result.pdf').is_file():
            outcome = {'status': 'failed', 'error': 'Připravený soubor chybí. Vytvoř PDF znovu.'}
        if outcome['status'] == 'ready':
            outcome['current'] = current(root, job, target)
        return {**job, **outcome}
    with (target / 'worker.lock').open('a') as lease:
        try:
            fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            progress = target / 'progress.json'
            return {**job, 'status': 'running',
                    **(json.loads(progress.read_text()) if progress.exists() else {})}
    # Recheck publication after acquiring the worker's released lease.
    if result.is_file():
        return read(root, identifier)
    return {**job, 'status': 'failed', 'error': 'Příprava byla přerušena. Vytvoř PDF znovu.'}


def list_jobs(root):
    jobs = [read(root, path.parent.name) for path in directory(root).glob('*/job.json')]
    return sorted(jobs, key=lambda job: job['created'], reverse=True)[:10]


def start(root, options=None):
    root = Path(root).resolve()
    options = PdfExport.validate_options(options)
    with locked(root):
        for job in list_jobs(root):
            if job['status'] == 'running':
                if options in (job['request'], job['options']):
                    return job
                raise ResourceConflict('export_busy', 'Jiné PDF se právě připravuje. Počkej na dokončení.')
        pages = TextExport(root).index()['pages']
        selected, first, last = TextExport._selection(pages, options.get('page_from'),
                                                     options.get('page_to'), 'number')
        identifier = uuid.uuid4().hex
        target = folder(root, identifier)
        target.mkdir(parents=True)
        job = {'id': identifier, 'created': datetime.now(timezone.utc).isoformat(),
               'request': options, 'options': {'page_from': first, 'page_to': last},
               'filename': f'my-red-star-stranky-{first}-{last}.pdf',
               'completed': 0, 'total': len(selected), 'message': 'Spouštím přípravu PDF…'}
        # Parent acquires the lease before spawning. Passing the descriptor keeps
        # it held continuously, including interpreter startup and server restart.
        with (target / 'worker.lock').open('a') as lease:
            fcntl.flock(lease, fcntl.LOCK_EX)
            write(target / 'job.json', job)
            try:
                with (target / 'worker.log').open('ab') as log:
                    child = subprocess.Popen(
                        [sys.executable, '-m', 'orchestrator.pdf_jobs', str(root), identifier,
                         '--lease-fd', str(lease.fileno())],
                        cwd=Path(__file__).resolve().parents[1],
                        env={**os.environ, 'PYTHONPYCACHEPREFIX': str(root / 'cache/python')},
                        stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                        start_new_session=True, pass_fds=(lease.fileno(),))
                threading.Thread(target=child.wait, daemon=True).start()
            except OSError:
                write(target / 'result.json', {'status': 'failed',
                      'error': 'Proces přípravy PDF se nepodařilo spustit. Zkus to znovu.'})
                raise
        return read(root, identifier)


def run(root, identifier):
    target = folder(root, identifier)
    job = json.loads((target / 'job.json').read_text())
    try:
        result = PdfExport(root).download(job['options'],
            progress=lambda **values: write(target / 'progress.json', values))
        atomic(target / 'result.pdf', result['data'])
        write(target / 'manifest.json', result['manifest'])
        write(target / 'result.json', {'status': 'ready', 'filename': result['filename'],
              'sha256': result['sha256'], 'source_sha256': result['source_sha256'],
              'page_count': result['page_count'], 'size': len(result['data']),
              'completed': result['page_count'], 'total': result['page_count'],
              'finished': datetime.now(timezone.utc).isoformat(),
              'download_url': f'/export/pdf/jobs/{identifier}/download'})
    except Exception as exc:
        write(target / 'result.json', {'status': 'failed', 'error': str(exc)})


def download(root, identifier):
    job = read(root, identifier)
    if job['status'] != 'ready':
        raise ResourceConflict('export_not_ready', job.get('error', 'PDF se ještě připravuje.'))
    if job['current'] is not True:
        raise ResourceConflict('export_outdated', 'Kniha se změnila. Vytvoř aktuální PDF.')
    target = xml.confined(Path(root).resolve(), f'cache/pdf-jobs/{identifier}/result.pdf')
    # Verify the immutable artifact before serving it, without rendering again.
    with target.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != job['sha256']:
            raise ResourceConflict('export_damaged', 'Připravený soubor je poškozený. Vytvoř PDF znovu.')
    return target, job


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('identifier')
    parser.add_argument('--lease-fd', type=int, required=True)
    args = parser.parse_args()
    with os.fdopen(args.lease_fd, 'a'):
        run(args.root, args.identifier)


if __name__ == '__main__':
    main()
