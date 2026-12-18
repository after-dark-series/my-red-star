"""Edit the single authoritative window description, never PNG history."""
from pathlib import Path
import xml.etree.ElementTree as ET

from render import xml
from render.edit import save_page, signature
from render.scene_description import text, simplify
from . import planning, window_xml
from .layer_editor import revision


def read(root, page, window):
    _, before, _, node = window_xml.load(root, page, window)
    if node is None:
        raise FileNotFoundError('Okno neexistuje.')
    return state(before, node)


def state(data, node, status=None):
    return {'revision': revision(data), 'text': text(node),
            **({'status': status} if status else {})}


def write(root, page, window, body):
    if (not isinstance(body, dict) or set(body) != {'revision', 'text'}
            or not isinstance(body['text'], str) or not body['text'].strip()):
        raise ValueError('Zadej aktuální revision a neprázdný popis okna.')
    root = Path(root).resolve()
    with planning.locked(root):
        path, before, doc, node = window_xml.load(root, page, window)
        if body['revision'] != revision(before):
            raise planning.ResourceConflict('revision_conflict', 'Stránka se změnila. Načti aktuální návrh.')
        if node is None:
            raise FileNotFoundError('Okno neexistuje.')
        old = signature(node)
        simplify(node, body['text'])
        from .window_render import restore_description
        restored = restore_description(root, doc, f'P{page}W{window}')
        if old == signature(node) and not restored:
            return state(before, node, 'unchanged')
        proposed = xml.serialize_preserving_snapshots(doc,before)
        try:
            xml.parse(proposed)
        except ET.ParseError:
            raise ValueError('Popis okna obsahuje znaky nepovolené v XML.') from None
        window_xml.parse_window(root, window_xml.window_text(node), f'P{page}W{window}')
        save_page(root, path, proposed, before=before)
        return state(proposed.encode(), node, 'updated')
