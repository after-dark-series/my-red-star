"""Deterministic lettering from XML/Python, rasterized only in memory."""
from functools import lru_cache
from pathlib import Path
import math
import re
import random
import unicodedata

from PIL import Image, ImageChops, ImageDraw, ImageFont

FONTS = Path(__file__).with_name('fonts')
DEFAULT_FONT = 'LiberationSans-Regular.ttf'


def font_path(name):
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*\.(?:ttf|otf)', name):
        raise ValueError('Text font must be a TTF/OTF filename in render/fonts')
    path = (FONTS / name).resolve()
    if not path.is_relative_to(FONTS.resolve()) or not path.is_file():
        raise ValueError(f'Text font not found in render/fonts: {name}')
    return path


def integer(value, name, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise ValueError(f'Text {name} must be an integer from {minimum} to {maximum}')
    return value


def color(value):
    if not isinstance(value, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
        raise ValueError('Text colors must use #RRGGBB')
    return value


def validate(content, *, font=DEFAULT_FONT, font_size=48, fill='#000000',
             align='left', line_spacing=4, letter_spacing=0, stroke_width=0, stroke_fill='#000000',
             ink_wear=0, ink_seed=0):
    if not isinstance(content, str) or not content.strip() or len(content) > 10000:
        raise ValueError('Text must contain 1–10000 characters and cannot be whitespace only')
    font_path(font)
    if align not in ('left', 'center', 'right'):
        raise ValueError('Text align must be left, center or right')
    return {'content':content, 'font':font,
            'font_size':integer(font_size, 'fontSize', 1, 4096), 'fill':color(fill),
            'align':align, 'line_spacing':integer(line_spacing, 'lineSpacing', 0, 4096),
            'letter_spacing':integer(letter_spacing, 'letterSpacing', 0, 1024),
            'stroke_width':integer(stroke_width, 'strokeWidth', 0, 256),
            'stroke_fill':color(stroke_fill),
            'ink_wear':integer(ink_wear, 'inkWear', 0, 100),
            'ink_seed':integer(ink_seed, 'inkSeed', 0, 2147483647)}


@lru_cache(maxsize=32)
def load_font(path, size):
    return ImageFont.truetype(path, size=size, layout_engine=ImageFont.Layout.BASIC)


def layout(spec):
    font = load_font(str(font_path(spec['font'])), spec['font_size'])
    options = {'font':font, 'spacing':spec['line_spacing'], 'align':spec['align'],
               'stroke_width':spec['stroke_width']}
    draw = ImageDraw.Draw(Image.new('L', (1, 1)))
    glyphs = None
    if spec['letter_spacing']:
        # Keep Czech accents with their letters, including decomposed Unicode.
        lines = []
        for line in unicodedata.normalize('NFC', spec['content']).split('\n'):
            clusters = []
            for char in line:
                if clusters and unicodedata.combining(char): clusters[-1] += char
                else: clusters.append(char)
            x, placed = 0, []
            for i, cluster in enumerate(clusters):
                placed.append((x, cluster))
                advance = font.getlength(cluster)
                if i + 1 < len(clusters):
                    following = clusters[i + 1]
                    advance = font.getlength(cluster + following) - font.getlength(following)
                    advance += spec['letter_spacing']
                x += advance
            lines.append((x, placed))
        width = max(length for length, _ in lines)
        step = (draw.multiline_textbbox((0, 0), 'A\nA', **options)[3]
                - draw.multiline_textbbox((0, 0), 'A', **options)[3])
        glyphs, boxes = [], []
        for row, (length, placed) in enumerate(lines):
            offset = (width-length) * {'left':0, 'center':0.5, 'right':1}[spec['align']]
            for x, cluster in placed:
                position = (x+offset, row*step)
                glyphs.append((position, cluster))
                boxes.append(draw.textbbox(position, cluster, font=font, stroke_width=spec['stroke_width']))
        box = (min(b[0] for b in boxes), min(b[1] for b in boxes),
               max(b[2] for b in boxes), max(b[3] for b in boxes))
    else:
        box = draw.multiline_textbbox((0, 0), spec['content'], **options)
    left, top = math.floor(box[0]), math.floor(box[1])
    size = (max(1, math.ceil(box[2])-left), max(1, math.ceil(box[3])-top))
    if max(size) > 20000 or size[0]*size[1] > 64_000_000:
        raise ValueError('Text raster exceeds the size limit')
    return size, (-left, -top), options, glyphs


def measure(spec):
    return layout(spec)[0]


def rasterize(spec):
    size, position, options, glyphs = layout(spec)
    image = Image.new('RGBA', size)
    draw = ImageDraw.Draw(image)
    if glyphs is None:
        draw.multiline_text(position, spec['content'], fill=spec['fill'],
            stroke_fill=spec['stroke_fill'], **options)
    else:
        for (x, y), cluster in glyphs:
            draw.text((x+position[0], y+position[1]), cluster, font=options['font'],
                fill=spec['fill'], stroke_width=spec['stroke_width'], stroke_fill=spec['stroke_fill'])
    if spec.get('ink_wear', 0):
        # Local seeded defects affect ink coverage only; the editable text,
        # measured bounds and underlying artwork remain intact.
        rng = random.Random(spec.get('ink_seed', 0))
        coverage = Image.new('L', size, 255)
        marks = ImageDraw.Draw(coverage)
        radius = max(0.65, spec['font_size'] / 95)
        clusters = [(rng.uniform(0, size[0]), rng.uniform(0, size[1]))
                    for _ in range(max(4, min(200, len(spec['content']) * 3)))]
        count = min(200000, round(size[0] * size[1] * spec['ink_wear'] / 100
                                / (math.pi * radius * radius * 1.5)))
        for _ in range(count):
            if rng.random() < 0.65:
                cx, cy = rng.choice(clusters)
                x, y = rng.gauss(cx, radius * 6), rng.gauss(cy, radius * 6)
            else:
                x, y = rng.uniform(0, size[0]), rng.uniform(0, size[1])
            rx, ry = radius * rng.uniform(0.3, 1.8), radius * rng.uniform(0.3, 1.3)
            points = []
            for k in range(7):
                angle = k * 2 * math.pi / 7
                ragged = rng.uniform(0.5, 1.5)
                points.append((x + rx * math.cos(angle) * ragged,
                               y + ry * math.sin(angle) * ragged))
            marks.polygon(points, fill=rng.choice((0, 0, 35, 90, 160)))
        image.putalpha(ImageChops.multiply(image.getchannel('A'), coverage))
    return image
