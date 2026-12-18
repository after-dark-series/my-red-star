"""Read an existing window's layers in one medium; never synthesize replacements."""
from render.composition import STYLES, validate_style
from render.lazura_source import is_wash, is_legacy_wash


def accepts(node, style):
    if style is None:
        return True
    style=validate_style(style)
    source=node.get('image','')
    if (not source or source.startswith(('04_objects/frames/','05_masks/'))
            or node.get('group')=='lettering' or is_wash(node) or is_legacy_wash(node)):
        return True
    parts=source.split('/')
    medium=parts[2] if len(parts)>2 and parts[0]=='04_objects' else parts[1] if len(parts)>1 and parts[0]=='03_composition' else None
    return medium not in (*STYLES,'realistic') or medium==style


def view(document, identifier, style):
    """Apply a temporary paint filter to the selected window only."""
    if style is not None:
        validate_style(style)
        for node in document.findall('render/layer'):
            if node.get('window')==identifier and not accepts(node,style):
                node.set('disabled','true')
    return document


def keys(document, identifier, style):
    return {n.get('key') for n in document.findall('render/layer')
            if n.get('window')==identifier and accepts(n,style)}
