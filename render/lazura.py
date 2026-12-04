"""Procedural, registered watercolor maps from an authored XML pigment plan.

No image model, segmentation, source-pixel recoloring or page XML writes. Curves
define coverage; seeded continuous noise modulates pigment, never tessellates it.
"""
from __future__ import annotations

import argparse
import hashlib
import math
from pathlib import Path
import random
import re
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


def number(value, low, high):
    value = float(value)
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f'Number must be in [{low}, {high}]')
    return value


def polygon(data):
    """Small explicit path language: absolute M, L, cubic C, final Z."""
    tokens = re.findall(r'[MLCZ]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?', data)
    residue = re.sub(r'[MLCZ]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?|[\s,]', '', data)
    if residue or not tokens or tokens[0] != 'M' or tokens[-1] != 'Z':
        raise ValueError('Each closed path must use absolute M/L/C/Z commands')
    points = []; i = 0
    while i < len(tokens):
        command = tokens[i]; i += 1
        count = {'M': 2, 'L': 2, 'C': 6, 'Z': 0}.get(command)
        if count is None or (command == 'M' and points):
            raise ValueError('Use a separate path for each polygon')
        values = [number(v, -100000, 100000) for v in tokens[i:i+count]]
        if len(values) != count:
            raise ValueError('Incomplete curve')
        i += count
        if command in ('M', 'L'):
            points.append(tuple(values))
        elif command == 'C':
            if not points:
                raise ValueError('Curve without starting point')
            a = points[-1]; b, c, d = [tuple(values[j:j+2]) for j in (0, 2, 4)]
            length = sum(math.dist(p, q) for p, q in ((a,b),(b,c),(c,d)))
            steps = max(8, min(2048, math.ceil(length / 1.5)))
            for step in range(1, steps+1):
                t = step / steps; u = 1-t
                points.append(tuple(u**3*a[k]+3*u*u*t*b[k]+3*u*t*t*c[k]+t**3*d[k] for k in (0,1)))
        elif i != len(tokens):
            raise ValueError('Z must end the path')
    if len(points) < 3:
        raise ValueError('Empty polygon')
    return points


def noise(size, spacing, rng):
    """Smooth random field; no Voronoi cells, edges or color quantization."""
    grid = (max(2, math.ceil(size[0]/spacing)+1), max(2, math.ceil(size[1]/spacing)+1))
    data = bytes(max(0, min(255, round(rng.gauss(128, 65)))) for _ in range(grid[0]*grid[1]))
    return Image.frombytes('L', grid, data).resize(size, Image.Resampling.BICUBIC)


def diffuse_noise(size, scale, rng):
    """Low-contrast pigment without isolated interpolation-grid lobes.

    Diffuse the random samples before enlargement, then soften the native grain.
    Geometry and crease edges are not blurred by this texture operation.
    """
    grid = (max(8, math.ceil(size[0]/(8*scale))), max(8, math.ceil(size[1]/(8*scale))))
    field = Image.frombytes('L', grid, rng.randbytes(grid[0]*grid[1]))
    field = field.filter(ImageFilter.GaussianBlur(2.2))
    field = ImageOps.autocontrast(field, cutoff=1).resize(size, Image.Resampling.BICUBIC)
    field = field.filter(ImageFilter.GaussianBlur(2*scale))
    grain = Image.frombytes('L', size, rng.randbytes(size[0]*size[1]))
    grain = grain.filter(ImageFilter.GaussianBlur(.65*scale))
    return Image.blend(field, grain, .12)


def splattered_noise(size, scale, rng):
    """Uneven pigment blooms and broken dry areas inside authored broad washes."""
    broad = noise(size, 29*scale, rng).filter(ImageFilter.GaussianBlur(5*scale))
    middle = noise(size, 7*scale, rng).filter(ImageFilter.GaussianBlur(1.1*scale))
    field = ImageOps.autocontrast(Image.blend(broad, middle, .48), cutoff=1)
    # Preserve genuinely thin, almost dry passages between deposited pigment.
    field = field.point(lambda v: min(255, max(0, round((v-55)*1.55))))
    grain = noise(size, 1.2*scale, rng).filter(ImageFilter.GaussianBlur(.25*scale))
    grain = grain.point(lambda v: round(150+105*v/255))
    return ImageChops.multiply(field, grain)


def validate_plan(raw, *, root=None):
    """Validate a stored geometric recipe without drawing or publishing rasters."""
    from .xml import parse, check
    plan = parse(raw)
    if plan.tag != 'lazura' or plan.get('version') != '1':
        raise ValueError('Expected lazura version 1')
    check(plan, {'version', 'id', 'width', 'height', 'rasterScale', 'textureMode'},
          {'notes', 'reference', 'alphaShape', 'shape', 'wash'})
    w = int(number(plan.get('width'), 1, 8192)); h = int(number(plan.get('height'), 1, 8192))
    scale = int(number(plan.get('rasterScale', '2'), 1, 4)); size = (w*scale, h*scale)
    if size[0]*size[1] > 40_000_000:
        raise ValueError('Raster exceeds 40 million pixels')
    prefix = plan.get('id', '')
    texture_mode = plan.get('textureMode', 'grid')
    if texture_mode not in ('grid', 'diffuse', 'splattered'):
        raise ValueError('Unknown textureMode')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]*', prefix):
        raise ValueError('Invalid asset ID')
    for ref in plan.findall('reference'):
        check(ref, {'image', 'sha256'})
        if root is not None:
            source = (Path(root)/ref.get('image', '')).resolve()
            if not source.is_relative_to(Path(root).resolve()):
                raise ValueError('Reference must be inside the repository')
            if hashlib.sha256(source.read_bytes()).hexdigest() != ref.get('sha256'):
                raise ValueError('Reference changed: review the authored masks first')
    for note in plan.findall('notes'):
        check(note)
    ids = set()
    for shape in [*plan.findall('alphaShape'), *plan.findall('shape')]:
        key = shape.get('id')
        if not key or key in ids:
            raise ValueError('Shape IDs must be unique')
        ids.add(key)
        if shape.tag == 'alphaShape':
            check(shape, {'id', 'image', 'x', 'y', 'scale'})
            if root is None or shape.get('image') not in {r.get('image') for r in plan.findall('reference')}:
                raise ValueError('An alphaShape requires a hash-checked reference and repository root')
            number(shape.get('x'), -8192, 8192); number(shape.get('y'), -8192, 8192)
            number(shape.get('scale'), .001, 10)
        else:
            check(shape, {'id'}, {'path'})
            if not shape.findall('path'):
                raise ValueError('Empty shape')
            for path in shape.findall('path'):
                check(path, {'d'})
                polygon(path.get('d', ''))
    washes = plan.findall('wash')
    if not 1 <= len(washes) <= 24:
        raise ValueError('Expected 1–24 washes')
    used = set()
    for wash in washes:
        check(wash, {'id', 'label', 'gray', 'opacity', 'feather', 'texture', 'pooling', 'seed'}, {'include', 'exclude', 'within'})
        key = wash.get('id', '')
        if not re.fullmatch('[a-z][a-z0-9-]*', key) or key in used:
            raise ValueError('Wash IDs must be unique lowercase slugs')
        used.add(key)
        for tag in ('include', 'exclude', 'within'):
            for ref in wash.findall(tag):
                check(ref, {'ref'})
                if ref.get('ref') not in ids:
                    raise ValueError('Unknown pigment shape reference')
        if not wash.findall('include'):
            raise ValueError(f'Empty wash: {key}')
        number(wash.get('gray', '90'), 0, 254); number(wash.get('opacity'), .001, 1)
        number(wash.get('feather', '2'), 0, 20); number(wash.get('texture', '.4'), 0, 1)
        number(wash.get('pooling', '.12'), 0, .5); int(wash.get('seed', '1'))
    return plan


def generate(plan_path, output, *, root=None):
    plan_path, output = Path(plan_path), Path(output)
    raw = plan_path.read_bytes()
    from .xml import parse
    if parse(raw).tag == 'lazuraFilter':
        if root is None:
            raise ValueError('A bitmap pigment filter requires a repository root')
        from .lazura_bitmap import generate as filter_bitmap
        return filter_bitmap(plan_path, output, root=root)
    plan = validate_plan(raw, root=root)
    w, h = int(float(plan.get('width'))), int(float(plan.get('height')))
    scale = int(float(plan.get('rasterScale', '2'))); size = (w*scale, h*scale)
    prefix, texture_mode = plan.get('id'), plan.get('textureMode', 'grid')
    shapes = {}
    for shape in plan.findall('alphaShape'):
        if root is None:
            raise ValueError('An alphaShape requires a repository root')
        source_name = shape.get('image')
        if source_name not in {ref.get('image') for ref in plan.findall('reference')}:
            raise ValueError('An alphaShape requires a hash-checked reference')
        key = shape.get('id')
        if not key or key in shapes:
            raise ValueError('Shape IDs must be unique')
        # Use the same placement engine as page rendering, then discard all RGB.
        # Only the existing silhouette constrains pigment; no source shading is used.
        from .object import RenderObject
        import importlib
        renderer = importlib.import_module('render.print')
        obj = RenderObject(key).set_position(
            number(shape.get('x'), -8192, 8192)*scale,
            number(shape.get('y'), -8192, 8192)*scale)
        obj.set_scale(number(shape.get('scale'), .001, 10)*scale)
        canvas = Image.new('RGBA', size)
        renderer._render_png(canvas, Path(root)/source_name, obj.to_metadata(), 'lazura alpha support')
        shapes[key] = canvas.getchannel('A')
    for shape in plan.findall('shape'):
        key = shape.get('id')
        if not key or key in shapes:
            raise ValueError('Shape IDs must be unique')
        mask = Image.new('L', size)
        draw = ImageDraw.Draw(mask)
        for path in shape.findall('path'):
            draw.polygon([(x*scale,y*scale) for x,y in polygon(path.get('d', ''))], fill=255)
        if not mask.getbbox():
            raise ValueError(f'Empty shape: {key}')
        shapes[key] = mask
    washes = plan.findall('wash')
    if not 1 <= len(washes) <= 24:
        raise ValueError('Expected 1–24 washes')
    records = []; outputs = {}; combined = Image.new('RGBA', size)
    for wash in washes:
        key = wash.get('id', '')
        if not re.fullmatch('[a-z][a-z0-9-]*', key) or key in outputs:
            raise ValueError('Wash IDs must be unique lowercase slugs')
        gray = int(number(wash.get('gray', '90'), 0, 254))
        opacity = number(wash.get('opacity'), 0.001, 1)
        feather = number(wash.get('feather', '2'), 0, 20)*scale
        texture = number(wash.get('texture', '0.4'), 0, 1)
        pooling = number(wash.get('pooling', '0.12'), 0, 0.5)
        rng = random.Random(int(wash.get('seed', '1')))
        mask = Image.new('L', size)
        for include in wash.findall('include'):
            mask = ImageChops.lighter(mask, shapes[include.get('ref')])
        soft = mask.filter(ImageFilter.GaussianBlur(feather))
        # An inward concentration at drying edges, broken up by continuous fields.
        inner = soft.filter(ImageFilter.GaussianBlur(max(1, 4*scale)))
        rim = ImageChops.subtract(soft, inner).point(lambda v: min(255, round(v*3)))
        if texture_mode == 'splattered':
            field = splattered_noise(size, scale, rng)
        elif texture_mode == 'diffuse':
            field = diffuse_noise(size, scale, rng)
        else:
            broad = noise(size, 90*scale, rng)
            medium = noise(size, 22*scale, rng)
            grain = noise(size, .8*scale, rng)
            field = Image.blend(Image.blend(broad, medium, .4), grain, .18)
        field = field.point(lambda v: round(255*(1-texture)+v*texture))
        # Irregular drying front: disturb only the narrow edge transition.
        # This keeps broad coherent washes instead of blurred drop shadows.
        edge_field = noise(size, 3*scale, rng)
        edge_loss = edge_field.point(lambda v: round(v*.18))
        soft = ImageChops.subtract(soft, edge_loss).point(lambda v:min(255,round(v*1.2)))
        coverage = ImageChops.multiply(soft, field)
        coverage = ImageChops.add(coverage, rim.point(lambda v: round(v*pooling)))
        # Material support applies after feathering, including the drying rim.
        for within in wash.findall('within'):
            support = shapes[within.get('ref')].filter(ImageFilter.GaussianBlur(.35*scale))
            coverage = ImageChops.multiply(coverage, support)
        for exclude in wash.findall('exclude'):
            protected = shapes[exclude.get('ref')].filter(ImageFilter.GaussianBlur(.7*scale))
            coverage = ImageChops.multiply(coverage, ImageChops.invert(protected))
        alpha = coverage.point(lambda v: round(v*opacity))
        if alpha.getbbox() is None:
            raise ValueError(f'Empty wash: {key}')
        painted = Image.new('RGBA', size, (gray,gray,gray,0)); painted.putalpha(alpha)
        combined = Image.alpha_composite(combined, painted)
        outputs[key] = painted
        records.append((key, wash.get('label', key), opacity))
    # Validate and render everything before publishing any output files.
    output.mkdir(parents=True, exist_ok=True)
    manifest = ET.Element('lazuraOutput', version='1', planSha256=hashlib.sha256(raw).hexdigest(),
                          width=str(size[0]), height=str(size[1]), rasterScale=str(scale),
                          method='procedural-curves-seeded-pigment-no-imagegen')
    for key,label,opacity in records:
        filename = f'{prefix}-{key}.png'; image = outputs[key]
        image.save(output/filename, dpi=(300*scale,300*scale))
        ET.SubElement(manifest,'map',id=key,label=label,image=filename,
                      sha256=hashlib.sha256((output/filename).read_bytes()).hexdigest(),opacity=str(opacity))
    combined.save(output/f'{prefix}.png', dpi=(300*scale,300*scale))
    ET.indent(manifest)
    (output/f'{prefix}-manifest.xml').write_bytes(ET.tostring(manifest,encoding='utf-8',xml_declaration=True))
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    manifest = generate(args.plan,args.output,root=Path(__file__).resolve().parents[1])
    kind = 'filtered existing pigment' if manifest.tag == 'lazuraFilterOutput' else f'{len(manifest)} separate maps'
    print(f'Lazura: {kind}, {manifest.get("width")} × {manifest.get("height")} px → {args.output}')


if __name__ == '__main__':
    main()
