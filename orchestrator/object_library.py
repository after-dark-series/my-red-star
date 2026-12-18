"""Read-only, confined folder picker for canonical object PNGs."""
from pathlib import Path, PurePosixPath

from PIL import Image
from render import xml
from render import assets


def confined(root, value, *, image=False):
    if not isinstance(value, str):
        raise ValueError('Vyber cestu ve složce Objects.')
    parts = PurePosixPath(value)
    if parts.is_absolute() or '..' in parts.parts:
        raise ValueError('Cesta musí zůstat ve složce Objects.')
    relative = parts.as_posix()
    if image:
        if not relative.startswith('04_objects/') or parts.suffix.lower() != '.png':
            raise ValueError('Vyber PNG ze složky Objects.')
    else:
        relative = '04_objects' + ('/' + relative if relative != '.' else '')
    target = assets.resolve(root, relative) if image else xml.confined(root, relative)
    expected = Path(root).resolve() / (assets.relocated(root, relative) if image else relative)
    local_expected = Path(root).resolve()/assets.LOCAL/expected.relative_to(Path(root).resolve())
    if target not in (expected, local_expected) or any(p.is_symlink() for p in (target, *target.parents)):
        raise ValueError('Výběr nesmí používat symbolické odkazy.')
    if image:
        with Image.open(target) as asset:
            if asset.format != 'PNG':
                raise ValueError('Vybraný soubor není PNG.')
            asset.verify()
    elif not target.is_dir() and not (Path(root)/assets.LOCAL/relative).is_dir():
        raise FileNotFoundError('Složka Objects neexistuje.')
    return target


def browse(root, path=''):
    root = Path(root).resolve()
    folder = confined(root, path)
    base = Path(root).resolve() / '04_objects'
    relative = folder.relative_to(base)
    entries = []
    children = {p.name:folder/p.name for base in (folder, Path(root)/assets.LOCAL/folder.relative_to(Path(root)))
                if base.is_dir() for p in base.iterdir()}
    def is_directory(p):
        return p.is_dir() or (Path(root)/assets.LOCAL/p.relative_to(Path(root))).is_dir()
    for child in sorted(children.values(), key=lambda p: (not is_directory(p), p.name.casefold())):
        if child.is_symlink() or child.name.startswith('.'):
            continue
        if is_directory(child):
            entries.append({'name':child.name, 'path':child.relative_to(base).as_posix(), 'kind':'folder'})
        elif assets.resolve(root, child).is_file() and child.suffix.lower() == '.png':
            entries.append({'name':child.name, 'image':child.relative_to(Path(root).resolve()).as_posix(), 'kind':'image'})
    subject = relative.parts[0] if relative.parts else None
    graph = base / subject / 'lineage.xml' if subject else None
    return {'path':'' if relative == Path('.') else relative.as_posix(),
            'parent':None if folder == base else ('' if folder.parent == base else folder.parent.relative_to(base).as_posix()),
            'lineage_subject':subject if graph and graph.is_file() and not graph.is_symlink() else None,
            'entries':entries}


def thumbnail(root, image, max_size=240):
    if type(max_size) is not int or not 64 <= max_size <= 1200:
        raise ValueError('Neplatná velikost miniatury.')
    path = confined(root, image, image=True)
    from .preview_images import thumbnail as image_thumbnail
    return image_thumbnail(root, path, max_size, 'WEBP', trim=True)
