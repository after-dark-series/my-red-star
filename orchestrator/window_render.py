"""Local, reversible window source selection. No image generation."""
import copy
import math
from pathlib import Path

from render import xml
from render import assets
from render.edit import save_page, validate_page_change
from . import planning
from .layer_editor import load, revision, artwork
from .composition import render_preview, atomic_bytes


def managed(doc, identifier):
    return [n for n in doc.findall('render/layer') if n.get('window') == identifier
            and not n.get('lazuraSourceMode')
            and (artwork(n) or n.get('description') == 'true' or 'layersDisabled' in n.attrib)]


def mode(doc, identifier):
    """Existing documents work unchanged; visibility remains authoritative."""
    layers = managed(doc, identifier)
    active = [n for n in layers if n.get('disabled') != 'true']
    panel = doc.find(f"windows/window[@id='{identifier}']")
    if panel.get('renderMode') in ('composition', 'layers'):
        return panel.get('renderMode')
    return ('composition' if len(active) == 1 and active[0].get('description') != 'true'
            and active[0].get('image', '').startswith('03_composition/') else 'layers')


def remember_layers(doc, identifier):
    for node in managed(doc, identifier):
        node.set('layersDisabled', node.get('disabled', 'false'))


def restore_description(root, doc, identifier):
    """An empty Composition shows its live instructions, retaining Layers state."""
    if mode(doc, identifier) != 'composition':
        return False
    layers = managed(doc, identifier)
    if any(artwork(node) and node.get('disabled') != 'true' for node in layers):
        return False
    # A saved scene can be deliberately hidden. Its visibility is authoritative;
    # only a genuinely empty/missing composition needs an automatic text fallback.
    if any(node.get('image', '').startswith('03_composition/')
           and node.get('description') != 'true'
           and assets.resolve(root, node.get('image')).is_file() for node in layers):
        return False
    panel = doc.find(f"windows/window[@id='{identifier}']")
    from render.scene_description import text
    if not text(panel).strip():
        return False
    slot = next((node for node in layers if node.get('description') == 'true'
                 and node.get('id') in (identifier, f'{identifier}-composition')), None)
    if slot is None:
        render = doc.find('render')
        used = {node.get(attr) for node in render for attr in ('key', 'id')}
        key = f'{identifier}-description'
        while key in used:
            key += '-new'
        slot = xml.ET.Element('layer', key=key, id=f'{identifier}-composition', window=identifier,
                              description='true', layersDisabled='true')
        geometry = panel.find('geometry')
        for tag in ('clip', 'clipPolygon'):
            if geometry.find(tag) is not None:
                slot.append(copy.deepcopy(geometry.find(tag)))
        if not len(slot):
            position, size = geometry.find('position'), geometry.find('size')
            x, y = float(position.get('x')), float(position.get('y'))
            xml.ET.SubElement(slot, 'clip', x0=str(x), y0=str(y),
                              x1=str(x+float(size.get('width'))), y1=str(y+float(size.get('height'))))
        frame = next((node for node in render if node.get('window') == identifier
                      and node.get('image', '').startswith('04_objects/frames/')), None)
        render.insert(list(render).index(frame) if frame is not None else len(render), slot)
    elif slot.get('disabled') != 'true':
        return False
    slot.set('disabled', 'false')
    return True


def selection(root, doc, identifier):
    from .composition_variants import catalog, authored_source
    current = mode(doc, identifier)
    layers = managed(doc, identifier)
    available = current == 'layers' or any(n.get('layersDisabled') == 'false' for n in layers)
    variants = catalog(root, doc, identifier)
    images = [item for group in variants for item in group['items']]
    source = authored_source(doc, identifier)
    # A planned output without a PNG is an empty Composition, not a broken
    # selection and not permission to activate a different style from disk.
    selected = source if any(item['image'] == source for item in images) else None
    return {'mode': current, 'image': selected,
            'compositions': images, 'layers_available': available,
            'layers_reason': '' if available else 'Skladba vrstev ještě není uložená. Nejdřív ji sestav a ulož v editoru Layers.'}


def state(root, page, window):
    _, before, doc = load(root, page, window)
    return {'revision': revision(before), **selection(root, doc, f'P{page}W{window}')}


def edit(root, page, window, body, *, preview=False, crop='window', max_size=1800, image_format='PNG'):
    if (not isinstance(body, dict) or not {'revision', 'mode'} <= set(body)
            or set(body) - {'revision', 'mode', 'image'} or body['mode'] not in ('composition', 'layers')):
        raise ValueError('Zadej revision, mode (composition nebo layers) a případně image kompozice.')
    if crop not in ('page', 'window') or type(max_size) is not int or not 64 <= max_size <= 1800:
        raise ValueError('Neplatný výřez nebo velikost náhledu (64–1800 px).')
    if body['mode'] == 'layers' and body.get('image'):
        raise ValueError('Layers nevybírá samostatnou kompozici.')
    root = Path(root).resolve()
    with planning.locked(root):
        path, before, doc = load(root, page, window)
        if body['revision'] != revision(before):
            raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov ji před výběrem zdroje.', [page])
        identifier = f'P{page}W{window}'
        panel = doc.find(f"windows/window[@id='{identifier}']")
        target = None
        if body['mode'] == 'composition':
            from .composition_variants import select
            image = body.get('image') or selection(root, doc, identifier)['image']
            if image:
                target = select(root, doc, identifier, image)
            else:
                if mode(doc, identifier) == 'layers':
                    remember_layers(doc, identifier)
                for node in managed(doc, identifier):
                    node.set('disabled', 'true')
        else:
            if mode(doc, identifier) == 'layers':
                remember_layers(doc, identifier)
            for node in managed(doc, identifier):
                node.set('disabled', node.get('layersDisabled', 'true'))
        panel.set('renderMode', body['mode'])
        restore_description(root, doc, identifier)
        proposed = xml.serialize_preserving_snapshots(doc,before).encode()
        bounds = None
        if preview and crop == 'window':
            from .workspace import window_shape
            x0, y0, x1, y1 = window_shape(panel)['bounds']
            bounds = (math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1))
        png = render_preview(root, path, proposed, max_size=max_size if preview else 0, crop=bounds,
                             image_format=image_format if preview else 'PNG')
        if path.read_bytes() != before:
            raise planning.ResourceConflict('page_changed', 'Stránka se během náhledu změnila. Obnov ji.', [page])
        if preview:
            return png
        output = xml.confined(root, f'06_print/page{page}.png')
        if output != root/f'06_print/page{page}.png':
            raise ValueError('Tiskový výstup nesmí být symbolický odkaz.')
        save_page(root, path, proposed, before=before)
        try:
            atomic_bytes(output, png)
        except Exception:
            if path.read_bytes() == proposed:
                # Restore the known input of this transaction, including permitted
                # legacy DPI debt. It is not a newly authored placement.
                validate_page_change(root, path, before, before=before)
                from .composition import atomic_bytes as restore_bytes
                restore_bytes(path, before)
            raise
        if target is not None:
            from .composition_jobs import mark_used
            mark_used(root, page, window, target.get('image'))
        return {'status': 'saved', 'revision': revision(proposed), 'mode': body['mode'],
                'image': target.get('image') if target is not None else None,
                'key': target.get('key') if target is not None else None}
