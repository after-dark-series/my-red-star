"""Deterministically edit XML scene membership and attributes; never generate images."""
import tempfile
import re
from pathlib import Path
import xml.etree.ElementTree as ET
from PIL import Image, UnidentifiedImageError
from render import xml
from render.composition import OBJECT_STYLES
from .service import integer
from . import planning, images


def panel(root, page, window):
    page, window = integer(page, 'page'), integer(window, 'window')
    path = xml.confined(root, f'02_pages/page{page}.xml')
    if not path.is_file():
        raise FileNotFoundError('Stránka neexistuje.')
    document = xml.read(path)
    node = document.find(f"windows/window[@id='P{page}W{window}']")
    if node is None:
        raise FileNotFoundError('Okno neexistuje.')
    # Use the same strict XML adapter as the generation pipeline.
    xml.window_manifest(node)
    return node


def asset(root, source, *, composition=False):
    if not source.startswith('/my-red-star/'):
        raise ValueError('Obrázek musí mít cestu /my-red-star/… v XML.')
    relative = source.removeprefix('/my-red-star/')
    path = xml.confined(root, relative)
    allowed = ('03_composition/',) if composition else ('04_objects/', '03_composition/')
    if not relative.startswith(allowed) or path.suffix.lower() != '.png':
        raise ValueError('Obrázek musí být PNG v 04_objects nebo 03_composition.')
    return path


def data(root, page, window):
    return scene_data(root, panel(root, page, window), page, window)


def reference_available(root, source):
    if not source:
        return False
    from render.assets import resolve
    if source.startswith('/my-red-star/00_draft/storyplot/'):
        # Retain old creation-board provenance without exposing it through the
        # current reference library. Confinement still rejects escaped paths.
        legacy = xml.confined(root, source.removeprefix('/my-red-star/'))
        if legacy.suffix.lower() == '.png':
            return False
    path = resolve(root, asset(root, source))
    if not path.is_file():
        return False
    try:
        with Image.open(path) as image:
            if image.format != 'PNG':
                return False
            image.verify()
        return True
    except (OSError, UnidentifiedImageError):
        return False


def scene_data(root, node, page, window):
    result = {'id': node.get('id'), 'page': page, 'window': window,
              'camera': {}, 'instructions': [], 'objects': []}
    camera = node.find('camera')
    if camera is not None:
        result['camera'] = dict(camera.attrib)
    from render.scene_description import text
    result['instructions'] = [text(node)] if text(node).strip() else []
    for obj in node.findall('scene/object'):
        item = dict(obj.attrib)
        if 'disabled' in item:
            item['disabled'] = xml.boolean(item['disabled'])
        for tag in ('description', 'appearance', 'crop'):
            child = obj.find(tag)
            if child is not None:
                item[tag] = child.text or ''
        box = obj.find('box')
        if box is not None:
            item['box'] = {k: xml.number(v) for k, v in box.attrib.items()}
        for tag in ('orientation', 'gaze'):
            child = obj.find(tag)
            if child is not None:
                item[tag] = dict(child.attrib)
        if obj.find('contacts') is not None:
            item['contacts'] = [dict(n.attrib) for n in obj.findall('contacts/contact')]
        if 'source' in item:
            item['source_available'] = reference_available(root, item['source'])
        result['objects'].append(item)
    return result


TEXT_FIELDS = {'description', 'appearance', 'crop'}
ATTRIBUTE_FIELDS = {'source', 'type'}
MAP_FIELDS = {
    'orientation': {'head', 'torso', 'shoulders', 'movement'},
    'gaze': {'target', 'targetPart', 'direction'},
    'box': {'x', 'y', 'width', 'height'},
}
CONTACT_FIELDS = {'part', 'target', 'targetPart', 'type'}


def text_value(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Textové parametry musí být neprázdné řetězce.')
    return value


def patches(body):
    if not isinstance(body, dict) or set(body) != {'objects'}:
        raise ValueError('Tělo musí obsahovat pouze pole objects.')
    values = body['objects']
    if not isinstance(values, list) or not values:
        raise ValueError('objects musí být neprázdný seznam.')
    seen = set()
    for item in values:
        if not isinstance(item, dict) or 'id' not in item:
            raise ValueError('Každá úprava musí obsahovat id objektu.')
        identifier = text_value(item['id'])
        if identifier in seen:
            raise ValueError(f'Duplicitní id: {identifier}.')
        seen.add(identifier)
        if set(item) - ({'id', 'contacts', 'disabled'} | TEXT_FIELDS | ATTRIBUTE_FIELDS | MAP_FIELDS.keys()):
            raise ValueError('Neznámý parametr objektu.')
        for key, value in item.items():
            if key == 'disabled':
                if type(value) is not bool:
                    raise ValueError('disabled musí být boolean.')
                continue
            if key == 'source' and value is None:
                continue
            if key in TEXT_FIELDS | ATTRIBUTE_FIELDS | {'id'}:
                text_value(value)
            elif key in MAP_FIELDS:
                if not isinstance(value, dict) or not value or set(value) - MAP_FIELDS[key]:
                    raise ValueError(f'Neplatná struktura {key}.')
                for member in value.values():
                    if key == 'box':
                        if type(member) not in (int, float):
                            raise ValueError('box obsahuje pouze čísla.')
                        xml.number(str(member))
                    else:
                        text_value(member)
            elif key == 'contacts':
                if not isinstance(value, list):
                    raise ValueError('contacts musí být seznam.')
                for contact in value:
                    if not isinstance(contact, dict) or set(contact) != CONTACT_FIELDS:
                        raise ValueError('Neplatná struktura kontaktu.')
                    for member in contact.values():
                        text_value(member)
    return values


def apply_patch(root, obj, patch):
    for key, value in patch.items():
        if key == 'id':
            continue
        if key == 'disabled':
            if value:
                obj.set('disabled', 'true')
            else:
                obj.attrib.pop('disabled', None)
            continue
        if key in ATTRIBUTE_FIELDS:
            if key == 'source':
                if value is None:
                    obj.attrib.pop('source', None)
                    continue
                from render.assets import resolve
                path = resolve(root, asset(root, value))
                if not path.is_file():
                    raise ValueError(f'Referenční obrázek neexistuje: {value}')
                try:
                    with Image.open(path) as image:
                        if image.format != 'PNG':
                            raise ValueError('Reference musí být PNG.')
                        image.verify()
                except (OSError, UnidentifiedImageError) as exc:
                    raise ValueError('Referenční PNG není čitelný.') from exc
            obj.set(key, value)
            continue
        node = obj.find(key)
        if node is None:
            node = ET.SubElement(obj, key)
        if key in TEXT_FIELDS:
            node.text = value
        elif key in MAP_FIELDS:
            # Merge attributes: changing head must preserve torso and movement.
            node.attrib.update({k: str(v) for k, v in value.items()})
        elif key == 'contacts' and [dict(c.attrib) for c in node] != value:
            node[:] = [ET.Element('contact', **contact) for contact in value]


def require_subject(root, object_id):
    if not isinstance(object_id, str) or not re.fullmatch(r'[a-z][a-z0-9-]*', object_id):
        raise ValueError('ID musí přesně odpovídat názvu složky v 04_objects.')
    subject = xml.confined(root, '04_objects/' + object_id)
    if not subject.is_dir():
        raise FileNotFoundError(f'Katalogový objekt {object_id} neexistuje v 04_objects.')


def read_object(root, page, window, object_id):
    require_subject(root, object_id)
    scene = data(root, page, window)
    matches = [obj for obj in scene['objects'] if obj['id'] == object_id]
    if not matches:
        raise FileNotFoundError(f'Objekt {object_id} neexistuje.')
    if len(matches) != 1:
        raise ValueError('XML obsahuje duplicitní ID objektu.')
    obj = matches[0]
    result = {'description': obj.get('description', '')}
    if obj.get('source'):
        prefix = f'/my-red-star/04_objects/{object_id}/'
        parts = obj['source'].removeprefix(prefix).split('/')
        if not obj['source'].startswith(prefix) or len(parts) != 2:
            raise ValueError('Reference nemá tvar 04_objects/<id>/<type>/<name>; uprav source přes PATCH.')
        reference = {'type': parts[0], 'name': parts[1]}
        reference_source(root, object_id, reference)
        result['reference'] = reference
    return result


def creation_fields(root, object_id, body):
    """Resolve a catalog-relative reference; callers cannot supply arbitrary paths."""
    if set(body) & {'source', 'id', 'type'}:
        raise ValueError('ID určuje URL; referenci zadej jako reference s type a name.')
    if not body.get('description'):
        raise ValueError('Přidání vyžaduje description.')
    if 'reference' not in body:
        return dict(body)
    return {**{k: v for k, v in body.items() if k != 'reference'},
            'source': reference_source(root, object_id, body['reference'])}


def reference_source(root, object_id, reference):
    """Resolve the same compact reference for POST, PATCH and GET."""
    require_subject(root, object_id)
    if not isinstance(reference, dict) or set(reference) != {'type', 'name'}:
        raise ValueError('reference musí obsahovat právě type a name.')
    style, name = reference['type'], reference['name']
    if not isinstance(style, str) or not re.fullmatch(r'[a-z][a-z0-9-]*', style):
        raise ValueError('reference.type musí být název složky stylu, například watercolor.')
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*\.png', name):
        raise ValueError('reference.name musí být název PNG souboru bez cesty.')
    relative = f'04_objects/{object_id}/{style}/{name}'
    path = xml.confined(root, relative)
    if not path.is_relative_to(xml.confined(root, f'04_objects/{object_id}')):
        raise ValueError('Reference musí patřit do složky zadaného objektu.')
    return '/my-red-star/' + relative


def default_box(node):
    """Window-local visible bounds; no pose inference or renderer movement."""
    geometry_node = node.find('geometry')
    if geometry_node is None:
        raise ValueError('Okno nemá geometrii pro umístění objektu.')
    geometry = xml.read_geometry(geometry_node)
    geometry.setdefault('Anchor', 'top_left')
    try:
        width, height, position, clip, polygon, feather = images.validate_window(node.get('id'), geometry)
    except images.AppError as exc:
        raise ValueError(str(exc)) from None
    local_clip, local_polygon = images.local_visible_area(
        position=position, clip=clip, clip_polygon=polygon)
    x0, y0, x1, y1 = local_clip
    if local_polygon:
        x0, y0 = max(x0, min(p[0] for p in local_polygon)), max(y0, min(p[1] for p in local_polygon))
        x1, y1 = min(x1, max(p[0] for p in local_polygon)), min(y1, max(p[1] for p in local_polygon))
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(width, x1), min(height, y1)
    if x1 <= x0 or y1 <= y0:
        raise ValueError('Okno nemá viditelnou oblast pro nový objekt.')
    return dict(x=x0, y=y0, width=x1-x0, height=y1-y0)


def add_member(root, node, object_id, body):
    if not body.get('description'):
        raise ValueError('Přidání vyžaduje description.')
    scene = node.find('scene')
    if scene is None:
        scene = ET.SubElement(node, 'scene')
    obj = ET.SubElement(scene, 'object', id=object_id)
    apply_patch(root, obj, {**body, 'box': {**default_box(node), **body.get('box', {})}})
    # Extend an existing extraction plan without changing authored groups.
    plan = node.find('generation/decomposition')
    if plan is not None:
        identifier = node.get('id')
        style = Path(body.get('source', '')).parent.name
        if style not in OBJECT_STYLES:
            style = 'storyboard'
        occupied = {n.get('output') for n in plan.findall('layer')}
        occupied.update(n.get('source') for n in scene.findall('object'))
        ids = {n.get('id') for n in plan.findall('layer')}
        index = 1
        while True:
            suffix = '' if index == 1 else f'-{index:02d}'
            layer_id = f'{identifier.lower()}-{object_id}{suffix}'
            output = f'/my-red-star/04_objects/{object_id}/{style}/{identifier.lower()}-{object_id}{suffix}.png'
            from render.assets import resolve
            if output not in occupied and layer_id not in ids and not resolve(root,asset(root, output)).exists():
                break
            index += 1
        layer = ET.SubElement(plan, 'layer', id=layer_id, output=output)
        ET.SubElement(layer, 'member', ref=object_id)
        ET.SubElement(layer, 'instruction').text = (
            f'Extract only {object_id}; preserve its position and geometry on the full composition canvas.')


def remove_member(node, obj):
    identifier = obj.get('id')
    node.find('scene').remove(obj)
    for other in node.findall('scene/object'):
        gaze = other.find('gaze')
        if gaze is not None and gaze.get('target') == identifier:
            other.remove(gaze)
        contacts = other.find('contacts')
        if contacts is not None:
            for contact in list(contacts):
                if contact.get('target') == identifier:
                    contacts.remove(contact)
    plan = node.find('generation/decomposition')
    if plan is not None:
        for layer in list(plan.findall('layer')):
            for member in list(layer.findall('member')):
                if member.get('ref') == identifier:
                    layer.remove(member)
            if not layer.findall('member'):
                plan.remove(layer)


def update(root, page, window, object_id, body, *, action='update'):
    integer(page, 'page'); integer(window, 'window')
    if action == 'add':
        require_subject(root, object_id)
    else:
        text_value(object_id)
    if not isinstance(body, dict) or 'objects' in body:
        raise ValueError('Tělo obsahuje přímo parametry jednoho objektu, bez seznamu objects.')
    if 'id' in body and body['id'] != object_id:
        raise ValueError('ID v těle musí odpovídat ID v URL.')
    if action not in {'update', 'add', 'remove'}:
        raise ValueError('Neznámá operace.')
    if action == 'remove' and set(body) - {'id'}:
        raise ValueError('Odstranění přijímá jen prázdné tělo nebo id.')
    if action == 'add':
        body = creation_fields(root, object_id, body)
    elif action == 'update' and 'reference' in body:
        if 'source' in body:
            raise ValueError('Zadej buď reference, nebo source, ne obojí.')
        body = {**{k: v for k, v in body.items() if k != 'reference'},
                'source': reference_source(root, object_id, body['reference'])}
    edits = patches({'objects': [{**body, 'id': object_id}]})
    with planning.locked(root):
        path = xml.confined(root, f'02_pages/page{page}.xml')
        if not path.is_file():
            raise FileNotFoundError('Stránka neexistuje.')
        before = path.read_bytes()
        document = xml.parse(before)
        identifier = f'P{page}W{window}'
        node = xml.page_windows(document).get(identifier)
        if node is None:
            raise FileNotFoundError('Okno neexistuje.')
        objects = node.findall('scene/object')
        by_id = {obj.get('id'): obj for obj in objects}
        if len(by_id) != len(objects) or None in by_id:
            raise ValueError('XML obsahuje chybějící nebo duplicitní ID objektu.')
        original = ET.tostring(node)
        if action == 'add':
            if object_id in by_id:
                if 'source' not in body or reference_available(root, by_id[object_id].get('source')):
                    raise planning.ResourceConflict('object_exists', 'Objekt už v okně existuje; úpravy ukládej přes PATCH. POST může doplnit chybějící referenci.', [page])
                # Fill a planned scene member; keep its authored placement and grouping.
                apply_patch(root, by_id[object_id], edits[0])
            else:
                add_member(root, node, object_id, edits[0])
        else:
            if object_id not in by_id:
                raise FileNotFoundError(f'Objekt {object_id} neexistuje.')
            if action == 'remove':
                remove_member(node, by_id[object_id])
            else:
                apply_patch(root, by_id[object_id], edits[0])
        names = {obj.get('id') for obj in node.findall('scene/object')}
        manifest = xml.window_manifest(node)[identifier]
        try:
            for index, obj in enumerate(manifest.get('Objects', [])):
                images.validate_interactions(obj, names, identifier)
                if 'Box' in obj:
                    images.validate_box(identifier, index, obj['Box'])
        except images.AppError as exc:
            raise ValueError(str(exc)) from None
        changed = ET.tostring(node) != original
        result = {'status': {'add': 'added', 'remove': 'removed', 'update': 'updated'}[action]
                  if changed else 'unchanged', 'page': page, 'window': window}
        result['object'] = ({'id': object_id} if action == 'remove' else
                            next(obj for obj in scene_data(root, node, page, window)['objects']
                                 if obj['id'] == object_id))
        if changed:
            proposed = xml.serialize(document).encode('utf-8')
            # Reject malformed XML (including JSON strings with XML control characters).
            try:
                xml.page_windows(xml.parse(proposed))
            except ET.ParseError as exc:
                raise ValueError('Text obsahuje znaky nepovolené v XML.') from exc
            from render.edit import validate_page_change
            validate_page_change(root,path,proposed,before=before)
            if path.read_bytes() != before:
                raise planning.ResourceConflict('page_changed', 'Stránka se mezitím změnila.', [page])
            directory = root/'cache/orchestrator/object-edits'
            directory.mkdir(parents=True, exist_ok=True)
            audit = Path(tempfile.mkdtemp(prefix=identifier+'-', dir=directory))
            planning.atomic(audit/'before.xml', before)
            planning.atomic(audit/'proposed.xml', proposed)
            if path.read_bytes() != before:
                raise planning.ResourceConflict('page_changed', 'Stránka se mezitím změnila.', [page])
            planning.atomic(path, proposed)
            result['audit'] = str(audit.relative_to(root))
        return result
