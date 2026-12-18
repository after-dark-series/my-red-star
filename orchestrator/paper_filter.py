"""Persist one book-wide paper switch without touching page XML or source PNGs."""
import hashlib
import json
from pathlib import Path

from render.paper import SOURCE, CONFIG, enabled
from . import planning


def get(root):
    path=Path(root)/CONFIG
    raw=path.read_bytes() if path.is_file() else b''
    return dict(revision=hashlib.sha256(raw).hexdigest(),enabled=enabled(root))


def save(root, body):
    if (type(body) is not dict or set(body) != {'revision','enabled'}
            or type(body['enabled']) is not bool):
        raise ValueError('Filtr vyžaduje revision a enabled (boolean).')
    with planning.locked(root):
        state=get(root)
        if body['revision'] != state['revision']:
            raise planning.ResourceConflict('stale_paper_filter','Nastavení filtru se změnilo. Načti je znovu.')
        if state['enabled'] != body['enabled']:
            data=(json.dumps(dict(version=1,enabled=body['enabled']),indent=2)+'\n').encode()
            planning.atomic(Path(root)/CONFIG,data)
        return get(root)
