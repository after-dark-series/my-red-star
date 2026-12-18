"""Window render-layer editing; XML is authoritative, previews never publish."""
import hashlib
import math
from pathlib import Path
import re
from PIL import Image
from render import xml
from render import assets
from render.edit import save_page
from . import planning
from .composition import render_preview, atomic_bytes


def load(root, page, window):
    if type(page) is not int or not 0 <= page <= 100000 or type(window) is not int or not 1 <= window <= 100000:
        raise ValueError('Neplatná stránka nebo okno.')
    path = xml.confined(root, f'02_pages/page{page}.xml')
    before = path.read_bytes()
    doc = xml.parse(before)
    if f'P{page}W{window}' not in xml.page_windows(doc):
        raise FileNotFoundError('Okno neexistuje.')
    return path, before, doc


def revision(data):
    return hashlib.sha256(data).hexdigest()


def artwork(node):
    source = node.get('image', '')
    return (source.startswith(('04_objects/', '03_composition/', '05_masks/'))
            and not source.startswith('04_objects/frames/')
            and node.get('group') != 'lettering'
            and node.get('description') != 'true')


def scene_references(root, doc, identifier):
    """Identity sources need not be placed as render layers to guide composition."""
    used = {n.get('key') for n in doc.findall('render/layer')}
    refs = []
    for obj in doc.findall(f"windows/window[@id='{identifier}']/scene/object"):
        source = obj.get('source', '').removeprefix('/my-red-star/')
        if (obj.get('disabled') == 'true' or not source.startswith('04_objects/')
                or source.startswith('04_objects/frames/') or not source.endswith('.png')):
            continue
        path = xml.confined(root, source)
        if not assets.resolve(root, path).is_file():
            continue
        key = 'scene:' + obj.get('id')
        while key in used:
            key = ':' + key
        used.add(key)
        refs.append({'key': key, 'name': obj.get('id'), 'image': source})
    return refs


def thumbnail(root, page, window, key, image=None, *, image_format='PNG', max_size=480):
    if type(max_size) is not int or not 64 <= max_size <= 1800:
        raise ValueError('Neplatná velikost náhledu (64–1800 px).')
    root = Path(root).resolve()
    _, _, doc = load(root, page, window)
    node = next((n for n in doc.findall('render/layer')
                 if n.get('window') == f'P{page}W{window}' and n.get('key') == key), None)
    scene = next((r for r in scene_references(root, doc, f'P{page}W{window}')
                  if r['key'] == key), None) if node is None else None
    if node is None and scene is None:
        from .composition_variants import catalog
        scene = next((v for group in catalog(root, doc, f'P{page}W{window}')
                      for v in group['items'] if v['key'] == key), None)
    if scene is None and key.startswith('reference:'):
        from .composition_references import items
        scene = next((r for r in items(root, doc, f'P{page}W{window}') if r['key'] == key), None)
    if node is None and scene is not None:
        source = scene['image']
        if image is not None and image != source:
            raise ValueError('Obrázek nepatří k referenci tohoto objektu.')
    elif node is None or not artwork(node):
        raise FileNotFoundError('Obrázková vrstva tohoto okna neexistuje.')
    else:
        source = node.get('image') if image is None else image
    if node is not None and source != node.get('image') and source not in {
            c['image'] for c in choices(root, node.get('image'), f'P{page}W{window}')}:
        raise ValueError('Obrázek nepatří mezi varianty této vrstvy.')
    from .preview_images import thumbnail as image_thumbnail
    return image_thumbnail(root, xml.confined(root, source), max_size, image_format, trim=True)


def choices(root, source, identifier):
    """Only same-subject artwork or this window's compositions, never arbitrary paths."""
    root = Path(root).resolve()
    if not source:
        return []
    path = xml.confined(root, source)
    parts = Path(source).parts
    paths = [path] if assets.resolve(root, path).is_file() else []
    if len(parts) == 4 and parts[0] == '04_objects' and parts[1] != 'frames':
        paths += assets.paths(root, f'04_objects/{parts[1]}/*/*.png')
    elif len(parts) == 4 and parts[0] == '05_masks':
        paths += assets.paths(root, f'05_masks/{parts[1]}/*/*.png')
    elif len(parts) == 4 and parts[0] == '03_composition' and parts[1] != 'lazura':
        paths += [p for p in assets.paths(root, f'03_composition/*/{parts[2]}/*.png')
                  if p.parts[-3] != 'lazura'
                  and re.fullmatch(re.escape(identifier) + r'(?:[-_].*)?\.png', p.name, re.IGNORECASE)]
    result = []
    for p in sorted(set(paths)):
        relative = p.relative_to(root).as_posix()
        if p.is_symlink() or xml.confined(root, relative) != p or not assets.resolve(root, p).is_file():
            continue
        style = p.parts[-2] if parts[0] in ('04_objects', '05_masks') else p.parts[-3]
        result.append({'image': relative, 'style': style, 'name': p.name})
    return result


def state(root, page, window, *, composition=False, style=None):
    from render.lazura_source import is_wash, is_legacy_wash
    from .layer_foglar import eligible
    from render.creation import read as read_creation
    if composition:
        from .composition_references import state as references_state
        return references_state(root, page, window, style)
    root = Path(root).resolve()
    _, before, doc = load(root, page, window)
    identifier = f'P{page}W{window}'
    layers = []
    for node in doc.findall('render/layer'):
        if node.get('window') != identifier:
            continue
        from .window_styles import accepts
        if not accepts(node,style):
            continue
        source = node.get('image', '')
        layers.append({'key': node.get('key'), 'name': node.get('label', node.get('id')), 'image': source,
                       'group': node.get('group', ''),
                       'artwork': artwork(node),
                       'lazura':is_wash(node),
                       'legacy_lazura':is_legacy_wash(node),
                       'foglar_conversion': eligible(node) and style in (None,'foglar'),
                       **({'creation':read_creation(node)} if node.find('creation') is not None else {}),
                       'x': float(node.get('x', 0)), 'y': float(node.get('y', 0)),
                       'scale': float(node.get('scale', 1)),
                       'rotation': float(node.get('rotation', 0)),
                       'brightness': float(node.get('brightness', 0)),
                       'uniform': 'scaleX' not in node.attrib and 'scaleY' not in node.attrib,
                       'disabled': node.get('disabled') == 'true',
                       'layers_disabled': node.get('layersDisabled') == 'true',
                       'description': node.get('description') == 'true',
                       'choices': [c for c in choices(root, source, identifier)
                                   if style is None or not artwork(node) or c['style'] in (style,'neutral')]})
    from render.protection import locked as artwork_locked
    return {'revision': revision(before), 'layers': layers,
            'protected': artwork_locked(doc.find(f"windows/window[@id='{identifier}']")),
            **({'style':style,'style_artwork_count':sum(n['artwork'] and f'/{style}/' in n['image'] for n in layers)} if style else {})}


def edit(root, page, window, body, *, preview=False, crop='page', max_size=1800, image_format='PNG', style=None):
    root = Path(root).resolve()
    if crop not in ('page', 'window') or type(max_size) is not int or not 64 <= max_size <= 1800:
        raise ValueError('Neplatný výřez nebo velikost náhledu (64–1800 px).')
    if (not isinstance(body, dict) or not {'revision', 'changes'} <= set(body)
            or set(body) - {'revision', 'changes', 'order'}):
        raise ValueError('Zadej revision, changes a případně order.')
    changes = body['changes']
    if not isinstance(changes, list) or len(changes) > 64 or (not changes and 'order' not in body):
        raise ValueError('Zadej nejvýše 64 změn vrstev nebo nové pořadí.')
    with planning.locked(root):
        path, before, doc = load(root, page, window)
        if body['revision'] != revision(before):
            raise planning.ResourceConflict('page_changed', 'Stránka se mezitím změnila. Obnov ji před další úpravou.', [page])
        identifier = f'P{page}W{window}'
        layers = {n.get('key'): n for n in doc.findall('render/layer') if n.get('window') == identifier}
        from .window_styles import accepts
        editable={key:node for key,node in layers.items() if accepts(node,style)}
        if 'order' in body:
            order = body['order']
            if (not isinstance(order, list) or len(order) != len(editable)
                    or any(not isinstance(key, str) for key in order)
                    or len(set(order)) != len(order) or set(order) != set(editable)):
                raise ValueError('Pořadí musí obsahovat každou vrstvu tohoto okna právě jednou.')
            # Reuse only this window's slots in the page-wide paint list.
            # Other windows retain their nodes, absolute slots and relative order.
            render = doc.find('render')
            replacements = iter(editable[key] for key in order)
            render[:] = [next(replacements) if node.get('key') in editable else node for node in render]
        seen = set()
        for change in changes:
            if not isinstance(change, dict) or set(change) - {'key', 'image', 'x', 'y', 'scale', 'rotation', 'disabled', 'brightness'}:
                raise ValueError('Neplatná změna vrstvy.')
            key = change.get('key')
            if not isinstance(key,str) or key not in editable:
                raise ValueError('Vrstva nepatří vybranému stylu tohoto okna.')
            if not isinstance(key, str) or key not in layers or key in seen:
                raise ValueError('Vrstva nepatří do tohoto okna nebo je uvedena vícekrát.')
            seen.add(key)
            node = layers[key]
            if 'brightness' in change:
                value = change['brightness']
                if type(value) not in (int, float) or not math.isfinite(value) or not -1 <= value <= 1:
                    raise ValueError('Světlost musí být konečné číslo od −1 do 1.')
                if value == 0:
                    node.attrib.pop('brightness', None)
                else:
                    node.set('brightness', str(value))
            for field in ('x', 'y', 'scale', 'rotation'):
                if field not in change:
                    continue
                value = change[field]
                if type(value) not in (int, float) or not math.isfinite(value):
                    raise ValueError('Posun, měřítko a otočení musí být konečná čísla.')
                if (field == 'scale' and not 0 < value <= 100) or (field != 'scale' and abs(value) > (36000 if field == 'rotation' else 100000)):
                    raise ValueError('Posun, měřítko nebo otočení je mimo povolený rozsah.')
                if field == 'scale' and ('scaleX' in node.attrib or 'scaleY' in node.attrib):
                    raise ValueError('Tato vrstva má nezávislá měřítka os; uprav je v Markeru.')
                if float(node.get(field, 1 if field == 'scale' else 0)) != value:
                    node.set(field, str(value))
            if 'disabled' in change:
                if type(change['disabled']) is not bool:
                    raise ValueError('disabled musí být boolean.')
                if (node.get('disabled') == 'true') != change['disabled']:
                    node.set('disabled', str(change['disabled']).lower())
            if 'image' in change:
                allowed = {v['image'] for v in choices(root, node.get('image', ''), identifier)}
                if change['image'] not in allowed or node.get('description') == 'true':
                    raise ValueError('Vyber existující obrázek ze seznamu variant této vrstvy.')
                node.set('image', change['image'])
                if not accepts(node,style):
                    raise ValueError('Obrázek nepatří vybranému stylu.')
                # nativeSize describes this PNG, not the desired on-page size.
                native = node.find('nativeSize')
                if native is not None:
                    with Image.open(assets.resolve(root, change['image'])) as source:
                        native.set('width', str(source.width))
                        native.set('height', str(source.height))
        # Explicit visibility edits in Layers define the next locally restorable stack.
        if any('disabled' in change for change in changes):
            from .window_render import mode, remember_layers
            selected_mode = 'layers' if style else mode(doc, identifier)
            doc.find(f"windows/window[@id='{identifier}']").set('renderMode', selected_mode)
            if selected_mode == 'layers':
                if style is None:remember_layers(doc, identifier)
                else:
                    from .window_render import managed
                    for node in managed(doc,identifier):
                        if node.get('key') in editable:node.set('layersDisabled',node.get('disabled','false'))
        proposed = xml.serialize_preserving_snapshots(doc, before).encode()
        bounds = None
        if preview and crop == 'window':
            from .workspace import window_shape
            shape = window_shape(doc.find(f"windows/window[@id='{identifier}']"))
            x0, y0, x1, y1 = shape['bounds']
            bounds = (math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1))
        # Same raster engine as print, including clipping and global paint order.
        from .window_styles import view
        preview_document=xml.serialize(view(xml.parse(proposed),identifier,style)) if preview else proposed
        png = render_preview(root, path, preview_document, max_size=max_size if preview else 0, crop=bounds,
                             image_format=image_format if preview else 'PNG')
        if path.read_bytes() != before:
            raise planning.ResourceConflict('page_changed', 'Stránka se během náhledu změnila. Obnov ji.', [page])
        if preview:
            return png
        # Guard checks effective PPI and optimistic revision before the XML write.
        output = root/'06_print'/f'page{page}.png'
        if output.parent.is_symlink() or output.is_symlink():
            raise ValueError('Tiskový výstup nesmí být symbolický odkaz.')
        save_page(root, path, proposed, before=before)
        try:
            atomic_bytes(output, png)
        except Exception:
            # Roll back only our XML, never a concurrent external edit.
            if path.read_bytes() == proposed:
                atomic_bytes(path, before)
            raise
        return {'status': 'saved', 'revision': revision(proposed)}


def add(root, page, window, body):
    """Place a new instance of an existing object; its PNG and scene stay intact."""
    if not isinstance(body, dict) or set(body) != {'revision', 'image'}:
        raise ValueError('Zadej revision a PNG z Objects.')
    from .object_library import confined
    from .window_render import managed, mode
    from render.lazura_source import geometry, is_wash
    from render.quality import read_policy, update_page
    from render.edit import validate_page_change
    root = Path(root).resolve()
    asset = confined(root, body['image'], image=True)
    with planning.locked(root):
        path, before, doc = load(root, page, window)
        if revision(before) != body['revision']:
            raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov vrstvy.', [page])
        identifier = f'P{page}W{window}'
        if mode(doc, identifier) != 'layers':
            for node in managed(doc, identifier):
                node.set('disabled', node.get('layersDisabled', 'true'))
        doc.find(f"windows/window[@id='{identifier}']").set('renderMode', 'layers')
        bounds, polygon = geometry(doc, identifier)
        x0, y0, x1, y1 = bounds
        with Image.open(asset) as image:
            width, height = image.size
        scale = min(.8*(x1-x0)/width, .8*(y1-y0)/height,
                    float(doc.get('dpi', '300')) / read_policy(doc)['minimum'])
        metadata = {'position':[x0+(x1-x0-width*scale)/2, y0+(y1-y0-height*scale)/2],
                    'scale':scale, 'anchor':'top_left', 'native_size':[width,height], 'clip':bounds}
        if polygon:
            metadata['clip_polygon'] = polygon
        render = doc.find('render')
        key = identifier+'-'+Path(body['image']).stem
        used = {n.get('key') for n in render} | {n.get('id') for n in render}
        while key in used:
            key += '-new'
        barrier = next((n for n in render if n.get('window') == identifier
                        and (is_wash(n) or n.get('image', '').startswith('04_objects/frames/'))), None)
        node = xml.write_layer(render, {'key':key, 'id':key, 'png':body['image'], 'disabled':False, 'metadata':metadata})
        node.attrib.update(window=identifier, layersDisabled='false')
        from .creation_inputs import enabled,added_asset_recipe
        if enabled(root):
            from render.creation import write as write_creation
            write_creation(node,added_asset_recipe(root,doc,identifier,body['image'],width,height))
        if barrier is not None:
            render.remove(node); render.insert(list(render).index(barrier), node)
        update_page(doc, root, only=[body['image']])
        proposed = xml.serialize_preserving_snapshots(doc, before).encode()
        proof = render_preview(root, path, proposed)
        output = xml.confined(root, f'06_print/page{page}.png')
        if output != root/f'06_print/page{page}.png':
            raise ValueError('Tiskový výstup nesmí být symbolický odkaz.')
        save_page(root, path, proposed, before=before)
        try:
            atomic_bytes(output, proof)
        except Exception:
            if path.read_bytes() == proposed:
                validate_page_change(root, path, before, before=before)
                from .composition import atomic_bytes as restore_bytes
                restore_bytes(path, before)
            raise
        return {'status':'added', 'key':key, **state(root, page, window)}
