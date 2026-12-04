"""Composition inputs are scene source links, independent of rendered layers."""
from pathlib import Path

from render import xml
from render.edit import save_page
from . import planning
from .layer_editor import load, revision, scene_references


def items(root, doc, identifier):
    grouped = {}
    for ref in scene_references(root, doc, identifier):
        if ref['image'] not in grouped:
            grouped[ref['image']] = {k: ref[k] for k in ('key', 'name', 'image')}
            grouped[ref['image']]['objects'] = []
        grouped[ref['image']]['objects'].append(ref['name'])
    for node in doc.findall(f"windows/window[@id='{identifier}']/generation/composition/reference"):
        image = node.get('source').removeprefix('/my-red-star/')
        if image not in grouped:
            grouped[image] = {'key':'reference:'+image, 'name':Path(image).stem,
                              'image':image, 'objects':[]}
    return list(grouped.values())


def add(root, page, window, body):
    if not isinstance(body, dict) or set(body) != {'revision', 'image'}:
        raise ValueError('Zadej revision a obrázek z Objects.')
    from .object_library import confined
    root = Path(root).resolve()
    confined(root, body['image'], image=True)
    with planning.locked(root):
        path, before, doc = load(root, page, window)
        if revision(before) != body['revision']:
            raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov reference.', [page])
        identifier = f'P{page}W{window}'
        if body['image'] in {r['image'] for r in items(root, doc, identifier)}:
            return {'status':'present', 'revision':revision(before)}
        group = doc.find(f"windows/window[@id='{identifier}']/generation/composition")
        if group is None:
            raise ValueError('Okno nemá zadání kompozice.')
        import xml.etree.ElementTree as ET
        ET.SubElement(group, 'reference', source='/my-red-star/'+body['image'])
        proposed = xml.serialize(doc).encode()
        save_page(root, path, proposed, before=before)
        return {'status':'added', 'revision':revision(proposed)}


def state(root, page, window, style=None):
    from .composition_variants import catalog
    from .composition_jobs import list_jobs
    from render.composition import validate_style
    root = Path(root).resolve()
    _, before, doc = load(root, page, window)
    if style is not None:
        validate_style(style)
    identifier = f'P{page}W{window}'
    variants = catalog(root, doc, identifier)
    return {'revision': revision(before), 'references': items(root, doc, identifier),
            'variants': variants, 'jobs': list_jobs(root, page, window, variants)}


def remove(root, page, window, key, expected_revision):
    """Remove this input's XML links, never its objects, render instances or PNG."""
    root = Path(root).resolve()
    with planning.locked(root):
        path, before, doc = load(root, page, window)
        if revision(before) != expected_revision:
            raise planning.ResourceConflict('page_changed',
                'Stránka se mezitím změnila. Obnov ji před odebráním reference.', [page])
        identifier = f'P{page}W{window}'
        reference = next((r for r in items(root, doc, identifier) if r['key'] == key), None)
        if reference is None:
            raise FileNotFoundError('Reference tohoto okna neexistuje.')
        removed = []
        for obj in doc.findall(f"windows/window[@id='{identifier}']/scene/object"):
            if obj.get('source', '').removeprefix('/my-red-star/') == reference['image']:
                del obj.attrib['source']
                removed.append(obj.get('id'))
        group = doc.find(f"windows/window[@id='{identifier}']/generation/composition")
        for node in list(group) if group is not None else []:
            if node.tag == 'reference' and node.get('source', '').removeprefix('/my-red-star/') == reference['image']:
                group.remove(node)
        save_page(root, path, xml.serialize(doc).encode(), before=before)
        return {'status': 'removed', 'image': reference['image'], 'objects': removed,
                'revision': revision(path.read_bytes())}
