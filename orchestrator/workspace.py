"""Read models for the author workspace; canonical content stays in page XML.

This module never generates, activates or writes artwork. Actions use the same
planning/composition services as other API clients.
"""
from collections import Counter
from pathlib import Path
import re

from render import xml
from render.composition import STYLES, select_path, path_style
from .window_objects import scene_data, asset
from .composition import check_creation
from .planning import ResourceConflict


def document(root, number):
    if type(number) is not int or not 0 <= number <= 100000:
        raise ValueError('Neplatné číslo stránky.')
    path = xml.confined(root, f'02_pages/page{number}.xml')
    if not path.is_file():
        raise FileNotFoundError('Stránka neexistuje.')
    page = xml.read(path)
    xml.page_windows(page)
    return page


def pages(root):
    result = []
    for path in (Path(root) / '02_pages').glob('page*.xml'):
        match = re.fullmatch(r'page(\d+)\.xml', path.name)
        if not match:
            continue
        number = int(match[1])
        page = document(root, number)
        result.append({'number': number, 'through': int(page.get('throughPage', number)),
                       'windows': len(page.findall('windows/window'))})
    return sorted(result, key=lambda item: item['number'])


def window_shape(node):
    from .images import validate_window, AppError
    geometry = xml.read_geometry(node.find('geometry'))
    geometry.setdefault('Anchor', 'top_left')
    try:
        _, _, _, clip, polygon, _ = validate_window(node.get('id'), geometry)
    except AppError as exc:
        raise ValueError(str(exc)) from None
    x0, y0, x1, y1 = clip
    return {'bounds': list(clip), 'points': polygon or [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]}


def window_lettering(window):
    """Live lettering only; historical composition snapshots are not preview text."""
    result = []
    generation = window.find('generation')
    if generation is None:
        return result
    for group in generation:
        tag = {'labels': 'label', 'bubbles': 'bubble'}.get(group.tag)
        if tag is None:
            continue
        for node in group.findall(tag):
            text = node.findtext('text', '')
            if text.strip():
                result.append({'kind': tag, 'text': text,
                               **{key: node.get(key, '') for key in ('placement', 'speaker', 'tail')}})
    return result


def lettering_overlay(page, identifier, items):
    """Native lettering owns its visibility; do not add a preview copy."""
    rendered = Counter(' '.join(node.findtext('text', '').split())
                       for node in page.findall('render/layer')
                       if node.get('window') == identifier and node.get('group') == 'lettering'
                       and node.find('text') is not None)
    result = []
    for item in items:
        key = ' '.join(item['text'].split())
        if rendered[key]:
            rendered[key] -= 1
        else:
            result.append(item)
    return result


def page(root, number, *, page_items=None):
    from .window_render import mode
    doc = document(root, number)
    windows = []
    for node in doc.findall('windows/window'):
        identifier = node.get('id')
        match = re.fullmatch(rf'P{number}W(\d+)', identifier or '')
        if not match:
            raise ValueError('Okno má neplatné ID.')
        instructions = [n.text or '' for n in node.findall('generation/composition/instruction')]
        descriptions = [n.text or '' for n in node.findall('scene/object/description')]
        windows.append({'id': identifier, 'number': int(match[1]), **window_shape(node),
                        'render_mode': mode(doc, identifier),
                        'description': '\n'.join(instructions or descriptions),
                        'objects': len(node.findall('scene/object'))})
    return {'number': number, 'through': int(doc.get('throughPage', number)),
            'width': int(doc.get('width')), 'height': int(doc.get('height')),
            'story': doc.findtext('story', ''), 'windows': windows,
            'renderable': bool(len(doc.find('render'))),
            'pages': pages(root) if page_items is None else page_items}


def reader(root, number, *, spread=False):
    """Pair live pages from the authored start; keep authored spreads whole."""
    if not spread:
        return page(root, number)
    if type(number) is not int or not 0 <= number <= 100000:
        raise ValueError('Neplatné číslo stránky.')
    items = pages(root)
    owner = next((p for p in items if p['number'] <= number <= p['through']), None)
    if owner is None:
        raise FileNotFoundError('Stránka neexistuje.')
    start = 2
    layout_path = Path(root) / '02_pages/layout.xml'
    if layout_path.is_file():
        layout = xml.read(layout_path)
        xml.check(layout, ['version', 'firstSpread', 'targetWindowsPerPage', 'frame', 'approvedThroughPage'])
        if layout.tag != 'layout' or layout.get('version') != '1':
            raise ValueError('Neplatná pravidla rozvržení stránek.')
        value = layout.get('firstSpread', '2')
        if not re.fullmatch(r'[1-9][0-9]*', value):
            raise ValueError('První dvojstrana musí začínat kladným číslem stránky.')
        start = int(value)
    groups = {}
    for item in items:
        n = item['number']
        paired = n >= start and item['through'] == n
        first = n - (n - start) % 2 if paired else n
        group = groups.setdefault(first, {'number': n, 'first': first,
            'through': first + 1 if paired else item['through'], 'paired': paired,
            'items': []})
        group['items'].append(item)
    navigation = list(groups.values())
    position = next(i for i, g in enumerate(navigation) if owner in g['items'])
    current = navigation[position]
    sheets = [page(root, p['number'], page_items=items) for p in current['items']]
    if current['paired'] and len(sheets) == 1 and sheets[0]['through'] == sheets[0]['number']:
        sheets.insert(0 if sheets[0]['number'] != current['first'] else 1, None)
    info = next(p for p in sheets if p is not None and p['number'] == owner['number'])
    return {**info, 'reader_sheets': sheets, 'reader_first': current['first'],
            'reader_through': current['through'], 'reader_position': position,
            'reader_navigation': [{k: g[k] for k in ('number', 'first', 'through')} for g in navigation]}


def window(root, number, window_number):
    info = page(root, number)
    selected = next((w for w in info['windows'] if w['number'] == window_number), None)
    if selected is None:
        raise FileNotFoundError('Okno neexistuje.')
    doc = document(root, number)
    node = doc.find(f"windows/window[@id='{selected['id']}']")
    scene = scene_data(root, node, number, window_number)
    from .layer_editor import scene_references
    reference_keys = {r['name']: r['key'] for r in scene_references(root, doc, selected['id'])}
    for obj in scene['objects']:
        obj['thumbnail_key'] = reference_keys.get(obj['id'])
    generation = node.find('generation')
    output = generation.get('output') if generation is not None else None
    variants = []
    from .composition_variants import catalog
    versions = catalog(root, doc, selected['id'])
    for style in STYLES:
        current = next(g['current'] for g in versions if g['style'] == style)
        exists = current is not None
        reason = ''
        try:
            check_creation(root, number, window_number, style)
        except (ValueError, FileNotFoundError, ResourceConflict) as exc:
            reason = str(exc)
        if number == 0:
            reason = 'Náhled podkladů obálky.'
        variants.append({'style': style, 'exists': exists, 'blocked': bool(reason), 'reason': reason,
                         'source': '/my-red-star/' + current if current else None})
    text_items = window_lettering(node)
    return {**info, 'selected': selected, 'scene': scene, 'variants': variants, 'lettering': text_items,
            'lettering_overlay': lettering_overlay(doc, selected['id'], text_items),
            'default_style': path_style(output) if output else STYLES[0]}
