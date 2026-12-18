"""A shared presentation skin, constrained to the exterior of authored apertures.

Original frame PNGs, artwork and protected XML remain immutable. No setting in
this profile can paint inside a window or over existing lettering.
"""
import json
import math
from pathlib import Path
import re

from PIL import Image, ImageChops, ImageDraw, ImageFont

CONFIG = 'orchestrator/frame-style.json'
STYLE = 'vertical-filmstrip'


def style(root):
    path = Path(root) / CONFIG
    if not path.is_file():
        return 'film-C'
    data = json.loads(path.read_text())
    if (not isinstance(data, dict) or set(data) != {'version', 'style'}
            or type(data['version']) is not int or data['version'] != 1
            or data['style'] not in ('film-C', STYLE)):
        raise ValueError('Neplatný společný styl filmového rámu.')
    return data['style']


def windows(page, path):
    """Only the current book; deferred layouts retain their own framing."""
    if Path(path).parent.name != '02_pages':
        return None
    result = []
    for window in page.findall('windows/window'):
        geometry = window.find('geometry')
        if geometry is None:
            continue
        position, size = geometry.find('position'), geometry.find('size')
        x, y = float(position.get('x')), float(position.get('y'))
        right, bottom = x + float(size.get('width')), y + float(size.get('height'))
        result.append({'id': window.get('id'),
                       'box': [round(x), round(y), round(right), round(bottom)],
                       'keep': [math.floor(x), math.floor(y), math.ceil(right), math.ceil(bottom)]})
    return result


def exterior_mask(size, apertures, objects, root):
    """Hard preservation boundary, including fractional-pixel edges and captions."""
    mask = Image.new('L', size, 255)
    draw = ImageDraw.Draw(mask)
    for window in apertures:
        x0, y0, x1, y1 = window['keep']
        draw.rectangle((x0, y0, x1 - 1, y1 - 1), fill=0)
    from . import print as renderer
    previous = renderer.ROOT
    try:
        renderer.ROOT = Path(root)
        for obj in objects:
            if obj.disabled or obj.is_frame:
                continue
            rule_ink = (obj.rule_enabled and obj.rule_spec.get('fill', '#000000').upper()
                        not in ('#FFFFFF', '#FFF', 'WHITE'))
            if (obj.text_enabled or rule_ink
                    or (obj._png_path and obj.png_path.startswith('04_objects/bublina/'))):
                paint = Image.new('RGBA', size)
                renderer.render_object(paint, obj)
                ink = paint.getchannel('A').point(lambda a: 255 if a else 0)
                mask = ImageChops.multiply(mask, ImageChops.invert(ink))
    finally:
        renderer.ROOT = previous
    return mask


def apply(canvas, objects, root, apertures, *, selected=None):
    """Draw technical geometry at the output grid, without resampling any art."""
    if not apertures or (selected or style(root)) != STYLE:
        return False
    from .assets import relocated
    borders = [obj for obj in objects if obj.is_frame and not obj.disabled
               and relocated(root, obj.png_path).name.startswith('film-c-border-')]
    if not borders:
        return False
    unit = canvas.width / 1748
    px = lambda value: max(1, round(value * unit))
    boxes = [w['box'] for w in apertures]
    left = max(px(16), min(b[0] for b in boxes) - px(104))
    right = min(canvas.width - px(16), max(b[2] for b in boxes) + px(104))
    top = max(0, min(b[1] for b in boxes) - px(50))
    bottom = min(canvas.height, max(b[3] for b in boxes) + px(40))
    paper = canvas.getpixel((0, 0))
    # Follow the same warm/neutral paper setting as the existing page. For a
    # transparent render pass the holes erase old framing to transparency.
    from .paper import enabled
    tone = paper[:3] if paper[3] else ((244, 232, 210) if enabled(root) else (255, 255, 255))
    black = tuple(round(24 * v / 255) for v in tone) + (255,)
    letter = tuple(round(215 * v / 255) for v in tone) + (255,)
    design = Image.new('RGBA', canvas.size)
    draw = ImageDraw.Draw(design)
    draw.rectangle((left, top, right - 1, bottom - 1), fill=black)
    for edge, aperture_edge in ((left, min(b[0] for b in boxes)),
                                (right, max(b[2] for b in boxes))):
        width = min(px(38), max(1, abs(aperture_edge - edge) - px(24)))
        x = round((edge + aperture_edge - width) / 2)
        for y in range(top + px(38), bottom - px(40), px(114)):
            draw.rounded_rectangle((x, y, x + width - 1, y + px(34) - 1),
                                   radius=px(7), fill=paper)
    font = ImageFont.truetype(str(Path(__file__).parent / 'fonts/LiberationSans-Regular.ttf'), px(22))
    for window in apertures:
        match = re.fullmatch(r'P(\d+)W(\d+)', window['id'])
        if not match:
            continue
        page, number = map(int, match.groups())
        suffix = chr(64 + number) if 1 <= number <= 26 else str(number)
        x0, y0, _, _ = window['box']
        draw.text((x0 + px(8), y0 - px(31)), f'MRS  {page:03d}{suffix}', font=font, fill=letter)
    last = max(apertures, key=lambda w: (w['box'][3], w['box'][0]))
    match = re.fullmatch(r'P(\d+)W\d+', last['id'])
    if match:
        draw.text((min(b[0] for b in boxes) + px(8), bottom - px(28)),
                  f'MY RED STAR   /   {int(match.group(1))}', font=font, fill=letter)
    allowed = exterior_mask(canvas.size, apertures, objects, root)
    region = Image.new('L', canvas.size)
    ImageDraw.Draw(region).rectangle((left, top, right - 1, bottom - 1), fill=255)
    canvas.paste(design, (0, 0), ImageChops.multiply(allowed, region))
    return True
