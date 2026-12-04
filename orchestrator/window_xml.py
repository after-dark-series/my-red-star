"""CRUD of one embedded window; only the canonical page XML is written."""
from pathlib import Path
import copy
import xml.etree.ElementTree as ET

from render import xml
from render.edit import save_page, signature
from . import planning, images
from .layer_editor import revision
from .window_objects import asset


def window_text(node):
    node = copy.deepcopy(node)
    node.tail = None
    return xml.serialize(node)


def load(root, page, window):
    if type(page) is not int or not 0 <= page <= 100000 or type(window) is not int or not 1 <= window <= 100000:
        raise ValueError('Neplatná stránka nebo okno.')
    path = xml.confined(root, f'02_pages/page{page}.xml')
    before = path.read_bytes()
    document = xml.parse(before)
    windows = xml.page_windows(document)
    return path, before, document, windows.get(f'P{page}W{window}')


def read(root, page, window):
    _, before, _, node = load(root, page, window)
    if node is None:
        raise FileNotFoundError('Okno neexistuje.')
    return {'xml': window_text(node), 'revision': revision(before)}


def parse_window(root, text, identifier):
    if not isinstance(text, str) or not text.strip():
        raise ValueError('xml musí obsahovat jeden element window.')
    try:
        node = xml.parse(text)
        if node.tag != 'window' or node.get('id') != identifier:
            raise ValueError('XML musí obsahovat jedno window s ID odpovídajícím URL.')
        if node.find('render') is not None:
            raise ValueError('Renderové vrstvy patří stránce; použij API layers.')
        manifest = xml.window_manifest(node)[identifier]
        if 'Camera' in manifest:
            images.validate_camera(manifest['Camera'], f'{identifier}.Camera')
        if 'Window' not in manifest:
            raise ValueError('Okno musí obsahovat geometry.')
        images.validate_window(identifier, {'Anchor': 'top_left', **manifest['Window']})
        objects = manifest.get('Objects', [])
        names = [obj.get('Name') for obj in objects]
        if any(not name or not name.strip() for name in names) or len(set(names)) != len(names):
            raise ValueError('Objekty musí mít neprázdná unikátní ID.')
        for index, obj in enumerate(objects):
            images.validate_interactions(obj, set(names), identifier)
            if 'Box' in obj:
                images.validate_box(identifier, index, obj['Box'])
        for member in node.findall('generation/decomposition/layer/member'):
            if member.get('ref') not in names:
                raise ValueError('Dekompozice odkazuje na neexistující objekt.')
        for child in node.iter():
            for field in ('source', 'output'):
                if child.get(field) is not None:
                    asset(root, child.get(field))
    except (ET.ParseError, KeyError, images.AppError) as exc:
        raise ValueError(f'Neplatné XML okna: {exc}') from None
    return node


def write(root, page, window, body, *, action):
    root = Path(root).resolve()
    required = {'xml'} if action == 'create' else {'revision', 'xml'} if action == 'update' else {'revision'}
    if not isinstance(body, dict) or set(body) != required:
        raise ValueError('Nesprávná pole požadavku XML okna.')
    with planning.locked(root):
        path, before, document, old = load(root, page, window)
        if 'revision' in body and body['revision'] != revision(before):
            raise planning.ResourceConflict('revision_conflict', 'Stránka se změnila. Načti znovu XML okna.')
        if action == 'create' and old is not None:
            raise planning.ResourceConflict('window_exists', 'Okno již existuje; použij PUT.')
        if action != 'create' and old is None:
            raise FileNotFoundError('Okno neexistuje.')
        group = document.find('windows')
        removed = []
        if action == 'delete':
            group.remove(old)
            for layer in list(document.find('render')):
                if layer.get('window') == f'P{page}W{window}':
                    removed.append(layer.get('key'))
                    document.find('render').remove(layer)
        else:
            node = parse_window(root, body['xml'], f'P{page}W{window}')
            if old is not None:
                # Whole-window edits may omit application history, but cannot
                # silently erase or rewrite the inputs of an existing PNG.
                for snapshot in old.findall('generation/composition/snapshot'):
                    identity = (snapshot.get('source'), snapshot.get('sha256'))
                    current = next((s for s in node.findall('generation/composition/snapshot')
                                    if (s.get('source'), s.get('sha256')) == identity), None)
                    if current is not None and signature(current) != signature(snapshot):
                        raise ValueError('Záznam vstupů existující kompozice nelze přepsat úpravou scény.')
                    if current is None:
                        composition = node.find('generation/composition')
                        if composition is None:
                            generation = node.find('generation')
                            if generation is None: generation = ET.SubElement(node, 'generation')
                            composition = ET.SubElement(generation, 'composition')
                        composition.append(copy.deepcopy(snapshot))
            if old is not None and signature(old) == signature(node):
                return {'status': 'unchanged', 'xml': window_text(old), 'revision': revision(before)}
            if old is None:
                group.append(node)
            else:
                index = list(group).index(old)
                group.remove(old)
                group.insert(index, node)
        proposed = xml.serialize(document).encode('utf-8')
        save_page(root, path, proposed, before=before)
        result = {'status': {'create': 'created', 'update': 'updated', 'delete': 'deleted'}[action],
                  'revision': revision(proposed)}
        if action == 'delete':
            result['removed_layer_keys'] = removed
        else:
            result['xml'] = window_text(node)
        return result
