"""Screen encodings; source artwork and print output remain lossless PNG."""
import io


def thumbnail(root, path, max_size, image_format='PNG', *, trim=False):
    from render.assets import resolve
    path = resolve(root, path)
    from PIL import Image
    from . import preview_cache
    if not path.is_file():
        from render.masks import ensure
        ensure(root, path)
    identifier = preview_cache.image_key(path, max_size, image_format, trim)
    cached = preview_cache.read(root, identifier)
    if cached is not None:
        return cached
    with Image.open(path) as source:
        image = source.convert('RGBA')
        if trim:
            box = image.getchannel('A').getbbox()
            if box:
                image = image.crop(box)
        if max_size:
            image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        result = encode(image, image_format)
    if identifier == preview_cache.image_key(path, max_size, image_format, trim):
        preview_cache.write(root, identifier, result)
    return result


def encode(image, image_format='PNG', *, dpi=None):
    if image_format not in ('PNG', 'WEBP'):
        raise ValueError('Neplatný formát náhledu.')
    output = io.BytesIO()
    options = {'quality': 82, 'method': 4} if image_format == 'WEBP' else {}
    if dpi is not None and image_format == 'PNG':
        options['dpi'] = (dpi, dpi)
    image.save(output, format=image_format, **options)
    return output.getvalue()
