"""Independent red review marks; never publish to page XML or canonical artwork."""
import hashlib
import io
import json
import math
from pathlib import Path
import uuid
from PIL import Image, ImageDraw
from render import xml
from .layer_editor import load
from .workspace import window_shape
from .composition import atomic_bytes, render_preview
from .planning import ResourceConflict, locked
from . import visibility_preview


def context(root, page, window, view=None):
    path, before, doc = load(root, page, window)
    assets = {}
    for layer in doc.findall('render/layer'):
        if not layer.get('image') or (view is None and layer.get('disabled') == 'true'):
            continue
        source = layer.get('image')
        asset = xml.confined(root, source)
        if asset.is_file():
            assets[source] = hashlib.sha256(asset.read_bytes()).hexdigest()
    fingerprint = before + json.dumps(assets, sort_keys=True).encode()
    if view is not None:
        fingerprint += json.dumps(view, sort_keys=True).encode()
    revision = hashlib.sha256(fingerprint).hexdigest()
    shape = window_shape(doc.find(f"windows/window[@id='P{page}W{window}']"))
    return path, before, {'revision': revision, 'width': int(doc.get('width')),
                          'height': int(doc.get('height')), **shape, 'assets': assets, 'view': view}


def folder(root, page, window):
    return xml.confined(root, f'exports/annotations/P{page}W{window}')


def latest(root, page, window):
    path = folder(root, page, window) / 'latest.json'
    return json.loads(path.read_text()) if path.exists() else None


def resolve_view(root, page, window, view):
    # A reader without an explicit view (including the assistant) checks the
    # saved annotation against its own source, rather than a different mode.
    if view is None:
        view = (latest(root, page, window) or {}).get('view')
        # Retired review views remain historical; do not reinterpret unsupported preferences.
        if isinstance(view, dict) and set(view) - {'source_mode', 'visibility','style'}:
            return None
    elif isinstance(view, str):
        view = json.loads(view)
    if view is not None:
        if (not isinstance(view, dict) or set(view)-{'source_mode','visibility','style'} or not {'source_mode','visibility'}<=set(view)
                or view['source_mode'] not in ('layers', 'composition')
                or not isinstance(view['visibility'], dict)
                or any(type(v) is not bool for v in view['visibility'].values())):
            raise ValueError('Neplatný podklad Markeru.')
        if 'style' in view:
            from render.composition import validate_style
            if view['source_mode']!='layers':raise ValueError('Styl patří pouze vrstvám.')
            validate_style(view['style'])
    return view


def state(root, page, window, view=None):
    explicit = view is not None
    view = resolve_view(root, page, window, view)
    if explicit and view is not None:
        passes = visibility_preview.state(root, page, window, view['source_mode'],view.get('style'))['passes']
        visibility_preview.visibility_flags(passes, view['visibility'])
    _, _, info = context(root, page, window, view)
    annotation = latest(root, page, window)
    return {**info, 'annotation': annotation,
            'stale': bool(annotation and annotation['revision'] != info['revision'])}


def validate(body, info):
    if (not isinstance(body, dict) or set(body) - {'revision', 'previous', 'strokes', 'note', 'view'}
            or not {'revision', 'previous', 'strokes', 'note'} <= set(body)):
        raise ValueError('Marker vyžaduje revision, previous, strokes a note.')
    if body['revision'] != info['revision']:
        raise ResourceConflict('annotation_stale', 'Podklad se změnil. Zavři a znovu otevři Marker.')
    if not isinstance(body['note'], str) or len(body['note']) > 2000:
        raise ValueError('Poznámka může mít nejvýše 2000 znaků.')
    strokes = body['strokes']
    if not isinstance(strokes, list) or len(strokes) > 100:
        raise ValueError('Příliš mnoho tahů markeru.')
    count = 0
    x0, y0, x1, y1 = info['bounds']
    def finite(value):
        return type(value) in (int, float) and math.isfinite(value)
    for stroke in strokes:
        if not isinstance(stroke, dict) or set(stroke) != {'width', 'points'}:
            raise ValueError('Neplatný tah markeru.')
        if not finite(stroke['width']) or not 1 <= stroke['width'] <= 30:
            raise ValueError('Neplatná šířka markeru.')
        if not isinstance(stroke['points'], list) or not stroke['points']:
            raise ValueError('Prázdný tah markeru.')
        count += len(stroke['points'])
        if count > 1500:
            raise ValueError('Marker má příliš mnoho bodů; ulož kratší označení.')
        for point in stroke['points']:
            if (not isinstance(point, list) or len(point) != 2 or not all(map(finite, point))
                    or not x0 <= point[0] <= x1 or not y0 <= point[1] <= y1):
                raise ValueError('Bod markeru je mimo okno.')


def save(root, page, window, body):
    root = Path(root).resolve()
    with locked(root):
        view = resolve_view(root, page, window, body.get('view') if isinstance(body, dict) else None)
        path, before, info = context(root, page, window, view)
        validate(body, info)
        previous = latest(root, page, window)
        if body['previous'] != (previous['id'] if previous else None):
            raise ResourceConflict('annotation_conflict', 'Označení mezitím změnil jiný prohlížeč. Otevři Marker znovu.')
        clean = (visibility_preview.render_view(root, page, window, view, full_page=True)
                 if view is not None else render_preview(root, path, before))
        overlay = Image.new('RGBA', (info['width'], info['height']))
        draw = ImageDraw.Draw(overlay)
        for stroke in body['strokes']:
            points = [tuple(p) for p in stroke['points']]
            width = round(stroke['width'])
            if len(points) > 1:
                draw.line(points, fill=(225, 25, 35, 255), width=width, joint='curve')
            for x, y in (points[0], points[-1]):
                r = width / 2
                draw.ellipse((x-r, y-r, x+r, y+r), fill=(225, 25, 35, 255))
        # Detect external file edits during rendering too.
        if context(root, page, window, view)[2]['revision'] != info['revision']:
            raise ResourceConflict('annotation_stale', 'Podklad se během ukládání změnil. Otevři Marker znovu.')
        identifier = uuid.uuid4().hex
        destination = folder(root, page, window) / identifier
        record = {**info, 'id': identifier, 'page': page, 'window': window,
                  'strokes': body['strokes'], 'note': body['note'],
                  'directory': str(destination.relative_to(root)),
                  'purpose': 'Review annotation only; red strokes are not artwork or an automatic edit mask.'}
        def png(image):
            buffer = io.BytesIO(); image.save(buffer, format='PNG'); return buffer.getvalue()
        base = Image.open(io.BytesIO(clean)).convert('RGBA')
        bounds = info['bounds']; crop = (math.floor(bounds[0]), math.floor(bounds[1]), math.ceil(bounds[2]), math.ceil(bounds[3]))
        atomic_bytes(destination/'source.png', clean)
        atomic_bytes(destination/'overlay.png', png(overlay))
        atomic_bytes(destination/'preview.png', png(Image.alpha_composite(base, overlay).crop(crop)))
        atomic_bytes(destination/'page.xml', before)
        data = json.dumps(record, ensure_ascii=False, indent=2).encode()
        atomic_bytes(destination/'annotation.json', data)
        atomic_bytes(folder(root, page, window)/'latest.json', data)
        return record


def source(root, page, window, revision, view=None):
    view = resolve_view(root, page, window, view)
    path, before, info = context(root, page, window, view)
    if revision != info['revision']:
        raise ResourceConflict('annotation_stale', 'Podklad se změnil. Otevři Marker znovu.')
    bounds = info['bounds']
    crop = (math.floor(bounds[0]), math.floor(bounds[1]), math.ceil(bounds[2]), math.ceil(bounds[3]))
    result = (visibility_preview.render_view(root, page, window, view, max_size=1200)
              if view is not None else render_preview(root, path, before, crop=crop, max_size=1200))
    if context(root, page, window, view)[2]['revision'] != revision:
        raise ResourceConflict('annotation_stale', 'Podklad se změnil. Otevři Marker znovu.')
    return result
