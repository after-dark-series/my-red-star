"""Semantic artwork names; the live Layers stack selects the immutable PNG."""
from pathlib import Path
import re

import yaml
from render import assets, xml
from . import planning
from .layer_editor import load


def slug(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,79}', value):
        raise ValueError('Neplatný název stylu, objektu nebo varianty.')
    return value


def filename(object_id, *, variant=None, page=None, window=None):
    object_id = slug(object_id)
    if variant is not None:
        variant = slug(variant)
        return f'{object_id}.png' if variant == 'default' else f'{object_id}-{variant}.png'
    if type(page) is not int or page < 0 or type(window) is not int or window < 1:
        raise ValueError('Neplatná stránka nebo okno.')
    return f'p{page}w{window}-{object_id}.png'


def output_path(root, style, object_id, page, window, *, reserved=()):
    """Readable first filename; subsequent immutable native versions get a suffix."""
    style, object_id = map(slug, (style, object_id))
    base = Path(f'04_objects/{object_id}/{style}')/filename(object_id, page=page, window=window)
    candidate, number = base, 2
    while assets.occupied(root, candidate) or candidate.as_posix() in reserved:
        candidate = base.with_name(f'{base.stem}-{number:02d}.png')
        number += 1
    return Path(root)/candidate


def catalog(root, object_id):
    object_id = slug(object_id)
    path = xml.confined(root, f'04_objects/{object_id}/{object_id}.yaml')
    if not path.is_file():
        raise FileNotFoundError('Objekt neexistuje.')
    return yaml.safe_load(path.read_text()) or {}


def variant(root, style, object_id, variant):
    """Only a named approved canon, never a guessed historical filename."""
    style, object_id, variant = map(slug, (style, object_id, variant))
    entry = catalog(root, object_id).get('styles', {}).get(style, {}).get(variant)
    if not isinstance(entry, dict) or entry.get('canonical') is not True:
        raise FileNotFoundError('Kanonická varianta neexistuje.')
    name = entry.get('download_name', filename(object_id, variant=variant))
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9._-]*\.png', name):
        raise ValueError('Neplatný veřejný název kanonického PNG.')
    return image(root, style, object_id, entry.get('image'), name)


def default(root, style, object_id):
    return variant(root, style, object_id, 'default')


def scene(root, style, object_id, page, window):
    """Current individual unit, including remembered Layers in Composition mode."""
    style, object_id = map(slug, (style, object_id))
    _, _, doc = load(root, page, window)
    identifier = f'P{page}W{window}'
    from .window_render import mode
    composition = mode(doc, identifier) == 'composition'
    sources = set()
    for node in doc.findall('render/layer'):
        if node.get('window') != identifier or node.get('group') == 'lettering':
            continue
        hidden = node.get('layersDisabled', node.get('disabled', 'false')) if composition else node.get('disabled')
        if hidden == 'true':
            continue
        source = node.get('image', '')
        parts = Path(source).parts
        if len(parts) != 4 or parts[:3] != ('04_objects', object_id, style):
            continue
        creation = node.find('creation')
        # Ownership alone is insufficient: a folder can also own joined scenes.
        if creation is None or creation.get('subject') != object_id or creation.get('kind') == 'group':
            continue
        sources.add(source)
    if not sources:
        raise FileNotFoundError('Postava nemá v tomto okně samostatnou aktuální vrstvu tohoto stylu.')
    if len(sources) != 1:
        raise planning.ResourceConflict('ambiguous_artwork', 'Okno má více aktuálních vrstev tohoto objektu; vyber jednu v Layers.', [page])
    return image(root, style, object_id, sources.pop(), filename(object_id, page=page, window=window))


def image(root, style, object_id, source, name):
    if (not isinstance(source, str) or len(Path(source).parts) != 4
            or Path(source).parts[:3] != ('04_objects', object_id, style)):
        raise ValueError('Obrázek musí patřit vlastnímu objektu a stylu.')
    path = assets.resolve(root, xml.confined(root, source))
    if path.suffix.lower() != '.png' or not path.is_file():
        raise FileNotFoundError('Zdrojový PNG není dostupný.')
    return path.read_bytes(), name
