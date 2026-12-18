"""Durable single-layer conversions. Generation never selects the new PNG."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import uuid

from PIL import Image
import yaml

from render import xml
from render.edit import save_page, signature, validate_page_change
from render.quality import read_policy, update_page
from . import planning
from .composition import atomic_bytes, render_preview
from .composition_jobs import status as job_status, worker_lease, write
from .layer_editor import load, revision
from .object_style import ObjectStyleService, safe_path


def eligible(node):
    source = node.get('image', '')
    from render.creation import read as read_creation
    recipe = read_creation(node)
    if recipe is not None and recipe['kind'] in ('character','background','prop') and re.fullmatch(r'04_objects/(?!frames/)[a-z][a-z0-9-]*/(?:storyboard|foglar|watercolor|realistic)/[^/]+\.png', source):
        return all(node.find(tag) is None for tag in ('nineSlice','effects')) and 'scaleX' not in node.attrib and 'scaleY' not in node.attrib
    return bool(re.fullmatch(r'04_objects/(?!frames/)[a-z][a-z0-9-]*/storyboard/[^/]+\.png', source)
                and node.get('description') != 'true' and node.get('silhouetteFill') is None
                and all(node.find(tag) is None for tag in ('nineSlice', 'effects'))
                and 'scaleX' not in node.attrib and 'scaleY' not in node.attrib)


def directory(root):
    return Path(root)/'cache/layer-foglar'


@contextmanager
def locked(root):
    from render.cache import lock_path
    directory(root).mkdir(parents=True, exist_ok=True)
    with lock_path(root, 'layer-foglar-jobs.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def records(root):
    for path in sorted(directory(root).glob('*/job.json')):
        yield path, json.loads(path.read_text())


def public(path, job):
    return {**job_status(path, job), **{k: job[k] for k in ('key', 'name', 'source')}}


def jobs(root, page, window):
    # Reads reconnect; they never start or repeat a paid operation.
    load(root, page, window)
    return {'jobs': [public(path, job) for path, job in records(root)
                     if (job['page'], job['window']) == (page, window)]}


def selected(root, page, window, key, expected=None):
    path, before, doc = load(root, page, window)
    from render.protection import assert_unlocked
    assert_unlocked(doc, f'P{page}W{window}')
    if expected is not None and revision(before) != expected:
        raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov vrstvy.', [page])
    node = next((n for n in doc.findall('render/layer')
                 if n.get('window') == f'P{page}W{window}' and n.get('key') == key), None)
    if node is None:
        raise FileNotFoundError('Vrstva tohoto okna neexistuje.')
    if not eligible(node):
        raise ValueError('Převod vyžaduje objektový PNG ze složky storyboard s uniformním měřítkem, bez masky a zvláštních efektů.')
    return path, before, doc, node


def start(root, env, page, window, body):
    if not isinstance(body, dict) or set(body) != {'revision', 'key'} or not all(isinstance(v, str) for v in body.values()):
        raise ValueError('Zadej revision a key vrstvy.')
    root = Path(root).resolve()
    with locked(root):
        for path, job in records(root):
            state = public(path, job)
            if state['status'] == 'running':
                if (job['page'], job['window'], job['key'], job['revision']) == (page, window, body['key'], body['revision']):
                    return {'status': 'accepted', 'job': state}
                raise planning.ResourceConflict('planning_busy', 'Jiný převod vrstvy právě probíhá.')
            if (job['page'], job['window'], job['key'], job['revision']) == (page, window, body['key'], body['revision']) and state['status'] == 'ready':
                return {'status': 'accepted', 'job': state}
        with planning.locked(root):
            _, before, doc, node = selected(root, page, window, body['key'], body['revision'])
            source = node.get('image')
            from render.assets import resolve
            asset = resolve(root, safe_path(root, source))
            _, subject, style, name = Path(source).parts
            catalog = safe_path(root, f'04_objects/{subject}/{subject}.yaml')
            try:
                data = yaml.safe_load(catalog.read_bytes())
                entries = data['styles'].get(style, {}).values()
            except (KeyError, TypeError, AttributeError, yaml.YAMLError) as exc:
                raise ValueError('Neplatný katalog objektu.') from exc
            if not any(v.get('image') == source for v in entries if isinstance(v, dict)):
                raise ValueError('Zdrojový PNG není zaregistrovaný v katalogu objektu.')
            with Image.open(asset) as image:
                width_mm = image.width * float(node.get('scale', '1')) / float(doc.get('dpi', '300')) * 25.4
            if not 0 < width_mm <= 420:
                raise ValueError('Tisková šířka plátna musí být nejvýše 420 mm.')
            policy = read_policy(doc)
            floor = max(600, policy['generation'], policy['minimum'])
            ppi = float(env.get('OPENAI_ASSET_PPI') or max(floor, policy['reserve']))
            if not math.isfinite(ppi) or ppi < floor:
                raise ValueError(f'OPENAI_ASSET_PPI musí být nejméně {floor:g}.')
            job = {'id': uuid.uuid4().hex, 'page': page, 'window': window, 'style': 'foglar',
                   'previous': source, 'source': source, 'source_sha256': revision(asset.read_bytes()),
                   'key': body['key'], 'name': node.get('label', node.get('id')), 'revision': revision(before),
                   'layer_signature': signature(node), 'subject': subject,
                   'body': {'type': style, 'name': name, 'width_mm': width_mm},
                   'generation_ppi': ppi,
                   'created': datetime.now(timezone.utc).isoformat()}
            folder = directory(root)/job['id']
            folder.mkdir()
            geometry = doc.find(f"windows/window[@id='P{page}W{window}']/geometry")
            from .creation_inputs import enabled
            if enabled(root):
                from render.creation import read as read_creation
                job['creation'] = read_creation(node)
                if job['creation'] is None:
                    raise ValueError('Vrstva vyžaduje draft a storyboard.')
            if geometry is not None and not enabled(root):
                position, size = geometry.find('position'), geometry.find('size')
                if position is not None and size is not None:
                    x, y = float(position.get('x')), float(position.get('y'))
                    crop = (round(x), round(y), round(x+float(size.get('width'))), round(y+float(size.get('height'))))
                    context = render_preview(root, root/f'02_pages/page{page}.xml', before, crop=crop)
                    atomic_bytes(folder/'context.png', context)
                    job['context_image'] = (folder/'context.png').relative_to(root).as_posix()
                    job['context_sha256'] = revision(context)
            write(folder/'job.json', job)
        # Release the authoring lock before the worker tries to acquire it.
        child_env = {k: v for k, v in os.environ.items() if not k.startswith(('OPENAI_', 'ORCHESTRATOR_'))}
        child_env.update(env)
        child_env['PYTHONPYCACHEPREFIX'] = str(root/'cache/python')
        try:
            with (folder/'worker.log').open('w') as log:
                child = subprocess.Popen([sys.executable, '-m', 'orchestrator.layer_foglar', str(root), job['id']],
                                         cwd=Path(__file__).resolve().parents[1], env=child_env, stdin=subprocess.DEVNULL,
                                         stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            job['pid'] = child.pid
            write(folder/'job.json', job)
            threading.Thread(target=child.wait, daemon=True).start()
        except OSError:
            write(folder/'result.json', {'error': {'message': 'Proces převodu se nepodařilo spustit.'}})
            raise
        return {'status': 'accepted', 'job': public(folder/'job.json', job)}


def find(root, page, window, identifier):
    if not isinstance(identifier, str) or not re.fullmatch(r'[0-9a-f]{32}', identifier):
        raise ValueError('Neplatné ID převodu.')
    path = directory(root)/identifier/'job.json'
    job = json.loads(path.read_text())
    if (job['page'], job['window']) != (page, window):
        raise FileNotFoundError('Převod nepatří do tohoto okna.')
    return path, job


def apply(root, page, window, identifier, body):
    if not isinstance(body, dict) or set(body) != {'revision', 'action'} or body['action'] not in ('use', 'keep'):
        raise ValueError('Zadej aktuální revision stránky a action use nebo keep.')
    root = Path(root).resolve()
    with planning.locked(root):
        job_path, job = find(root, page, window, identifier)
        if public(job_path, job)['status'] != 'ready':
            raise ValueError('Návrh převodu není připravený k použití.')
        if body['action'] == 'keep':
            write(job_path, {**job, 'decision': 'kept'})
            return {'status': 'kept'}
        path, before, doc, node = selected(root, page, window, job['key'], body['revision'])
        if json.dumps(signature(node)) != json.dumps(job['layer_signature']):
            raise planning.ResourceConflict('layer_changed', 'Vrstva se od zadání převodu změnila. Návrh zůstal v knihovně.', [page])
        from render.assets import resolve
        source = resolve(root, safe_path(root, job['source']))
        if revision(source.read_bytes()) != job['source_sha256']:
            raise planning.ResourceConflict('source_changed', 'Zdrojový PNG se změnil. Návrh nebyl použit.', [page])
        result = json.loads((job_path.parent/'result.json').read_text())['result']
        output = result['output']
        if not output.startswith(f'04_objects/{job["subject"]}/foglar/'):
            raise ValueError('Výstup nepatří k převáděnému objektu.')
        target = resolve(root, safe_path(root, output))
        if revision(target.read_bytes()) != result['sha256']:
            raise ValueError('Výsledný PNG se změnil; nelze ho bezpečně použít.')
        with Image.open(source) as original, Image.open(target) as converted:
            ratio = converted.width / original.width
            if abs(converted.height / original.height / ratio - 1) > .01:
                raise ValueError('Výsledek nezachoval poměr stran zdroje.')
            node.set('scale', str(float(node.get('scale', '1')) / ratio))
            for attr, factor in (('anchorX', ratio), ('anchorY', converted.height / original.height)):
                if attr in node.attrib:
                    node.set(attr, str(float(node.get(attr)) * factor))
            native = node.find('nativeSize')
            if native is not None:
                native.set('width', str(converted.width)); native.set('height', str(converted.height))
        node.set('image', output)
        catalog_path = safe_path(root, f'04_objects/{job["subject"]}/{job["subject"]}.yaml')
        catalog_before = catalog_path.read_bytes()
        catalog = yaml.safe_load(catalog_before)
        usage = {'page': f'02_pages/page{page}.xml', 'window': f'P{page}W{window}',
                 'object': node.get('id'), 'role': 'active-render-object'}
        for style in catalog['styles'].values():
            for entry in style.values():
                if not isinstance(entry, dict) or entry.get('image') not in (job['source'], output):
                    continue
                uses = [u for u in entry.get('referenced_in', []) if not
                        (u.get('page') == usage['page'] and u.get('window') == usage['window']
                         and u.get('object') == usage['object'] and u.get('role') in (None, 'active-render-object'))]
                entry['referenced_in'] = uses + ([usage] if entry.get('image') == output else [])
        catalog_after = yaml.safe_dump(catalog, allow_unicode=True, sort_keys=False, width=110).encode()
        update_page(doc, root, only=[output])
        proposed = xml.serialize_preserving_snapshots(doc,before).encode()
        proof = render_preview(root, path, proposed)
        print_path = xml.confined(root, f'06_print/page{page}.png')
        if print_path != root/f'06_print/page{page}.png':
            raise ValueError('Tiskový výstup nesmí být symbolický odkaz.')
        previous_print = print_path.read_bytes() if print_path.exists() else None
        if catalog_path.read_bytes() != catalog_before:
            raise planning.ResourceConflict('catalog_changed', 'Katalog se mezitím změnil.', [page])
        save_page(root, path, proposed, before=before)
        try:
            atomic_bytes(print_path, proof)
            if catalog_path.read_bytes() != catalog_before:
                raise planning.ResourceConflict('catalog_changed', 'Katalog se mezitím změnil.', [page])
            planning.atomic(catalog_path, catalog_after)
            write(job_path, {**job, 'decision': 'used'})
        except Exception:
            if path.read_bytes() == proposed:
                validate_page_change(root, path, before, before=before)
                atomic_bytes(path, before)
            if catalog_path.read_bytes() == catalog_after:
                planning.atomic(catalog_path, catalog_before)
            if print_path.exists() and print_path.read_bytes() == proof:
                if previous_print is None: print_path.unlink()
                else: atomic_bytes(print_path, previous_print)
            raise
        return {'status': 'saved', 'revision': revision(proposed), 'image': output}


def run(root, identifier, env, *, converter=None):
    """One attempt only; a detached worker retains the result after browser close."""
    root = Path(root).resolve()
    folder = directory(root)/identifier
    with worker_lease(folder):
        job = json.loads((folder/'job.json').read_text())
        try:
            if (folder/'result.json').exists():
                return
            # Validate the frozen input again before any paid call. Other page edits
            # are allowed; activation separately checks the selected layer/revision.
            _, _, _, node = selected(root, job['page'], job['window'], job['key'])
            from render.assets import resolve
            if json.dumps(signature(node)) != json.dumps(job['layer_signature']) or revision(resolve(root, safe_path(root, job['source'])).read_bytes()) != job['source_sha256']:
                raise ValueError('Zdrojová vrstva se změnila před spuštěním převodu.')
            service = converter or ObjectStyleService(root, env)
            context = job.get('context_image')
            if context and revision(resolve(root, safe_path(root, context)).read_bytes()) != job['context_sha256']:
                raise ValueError('Uložený kontext okna se změnil před převodem.')
            extra = {'creation':job['creation']} if job.get('creation') is not None else {}
            result = service.convert(job['subject'], job['body'], variant=True, generation_ppi=job['generation_ppi'], expected_source=job['source_sha256'], context_image=context, **extra)
            record = {'result': result}
        except Exception as exc:
            record = {'error': {'message': str(exc) if isinstance(exc, (ValueError, FileNotFoundError)) else 'Převod vrstvy selhal; zkontroluj audit.'}}
        write(folder/'result.json', record)
    from .asset_storage import synchronize
    with planning.locked(root):
        synchronize(root)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('job')
    args = parser.parse_args()
    if not re.fullmatch(r'[0-9a-f]{32}', args.job):
        raise SystemExit('Neplatné ID převodu.')
    run(args.root, args.job, {k: v for k, v in os.environ.items() if k.startswith('OPENAI_')})
