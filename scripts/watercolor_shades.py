"""Experimental grayscale wash rendering from disjoint shade PNGs.

Requires NumPy and Pillow. Writes a new output directory; no API calls or canon
edits. This is a deterministic artistic approximation, not fluid simulation.
Example: python scripts/watercolor_shades.py --source exports/BW_shades_layers_50
    --output exports/BW_watercolor_experiment
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def box_blur(a, radius):
    """Float box filter with reflected edges, preserving partition weights."""
    if radius <= 0:
        return a.copy()
    for axis in (0, 1):
        pads = [(0, 0), (0, 0)]
        pads[axis] = (radius, radius)
        b = np.pad(a, pads, mode='reflect')
        sums = np.cumsum(b, axis=axis, dtype=np.float64)
        pads[axis] = (1, 0)
        sums = np.pad(sums, pads, mode='constant')
        width = radius * 2 + 1
        lo = [slice(None), slice(None)]
        hi = [slice(None), slice(None)]
        lo[axis] = slice(None, -width)
        hi[axis] = slice(width, None)
        a = ((sums[tuple(hi)] - sums[tuple(lo)]) / width).astype(np.float32)
    return a


def soften(a, radius):
    for _ in range(3):
        a = box_blur(a, radius)
    return a


def noise(rng, size, spacing):
    w, h = size
    small = rng.uniform(0, 1, (max(2, h // spacing), max(2, w // spacing)))
    field = np.asarray(Image.fromarray(small.astype(np.float32), 'F').resize(
        size, Image.Resampling.BICUBIC)).copy()
    field -= field.mean()
    field /= max(float(field.std()), 1e-6)
    return np.clip(field, -2.5, 2.5)


def rgba_from_gray(gray):
    return Image.fromarray(np.uint8(np.clip(gray, 0, 1) * 255 + .5), 'L').convert('RGBA')


def load_source(source):
    paths = sorted(p for p in source.glob('*.png') if re.match(r'\d+_#', p.name))
    if not paths:
        raise ValueError('No numbered shade layers found')
    shades = []
    original = coverage = labels = None
    hashes = {}
    for idx, p in enumerate(paths):
        hashes[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
        a = np.asarray(Image.open(p).convert('RGBA'))
        mask = a[:, :, 3] > 0
        if not np.isin(a[:, :, 3], [0, 255]).all():
            raise ValueError(f'{p.name}: expected binary source coverage')
        colors = np.unique(a[:, :, :3][mask], axis=0)
        if len(colors) != 1 or not (colors[0] == colors[0, 0]).all():
            raise ValueError(f'{p.name}: expected one grayscale color')
        if original is None:
            original = np.zeros(mask.shape, np.float32)
            coverage = np.zeros(mask.shape, np.uint16)
            labels = np.zeros(mask.shape, np.uint16)
        if mask.shape != original.shape:
            raise ValueError('Source canvases differ')
        shade = int(colors[0, 0])
        original[mask] = shade / 255
        labels[mask] = idx
        coverage += mask
        shades.append(shade)
    if not (coverage == 1).all():
        raise ValueError('Expected a complete disjoint partition of the canvas')
    return paths, shades, original, labels, hashes


def render_variant(out, name, radius, strength, shades, original, labels, texture, grain):
    target = out / name
    (target / 'layers').mkdir(parents=True)
    h, w = original.shape
    # Dark, locally contrasting pixels protect ink; this is a heuristic, not
    # a semantic outline/material segmentation.
    contrast = np.maximum(0, soften(original, 2) - original)
    protect = np.clip((.18 - original) / .12, 0, 1) * np.clip(contrast / .025, 0, 1)
    # Remove protected ink from the wash before smoothing; restoring only its
    # center afterwards would still leave a broad dark halo around each line.
    wash_coverage = np.maximum(soften(1 - protect, radius), 1e-8)
    pigment = np.clip(.96 + strength * texture + .035 * grain, .62, 1.45)
    pigment = pigment * (1 - protect) + protect
    smooth_density = np.zeros_like(original)
    weights = np.zeros_like(original)
    composed = Image.new('RGBA', (w, h), 'white')
    records = []
    for i, shade in enumerate(shades):
        mask = (labels == i).astype(np.float32)
        weight = (soften(mask * (1 - protect), radius) / wash_coverage
                  * (1 - protect) + mask * protect)
        weights += weight
        density = -np.log(max(shade, 1) / 255)
        smooth_density += density * weight
        # One black pigment, with original gray expressed as optical density.
        # Normal alpha compositing on white multiplies transmittances. Thus
        # feathered regions mix without the white gaps of naive gray RGBA layers.
        alpha = 1 - np.exp(-density * weight * pigment)
        pixels = np.zeros((h, w, 4), np.uint8)
        pixels[:, :, 3] = np.uint8(np.clip(alpha, 0, 1) * 255 + .5)
        layer = Image.fromarray(pixels)
        path = target / 'layers' / f'{i+1:02d}-source-gray-{shade:03d}.png'
        layer.save(path)
        composed = Image.alpha_composite(composed, layer)
        records.append({'file': str(path.relative_to(out)), 'source_gray': shade,
                        'pigment_rgb': [0, 0, 0]})
    error = float(np.max(np.abs(weights - 1)))
    if error > 1e-4:
        raise ValueError(f'Coverage normalization failed: {error}')
    smooth = rgba_from_gray(np.exp(-smooth_density))
    smooth.save(target / 'smoothed.png')
    composed.save(target / 'watercolor.png')
    # Reopen the actual exported layers, not just floating point intermediates.
    verification = Image.new('RGBA', (w, h), 'white')
    for row in records:
        with Image.open(out / row['file']) as im:
            verification = Image.alpha_composite(verification, im.convert('RGBA'))
    assert verification.tobytes() == composed.tobytes()
    (target / 'layers.json').write_text(json.dumps({
        'background': 'white', 'compositing': 'normal source-over',
        'note': 'Grayscale values are encoded in alpha of a common black pigment.',
        'radius': radius, 'texture_strength': strength,
        'coverage_error': error, 'layers': records}, indent=2) + '\n')
    print(name, 'done:', len(records), 'layers; exact PNG reconstruction verified', flush=True)
    return composed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--seed', type=int, default=20260922)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output must be a new directory')
    paths, shades, original, labels, hashes = load_source(args.source)
    args.output.mkdir(parents=True)
    h, w = original.shape
    rng = np.random.default_rng(args.seed)
    texture = (.5 * noise(rng, (w, h), 100) + .30 * noise(rng, (w, h), 32)
               + .13 * noise(rng, (w, h), 8))
    grain = noise(rng, (w, h), 2)
    source = rgba_from_gray(original)
    source.save(args.output / 'original.png')
    gentle = render_variant(args.output, 'gentle', 3, .14, shades, original, labels, texture, grain)
    diffuse = render_variant(args.output, 'diffuse', 7, .23, shades, original, labels, texture, grain)
    tiles = [('Original', source), ('Gentle wash', gentle), ('Diffuse wash', diffuse)]
    comparison = Image.new('RGB', (w * 3, h + 42), '#eeeeee')
    draw = ImageDraw.Draw(comparison)
    for i, (name, im) in enumerate(tiles):
        comparison.paste(im.convert('RGB'), (i*w, 42))
        draw.text((i*w+14, 12), name, fill='black', font_size=22)
    comparison.save(args.output / 'comparison.png')
    box = (100, 370, 800, 1000)
    crop_w, crop_h = box[2]-box[0], box[3]-box[1]
    detail = Image.new('RGB', (crop_w*3, crop_h+42), '#eeeeee')
    draw = ImageDraw.Draw(detail)
    for i, (name, im) in enumerate(tiles):
        detail.paste(im.crop(box).convert('RGB'), (i*crop_w, 42))
        draw.text((i*crop_w+14, 12), name, fill='black', font_size=22)
    detail.save(args.output / 'detail.png')
    for path in paths:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == hashes[path.name]
    (args.output / 'experiment.json').write_text(json.dumps({
        'source': str(args.source), 'seed': args.seed, 'size': [w, h],
        'source_sha256': hashes, 'api_calls': 0,
        'method': 'Joint normalized shade feathering, protected dark ink, optical-density washes, seeded multiscale pigment texture.',
        'limits': 'No material segmentation or fluid simulation. Broad geometric shapes may remain. Layers encode shade in alpha, not RGB.'
    }, indent=2) + '\n')


if __name__ == '__main__':
    main()
