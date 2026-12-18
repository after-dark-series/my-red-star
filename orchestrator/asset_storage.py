"""Move unused PNGs into a mirrored ignored store without rewriting their names."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET

import yaml
from render import assets, xml

CONFIG = 'orchestrator/asset_storage.json'
PATH = re.compile(r'(?:03_composition|04_objects|05_masks)/[^\s<>\"\'`;,{}\[\]()]+?\.png')
HISTORY = {'generation_uses', 'history', 'usage_history', 'selection_history',
           'lettering_history', 'retired', 'discarded_outputs'}


def references(value):
    if isinstance(value, str):
        name = value.removeprefix('/my-red-star/')
        if assets.eligible(name) and name.startswith(assets.DIRECTORIES):
            return {name}
        return set(PATH.findall(value))
    if isinstance(value, dict):
        return set().union(*(references(v) for k,v in value.items() if k not in HISTORY)) if value else set()
    if isinstance(value, list):
        return set().union(*(references(v) for v in value)) if value else set()
    return set()


def enabled(root):
    path = Path(root)/CONFIG
    if not path.is_file():
        return False
    config = json.loads(path.read_text())
    if config.get('version') != 1 or type(config.get('enabled')) is not bool:
        raise ValueError('Invalid asset storage configuration.')
    pins = config.get('pins', [])
    if not isinstance(pins, list) or any(not isinstance(p,str) or not assets.eligible(p)
            or assets.logical(root,p).as_posix() != p for p in pins):
        raise ValueError('Storage pins must be logical PNG paths.')
    return config['enabled']


def required(root):
    """Global render/remembered stack, canonical references and their real parents."""
    root = Path(root).resolve()
    keep, dependencies = set(), {}
    from render.protection import protected_sources
    keep.update(protected_sources(root))
    for path in (root/'02_pages').rglob('*.xml'):
        doc = xml.read(path)
        for node in doc.findall('render/layer'):
            if node.get('disabled') != 'true' or node.get('layersDisabled') == 'false':
                keep.update(references(node.get('image', '')))
                keep.update(references(node.get('compositionSource', '')))
        for window in doc.findall('windows/window'):
            # A selected context remains available when switching Composition/Layers.
            for node in window.findall('generation/composition/selected'):
                keep.update(references(node.get('source', '')))
            # Sources of the next generation remain reproducible, unlike old snapshots.
            for node in window.findall('generation/references/reference'):
                keep.update(references(dict(node.attrib)))
    for path in [*(root/'04_objects').glob('*/*.yaml'), *(root/'05_masks').glob('*/*.yaml')]:
        data = yaml.safe_load(path.read_text()) or {}
        if not isinstance(data, dict):
            continue
        keep.update(references({k:v for k,v in data.items() if k != 'styles'}))
        for entries in data.get('styles', {}).values():
            if not isinstance(entries, dict):
                continue
            for entry in entries.values():
                if not isinstance(entry, dict) or not entry.get('image'):
                    continue
                image = entry['image']
                if entry.get('canonical') is True or entry.get('storage_pin') is True:
                    keep.add(image)
                dependencies.setdefault(image, set()).update(references(entry)-{image})
    for path in (root/'04_objects').glob('*/lineage.xml'):
        graph = xml.read(path)
        names = {n.get('id'):n.get('source') for n in graph.findall('nodes/image')}
        for edge in graph.findall('edges/edge'):
            parent, child = names.get(edge.get('from')), names.get(edge.get('to'))
            if parent and child:
                dependencies.setdefault(child, set()).add(parent)
        for node in graph.findall('references/reference'):
            keep.update(references(dict(node.attrib)))
    # Persistent style settings and runtime constants are working inputs.
    for folder in ('prompts', 'docs', 'render', 'orchestrator', 'server', 'marker'):
        for path in (root/folder).rglob('*'):
            if path.suffix not in ('.py', '.js', '.yaml', '.yml', '.json') or any(
                    part in ('node_modules', '__pycache__', 'tests') for part in path.parts):
                continue
            if path.name in ('local_assets.json', 'asset_relocations.json', 'usage.json'):
                continue
            if folder == 'prompts' and path.suffix not in ('.yaml', '.yml', '.json'):
                continue
            keep.update(references(path.read_text(errors='replace')))
    config = json.loads((root/CONFIG).read_text()) if (root/CONFIG).is_file() else {}
    keep.update(config.get('pins', []))
    # Static reusable furniture/frame/paper families remain part of a fresh clone.
    for folder in ('04_objects/frames', '04_objects/backgrounds'):
        keep.update(p.relative_to(root).as_posix() for p in assets.paths(root, folder+'/**/*.png'))
    # Historical graph/input names may precede a byte-preserving ownership move.
    # Normalize both sides before walking ancestry, including parents in old graphs.
    keep = {assets.relocated(root, name).as_posix() for name in keep}
    canonical_dependencies = {}
    for child, parents in dependencies.items():
        canonical_dependencies.setdefault(assets.relocated(root, child).as_posix(), set()).update(
            assets.relocated(root, parent).as_posix() for parent in parents)
    dependencies = canonical_dependencies
    queue = list(keep)
    while queue:
        for parent in dependencies.get(queue.pop(), ()):
            if parent not in keep:
                keep.add(parent); queue.append(parent)
    return keep


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.assets-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def create(path, data):
    """Publish without ever replacing a concurrently created PNG."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.assets-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        os.link(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def move(source, target, digest):
    """Create-only relocation; concurrent files are never replaced."""
    os.link(source, target)
    try:
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest or not source.samefile(target):
            raise ValueError(f'Asset changed during relocation: {source}')
        source.unlink()
    except Exception:
        if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
            target.unlink()
        raise


def promote(root, value):
    """Prepare a local asset for an explicit write; caller holds the planning lock."""
    root = Path(root).resolve()
    name = assets.relocated(root, value)
    source, target = assets.resolve(root, name), root/name
    if source == target:
        return target
    index = root/assets.INDEX
    before = index.read_bytes()
    document = json.loads(before)
    record = document['assets'].get(name.as_posix())
    if record and hashlib.sha256(source.read_bytes()).hexdigest() != record['sha256']:
        raise ValueError(f'Local asset changed: {name}')
    document['assets'].pop(name.as_posix(), None)
    target.parent.mkdir(parents=True, exist_ok=True)
    checksum = hashlib.sha256(source.read_bytes()).hexdigest()
    move(source, target, checksum)
    try:
        atomic(index, (json.dumps(document,ensure_ascii=False,indent=2)+'\n').encode())
    except Exception:
        move(target, source, checksum)
        raise
    return target


def publish(root, name, data):
    """Create-only publication for native/generated trials. Return the logical name.

    Call under planning.locked(root). No re-encoding, implicit replacement or Git IO.
    """
    root = Path(root).resolve()
    relative = assets.relocated(root, name)
    if not assets.eligible(relative):
        raise ValueError('Publish a logical PNG path in the artwork library.')
    current = assets.resolve(root, relative)
    if current.is_file():
        if current.read_bytes() != data:
            raise FileExistsError(str(relative))
        return relative.as_posix()
    pending = enabled(root) and relative.as_posix() not in required(root)
    target = root/assets.LOCAL/relative if pending else root/relative
    # Resolve verifies the local-store boundary even for a not-yet-created path.
    assets.resolve(root, relative)
    index = root/assets.INDEX
    index_before = index.read_bytes() if index.exists() else None
    document = json.loads(index_before) if index_before else {'version':1,'assets':{}}
    digest = hashlib.sha256(data).hexdigest()
    old = document['assets'].get(relative.as_posix())
    if old and old['sha256'] != digest:
        raise ValueError('Cannot replace an unavailable recorded variant with different pixels.')
    create(target, data)
    if pending:
        document['assets'][relative.as_posix()] = {'sha256':digest,'bytes':len(data)}
        try:
            if (index.read_bytes() if index.exists() else None) != index_before:
                raise ValueError('Local asset index changed during publication.')
            atomic(index, (json.dumps(document,ensure_ascii=False,indent=2)+'\n').encode())
        except Exception:
            if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
                target.unlink()
            raise
    return relative.as_posix()


def synchronize(root, *, dry_run=False):
    """Caller holds the planning lock. All moves and the index roll back together."""
    root = Path(root).resolve()
    if not enabled(root):
        return {'archived': [], 'promoted': [], 'bytes_local': 0}
    keep = required(root)
    busy = worker_running(root)
    index = root/assets.INDEX
    before = index.read_bytes() if index.exists() else None
    recorded = json.loads(before)['assets'] if before else {}
    changes, records = [], dict(recorded)
    for directory in assets.DIRECTORIES:
        for path in assets.paths(root, directory+'/**/*.png'):
            relative = path.relative_to(root).as_posix()
            canonical, local = path, root/assets.LOCAL/relative
            if canonical.is_symlink() or local.is_symlink():
                raise ValueError('Asset storage cannot move symbolic links.')
            source = assets.resolve(root, path)
            encoded = source.read_bytes()
            digest = hashlib.sha256(encoded).hexdigest()
            if canonical.is_file() and local.is_file():
                raise ValueError(f'Both asset locations exist; reconcile explicitly: {relative}')
            if relative in recorded and recorded[relative]['sha256'] != digest:
                raise ValueError(f'Local asset changed without publication: {relative}')
            if busy and relative not in keep and source == canonical:
                continue  # Let the worker finish consuming/publishing native files.
            destination = canonical if relative in keep else local
            if destination != source:
                changes.append((source, destination, relative, digest))
            if relative in keep:
                records.pop(relative, None)
            else:
                records[relative] = {'sha256': digest, 'bytes': len(encoded)}
    result = {'archived':[name for _,dst,name,_ in changes if dst.is_relative_to(root/assets.LOCAL)],
              'promoted':[name for _,dst,name,_ in changes if not dst.is_relative_to(root/assets.LOCAL)],
              'bytes_local':sum(v['bytes'] for v in records.values())}
    if busy:
        result['archiving_deferred'] = True
    if dry_run:
        return result
    data = (json.dumps({'version':1, 'assets':dict(sorted(records.items()))}, ensure_ascii=False, indent=2)+'\n').encode()
    moved = []
    try:
        for source,destination,name,digest in changes:
            if hashlib.sha256(source.read_bytes()).hexdigest() != digest or destination.exists():
                raise ValueError(f'Asset changed during storage move: {name}')
            destination.parent.mkdir(parents=True, exist_ok=True)
            move(source, destination, digest); moved.append((source,destination,digest))
        if (index.read_bytes() if index.exists() else None) != before:
            raise ValueError('Local asset index changed during reconciliation.')
        if data != before:
            atomic(index, data)
    except Exception:
        conflicts = []
        for source,destination,digest in reversed(moved):
            if source.exists():
                conflicts.append(str(source))
            else:
                move(destination, source, digest)
        observed_index = index.read_bytes() if index.exists() else None
        if before is None and observed_index == data:
            index.unlink(missing_ok=True)
        elif before is not None and observed_index == data:
            atomic(index, before)
        if conflicts:
            raise ValueError('Concurrent assets retained in both locations: '+', '.join(conflicts))
        raise
    return result


def worker_running(root):
    root = Path(root)
    leases = [*(root/'cache/locks').glob('composition-*.lock'),
              *(root/'cache/lazura').glob('*/running.lock')]
    for path in leases:
        if path.name.startswith('composition-') and not re.fullmatch(r'composition-[a-f0-9]{32}\.lock',path.name):
            continue
        try:
            stream = path.open('r')
        except FileNotFoundError:
            continue
        with stream:
            try:
                fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                return True
            finally:
                fcntl.flock(stream,fcntl.LOCK_UN)
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    from .planning import locked
    with locked(args.root):
        print(json.dumps(synchronize(args.root, dry_run=args.dry_run), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
