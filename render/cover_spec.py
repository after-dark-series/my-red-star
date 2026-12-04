"""Physical paperback geometry; XML remains the single layout source."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class CoverSpec:
    trimWidthMm: float
    trimHeightMm: float
    spineMm: float
    bleedMm: float
    textInsetMm: float
    spineInsetMm: float
    barcodeWidthMm: float
    barcodeHeightMm: float
    barcodeMarginMm: float

    @property
    def width(self):
        return 2 * (self.trimWidthMm + self.bleedMm) + self.spineMm

    @property
    def height(self):
        return self.trimHeightMm + 2 * self.bleedMm

    @property
    def regions(self):
        b, w, h, s = self.bleedMm, self.trimWidthMm, self.trimHeightMm, self.spineMm
        t, i, m = self.textInsetMm, self.spineInsetMm, self.barcodeMarginMm
        return {
            'trim': (b, b, self.width-b, self.height-b),
            'back': (b, b, b+w, b+h),
            'spine': (b+w, b, b+w+s, b+h),
            'front': (b+w+s, b, b+2*w+s, b+h),
            'back_safe': (b+t, b+t, b+w-t, b+h-t),
            'front_safe': (b+w+s+t, b+t, b+2*w+s-t, b+h-t),
            'spine_safe': (b+w+i, b+t, b+w+s-i, b+h-t),
            'barcode': (b+w-m-self.barcodeWidthMm, b+h-m-self.barcodeHeightMm, b+w-m, b+h-m),
        }


def read_spec(page):
    from .xml import check, unique, number
    node = unique(page, 'printCover')
    if node is None:
        return None
    fields = CoverSpec.__dataclass_fields__
    check(node, fields)
    if set(node.attrib) != set(fields):
        raise ValueError('printCover requires every physical dimension')
    values = {k: number(node.attrib[k]) for k in fields}
    if any(v <= 0 for v in values.values()):
        raise ValueError('printCover dimensions must be positive')
    spec = CoverSpec(**values)
    for name, (x0,y0,x1,y1) in spec.regions.items():
        if not (0 <= x0 < x1 <= spec.width and 0 <= y0 < y1 <= spec.height):
            raise ValueError(f'Invalid printCover region: {name}')
    if spec.barcodeWidthMm + 2*spec.barcodeMarginMm > spec.trimWidthMm:
        raise ValueError('Barcode does not fit on back cover')
    dpi = number(page.get('dpi', '300'))
    for field, mm in [('width',spec.width), ('height',spec.height)]:
        if int(page.attrib[field]) != math.ceil(mm*dpi/25.4):
            raise ValueError(f'Page {field} must be ceil(printCover mm * dpi / 25.4)')
    return spec
