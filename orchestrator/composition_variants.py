"""Style-specific composition versions and explicit activation in page XML."""
import copy
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from PIL import Image
from render import xml
from render import assets
from render.composition import STYLES, select_path


def catalog(root, doc, identifier):
    root = Path(root).resolve()
    panel = doc.find(f"windows/window[@id='{identifier}']")
    output = panel.find('generation').get('output') if panel.find('generation') is not None else None
    layers = [n for n in doc.findall('render/layer') if n.get('window') == identifier]
    result = []
    for style in STYLES:
        preferred = select_path(output, style).removeprefix('/my-red-star/') if output else None
        paths = set()
        if preferred:
            directory = xml.confined(root, preferred).parent
            paths.update(p for p in assets.paths(root, directory.relative_to(root).as_posix()+'/*.png')
                         if re.fullmatch(re.escape(identifier) + r'(?:[-_].*)?\.png', p.name, re.IGNORECASE))
        for layer in layers:
            source = layer.get('image', '')
            if source.startswith(f'03_composition/{style}/'):
                paths.add(xml.confined(root, source))
        items = []
        for path in sorted(paths):
            if not assets.resolve(root, path).is_file() or path.is_symlink() or path.resolve() != path:
                continue
            source = path.relative_to(root).as_posix()
            matches = [n for n in layers if n.get('image') == source and n.get('description') != 'true']
            active = [n for n in matches if n.get('disabled') != 'true']
            node = (active or matches or [None])[-1]
            items.append({'image': source, 'name': path.name, 'style': style,
                          'key': node.get('key') if node is not None else 'composition:' + source,
                          'layer_key': node.get('key') if node is not None else None,
                          'active': bool(active)})
        selected = panel.find(f"generation/composition/selected[@style='{style}']")
        chosen = selected.get('source', '').removeprefix('/my-red-star/') if selected is not None else None
        current = next((v for v in reversed(items) if v['active']), None)
        current = current or next((v for v in items if v['image'] == chosen), None)
        current = current or next((v for v in items if v['image'] == preferred), None)
        current = current or (items[-1] if items else None)
        result.append({'style': style, 'current': current['image'] if current else None, 'items': items})
    return result


def find(root, doc, identifier, source):
    item = next((v for group in catalog(root, doc, identifier) for v in group['items'] if v['image'] == source), None)
    if item is None:
        raise ValueError('Obrázek nepatří mezi kompozice tohoto okna.')
    return item


def authored_source(doc, identifier):
    """The painted XML composition, or its explicit saved output in Layers mode.

    File discovery is only a catalogue for explicit authoring choices. Adding a
    PNG, changing its style or its filename must never change this selection.
    """
    from render.lazura_source import is_wash
    active = [n for n in doc.findall('render/layer') if n.get('window') == identifier
              and n.get('image', '').startswith('03_composition/') and not is_wash(n)
              and n.get('description') != 'true' and n.get('disabled') != 'true']
    if active:
        return active[-1].get('image')
    generation = doc.find(f"windows/window[@id='{identifier}']/generation")
    output = generation.get('output', '').removeprefix('/my-red-star/') if generation is not None else ''
    return output if any(output.startswith(f'03_composition/{style}/') for style in STYLES) else None


def activate(root, page, window, body):
    if not isinstance(body, dict) or set(body) != {'revision', 'image'}:
        raise ValueError('Zadej revision a image vybrané kompozice.')
    from .window_render import edit
    return {**edit(root, page, window, {**body, 'mode': 'composition'}), 'status': 'activated'}


def select(root, doc, identifier, source):
    """Prepare a composition selection in memory, including the Layers return state."""
    from .window_render import mode, managed, remember_layers
    item = find(root, doc, identifier, source)
    previous = authored_source(doc, identifier)
    if mode(doc, identifier) == 'layers':
        remember_layers(doc, identifier)
    panel = doc.find(f"windows/window[@id='{identifier}']")
    render = doc.find('render')
    target = next((n for n in render if n.get('key') == item['layer_key']), None)
    if target is None:
        geometry = panel.find('geometry')
        size, position = geometry.find('size'), geometry.find('position')
        with Image.open(assets.resolve(root, item['image'])) as source_image:
            width, height = source_image.size
        scale = max(float(size.get('width')) / width, float(size.get('height')) / height)
        key = Path(item['image']).stem + '-composition'
        used = {n.get('key') for n in render} | {n.get('id') for n in render}
        while key in used:
            key += '-new'
        target = ET.Element('layer', key=key, id=key, window=identifier, image=item['image'],
                            anchor='top_left', x=position.get('x'), y=position.get('y'), scale=str(scale),
                            layersDisabled='true')
        ET.SubElement(target, 'nativeSize', width=str(width), height=str(height))
        for tag in ('clip', 'clipPolygon'):
            if geometry.find(tag) is not None:
                target.append(copy.deepcopy(geometry.find(tag)))
        frame = next((n for n in render if n.get('window') == identifier and n.get('image', '').startswith('04_objects/frames/')), None)
        render.insert(list(render).index(frame) if frame is not None else len(render), target)
    for layer in managed(doc, identifier):
        layer.set('disabled', 'false' if layer is target else 'true')
    composition = panel.find('generation/composition')
    if composition is None:
        raise ValueError('Okno nemá zadání kompozice.')
    for selected_source in dict.fromkeys(p for p in (previous, item['image']) if p):
        style = selected_source.split('/')[1]
        selected = composition.find(f"selected[@style='{style}']")
        if selected is None:
            selected = ET.SubElement(composition, 'selected', style=style)
        selected.set('source', '/my-red-star/' + selected_source)
    panel.find('generation').set('output', '/my-red-star/' + item['image'])
    from render.quality import update_page
    update_page(doc, root, only=[item['image']])
    return target
