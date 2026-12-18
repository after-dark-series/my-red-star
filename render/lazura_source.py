"""Explicit wash bindings to a composition or an ordered XML layer stack.

This module never writes XML or generates imagery. Both the renderer and the
generation workers use the same source fingerprint and geometry.
"""
import hashlib
import io
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

MODES = ('composition', 'layers')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def is_wash(node):
    return (node.get('lazuraSourceMode') is not None
            or node.get('compositionRole') in ('lazura-ai', 'lazura-python')
            or '/lazura/' in node.get('image', ''))


def is_legacy_wash(node):
    """Original independent pigment passes, outside the current AI/Python slots."""
    return is_wash(node) and not node.get('lazuraSourceMode') and not node.get('compositionRole')


def is_background(node):
    """The canonical backgrounds library and its derived underpaints."""
    return node.get('image', '').startswith(('04_objects/backgrounds/', '05_masks/backgrounds/'))


def mode(page, identifier):
    panel = page.find(f"windows/window[@id='{identifier}']")
    if panel.get('renderMode') in MODES:
        return panel.get('renderMode')
    active = [n for n in page.findall('render/layer') if n.get('window') == identifier
              and n.get('disabled') != 'true' and not is_wash(n)
              and n.get('image') and not n.get('image').startswith('04_objects/frames/')]
    return ('composition' if len(active) == 1 and active[0].get('image').startswith('03_composition/')
            else 'layers')


def layers(page, identifier):
    """Saved wash inputs, excluding backgrounds, framing, lettering and prior washes."""
    current = mode(page, identifier)
    result = []
    for node in page.findall('render/layer'):
        if (node.get('window') != identifier or is_wash(node) or is_background(node)
                or node.get('description') == 'true' or node.find('text') is not None
                or node.get('image', '').startswith('04_objects/frames/')
                or (not node.get('image') and node.find('rule') is None)
                or (node.find('rule') is not None and 'layersDisabled' not in node.attrib)):
            continue
        disabled = node.get('disabled', 'false') if current == 'layers' else node.get('layersDisabled', 'true')
        if disabled != 'true':
            result.append(node)
    return result


def geometry(page, identifier):
    node = page.find(f"windows/window[@id='{identifier}']/geometry")
    clip = node.find('clip')
    polygon = node.find('clipPolygon')
    points = [[float(p.get('x')), float(p.get('y'))] for p in polygon] if polygon is not None else None
    if clip is not None:
        bounds = [float(clip.get(k)) for k in ('x0', 'y0', 'x1', 'y1')]
    elif points:
        bounds = [min(p[0] for p in points), min(p[1] for p in points),
                  max(p[0] for p in points), max(p[1] for p in points)]
    else:
        position, size = node.find('position'), node.find('size')
        x, y = float(position.get('x')), float(position.get('y'))
        bounds = [x, y, x + float(size.get('width')), y + float(size.get('height'))]
    bounds = [math.floor(bounds[0]), math.floor(bounds[1]), math.ceil(bounds[2]), math.ceil(bounds[3])]
    return bounds, points


def signature(node):
    # Brightness is a finishing adjustment: keep registered pigment layers usable.
    ignored = {'disabled', 'layersDisabled', 'group', 'label', 'notes', 'brightness', 'compositionRole', 'compositionJob',
               'compositionSource', 'compositionSourceHash', 'lazuraSourceMode', 'lazuraSourceHash', 'lazuraAcceptedSourceHash', 'lazuraType'}
    return [node.tag, sorted((k, v) for k, v in node.attrib.items() if k not in ignored),
            (node.text or '').strip(), [signature(n) for n in node]]


def layers_hash(root, page, identifier, *, allow_empty=False):
    from . import xml
    selected = layers(page, identifier)
    if not allow_empty and (not selected or not any(n.get('image') for n in selected)):
        raise ValueError('Pro lazuru zapni alespoň jednu objektovou vrstvu. Pozadí a existující lazury se jako podklad nepoužívají.')
    from .assets import resolve
    inputs = [[signature(n), digest(resolve(root, n.get('image')).read_bytes()) if n.get('image') else None]
              for n in selected]
    data = ['layers', page.get('width'), page.get('height'), page.get('dpi', '300'),
            signature(page.find(f"windows/window[@id='{identifier}']/geometry")), inputs]
    return digest(json.dumps(data, ensure_ascii=False, sort_keys=True).encode())


def composition_hash(root, page, identifier, source):
    from . import xml
    node = next((n for n in page.findall('render/layer')
                 if n.get('window') == identifier and n.get('image') == source and not is_wash(n)), None)
    metadata = xml.layer_object(node).to_metadata() if node is not None else None
    if metadata:
        metadata = {k: v for k, v in metadata.items() if k not in {'notes', 'blend_mode', 'opacity', 'brightness'}}
    from .assets import resolve
    data = ['composition', source, digest(resolve(root, source).read_bytes()), metadata,
            signature(page.find(f"windows/window[@id='{identifier}']/geometry"))]
    return digest(json.dumps(data, ensure_ascii=False, sort_keys=True).encode())


def current_composition(page, identifier):
    candidates = [n for n in page.findall('render/layer') if n.get('window') == identifier
                  and n.get('image', '').startswith('03_composition/') and not is_wash(n)]
    active = [n for n in candidates if n.get('disabled') != 'true']
    bound = [n for n in candidates if n.get('compositionRole') == 'foglar']
    if active or bound:
        return (active or bound)[-1].get('image')
    generation = page.find(f"windows/window[@id='{identifier}']/generation")
    return generation.get('output', '').removeprefix('/my-red-star/') if generation is not None else ''


def compatible(root, page, node, cache=None):
    """New typed washes are invisible when their source mode or content is stale."""
    kind = node.get('lazuraSourceMode')
    if kind is None:
        return True  # Legacy XML retains its original paint semantics.
    identifier = node.get('window')
    if mode(page, identifier) != kind:
        return False
    try:
        source = current_composition(page, identifier) if kind == 'composition' else None
        key = (identifier, kind, source)
        cache = {} if cache is None else cache
        if key not in cache:
            cache[key] = (layers_hash(root, page, identifier, allow_empty=True) if kind == 'layers'
                          else composition_hash(root, page, identifier, source))
        original = (kind != 'composition' or source == node.get('compositionSource')) and node.get('lazuraSourceHash') == cache[key]
        return original or node.get('lazuraAcceptedSourceHash') == cache[key]
    except (OSError, ValueError):
        return False


def export_layers(root, page, identifier, factor):
    """Rasterize source PNGs directly at print sampling, never upscale a screenshot."""
    from . import xml, Page
    from . import print as renderer
    bounds, points = geometry(page, identifier)
    x0, y0, x1, y1 = bounds
    size = ((x1 - x0) * factor, (y1 - y0) * factor)
    previous = renderer.ROOT
    try:
        renderer.ROOT = Path(root)
        with Page(size=size, dpi=float(page.get('dpi', '300')) * factor) as canvas:
            for node in layers(page, identifier):
                obj = xml.layer_object(node)
                m = obj.to_metadata()
                obj.setDisabled(False).set_position((m['position'][0] - x0) * factor,
                                                    (m['position'][1] - y0) * factor)
                scale = m['scale']
                obj.set_scale([v * factor for v in scale] if isinstance(scale, list) else scale * factor)
                if m.get('clip'):
                    a, b, c, d = m['clip']
                    obj.set_clip([(a-x0)*factor, (b-y0)*factor, (c-x0)*factor, (d-y0)*factor])
                if m.get('clip_regions'):
                    obj.set_clip_regions([[(a-x0)*factor, (b-y0)*factor, (c-x0)*factor, (d-y0)*factor]
                                          for a, b, c, d in m['clip_regions']])
                if m.get('clip_polygon'):
                    obj.set_clip_polygon([[(a-x0)*factor, (b-y0)*factor] for a, b in m['clip_polygon']])
                obj.set_clip_feather(m.get('clip_feather_px', 0) * factor)
                obj.set_blur(m.get('gaussian_blur_px', 0) * factor)
                obj.set_blur_under(m.get('blur_under_px', 0) * factor)
                canvas.draw(obj)
        result = canvas.canvas
    finally:
        renderer.ROOT = previous
    if points:
        mask = Image.new('L', size)
        ImageDraw.Draw(mask).polygon([((x-x0)*factor, (y-y0)*factor) for x, y in points], fill=255)
        result = Image.composite(result, Image.new('RGBA', size, 'white'), mask)
    stream = io.BytesIO()
    result.save(stream, format='PNG')
    metadata = {'position': [x0, y0], 'anchor': 'top_left', 'scale': 1 / factor,
                'clip': bounds, 'native_size': list(size)}
    if points:
        metadata['clip_polygon'] = points
    return stream.getvalue(), metadata
