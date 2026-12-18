"""Persist explicit visibility choices without publishing placement drafts."""
from pathlib import Path

from render import xml
from render.edit import save_page
from render.lazura_source import layers_hash, composition_hash, current_composition, is_wash
from . import planning, visibility_preview
from .composition import render_preview, atomic_bytes
from .layer_editor import load, revision
from .window_render import mode, remember_layers


def save(root, page, window, body, *, style=None):
    if not isinstance(body, dict) or set(body) != {'revision', 'source_mode', 'visibility'}:
        raise ValueError('Zadej revizi, režim a viditelnost vrstev.')
    flags = body['visibility']
    if not isinstance(flags, dict) or not flags or len(flags) > 128:
        raise ValueError('Vyber 1–128 vrstev.')
    root = Path(root).resolve()
    identifier = f'P{page}W{window}'
    selected_mode = body['source_mode']
    with planning.locked(root):
        state = visibility_preview.state(root, page, window, selected_mode,style)
        if body['revision'] != state['revision']:
            raise planning.ResourceConflict('page_changed', 'Stránka nebo obrázek se změnily. Obnov vrstvy.', [page])
        path, before, doc = load(root, page, window)
        if mode(doc, identifier) != selected_mode:
            if style is None:
                raise planning.ResourceConflict('page_changed', 'Změnil se režim okna. Obnov vrstvy.', [page])
            from .window_render import managed
            from .window_styles import accepts
            for node in managed(doc,identifier):
                if accepts(node,style):node.set('disabled',node.get('layersDisabled','true'))
        allowed = {p['key'] for p in state['passes'] if p['controlled'] and p['available']}
        if set(flags) - allowed or any(type(value) is not bool for value in flags.values()):
            raise ValueError('Vyber dostupné vrstvy tohoto okna a režimu.')
        # Preview planning may reset an absent draft in memory. Save only changes
        # to the real canonical document, never those preview-only adjustments.
        doc.find(f"windows/window[@id='{identifier}']").set('renderMode', selected_mode)
        nodes = {n.get('key'): n for n in doc.findall('render/layer') if n.get('window') == identifier}
        for key, enabled in flags.items():
            nodes[key].set('disabled', str(not enabled).lower())
        if selected_mode == 'layers':
            if style is None:remember_layers(doc, identifier)
            else:
                from .window_styles import accepts
                from .window_render import managed
                for node in managed(doc,identifier):
                    if accepts(node,style):node.set('layersDisabled',node.get('disabled','false'))
        for key, enabled in flags.items():
            node = nodes[key]
            if enabled and node.get('lazuraSourceMode'):
                current = (layers_hash(root, doc, identifier, allow_empty=True) if selected_mode == 'layers' else
                           composition_hash(root, doc, identifier, current_composition(doc, identifier)))
                # Preserve generation provenance. This is deliberate reuse for
                # exactly this saved stack, not a claim of fresh generation.
                if current != node.get('lazuraSourceHash'):
                    node.set('lazuraAcceptedSourceHash', current)
                else:
                    node.attrib.pop('lazuraAcceptedSourceHash', None)
        if selected_mode == 'composition' and any(is_wash(n) and n.get('disabled') != 'true' for n in nodes.values()):
            source = current_composition(doc, identifier)
            for node in nodes.values():
                if node.get('image') == source and not is_wash(node):
                    node.set('blendMode', 'multiply')
        proposed = xml.serialize_preserving_snapshots(doc,before).encode()
        png = render_preview(root, path, proposed)
        # Detect external PNG edits while rendering, as well as XML edits.
        if visibility_preview.state(root, page, window, selected_mode,style)['revision'] != state['revision']:
            raise planning.ResourceConflict('page_changed', 'Podklad se během ukládání změnil. Obnov vrstvy.', [page])
        output = root/'06_print'/f'page{page}.png'
        if output.parent.is_symlink() or output.is_symlink():
            raise ValueError('Tiskový výstup nesmí být symbolický odkaz.')
        save_page(root, path, proposed, before=before)
        try:
            atomic_bytes(output, png)
        except Exception:
            if path.read_bytes() == proposed:
                atomic_bytes(path, before)
            raise
        result = visibility_preview.state(root, page, window, selected_mode,style)
        result['page_revision'] = revision(proposed)
        return result
