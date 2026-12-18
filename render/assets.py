"""Logical PNG names stay stable while optional variants live outside Git."""
from functools import lru_cache
import json
from pathlib import Path

LOCAL = '_local_assets'
INDEX = 'orchestrator/local_assets.json'
RELOCATIONS = 'orchestrator/asset_relocations.json'
DIRECTORIES = ('03_composition', '04_objects', '05_masks')


def logical(root, value):
    root = Path(root).resolve()
    path = Path(value)
    if path.is_absolute():
        path = path.resolve().relative_to(root)
    if '..' in path.parts or '\\' in str(path):
        raise ValueError('Asset path must stay inside the project.')
    if path.parts[:1] == (LOCAL,):
        path = Path(*path.parts[1:])
    return path


def eligible(value):
    path = Path(value)
    return bool(path.parts and path.parts[0] in DIRECTORIES and path.suffix.lower() == '.png')


def relocatable(value):
    """Historical paths may also name vector art and source photographs."""
    path = Path(value)
    return bool(path.parts and path.parts[0] in DIRECTORIES and path.suffix.lower()
                in ('.png', '.svg', '.jpg', '.jpeg', '.webp'))


def resolve(root, value):
    """Read path only. Writers and XML continue using the logical name."""
    root = Path(root).resolve()
    relative = relocated(root, value)
    target = root/relative
    alternative = root/LOCAL/relative
    for candidate in (target, alternative) if eligible(relative) else (target,):
        if not candidate.resolve().is_relative_to(root):
            raise ValueError('Asset path escapes the project.')
        if candidate.is_file():
            return candidate
    return target


@lru_cache(maxsize=8)
def _read_relocations(path, stamp):
    data = json.loads(Path(path).read_text())
    if data.get('version') != 1 or not isinstance(data.get('assets'), dict):
        raise ValueError('Invalid asset relocation index.')
    for source, record in data['assets'].items():
        target = record.get('target') if isinstance(record, dict) else None
        for name in (source, target):
            if (not isinstance(name, str) or not relocatable(name) or Path(name).is_absolute()
                    or '..' in Path(name).parts or '\\' in name):
                raise ValueError('Invalid asset relocation path.')
    return data['assets']


def relocated(root, value):
    """Resolve recorded moves while leaving immutable creation paths unchanged."""
    root = Path(root).resolve()
    name = logical(root, value)
    index = root / RELOCATIONS
    if not relocatable(name) or not index.is_file():
        return name
    stat = index.stat()
    records = _read_relocations(str(index), (stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size))
    seen = set()
    while name.as_posix() in records:
        if name.as_posix() in seen:
            raise ValueError('Cyclic asset relocation.')
        seen.add(name.as_posix())
        name = logical(root, records[name.as_posix()]['target'])
    return name


def paths(root, pattern):
    """Discover both stores, returning canonical logical Paths, never symlinks."""
    root = Path(root).resolve()
    found = set()
    for base in (root, root/LOCAL):
        for path in base.glob(pattern):
            if path.is_file() and not path.is_symlink():
                name = logical(root, path)
                if eligible(name) and resolve(root, name).resolve().is_relative_to(root):
                    found.add(root/name)
    return sorted(found)


@lru_cache(maxsize=8)
def _read_index(path, stamp):
    data = json.loads(Path(path).read_text())
    if data.get('version') != 1 or not isinstance(data.get('assets'), dict):
        raise ValueError('Invalid local asset index.')
    return data['assets']


def local_record(root, value):
    path = Path(root)/INDEX
    if not path.is_file():
        return None
    stat = path.stat()
    return _read_index(str(path), (stat.st_mtime_ns, stat.st_size)).get(relocated(root, value).as_posix())


def occupied(root, value):
    """An unavailable optional variant still owns its immutable logical filename."""
    return resolve(root, value).exists() or local_record(root, value) is not None
