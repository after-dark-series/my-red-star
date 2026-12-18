"""Deterministic catalog color-key editing and the existing make background entry point."""
import io
import os
import re
from pathlib import Path
import tempfile

from PIL import Image, ImageChops, PngImagePlugin, UnidentifiedImageError

from . import planning


def remove_rgb(source, rgb):
    """Remove exact RGB matches, retaining all other RGBA pixels and canvas geometry."""
    result = source.convert('RGBA')
    channels = result.split()
    mask = channels[3].point(lambda alpha: 255 if alpha else 0)
    for channel, key in zip(channels[:3], rgb):
        mask = ImageChops.multiply(mask, channel.point(lambda value: 255 if value == key else 0))
    count = mask.histogram()[255]
    result.paste((0, 0, 0, 0), mask=mask)
    return result, count


def catalog_path(root, object_id, body):
    from .window_objects import reference_source
    source = reference_source(root, object_id, {key: body[key] for key in ('type', 'name')})
    relative = source.removeprefix('/my-red-star/')
    path = root
    for part in Path(relative).parts:
        path = path / part
        if path.is_symlink():
            raise ValueError('Obrázek ani jeho katalogové složky nesmí být symbolický odkaz.')
    from render.assets import resolve
    if not resolve(root, path).is_file():
        raise FileNotFoundError('Katalogový PNG neexistuje.')
    return path


def remove_background(root, object_id, body):
    try:
        return _remove_background(root, object_id, body)
    finally:
        from .asset_storage import synchronize
        with planning.locked(root):
            synchronize(root)


def _remove_background(root, object_id, body):
    if type(body) is not dict or set(body) != {'type', 'name', 'rgb'}:
        raise ValueError('Tělo musí obsahovat právě type, name a rgb.')
    rgb = body['rgb']
    if type(rgb) is not str or not re.fullmatch(r'#[0-9A-Fa-f]{6}', rgb):
        raise ValueError('rgb musí být hexadecimální RGB kód ve tvaru #00FF00.')
    rgb = tuple(int(rgb[index:index + 2], 16) for index in (1, 3, 5))
    with planning.locked(root):
        from .asset_storage import promote
        path = promote(root, catalog_path(root, object_id, body))
        before = path.read_bytes()
        mode = path.stat().st_mode & 0o777
        try:
            with Image.open(io.BytesIO(before)) as source:
                if source.format != 'PNG' or getattr(source, 'n_frames', 1) != 1:
                    raise ValueError('Obrázek musí být statický PNG.')
                source.load()
                result, count = remove_rgb(source, rgb)
                options = {key: source.info[key] for key in ('dpi', 'icc_profile', 'exif') if key in source.info}
                metadata = PngImagePlugin.PngInfo()
                for key, value in source.text.items():
                    metadata.add_itxt(key, value)
        except (OSError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
            raise ValueError('Obrázek není čitelný PNG.') from exc
        if not count:
            raise ValueError(f'Žádné viditelné pixely s barvou {body["rgb"]} nebyly nalezeny; pozadí nebylo odstraněno.')
        with tempfile.TemporaryDirectory(prefix='.background-', dir=path.parent) as folder:
            staged = Path(folder) / 'result.png'
            result.save(staged, format='PNG', pnginfo=metadata, **options)
            os.chmod(staged, mode)
            png = staged.read_bytes()
            if catalog_path(root, object_id, body) != path or path.read_bytes() != before:
                raise planning.ResourceConflict('image_changed', 'Obrázek byl během úpravy změněn.')
            staged.replace(path)
        return png


def main():
    # Keep the green soft-matting CLI behavior; importing the HTTP helper must not load .env.
    from scripts.background import main as background_main
    background_main()

if __name__ == '__main__':main()
