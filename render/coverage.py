"""Detect uncovered frame interiors using source alpha, never paper RGB values.

Complete compositions are panel fills. In a decomposed scene, kind="panel"
identifies its background fill; transparent character-only scenes need no fill.
The aperture comes from the actual placed frame PNGs, including their clips.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

from . import xml


def is_panel(node):
    from .lazura_source import is_wash
    image = node.get('image', '')
    return (not is_wash(node) and node.get('kind') != 'gutter'
            and (node.get('kind') == 'panel' or image.startswith('03_composition/')))


def protected_windows(page):
    if page is None:
        return set()
    return {n.get('window') for n in page.findall('render/layer')
            if n.get('window') and is_panel(n) and n.get('disabled') != 'true'
            and n.get('description') != 'true'}


def frame_opening(root, page, identifier, snapshots):
    """Return the enclosed opening of the real frame; fail on an open outline.

    A small nonzero ink threshold ignores antialias fringes, while keeping the
    authored dry-brush edge. No dilation closes gaps or conceals missing content.
    """
    from . import print as renderer
    from .lazura_source import geometry
    size = (int(page.get('width')), int(page.get('height')))
    frame = Image.new('RGBA', size)
    previous = renderer.ROOT
    try:
        renderer.ROOT = Path(root)
        for item in snapshots:
            obj = item['object']
            if item['node'].get('window') == identifier and obj.is_frame and not obj.disabled:
                renderer.render_object(frame, obj)
    finally:
        renderer.ROOT = previous
    ink = frame.getchannel('A').point(lambda a: 255 if a >= 32 else 0)
    box = ink.getbbox()
    if box is None:
        raise ValueError(f'{identifier}: chybí viditelný rám pro kontrolu pokrytí.')
    bounds, points = geometry(page, identifier)
    seed = (tuple(round(sum(p[i] for p in points) / len(points)) for i in (0, 1))
            if points else (round((bounds[0] + bounds[2]) / 2), round((bounds[1] + bounds[3]) / 2)))
    # Crop first: flooding a whole A5 page needlessly scans its outer margins.
    box = (max(0, box[0] - 1), max(0, box[1] - 1),
           min(size[0], box[2] + 1), min(size[1], box[3] + 1))
    region = ink.crop(box)
    local = (seed[0] - box[0], seed[1] - box[1])
    if not (0 <= local[0] < region.width and 0 <= local[1] < region.height) or region.getpixel(local):
        raise ValueError(f'{identifier}: střed otvoru neleží uvnitř rámu.')
    ImageDraw.floodfill(region, local, 128, thresh=0)
    region = region.point(lambda a: 255 if a == 128 else 0)
    enclosed = region.getbbox()
    if (not enclosed or enclosed[0] == 0 or enclosed[1] == 0
            or enclosed[2] == region.width or enclosed[3] == region.height):
        raise ValueError(f'{identifier}: rám nemá uzavřený otvor; kontrolu mezer nelze dokončit.')
    opening = Image.new('L', size)
    opening.paste(region, box[:2])
    return opening


def _frame_gaps(root, path, *, documents=None, required_windows=()):
    """Measure missing pixels per window, preserving actual rendering and order.

    White opaque source pixels are valid artwork. Frames, text and washes cannot
    fill a missing panel. Exterior paper masks erase coverage even when white.
    """
    from . import print as renderer
    root, path = Path(root).resolve(), Path(path).resolve()
    page, _, snapshots = xml.page_documents(root, path, documents)
    windows = protected_windows(page) | set(required_windows)
    gaps = {}
    previous = renderer.ROOT
    try:
        renderer.ROOT = root
        for identifier in sorted(windows):
            members = [i for i in snapshots if i['node'].get('window') == identifier
                       and not i['object'].disabled]
            if not any(i['object'].is_frame for i in members):
                continue  # An explicitly frameless scene has no frame seam.
            try:
                opening = frame_opening(root, page, identifier, snapshots)
                coverage = Image.new('L', opening.size)
                for item in snapshots:
                    node, obj = item['node'], item['object']
                    if obj.disabled or obj.is_frame or obj.description_enabled:
                        continue
                    erase = node.get('kind') == 'gutter' or '-outer-paper-' in node.get('key', '')
                    if not erase and (node.get('window') != identifier or not is_panel(node)):
                        continue
                    paint = Image.new('RGBA', opening.size)
                    renderer.render_object(paint, obj)
                    alpha = paint.getchannel('A')
                    coverage = (ImageChops.multiply(coverage, ImageChops.invert(alpha)) if erase
                                else ImageChops.screen(coverage, alpha))
                missing = ImageChops.multiply(opening, coverage.point(lambda a: 255 if a < 250 else 0))
                gaps[identifier] = missing
            except (ValueError, OSError, RuntimeError) as exc:
                gaps[identifier] = str(exc)
    finally:
        renderer.ROOT = previous
    return gaps


def audit_frames(root, path, *, documents=None, required_windows=(), baseline=None):
    """Report missing fill; optionally reject only pixels newly missing since HEAD.

    ``baseline`` is an immutable (root, page_path) revision with its own PNGs.
    Full-page audits omit it. Comparing masks, rather than pixel counts, also
    catches a moved gap or a new hole while another historical gap is repaired.
    Invalid frame geometry always fails, even if it was already invalid.
    """
    gaps = _frame_gaps(root, path, documents=documents, required_windows=required_windows)
    old_gaps = _frame_gaps(*baseline) if baseline else {}
    errors = []
    for identifier, missing in gaps.items():
        if isinstance(missing, str):
            errors.append(missing)
            continue
        old = old_gaps.get(identifier)
        if isinstance(old, Image.Image) and old.size == missing.size:
            missing = ImageChops.subtract(missing, old)
        box = missing.getbbox()
        if box:
            pixels = missing.histogram()[255]
            errors.append(f'{identifier}: mezera mezi obrazem a rámem: {pixels} px, '
                          f'oblast x={box[0]}–{box[2]-1}, y={box[1]}–{box[3]-1}. '
                          'Rozšiř obraz i jeho ořez pod rám.')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--page', default='all')
    parser.add_argument('--root', type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.root.resolve()
    paths = (sorted((root / '02_pages').glob('page*.xml')) if args.page == 'all' else
             [root / '02_pages' / f'page{args.page.removeprefix("page")}.xml'])
    errors = [f'{p.name}: {error}' for p in paths for error in audit_frames(root, p)]
    for error in errors:
        print(error)
    if not errors:
        print('Kontrola pokrytí rámů: OK.')
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
