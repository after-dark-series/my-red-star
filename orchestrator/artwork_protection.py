"""Explicit, revision-checked lock/unlock of an existing illustrated window."""
from pathlib import Path
from render import xml, protection
from render.edit import save_page
from . import planning
from .layer_editor import load, revision


def state(root, page, window):
    _, raw, doc = load(root, page, window)
    node = doc.find(f"windows/window[@id='P{page}W{window}']")
    return {'revision': revision(raw), 'protected': protection.locked(node),
            'protected_assets': len(protection.manifest(node))}


def set_protected(root, page, window, body):
    if (not isinstance(body, dict) or set(body) != {'revision', 'protected'}
            or not isinstance(body['revision'], str) or type(body['protected']) is not bool):
        raise ValueError('Zadej revision a protected jako true nebo false.')
    root = Path(root).resolve()
    with planning.locked(root):
        path, raw, doc = load(root, page, window)
        if body['revision'] != revision(raw):
            raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov okno.', [page])
        identifier = f'P{page}W{window}'
        node = doc.find(f"windows/window[@id='{identifier}']")
        if protection.locked(node) == body['protected']:
            return state(root, page, window)
        if body['protected']:
            protection.capture(root, doc, identifier)
        else:
            node.attrib.pop('protected', None)
            for record in node.findall('protection'):
                node.remove(record)
        save_page(root, path, xml.serialize_preserving_snapshots(doc, raw), before=raw,
                  sync_assets=False, unprotect_window=identifier if not body['protected'] else None)
    return state(root, page, window)
