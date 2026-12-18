"""Read-only registered screen passes; visibility writes live in visibility.py."""
import importlib
import json
import math
from pathlib import Path

from PIL import Image

from render import xml, Page
from render.lazura_source import compatible, is_wash, is_legacy_wash
from .layer_editor import load, revision
from . import preview_cache, proof_cache
from .planning import ResourceConflict
from .preview_images import encode

VERSION = 'registered-v8-style'


def plan(root, page, window, source_mode, style=None):
    if source_mode not in ('layers', 'composition'):
        raise ValueError('Neplatný režim náhledu.')
    root = Path(root).resolve()
    path, before, doc = load(root, page, window)
    identifier = f'P{page}W{window}'
    if source_mode == 'composition':
        from .composition_drafts import reset_missing
        from .window_render import restore_description
        reset_missing(root, doc, identifier)
        restore_description(root, doc, identifier)
    from .window_styles import view, accepts
    if source_mode=='layers':
        if style is not None:
            from .window_render import mode,managed
            if mode(doc,identifier)!='layers':
                for node in managed(doc,identifier):node.set('disabled',node.get('layersDisabled','true'))
        view(doc,identifier,style)
    from .workspace import window_shape
    bounds = window_shape(doc.find(f"windows/window[@id='{identifier}']"))['bounds']
    crop = tuple(fn(v) for fn, v in zip((math.floor, math.floor, math.ceil, math.ceil), bounds))
    _, _, snapshots = xml.page_documents(root, path, {path: xml.serialize(doc)})
    if source_mode == 'layers':
        from .layers_lazura import nodes
        from .lazura_types import TYPES
        washes = [group[-1] for role in ('lazura-ai', 'lazura-python')
                  for wash_type in TYPES if (group := nodes(doc, identifier, role, wash_type))]
        selected = {n.get('key') for n in washes}
    else:
        from .composition_components import nodes
        selected = {n.get('key') for role in ('lazura-ai', 'lazura-python') for n in nodes(doc, identifier, role)}
    # Validate washes against authored input, before any temporary visibility changes.
    compatible_doc = xml.parse(before)
    compatible_doc.find(f"windows/window[@id='{identifier}']").set('renderMode', source_mode)
    passes = []
    local = True
    for snapshot in snapshots:
        node, obj = snapshot['node'], snapshot['object']
        key = node.get('key')
        own = node.get('window') == identifier
        if own and source_mode=='layers' and not accepts(node,style):
            continue
        source = node.get('image', '')
        legacy_wash = own and is_legacy_wash(node)
        controlled = own and (key in selected or (source_mode == 'layers' and
            (legacy_wash or (source.startswith(('03_composition/', '04_objects/', '05_masks/'))
                            and not source.startswith('04_objects/frames/') and not is_wash(node)))))
        if source_mode == 'layers' and own and source.startswith(('03_composition/', '04_objects/', '05_masks/')) and not source.startswith('04_objects/frames/') and not controlled and not legacy_wash:
            continue
        if own and is_wash(node) and key not in selected and not legacy_wash:
            continue
        if not controlled and obj.disabled:
            continue
        # Absent archived alternatives cannot prevent viewing current artwork.
        if source.startswith('05_masks/') and not xml.confined(root, source).is_file():
            from render.masks import ensure
            ensure(root, source)
        from render.assets import resolve
        available = not source or resolve(root,source).is_file()
        valid = available and (not node.get('lazuraSourceMode') or compatible(root, compatible_doc, node, {}))
        # Current same-mode washes remain inspectable after artwork changes.
        # Explicit persistence records acceptance of the current source hash;
        # this read-only endpoint alone never alters source bindings.
        stale_wash = bool(available and own and controlled and key in selected
                          and node.get('lazuraSourceMode') == source_mode and not valid)
        enabled = node.get('disabled') != 'true' and valid
        if not controlled and not enabled:
            continue
        if controlled:
            role = node.get('compositionRole') or ('lazura-ai' if is_wash(node) and not legacy_wash else None)
            passes.append({'key': key, 'nodes': [obj], 'controlled': True, 'enabled': enabled,
                           'available': valid or stale_wash, 'stale': stale_wash,
                           'role': role, 'blend': node.get('blendMode', 'normal')})
        else:
            blend = node.get('blendMode', 'normal')
            if passes and not passes[-1]['controlled'] and passes[-1]['blend'] == blend == 'normal':
                passes[-1]['nodes'].append(obj)
            else:
                passes.append({'key': 'fixed:'+str(len(passes)), 'nodes': [obj], 'controlled': False,
                               'enabled': True, 'available': True, 'blend': blend})
        meta = obj.to_metadata()
        if meta.get('effect') or meta.get('blur_under_px', 0) or obj.description_enabled:
            local = False  # Preserve backdrop-dependent effects with the full engine.
        obj.setDisabled(False)
    return root, path, before, doc, crop, passes, local


def _revision(root, path, before, doc, passes):
    bound = {node.get('image') for node in doc.findall('render/layer')}
    extra = {obj.png_path for item in passes for obj in item['nodes'] if obj._png_path} - bound
    return preview_cache.key(VERSION, proof_cache.screen_key(root,path,before,max_size=64) or revision(before),
                             [item['key'] for item in passes],
                             [preview_cache.image_key(xml.confined(root,name)) for name in sorted(extra)])


def state(root, page, window, source_mode='layers', style=None):
    root, path, before, doc, crop, passes, local = plan(root, page, window, source_mode,style)
    return {'revision': _revision(root,path,before,doc,passes), 'local': local, 'width': crop[2]-crop[0], 'height': crop[3]-crop[1],
            'passes': [{k: v for k, v in item.items() if k != 'nodes'} for item in passes]}


def visibility_flags(passes, flags):
    allowed = {p['key'] for p in passes if p['controlled']}
    if not isinstance(flags, dict) or set(flags) - allowed or any(type(v) is not bool for v in flags.values()):
        raise ValueError('Neplatná náhledová viditelnost.')
    return flags


def render_view(root, page, window, view, *, full_page=False, max_size=0):
    """Render the browser's visibility snapshot without changing authored XML."""
    root, path, before, doc, crop, passes, _ = plan(root, page, window, view['source_mode'],view.get('style'))
    flags = visibility_flags(passes, view['visibility'])
    result = _render(root, doc, None if full_page else crop, passes, flags, max_size=max_size)
    if path.read_bytes() != before:
        raise ResourceConflict('page_changed', 'Stránka se během náhledu změnila. Obnov ji.', [page])
    return result


def image(root, page, window, source_mode='layers', key=None, revision_id=None, visibility=None, max_size=1200, style=None):
    if type(max_size) is not int or not 64 <= max_size <= 1800:
        raise ValueError('Neplatná velikost náhledu.')
    root, path, before, doc, crop, passes, local = plan(root, page, window, source_mode,style)
    current_revision = _revision(root,path,before,doc,passes)
    if revision_id != current_revision:
        raise ResourceConflict('page_changed', 'Stránka se změnila. Obnov náhled.', [page])
    flags = visibility_flags(passes, json.loads(visibility) if visibility else {})
    if key is not None and (not local or not any(p['key'] == key for p in passes)):
        raise ValueError('Vrstva náhledu neexistuje.')
    cache_id = preview_cache.key(VERSION, current_revision, max_size, crop, source_mode, key, sorted(flags.items()))
    cached = preview_cache.read(root, cache_id)
    if cached is not None:
        return cached
    raw = _render(root, doc, crop, passes, flags, key=key, max_size=max_size)
    if path.read_bytes() != before:
        raise ResourceConflict('page_changed', 'Stránka se během náhledu změnila. Obnov ji.', [page])
    preview_cache.write(root, cache_id, raw)
    return raw


def _render(root, doc, crop, passes, flags, *, key=None, max_size=0):
    # Shared renderer ROOT is process-global; use its existing proof lock.
    renderer = importlib.import_module('render.print')
    with proof_cache._lock:
        previous = renderer.ROOT
        try:
            renderer.ROOT = root
            from render.filmstrip import windows
            canvas = Page(size=(int(doc.get('width')), int(doc.get('height'))), dpi=float(doc.get('dpi', 300)),
                          frame_windows=windows(doc,Path(root)/'02_pages'/f'{doc.get("id")}.xml'))
            if key is not None:
                canvas.canvas = Image.new('RGBA', canvas.size)
            for item in passes:
                if key is not None and item['key'] != key:
                    continue
                if not item['available'] or (key is None and not flags.get(item['key'], item['enabled'])):
                    continue
                for obj in item['nodes']:
                    canvas.draw(obj)
            if key is None:
                canvas.finish()
            result = canvas.canvas.crop(crop) if crop else canvas.canvas
        finally:
            renderer.ROOT = previous
    if max_size:
        result.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    return encode(result, 'PNG')
