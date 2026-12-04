"""Move old local caches into cache/ without losing completed lazura results."""
from contextlib import ExitStack
import fcntl
import hashlib
import json
from pathlib import Path
import re
import uuid


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def move(source, target):
    if not source.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        source.rename(target)
    elif source.is_dir() and target.is_dir():
        for child in sorted(source.iterdir()):
            move(child, target/child.name)
        source.rmdir()
    elif source.is_file() and target.is_file() and digest(source) == digest(target):
        source.unlink()
    else:
        raise ValueError(f'Cache má odlišný existující soubor: {target}')


def persist_washes(root):
    from orchestrator import lazura_store
    from orchestrator.lazura_assets import install
    names = ('job.json', 'result.json', 'ai-result.json', 'sampling.json',
             'inputs/manifest.json', 'inputs/smoothing.json')
    for folder in sorted((root/'cache/lazura').glob('*')):
        if not (folder/'job.json').is_file():
            continue
        job = json.loads((folder/'job.json').read_text())
        manifest = json.loads((folder/'inputs/manifest.json').read_text())
        # Old explicit geometry plans keep their exact reference paths and archives.
        geometric = manifest.get('python_method') == 'xml-plan'
        for name in names:
            source = folder/name
            if not source.is_file():
                continue
            value = lazura_store.read(source)
            result = value.get('result') if isinstance(value, dict) else None
            if result and not result.get('output', '').startswith('03_composition/lazura/'):
                wash = folder/'wash.png'
                if wash.is_file():
                    mode = manifest.get('source_mode', job.get('source_mode', 'composition'))
                    prefix = f'P{job["page"]}W{job["window"]}' + ('-python' if job['style'] == 'lazura-python' else '')
                    candidates = (root/'03_composition/lazura').rglob(f'P{job["page"]}W{job["window"]}*-{mode}.png')
                    target = next((p.relative_to(root).as_posix() for p in candidates
                                   if re.fullmatch(rf'{prefix}(?:-\d+)?-{mode}\.png',p.name) and digest(p) == digest(wash)), None)
                    result['output'] = target or install(root, job['page'], job['window'], wash.read_bytes(), mode,
                                                        python=job['style'] == 'lazura-python')
            if not geometric:
                if name == 'job.json':
                    value['storage'] = 'xml'
                for record in (value, result):
                    if (isinstance(record, dict) and manifest.get('source_mode') == 'layers'
                            and record.get('source', '').startswith(('artifacts/lazura/', 'cache/lazura/'))):
                        record['source'] = f'layers:P{job["page"]}W{job["window"]}'
            lazura_store.write(source, value)


def migrate(root):
    root = Path(root).resolve()
    from render.cache import lock_path
    # Hold old and current lock inodes throughout the move. Never move active work.
    locks = {lock_path(root, 'planning.lock'), lock_path(root, 'cache-migration.lock')}
    locks.update((root/'artifacts').rglob('*.lock'))
    with ExitStack() as stack:
        for path in sorted(locks):
            stream = stack.enter_context(path.open('a'))
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError(f'Probíhá výpočet; cache nebyla přesunuta ({path.name}).') from None
        from orchestrator import lazura_store
        for path, job in lazura_store.records(root):
            if lazura_store.status(path, job)['status'] == 'running':
                raise ValueError('Probíhá generování lazury; cache nebyla přesunuta.')
            request = lazura_store.read(path.parent/'inputs/manifest.json')
            if (request.get('python_method') == 'xml-plan'
                    and request.get('source', '').startswith('artifacts/lazura/')):
                raise ValueError('Historický geometrický plán používá archiv jako zdroj; vyžaduje převod referencí před přesunem cache.')
        for source, target in (
            ('artifacts/server/preview-cache', 'cache/previews'),
            ('artifacts/lazura', 'cache/lazura'),
            ('server/tests/browser/.browsers', 'cache/playwright'),
            ('.pytest_cache', 'cache/pytest'), ('.mypy_cache', 'cache/mypy'), ('.ruff_cache', 'cache/ruff'),
        ):
            move(root/source, root/target)
        for path in sorted((root/'artifacts').rglob('*.lock')):
            if path.parent.name == 'composition-jobs':
                name = 'composition-jobs.lock'
            elif path.name == 'running.lock' and path.parent.parent.name == 'composition-jobs':
                name = f'composition-{path.parent.name}.lock'
            elif path.parent.name == 'flux':
                name = 'flux-'+path.name
            else:
                name = path.name
            move(path, root/'cache/locks'/name)
        persist_washes(root)
        # These bytecode files are disposable; retain them inside cache as well.
        previous = root/'cache/python/previous'/uuid.uuid4().hex
        for path in sorted(root.rglob('__pycache__')):
            if not path.is_relative_to(root/'cache') and not path.is_relative_to(root/'.git'):
                move(path, previous/path.relative_to(root))


def main():
    root = Path(__file__).resolve().parents[1]
    try:
        migrate(root)
    except (OSError, ValueError) as exc:
        raise SystemExit(f'ERROR: {exc}') from None
    print('Cache přesunuty do cache/; stav lazur zůstal v XML a výsledky v 03_composition/lazura/.')


if __name__ == '__main__':
    main()
