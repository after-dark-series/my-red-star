"""Portable page workspaces and checked, non-executing return imports.

The originating repository keeps the baseline. A return archive cannot expand
its permissions by editing its manifest. Shared tools/references travel with
the page but never get installed by an import.
"""
from __future__ import annotations

import ast
import base64
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tempfile
import uuid
import zipfile

import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from render import xml
MANIFEST = '.sandbox/manifest.json'
MAX_FILE = 256 * 1024 * 1024
MAX_ARCHIVE = 2 * 1024 * 1024 * 1024
EDITABLE = {'page', 'prose', 'window', 'asset'}


class SandboxError(ValueError):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def relative_path(name):
    if not isinstance(name, str) or not name or '\\' in name or '\x00' in name:
        raise SandboxError(f'Invalid archive path: {name!r}')
    p = PurePosixPath(name)
    if p.is_absolute() or p.as_posix() != name or any(x in ('', '.', '..') for x in name.split('/')):
        raise SandboxError(f'Path must be canonical and repository-relative: {name!r}')
    if ':' in name or any(x in ('.git', '.venv', '__pycache__') for x in p.parts):
        raise SandboxError(f'Forbidden path: {name}')
    return name


def local_path(root, name):
    relative_path(name)
    path = root / name
    for item in (path, *path.parents):
        if item == root:
            break
        if item.is_symlink():
            raise SandboxError(f'Symlink is not a portable input or import target: {name}')
    if not path.resolve().is_relative_to(root.resolve()):
        raise SandboxError(f'Path escapes the repository: {name}')
    return path


def read(root, name):
    path = local_path(root, name)
    return path.read_bytes() if path.is_file() else None


def page_number(value):
    match = re.fullmatch(r'(?:page)?([1-9][0-9]*)', str(value))
    if not match:
        raise SandboxError('SANDBOX_PAGE must be a positive number or pageN')
    return int(match[1])


def spread(page):
    return '001' if page == 1 else f'{page - page % 2:03d}_{page - page % 2 + 1:03d}'


def asset_path(value):
    if not isinstance(value, str):
        raise SandboxError('Image paths must be strings')
    value = value.removeprefix('/my-red-star/')
    relative_path(value)
    if PurePosixPath(value).parts[0] not in ('03_composition', '04_objects', '05_masks') or not value.endswith('.png'):
        raise SandboxError(f'Image must be a PNG in 03_composition, 04_objects or 05_masks: {value}')
    return value


def python_images(data, label):
    """Inspect source without executing either local or returned page code."""
    if label.endswith('.xml'):
        node = xml.parse(data)
        if node.tag != 'page': raise SandboxError('Expected page XML')
        if node.get('version') == '2':
            xml.page_windows(node)
            if node.get('id') != PurePosixPath(label).stem:
                raise SandboxError('Page XML id must match its filename')
            required, optional = yaml_images(data, label)
            return required
        refs = node.find('windows')
        if refs is not None:
            page = int(re.fullmatch(r'page([1-9][0-9]*)', PurePosixPath(label).stem)[1])
            for ref in refs:
                if not window_path(ref.get('src', ''), page): raise SandboxError('Page XML references another page window')
        return {asset_path(n.attrib['image']) for n in node.findall('./render/layer') if 'image' in n.attrib}
    tree = ast.parse(data, filename=label)
    if not any(isinstance(n, ast.FunctionDef) and n.name == 'draw' for n in tree.body):
        raise SandboxError(f'{label} must define draw()')
    result = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'set_png':
            argument = node.args[0] if node.args else next((x.value for x in node.keywords if x.arg == 'path'), None)
            if not isinstance(argument, ast.Constant) or not isinstance(argument.value, str):
                raise SandboxError(f'{label}:{node.lineno}: portable pages require literal set_png paths')
            result.add(asset_path(argument.value))
    return result


def yaml_images(data, label):
    required, optional = set(), set()
    def walk(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key in ('Source', 'Output'):
                    (required if key == 'Source' else optional).add(asset_path(item))
                else:
                    walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)
    if label.endswith('.xml'):
        node = xml.parse(data)
        walk(xml.manifest_document(node))
        for layer in node.findall('./render/layer'):
            if 'image' in layer.attrib: required.add(asset_path(layer.attrib['image']))
    else:
        walk(yaml.safe_load(data))
    return required, optional


def window_path(name, page):
    return bool(re.fullmatch(rf'03_windows/{spread(page)}/P{page}W[1-9][0-9]*\.(?:yaml|xml)', name))


def owned_asset(name, page):
    p = PurePosixPath(name)
    if ((len(p.parts) == 4 and p.parts[0] == '03_composition'
         and p.parts[1] in ('storyboard', 'watercolor') and p.parts[2] == spread(page))
        or (len(p.parts) == 3 and p.parts[:2] == ('03_composition', spread(page)))):
        return bool(re.fullmatch(rf'[Pp]{page}[Ww][1-9][0-9]*(?:[-_][A-Za-z0-9_-]+)?\.png', p.name))
    if len(p.parts) == 4 and p.parts[0] in ('04_objects', '05_masks'):
        return bool(re.fullmatch(rf'P{page}W[1-9][0-9]*-[a-z][a-z0-9-]*\.png', p.name))
    return False


def catalog_path(name):
    p = PurePosixPath(name)
    return len(p.parts) == 3 and p.parts[0] in ('04_objects', '05_masks') and p.name == p.parts[1] + '.yaml'


def candidate_role(name, page):
    if name == '05_masks/.gitignore': return 'support'
    if name in (f'02_pages/page{page}.xml', f'render/page{page}.py', f'render/page{page}.xml'): return 'page'
    if name == f'02_pages/page{page}.md': return 'prose'
    if window_path(name, page): return 'window'
    if owned_asset(name, page): return 'asset'
    if catalog_path(name): return 'catalog'
    return None


def other_assets(root, page):
    result = set()
    for p in [*(root / '02_pages').glob('page[0-9]*.xml'), *(root / 'render').glob('page[0-9]*.*')]:
        if p.suffix in ('.py', '.xml') and p.stem != f'page{page}':
            result |= python_images(p.read_bytes(), str(p))
            if p.suffix == '.xml' and xml.read(p).get('version') == '2':
                required, optional = yaml_images(p.read_bytes(), str(p))
                result |= required | optional
    for p in (root / '03_windows').glob('*/*.*'):
        name = p.relative_to(root).as_posix()
        if p.suffix in ('.yaml', '.xml') and not window_path(name, page):
            required, optional = yaml_images(p.read_bytes(), name)
            result |= required | optional
    return result


def collect_page(root, page):
    files, roles, images = {}, {}, set()
    def add(name, role, required=True):
        if required and name.startswith('05_masks/') and name.endswith('.png') and read(root, name) is None:
            from render.masks import ensure
            ensure(root, name)
        data = read(root, name)
        if data is None:
            if required: raise SandboxError(f'Missing dependency: {name}')
            return
        files[name], roles[name] = data, role
    source = xml.page_source(root, page).relative_to(root).as_posix()
    add(source, 'page')
    images |= python_images(files[source], source)
    unified = source.endswith('.xml') and xml.parse(files[source]).get('version') == '2'
    if unified:
        required, optional = yaml_images(files[source], source)
        images |= required | {name for name in optional if local_path(root, name).is_file()}
    windows = sorted((root / '03_windows' / spread(page)).glob(f'P{page}W*.*'))
    for path in windows:
        name = path.relative_to(root).as_posix()
        if not window_path(name, page): continue
        add(name, 'window')
        required, optional = yaml_images(files[name], name)
        images |= required | {name for name in optional if local_path(root, name).is_file()}
    # Keep approved alternatives, even when not currently drawn or referenced.
    for folder in ('03_composition', '04_objects', '05_masks'):
        for path in (root / folder).rglob('*.png'):
            name = path.relative_to(root).as_posix()
            if owned_asset(name, page): images.add(name)
    shared = other_assets(root, page)
    for name in sorted(images):
        add(name, 'asset' if owned_asset(name, page) and name not in shared else 'reference')
        parts = PurePosixPath(name).parts
        if parts[0] in ('04_objects', '05_masks'):
            add(f'{parts[0]}/{parts[1]}/{parts[1]}.yaml', 'catalog', required=False)
    # Context: the selected prose, its neighbors, and chapters containing it.
    selected = []
    if unified:
        selected.append(xml.parse(files[source]).find('story').text or '')
        for neighbor in (page - 1, page + 1):
            path = xml.page_source(root, neighbor)
            if path.is_file():
                add(path.relative_to(root).as_posix(), 'reference')
    for path in (root / '02_pages').glob('page*.md'):
        match = re.fullmatch(r'page([0-9]+(?:_[0-9]+)*)\.md', path.name)
        if not match: continue
        numbers = {int(n) for n in match[1].split('_')}
        if numbers.intersection({page - 1, page, page + 1}):
            name = path.relative_to(root).as_posix()
            add(name, 'prose' if numbers == {page} else 'reference')
            if page in numbers: selected.append(path.read_text())
    paragraphs = [s.strip() for text in selected for s in text.splitlines() if len(s.strip()) >= 80]
    for chapter in (root / '01_chapters').glob('chapter*.md'):
        content = chapter.read_text()
        if any(p in content for p in paragraphs):
            add(chapter.relative_to(root).as_posix(), 'reference')
    add(f'06_print/page{page}.png', 'preview', required=False)
    return files, roles


def support_files(root):
    names = {'Makefile', 'requirements.txt', 'README.md', 'AGENTS.md', '.gitignore', '05_masks/.gitignore'}
    patterns = {
        'render': ('*.py', '*.md', 'fonts/*', 'tests/*.py'),
        'scripts': ('*.py', '*.sh', 'tests/*.py'),
        'orchestrator': ('*.py', '*.md', 'prompts/*.md', 'tests/*.py'),
        'marker': ('*.mjs', 'package.json', 'README.md', 'public/*', 'backend/*.py', 'tests/*.py', 'tests/*.mjs'),
        'docs': ('*.md', '*.xml'),
    }
    for directory, globs in patterns.items():
        for pattern in globs:
            for p in (root / directory).glob(pattern):
                if p.is_file() and not re.fullmatch(r'page[0-9]+\.py', p.name):
                    names.add(p.relative_to(root).as_posix())
    for p in (root / '.codex/skills').rglob('*'):
        if p.is_file() and p.suffix in ('.md', '.yaml'):
            names.add(p.relative_to(root).as_posix())
    for directory in ('02_pages', '03_composition', '04_objects', '04_objects/frames', '05_masks', '06_print'):
        names.add(directory + '/README.md')
    return {name: data for name in sorted(names) if (data := read(root, name)) is not None}


def clean_env(page, source='02_pages'):
    return (f'RENDER_SOURCE={source}\nRENDER_OUTPUT=06_print\nRENDER_PAGE=page{page}\n'
            f'MARKER_PAGE={page}\nMARKER_WINDOW=1\nORCHESTRATOR_PAGE={page}\nOPENAI_PAGE={page}\nOPENAI_WINDOW=1\n'
            f'OPENAI_OVERWRITE=false\nSANDBOX_PAGE={page}\n').encode()


def atomic_write(path, data, mode=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.sandbox-write-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream: stream.write(data)
        os.chmod(temporary, mode if mode is not None else 0o644)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary): os.unlink(temporary)


def export_bundle(root, page=None, output=None):
    root = Path(root).resolve()
    origin_data = read(root, MANIFEST)
    origin = json.loads(origin_data) if origin_data else None
    page = page_number(page if page is not None else origin['page'] if origin else '')
    if origin and page != origin['page']:
        raise SandboxError('A sandbox can only return its original page')
    files, roles = collect_page(root, page)
    for name, data in support_files(root).items():
        if name not in files: files[name], roles[name] = data, 'support'
    files['artifacts/.env'], roles['artifacts/.env'] = clean_env(page, xml.page_source(root, page).parent.relative_to(root).as_posix()), 'support'
    if not origin:
        instructions = files.get('docs/sandbox-agent.md', b'').decode().replace('{{PAGE}}', str(page))
        files['SANDBOX.md'], roles['SANDBOX.md'] = instructions.encode(), 'support'
        files['AGENTS.md'] = files.get('AGENTS.md', b'') + (
            f'\n\n## Portable sandbox scope\n\nThis workspace is limited to page {page}. '
            'Read SANDBOX.md and .sandbox/manifest.json before editing. '
            'Shared references and tools are provided for use, not return import.\n').encode()
        roles['AGENTS.md'] = 'support'
    else:
        # Retain original context and references even if the edited page stops
        # using them. Missing editable inputs represent intentional deletions.
        for name, info in origin['files'].items():
            if name not in files and (data := read(root, name)) is not None:
                files[name], roles[name] = data, info['role']
        for name in files.keys() - origin['files'].keys():
            if candidate_role(name, page) is None and name != f'06_print/page{page}.png':
                raise SandboxError(f'New input is outside this page: {name}. Copy artwork to a P{page}Wn asset.')
    if not origin:
        origin = {'format': 1, 'id': uuid.uuid4().hex, 'page': page,
                  'created': datetime.now(timezone.utc).isoformat(),
                  'files': {name: {'sha256': digest(data), 'role': roles[name]}
                            for name, data in sorted(files.items())}}
        record = {'manifest': origin,
                  'catalogs': {name: yaml.safe_load(files[name]) for name in files if roles[name] == 'catalog'}}
        atomic_write(local_path(root, f"exports/sandbox/{origin['id']}/origin.json"),
                     json.dumps(record, ensure_ascii=False, indent=2).encode())
    files[MANIFEST] = json.dumps(origin, ensure_ascii=False, indent=2).encode()
    suffix = '-return' if origin_data else ''
    target = Path(output) if output else root / f'sandbox-page{page}{suffix}.zip'
    if not target.is_absolute(): target = root / target
    if target.suffix.lower() != '.zip' or target.is_symlink():
        raise SandboxError('SANDBOX_ZIP must be a regular .zip output path')
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(suffix='.zip', dir=target.parent)
    os.close(fd)
    try:
        with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for name, data in sorted(files.items()):
                info = zipfile.ZipInfo(relative_path(name), date_time=(2020, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (stat.S_IFREG | (0o755 if name.endswith('.sh') else 0o644)) << 16
                archive.writestr(info, data)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary): os.unlink(temporary)
    return target, origin


def read_archive(path):
    files, seen, total = {}, set(), 0
    with zipfile.ZipFile(path) as archive:
        if len(archive.infolist()) > 10000: raise SandboxError('Too many archive entries')
        for info in archive.infolist():
            name = relative_path(info.filename.rstrip('/') if info.is_dir() else info.filename)
            if name.casefold() in seen: raise SandboxError(f'Duplicate archive path: {name}')
            seen.add(name.casefold())
            kind = stat.S_IFMT(info.external_attr >> 16)
            if kind not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise SandboxError(f'Links and special files are not allowed: {name}')
            total += info.file_size
            if info.file_size > MAX_FILE or total > MAX_ARCHIVE:
                raise SandboxError('Archive exceeds the supported size limits')
            if not info.is_dir(): files[name] = archive.read(info)
    if MANIFEST not in files: raise SandboxError(f'ZIP must contain {MANIFEST} at its root')
    return files


def entries(catalog):
    if not isinstance(catalog, dict) or not isinstance(catalog.get('styles'), dict):
        raise SandboxError('Catalog must contain a styles mapping')
    result = {}
    for style, group in catalog['styles'].items():
        if not isinstance(group, dict): raise SandboxError('Catalog style must be a mapping')
        for key, entry in group.items(): result[(style, key)] = entry
    return result


def png_size(data, name):
    with Image.open(io.BytesIO(data)) as image:
        if image.format != 'PNG': raise SandboxError(f'Not a PNG: {name}')
        size = list(image.size)
        image.verify()
    return size


def merge_catalog(name, base, incoming, current, editable_asset):
    """Merge entries independently so unrelated local catalog edits survive."""
    if base is None:
        base = {**incoming, 'styles': {}}
        if not entries(incoming): raise SandboxError(f'New catalog needs page-specific entries: {name}')
        if current is not None and {k: v for k, v in current.items() if k != 'styles'} != {k: v for k, v in incoming.items() if k != 'styles'}:
            raise SandboxError(f'New catalog conflicts with existing metadata: {name}')
    old, new = entries(base), entries(incoming)
    if {k: v for k, v in base.items() if k != 'styles'} != {k: v for k, v in incoming.items() if k != 'styles'}:
        raise SandboxError(f'Catalog-wide metadata is read-only: {name}')
    merged = deepcopy(current if current is not None else base)
    local = entries(merged)
    for key in old.keys() | new.keys():
        if old.get(key) == new.get(key): continue
        for value in (old.get(key), new.get(key)):
            if value is not None:
                if not isinstance(value, dict): raise SandboxError(f'Invalid catalog entry: {name}/{key}')
                image = asset_path(value.get('image'))
                expected = f"{PurePosixPath(name).parts[0]}/{PurePosixPath(name).parts[1]}/{key[0]}/{key[1]}.png"
                if image != expected or not editable_asset(image):
                    raise SandboxError(f'Cannot change a shared or unrelated catalog entry: {name}/{key}')
        if local.get(key) != old.get(key) and local.get(key) != new.get(key):
            raise SandboxError(f'Catalog entry changed locally: {name}/{key}; merge it before importing')
        group = merged['styles'].setdefault(key[0], {})
        if key in new: group[key[1]] = deepcopy(new[key])
        else: group.pop(key[1], None)
    return merged


def import_bundle(root, archive_path, dry_run=False):
    root = Path(root).resolve()
    files = read_archive(archive_path)
    manifest = json.loads(files[MANIFEST])
    if not isinstance(manifest, dict) or manifest.get('format') != 1 or not re.fullmatch(r'[a-f0-9]{32}', str(manifest.get('id'))):
        raise SandboxError('Unsupported sandbox manifest')
    record_path = f"exports/sandbox/{manifest['id']}/origin.json"
    record_data = read(root, record_path)
    if record_data is None:
        raise SandboxError(f'Export baseline not found: {record_path}. Import into the originating repository.')
    record = json.loads(record_data)
    if manifest != record['manifest']:
        raise SandboxError('Sandbox identity or baseline was modified; keep the original manifest unchanged')
    page, baseline = page_number(manifest['page']), manifest['files']
    shared = other_assets(root, page)
    observed = {}
    def current_read(name):
        if name not in observed: observed[name] = read(root, name)
        return observed[name]
    def editable_asset(name):
        return owned_asset(name, page) and name not in shared and baseline.get(name, {}).get('role', 'asset') == 'asset'
    changes, ignored, catalog_candidates = {}, [], {}
    # Normalize derived catalog fields before three-way comparison, so repeating
    # the same import is idempotent even when the agent did not update hashes.
    changed_pngs = {name: data for name, data in files.items()
                    if candidate_role(name, page) == 'asset' and digest(data) != baseline.get(name, {}).get('sha256')}
    sizes = {name: png_size(data, name) for name, data in changed_pngs.items()}
    for name in sorted(files.keys() | baseline.keys()):
        if name == MANIFEST: continue
        role = baseline.get(name, {}).get('role') or candidate_role(name, page)
        if role is None:
            if name == f'06_print/page{page}.png': continue
            raise SandboxError(f'Unexpected file outside page {page}: {name}')
        data, previous = files.get(name), baseline.get(name, {}).get('sha256')
        if role in ('support', 'reference', 'preview'):
            if digest(data) != previous:
                if role == 'reference' and name.endswith('.png'):
                    raise SandboxError(f'Shared image is read-only: {name}. Create a P{page}Wn copy instead.')
                ignored.append(name)
            continue
        if role == 'catalog':
            if data is None: raise SandboxError(f'Keep the catalog in the return bundle: {name}')
            incoming = yaml.safe_load(data)
            for entry in entries(incoming).values():
                if isinstance(entry, dict) and entry.get('image') in changed_pngs:
                    image = entry['image']
                    entry.update(sha256=digest(changed_pngs[image]), native_size=sizes[image])
            if incoming != record['catalogs'].get(name):
                current_data = current_read(name)
                current = yaml.safe_load(current_data) if current_data is not None else None
                if name in baseline and current is None:
                    raise SandboxError(f'Catalog was removed locally: {name}')
                catalog_candidates[name] = merge_catalog(name, record['catalogs'].get(name),
                    incoming, current, editable_asset)
            continue
        if role not in EDITABLE or candidate_role(name, page) != role:
            raise SandboxError(f'Invalid import scope: {name}')
        if digest(data) == previous: continue
        if role == 'asset' and not editable_asset(name):
            raise SandboxError(f'Image is now used by another page: {name}; make a page-specific copy')
        current = current_read(name)
        if digest(current) not in (previous, digest(data)):
            raise SandboxError(f'Local conflict: {name} changed since export; nothing imported')
        if data != current: changes[name] = data

    def final(name):
        return changes[name] if name in changes else current_read(name)
    source = xml.page_source(root, page).relative_to(root).as_posix()
    if final(source) is None: raise SandboxError('The returned page source cannot be deleted')
    dependencies = python_images(final(source), source)
    unified = source.endswith('.xml') and xml.parse(final(source)).get('version') == '2'
    if unified:
        for name in changes:
            if (window_path(name, page) or name == f'02_pages/page{page}.md'
                    or (candidate_role(name, page) == 'page' and name != source)):
                raise SandboxError('Unified pages cannot add parallel story/window sources')
        if source in changes:
            _, outputs = yaml_images(final(source), source)
            # Existing cross-page outputs are provenance; new/changed ones must be scoped.
            _, original_outputs = yaml_images(current_read(source), source)
            for output in outputs - original_outputs:
                if not owned_asset(output, page):
                    raise SandboxError(f'Window output must belong to page {page}: {output}')
        current_page = xml.parse(current_read(source))
        incoming_page = xml.parse(final(source))
        if incoming_page.get('throughPage') != current_page.get('throughPage'):
            raise SandboxError('Returned page cannot change its page range')
    window_names = {p.relative_to(root).as_posix() for p in (root / '03_windows' / spread(page)).glob(f'P{page}W*.*') if window_path(p.relative_to(root).as_posix(), page)}
    window_names |= {n for n in changes if window_path(n, page)}
    for name in window_names:
        data = final(name)
        if data is not None:
            document = xml.window_manifest(xml.parse(data)) if name.endswith('.xml') else yaml.safe_load(data)
            if not isinstance(document, dict) or set(document) != {PurePosixPath(name).stem}:
                raise SandboxError(f'Window manifest must contain its matching PnWn entry: {name}')
            required, outputs = yaml_images(data, name)
            if name in changes:
                for output in outputs:
                    if not owned_asset(output, page):
                        raise SandboxError(f'Window output must belong to page {page}: {output}')
            dependencies |= required
    if source.endswith('.xml'):
        for ref in ([] if unified else xml.parse(final(source)).findall('./windows/window')):
            if final(ref.attrib['src']) is None:
                raise SandboxError(f"Page references a deleted window: {ref.attrib['src']}")
        overrides = {root / name: data.decode() for name in {source, *window_names}
                     if (data := final(name)) is not None}
        xml.page_documents(root, root / source, overrides)
    for name in dependencies:
        if final(name) is None: raise SandboxError(f'Returned page has a missing dependency: {name}')
    # Verify image files and refresh the corresponding canon catalog entries.
    for name, data in list(changes.items()):
        if not name.endswith('.png'): continue
        p = PurePosixPath(name)
        if p.parts[0] not in ('04_objects', '05_masks'): continue
        catalog = f'{p.parts[0]}/{p.parts[1]}/{p.parts[1]}.yaml'
        if catalog not in catalog_candidates:
            current = current_read(catalog)
            if current is None: raise SandboxError(f'New object needs a catalog entry: {name}')
            catalog_candidates[catalog] = yaml.safe_load(current)
        entry = entries(catalog_candidates[catalog]).get((p.parts[2], p.stem))
        if data is None:
            if entry is not None: raise SandboxError(f'Remove the catalog entry for deleted image: {name}')
            continue
        if not isinstance(entry, dict) or entry.get('image') != name:
            raise SandboxError(f'New object needs a matching catalog entry: {name}')
        entry.update(sha256=digest(data), native_size=sizes[name])
    for name, catalog in catalog_candidates.items():
        for entry in entries(catalog).values():
            if isinstance(entry, dict) and owned_asset(str(entry.get('image', '')), page) and final(entry['image']) is None:
                raise SandboxError(f'Catalog refers to a deleted image: {entry["image"]}')
        current = current_read(name)
        if current is None or yaml.safe_load(current) != catalog:
            changes[name] = yaml.safe_dump(catalog, allow_unicode=True, sort_keys=False, width=100).encode()
    if unified:
        from render.edit import validate_page_change
        validate_page_change(root,root/source,final(source),before=current_read(source),
                             files={root/name:data for name,data in changes.items() if name.endswith('.png')})
    result = {'page': page, 'changed': sorted(changes), 'ignored': sorted(ignored), 'backup': None}
    if dry_run or not changes: return result
    # Validate everything before changing any input. Keep a durable rollback
    # record, then use per-file atomic replaces; restore earlier writes on error.
    originals = {name: current_read(name) for name in changes}
    for name in changes:
        if read(root, name) != originals[name]: raise SandboxError(f'File changed during import: {name}')
    modes = {name: stat.S_IMODE(local_path(root, name).stat().st_mode) if originals[name] is not None else 0o644 for name in changes}
    backup_name = f"exports/sandbox/{manifest['id']}/imports/{uuid.uuid4().hex}.json"
    backup = {'page': page, 'files': {n: base64.b64encode(v).decode() if v is not None else None for n, v in originals.items()}, 'modes': modes}
    atomic_write(local_path(root, backup_name), json.dumps(backup).encode())
    result['backup'] = backup_name
    applied = []
    try:
        for name, data in changes.items():
            if read(root, name) != originals[name]: raise SandboxError(f'File changed during import: {name}')
            target = local_path(root, name)
            if data is None: target.unlink(missing_ok=True)
            else: atomic_write(target, data, modes[name])
            applied.append(name)
    except Exception:
        for name in reversed(applied):
            target = local_path(root, name)
            if originals[name] is None: target.unlink(missing_ok=True)
            else: atomic_write(target, originals[name], modes[name])
        raise
    return result


def settings(root):
    """Read only known settings, never source shell code or print credentials."""
    names = ('SANDBOX_PAGE', 'SANDBOX_ZIP', 'SANDBOX_DRY_RUN')
    result = {}
    env = root / '.env'
    if not env.is_file():
        env = root / 'artifacts/.env'
    if env.is_file():
        for line in env.read_text().splitlines():
            match = re.fullmatch(r'\s*(?:export\s+)?(SANDBOX_[A-Z_]+)\s*=\s*(.*?)\s*', line)
            if match and match[1] in names:
                result[match[1]] = match[2].strip('\"\'')
    result.update({n: os.environ[n] for n in names if n in os.environ})
    return result


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    config = settings(ROOT)
    if len(argv) != 1 or argv[0] not in ('export', 'import'):
        raise SandboxError('Use make sandbox or make unzip')
    if argv[0] == 'export':
        path, manifest = export_bundle(ROOT, config.get('SANDBOX_PAGE'), config.get('SANDBOX_ZIP'))
        print(f"Page {manifest['page']} sandbox: {path}\nFiles: {len(manifest['files'])}; baseline: {manifest['id']}")
    else:
        path = config.get('SANDBOX_ZIP')
        if not path:
            candidates = sorted(ROOT.glob('sandbox-page*.zip'))
            if len(candidates) != 1:
                raise SandboxError('Set SANDBOX_ZIP: expected exactly one sandbox-page*.zip in the repository root')
            path = candidates[0]
        path = Path(path)
        if not path.is_absolute(): path = ROOT / path
        dry = config.get('SANDBOX_DRY_RUN', 'false').lower()
        if dry not in ('true', 'false'): raise SandboxError('SANDBOX_DRY_RUN must be true or false')
        result = import_bundle(ROOT, path, dry == 'true')
        print(f"Page {result['page']}: {'planned' if dry == 'true' else 'imported'} {len(result['changed'])} changes")
        for name in result['changed']: print(f'  {name}')
        if result['ignored']: print('Not imported (context/tools/preview): ' + ', '.join(result['ignored']))
        if result['backup']: print('Backup: ' + result['backup'])
        if dry != 'true': print(f"Review the Python changes, then render with make render RENDER_PAGE=page{result['page']}")


if __name__ == '__main__':
    try:
        main()
    except (SandboxError, OSError, SyntaxError, yaml.YAMLError, zipfile.BadZipFile, ValueError) as error:
        print(f'Sandbox error: {error}', file=sys.stderr)
        sys.exit(1)
