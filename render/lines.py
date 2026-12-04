"""Horizontal typographic rules rasterized in memory from XML dimensions."""
import re
from PIL import Image


def validate(width, *, thickness=1, fill='#000000'):
    for name, value, limit in (('width', width, 20000), ('thickness', thickness, 256)):
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= limit:
            raise ValueError(f'Rule {name} must be an integer from 1 to {limit}')
    if not isinstance(fill, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', fill):
        raise ValueError('Rule fill must use #RRGGBB')
    return {'width':width, 'thickness':thickness, 'fill':fill}


def rasterize(spec):
    return Image.new('RGBA', (spec['width'], spec['thickness']), spec['fill'])
