"""Remove one XML render instance, preserving PNGs, catalogs and scene references."""
from pathlib import Path
from render import xml
from render.edit import save_page, validate_page_change
from . import planning
from .composition import atomic_bytes, render_preview
from .layer_editor import artwork, load, revision, state


def delete(root, page, window, key, expected_revision):
    root = Path(root).resolve()
    with planning.locked(root):
        path, before, doc = load(root, page, window)
        if revision(before) != expected_revision:
            raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov vrstvy.', [page])
        identifier = f'P{page}W{window}'
        layer = next((n for n in doc.findall('render/layer')
                      if n.get('key') == key and n.get('window') == identifier), None)
        if layer is None or not artwork(layer):
            raise FileNotFoundError('Obrázková vrstva tohoto okna neexistuje.')
        source = layer.get('image')
        doc.find('render').remove(layer)
        if source.startswith('03_composition/'):
            from .window_render import restore_description
            restore_description(root, doc, identifier)
        proposed = xml.serialize(doc).encode()
        proof = render_preview(root, path, proposed)
        output = xml.confined(root, f'06_print/page{page}.png')
        if output != root/f'06_print/page{page}.png':
            raise ValueError('Tiskový výstup nesmí být symbolický odkaz.')
        save_page(root, path, proposed, before=before)
        try:
            atomic_bytes(output, proof)
        except Exception:
            if path.read_bytes() == proposed:
                validate_page_change(root, path, before, before=before)
                from .composition import atomic_bytes as restore_bytes
                restore_bytes(path, before)
            raise
        return {'status':'removed', 'deleted_key':key, 'retained_image':source,
                **state(root, page, window)}
