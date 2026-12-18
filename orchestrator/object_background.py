"""Review deterministic make-background results and replace the selected PNG."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import uuid

from PIL import Image
import yaml

from render import xml
from render.cache import path as cache_path
from render.edit import validate_page_change
from render.quality import asset_node, read_policy
from render.resolution import read_registry, _store_digest
from . import object_library, planning
from .composition import atomic_bytes

RUNTIME = Path(__file__).resolve().parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def details(root, image):
    path = object_library.confined(root, image, image=True)
    raw = path.read_bytes()
    with Image.open(io.BytesIO(raw)) as bitmap:
        if getattr(bitmap, 'n_frames', 1) != 1:
            raise ValueError('Vyber statický PNG.')
        alpha = bitmap.convert('RGBA').getchannel('A')
        return {'image': image, 'name': path.name, 'revision': digest(raw),
                'width': bitmap.width, 'height': bitmap.height,
                'alpha_extrema': list(alpha.getextrema()), 'bytes': len(raw)}


def source(root, image, revision):
    path = object_library.confined(root, image, image=True)
    raw = path.read_bytes()
    if digest(raw) != revision:
        raise planning.ResourceConflict('image_changed', 'Obrázek se změnil. Otevři ho znovu.')
    return raw


def folder(root, identifier):
    if not isinstance(identifier, str) or not re.fullmatch('[0-9a-f]{32}', identifier):
        raise ValueError('Neplatný náhled odstranění pozadí.')
    return cache_path(root, 'object-background', identifier)


def read_preview(root, identifier):
    directory = folder(root, identifier)
    record = json.loads((directory / 'preview.json').read_text())
    raw = (directory / 'result.png').read_bytes()
    if digest(raw) != record['result_revision']:
        raise planning.ResourceConflict('preview_changed', 'Náhled se změnil. Připrav ho znovu.')
    return directory, record, raw


def preview_image(root, preview):
    return read_preview(root, preview)[2]


def preview(root, body):
    if not isinstance(body, dict) or set(body) != {'image', 'revision'}:
        raise ValueError('Zadej image a revision vybraného objektu.')
    info = details(root, body['image'])
    if info['revision'] != body['revision']:
        raise planning.ResourceConflict('image_changed', 'Obrázek se změnil. Otevři ho znovu.')
    raw = source(root, body['image'], body['revision'])
    identifier = uuid.uuid4().hex
    directory = folder(root, identifier)
    directory.mkdir(parents=True)
    atomic_bytes(directory / 'source.png', raw)
    try:
        # Run the actual shared CLI, including its soft green matting and spill
        # removal. No SDK, image generation, page XML or canonical writes here.
        env = {**os.environ, 'PROJECT_ROOT': str(Path(root).resolve()),
               'BACKGROUND_INPUT_IMAGE': str(directory / 'source.png'),
               'BACKGROUND_OUTPUT_IMAGE': str(directory / 'result.png')}
        try:
            result = subprocess.run(['make', 'background'], cwd=RUNTIME, env=env,
                                    capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired as exc:
            raise ValueError('Odstranění pozadí překročilo časový limit. Zkus menší objekt.') from exc
        if result.returncode:
            if 'no strong #00FF00-like' in result.stdout + result.stderr:
                raise ValueError('Zelené pozadí #00FF00 nebylo nalezeno. Tento nástroj odstraňuje zelený klíč.')
            raise ValueError('Odstranění zeleného pozadí se nepodařilo; původní PNG zůstalo zachované.')
        png = (directory / 'result.png').read_bytes()
        with Image.open(io.BytesIO(png)) as bitmap:
            if bitmap.size != (info['width'], info['height']) or bitmap.mode != 'RGBA':
                raise ValueError('Výsledek nezachoval plátno objektu.')
            alpha = list(bitmap.getchannel('A').getextrema())
        source(root, body['image'], body['revision'])
        record = {**info, 'preview': identifier, 'result_revision': digest(png),
                  'result_alpha_extrema': alpha,
                  'preview_url': '/objects/library/background/image?preview=' + identifier}
        atomic_bytes(directory / 'preview.json', json.dumps(record, ensure_ascii=False).encode())
        return record
    except Exception:
        shutil.rmtree(directory)
        raise


def save(root, body):
    if not isinstance(body, dict) or set(body) != {'image', 'revision', 'preview'}:
        raise ValueError('Zadej image, revision a preview zkontrolovaného náhledu.')
    root = Path(root).resolve()
    with planning.locked(root):
        directory, record, png = read_preview(root, body['preview'])
        if (record['image'], record['revision']) != (body['image'], body['revision']):
            raise ValueError('Náhled nepatří k vybranému objektu.')
        if record.get('saved_image') == body['image']:
            saved = details(root, body['image'])
            if saved['revision'] != record['result_revision']:
                raise planning.ResourceConflict('image_changed', 'Uložený výsledek se mezitím změnil.')
            return saved
        original_bytes = source(root, body['image'], body['revision'])
        original = object_library.confined(root, body['image'], image=True)
        parts = Path(body['image']).parts
        if len(parts) < 4:
            raise ValueError('Objekt musí být ve složce subjektu a stylu.')
        subject, style = parts[1:3]
        catalog = root / f'04_objects/{subject}/{subject}.yaml'
        if catalog.is_symlink() or xml.confined(root, str(catalog.relative_to(root))) != catalog:
            raise ValueError('Katalog nesmí být symbolický odkaz.')
        before = catalog.read_bytes() if catalog.exists() else None
        try:
            data = yaml.safe_load(before) if before else {'version': 2, 'name': subject,
                'kind': 'object', 'path_base': 'repository', 'styles': {}}
            entries = data['styles'].setdefault(style, {})
            matching = [key for key, value in entries.items() if value.get('image') == body['image']]
        except (yaml.YAMLError, KeyError, AttributeError, TypeError) as exc:
            raise ValueError('Katalog objektu není platný YAML.') from exc
        if not matching and original.stem in entries:
            raise ValueError('Katalogové ID patří jinému PNG. Oprav nejdřív jeho katalogovou vazbu.')
        image = body['image']
        with Image.open(io.BytesIO(png)) as bitmap:
            metadata = dict(image=image, native_size=list(bitmap.size), sha256=digest(png),
                alpha_bounds=list(bitmap.getbbox()) if bitmap.getbbox() else None,
                alpha_extrema=list(bitmap.getchannel('A').getextrema()))
        # Keep authored catalog keys, descriptions, status and all existing usages.
        for key in matching or [original.stem]:
            entry = entries.setdefault(key, {'description': original.stem, 'status': 'generated'})
            entry.update(metadata)
            entry['provenance'] = {**entry.get('provenance', {}),
                'type': 'deterministic-background', 'method': 'make background',
                'source_image': image, 'source_sha256': body['revision'],
                'notes': 'Měkké klíčování zelené, přepsání původního PNG bez změny plátna a převzorkování.'}
        proposed = yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=110).encode()
        if (catalog.read_bytes() if catalog.exists() else None) != before:
            raise planning.ResourceConflict('catalog_changed', 'Katalog se změnil. Zkus uložit znovu.')
        parent_sampling = read_registry(root).get(body['revision'])
        evidence = [parent_sampling] if parent_sampling else []
        pages = []
        for path in sorted((root / '02_pages').glob('page*.xml')):
            page_before = path.read_bytes()
            page = xml.parse(page_before)
            if not any(node.get('image') == image for node in page.findall('render/layer')):
                continue
            pages.append((path, page_before, page))
            declared = read_policy(page)['assets'].get(image)
            if declared and declared[0] == body['revision']:
                evidence.append(declared[1])
        sampling = {'path': image, 'output_px': [record['width'], record['height']],
            'samples_per_output_pixel': [min(e['samples_per_output_pixel'][i] for e in evidence) for i in range(2)] if evidence else [1, 1],
            'operation': 'registered-extraction' if any(e['operation'] != 'observed' for e in evidence) else 'observed',
            'parent_sha256': body['revision'],
            'evidence': 'deterministic-make-background; canvas-and-source-sampling-preserved'}
        # Hash-bound evidence may precede publication: an orphan cannot certify
        # different bytes and lets the shared guard measure staged artwork.
        _store_digest(root, digest(png), sampling)
        changes = {original: png, catalog: proposed}
        observed = {original: original_bytes, catalog: before}
        for path, page_before, page in pages:
            quality = page.find('printQuality')
            if quality is None:
                quality = xml.ET.Element('printQuality', minimumPpi='300', reservePpi='600', generationPpi='600')
                page.insert(0, quality)
            for node in list(quality):
                if node.get('image') == image:
                    quality.remove(node)
            quality.append(asset_node(digest(png), sampling))
            page_after = xml.serialize(page).encode()
            validate_page_change(root, path, page_after, before=page_before, files={root/image: png})
            changes[path], observed[path] = page_after, page_before
        from render import assets
        local = assets.local_record(root, image)
        if local:
            index = root/assets.INDEX
            old_index = index.read_bytes()
            document = json.loads(old_index)
            document['assets'][image] = {'sha256':digest(png),'bytes':len(png)}
            changes[index] = (json.dumps(document,ensure_ascii=False,indent=2)+'\n').encode()
            observed[index] = old_index
        for path, old in observed.items():
            if (path.read_bytes() if path.exists() else None) != old:
                raise planning.ResourceConflict('source_changed', 'Podklady se mezitím změnily. Otevři objekt znovu.')
        written = []
        try:
            for path, content in changes.items():
                if (path.read_bytes() if path.exists() else None) != observed[path]:
                    raise planning.ResourceConflict('source_changed', 'Podklady se mezitím změnily. Otevři objekt znovu.')
                atomic_bytes(path, content)
                written.append(path)
            record['saved_image'] = image
            atomic_bytes(directory / 'preview.json', json.dumps(record, ensure_ascii=False).encode())
        except Exception:
            for path in reversed(written):
                if path.read_bytes() != changes[path]:
                    continue
                if observed[path] is None:
                    path.unlink()
                else:
                    atomic_bytes(path, observed[path])
            raise
        return details(root, image)
