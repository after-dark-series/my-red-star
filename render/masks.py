"""Persist registered underpaints from object alpha, without image generation."""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import io
from pathlib import Path, PurePosixPath
import re

from PIL import Image
import yaml

from . import xml
from .edit import save_page, validate_page_change
from .quality import asset_node
from .resolution import record_alpha_mask


def mask_image(source, *, fill='#FFFFFF', alpha_gain=1):
    """Use exactly the renderer's source-alpha recipe, before any page transforms."""
    from .print import _transform_layer
    image, _ = _transform_layer(source, {'anchor': 'top_left', 'silhouette_fill': fill,
                                         'silhouette_alpha_gain': alpha_gain})
    return image


def encode_mask(raw, recipe):
    """The same encoder is used by generation, cache recovery and the Git gate."""
    with Image.open(io.BytesIO(raw)) as source:
        image = mask_image(source, fill=recipe['fill'], alpha_gain=recipe['alpha_gain'])
        output = io.BytesIO()
        image.save(output, format='PNG', dpi=source.info.get('dpi', (300, 300)))
    return output.getvalue(), image.size


def catalog_name(name):
    path = PurePosixPath(name)
    if (len(path.parts) != 4 or path.parts[0] != '05_masks' or path.suffix != '.png'
            or '..' in path.parts or '\\' in name):
        raise ValueError('Neplatná cesta masky.')
    return f'05_masks/{path.parts[1]}/{path.parts[1]}.yaml'


def recipe_for(name, read):
    """Read only through the supplied snapshot reader (disk or Git revision)."""
    data = read(catalog_name(name))
    if data is None:
        return None
    catalog = yaml.safe_load(data)
    parts = PurePosixPath(name).parts
    if not isinstance(catalog, dict) or catalog.get('version') != 1 or catalog.get('subject') != parts[1]:
        raise ValueError(f'Neplatný katalog masky {name}.')
    entry = catalog.get('styles', {}).get(parts[2], {}).get(PurePosixPath(name).stem)
    if entry is None or entry.get('generated', True) is False:
        return None
    if entry.get('image') != name:
        raise ValueError(f'Recept neodpovídá masce {name}.')
    source = PurePosixPath(entry.get('source_image', ''))
    if (len(source.parts) != 4 or source.parts[0] != '04_objects' or source.suffix != '.png'
            or '..' in source.parts or '\\' in str(source)):
        raise ValueError(f'Neplatný zdroj masky {name}.')
    return entry


def dependencies(name, read):
    entry = recipe_for(name, read)
    return {catalog_name(name), *([entry['source_image']] if entry else [])}


def reconstruct(name, read):
    """Recreate exact bytes from recorded inputs; never use working-copy fallbacks."""
    recipe = recipe_for(name, read)
    if recipe is None:
        raise ValueError(f'Maska {name} nemá generační recept; její PNG musí být v Gitu (git add).')
    raw = read(recipe['source_image'])
    if raw is None or hashlib.sha256(raw).hexdigest() != recipe.get('source_sha256'):
        raise ValueError(f'Zdroj masky {name} chybí nebo neodpovídá hashi v receptu.')
    data, _ = encode_mask(raw, recipe)
    if hashlib.sha256(data).hexdigest() != recipe.get('sha256'):
        raise ValueError(f'Obnovená maska {name} neodpovídá hashi v receptu.')
    return data


def ensure(root, name):
    """Restore a missing generated PNG cache without editing XML or catalogs."""
    root = Path(root).resolve()
    name = Path(name)
    relative = name.resolve().relative_to(root).as_posix() if name.is_absolute() else name.as_posix()
    from .assets import resolve
    target = resolve(root, relative)
    if target.is_file() or not relative.startswith('05_masks/'):
        return target
    def read(value):
        path = resolve(root, value)
        return path.read_bytes() if path.is_file() else None
    data = reconstruct(relative, read)
    from orchestrator.composition import atomic_bytes
    atomic_bytes(target, data)
    return target


def sync_ignores(root):
    """Ignore only recipe-generated PNGs; unregistered/manual masks stay visible."""
    root = Path(root).resolve()
    names = set()
    for path in (root/'05_masks').glob('*/*.yaml'):
        catalog = yaml.safe_load(path.read_bytes())
        for group in catalog.get('styles', {}).values():
            for entry in group.values():
                if entry.get('generated', True) is False:
                    continue
                name = entry['image']
                catalog_name(name)
                names.add('/'+str(PurePosixPath(name).relative_to('05_masks')))
    target = root/'05_masks/.gitignore'
    data = ('# Rebuilt from versioned recipes and source objects by make masks.\n'
            '# Manual masks (generated: false) remain versioned.\n'+
            ''.join(name+'\n' for name in sorted(names))).encode()
    if not target.exists() or target.read_bytes() != data:
        from orchestrator.composition import atomic_bytes
        atomic_bytes(target, data)


def _source(root, name):
    path = PurePosixPath(name)
    if (len(path.parts) != 4 or path.parts[0] != '04_objects' or path.parts[1] == 'frames'
            or path.suffix != '.png' or '..' in path.parts):
        raise ValueError('Zdroj masky musí být PNG v 04_objects/<objekt>/<styl>/.')
    from .assets import resolve
    return resolve(root, name)


def generate(root, path):
    """Create/refresh this page's masks and publish guarded XML and YAML recipes.

    Existing hand-edited masks are retained: a recorded output hash must still
    agree before regeneration. Unregistered masks are ordinary author-supplied PNGs.
    """
    from orchestrator.planning import locked
    from orchestrator.composition import atomic_bytes

    root, path = Path(root).resolve(), Path(path).resolve()
    if path.parent != root/'02_pages':
        raise ValueError('Vyber kanonickou stránku v 02_pages.')
    with locked(root):
        original = path.read_bytes()
        page = xml.parse(original)
        xml.page_windows(page)
        observed = {path: original}
        files, catalogs, object_catalogs, results = {}, {}, {}, []

        def read(target):
            if target not in observed:
                observed[target] = target.read_bytes() if target.exists() else None
            return observed[target]

        def catalog_for(subject):
            target = xml.confined(root, f'05_masks/{subject}/{subject}.yaml')
            if target not in catalogs:
                data = read(target)
                catalog = yaml.safe_load(data) if data is not None else {
                    'version': 1, 'subject': subject, 'styles': {}}
                if (not isinstance(catalog, dict) or catalog.get('version') != 1
                        or catalog.get('subject') != subject or not isinstance(catalog.get('styles'), dict)):
                    raise ValueError(f'Neplatný katalog masek: {target}')
                catalogs[target] = catalog
            return catalogs[target]

        for node in page.findall('render/layer'):
            image = node.get('image', '')
            if node.get('silhouetteFill') and image.startswith('04_objects/'):
                source = _source(root, image)
                subject, style = PurePosixPath(image).parts[1:3]
                identifier = node.get('id', '').removesuffix('-underpaint')
                if not re.fullmatch(r'P[0-9]+W[1-9][0-9]*-[a-z][a-z0-9-]*', identifier):
                    raise ValueError('Podmalba potřebuje ID PnWn-objekt[-underpaint].')
                name = identifier + '-mask'
                target = xml.confined(root, f'05_masks/{subject}/{style}/{name}.png')
                recipe = {'source_image': image, 'fill': node.get('silhouetteFill'),
                          'alpha_gain': float(node.get('silhouetteAlphaGain', '1'))}
                prior = catalog_for(subject)['styles'].get(style, {}).get(name)
            elif image.startswith('05_masks/'):
                parts = PurePosixPath(image).parts
                if len(parts) != 4:
                    continue
                subject, style, name = parts[1], parts[2], PurePosixPath(image).stem
                prior = catalog_for(subject)['styles'].get(style, {}).get(name)
                if prior is None:
                    continue  # No recipe: keep an author's manually supplied mask.
                if prior.get('generated', True) is False:
                    continue
                target = xml.confined(root, image)
                source = _source(root, prior['source_image'])
                recipe = {key: prior[key] for key in ('source_image', 'fill', 'alpha_gain')}
                if not target.exists():
                    ensure(root, image)
            else:
                continue

            existing = read(target)
            if existing is not None and (not prior or
                    hashlib.sha256(existing).hexdigest() != prior.get('sha256')):
                raise ValueError(f'Maska byla ručně změněna nebo nemá záznam; nepřepisuji {target.relative_to(root)}.')
            raw = read(source)
            if raw is None:
                raise FileNotFoundError(f'Chybí zdroj masky: {source.relative_to(root)}')
            data, size = encode_mask(raw, recipe)
            relative = target.relative_to(root).as_posix()
            record = record_alpha_mask(root, target, source, data)
            digest = hashlib.sha256(data).hexdigest()
            usages = [u for u in deepcopy((prior or {}).get('referenced_in', []))
                      if (u.get('page'), u.get('object')) != (path.relative_to(root).as_posix(), node.get('id'))]
            usages.append({'page': path.relative_to(root).as_posix(), 'window': node.get('window'),
                           'object': node.get('id')})
            entry = {'image': relative, 'generated': True, **recipe, 'source_sha256': hashlib.sha256(raw).hexdigest(),
                     'native_size': list(size), 'sha256': digest, 'referenced_in': usages}
            catalog_for(subject)['styles'].setdefault(style, {})[name] = entry
            source_catalog = root/f'04_objects/{subject}/{subject}.yaml'
            if read(source_catalog) is not None:
                if source_catalog not in object_catalogs:
                    object_catalogs[source_catalog] = yaml.safe_load(observed[source_catalog])
                for original_entry in object_catalogs[source_catalog].get('styles', {}).get(style, {}).values():
                    if original_entry.get('image') != recipe['source_image']:
                        continue
                    references = original_entry.setdefault('referenced_in', [])
                    references[:] = [u for u in references
                                     if (u.get('page'), u.get('object'), u.get('role')) not in (
                                         (path.relative_to(root).as_posix(), node.get('id'), 'render-object'),
                                         (path.relative_to(root).as_posix(), node.get('id'), 'mask-source'))]
                    references.append({'page': path.relative_to(root).as_posix(), 'window': node.get('window'),
                                       'object': node.get('id'), 'role': 'mask-source', 'mask': relative})
            files[target] = data
            node.set('image', relative)
            for attribute in ('silhouetteFill', 'silhouetteAlphaGain'):
                node.attrib.pop(attribute, None)  # Alpha gain is already baked into the mask.
            node.set('notes', 'Samostatná bílá podmalba uložená v 05_masks. Stejné plátno, transform a ořez jako kresba; recept a zdrojový hash uchovává katalog masek.')
            quality = page.find('printQuality')
            if quality is None:
                quality = xml.ET.Element('printQuality', minimumPpi='300', reservePpi='600', generationPpi='600')
                page.insert(0, quality)
            for old in list(quality):
                if old.get('image') == relative:
                    quality.remove(old)
            quality.append(asset_node(digest, record))
            results.append(relative)

        if not results:
            return []
        for target, catalog in {**catalogs, **object_catalogs}.items():
            files[target] = yaml.safe_dump(catalog, allow_unicode=True, sort_keys=False, width=100).encode()
        files = {target: data for target, data in files.items() if data != observed.get(target)}
        proposed = xml.serialize(page).encode()
        validate_page_change(root, path, proposed, before=original, files=files)
        for target, before in observed.items():
            if (target.read_bytes() if target.exists() else None) != before:
                raise ValueError(f'Soubor se mezitím změnil; nic neukládám: {target}')
        written = []
        try:
            for target, data in files.items():
                if data == observed.get(target):
                    continue
                atomic_bytes(target, data)
                written.append(target)
            if proposed != original:
                save_page(root, path, proposed, before=original)
        except Exception:
            for target in reversed(written):
                if target.read_bytes() != files[target]:
                    continue
                before = observed[target]
                if before is None:
                    target.unlink()
                else:
                    atomic_bytes(target, before)
            raise
        return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--page', default='all', help='Page number, pageN, or all')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.page != 'all' and not re.fullmatch(r'(?:page)?(?:0|[1-9][0-9]*)', args.page):
        parser.error('--page musí být číslo, pageN nebo all')
    paths = sorted((root/'02_pages').glob('page*.xml')) if args.page == 'all' else [
        root/'02_pages'/f'page{args.page.removeprefix("page")}.xml']
    for path in paths:
        for image in generate(root, path):
            print(image)
    sync_ignores(root)


if __name__ == '__main__':
    main()
