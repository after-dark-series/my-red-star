"""Read-only views of the scene inputs stored in a page's window XML."""
from html import escape

from PIL import UnidentifiedImageError
from orchestrator.window_objects import panel, asset, data


def png(root, path, max_size, *, image_format='PNG'):
    if not path.is_file():
        raise FileNotFoundError('Obrázek zatím neexistuje.')
    try:
        from orchestrator.preview_images import thumbnail
        return thumbnail(root, path, max_size, image_format)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError('Podklad není čitelný obrázek.') from exc


def composition(root, page, window, max_size, style=None, image=None, *, image_format='PNG'):
    from orchestrator.layer_editor import load
    from orchestrator.composition_variants import catalog, find
    from render.composition import path_style, validate_style
    _, _, doc = load(root, page, window)
    identifier = f'P{page}W{window}'
    output = doc.find(f"windows/window[@id='{identifier}']/generation")
    style = validate_style(style) if style else (path_style(output.get('output')) if output is not None and output.get('output') else 'storyboard')
    group = next(g for g in catalog(root, doc, identifier) if g['style'] == style)
    source = image or group['current']
    if source is None:
        raise FileNotFoundError('Kompozice tohoto stylu zatím neexistuje.')
    item = find(root, doc, identifier, source)
    if item['style'] != style:
        raise ValueError('Obrázek nepatří k vybranému stylu.')
    return png(root, asset(root, '/my-red-star/' + source, composition=True), max_size, image_format=image_format)


def attributes(values):
    return '<dl>' + ''.join(f'<dt>{escape(k)}</dt><dd>{escape(str(v))}</dd>'
                           for k, v in values.items()) + '</dl>'
