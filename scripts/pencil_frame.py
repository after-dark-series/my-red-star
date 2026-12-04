"""Rasterize a restrained pencil-study frame from an exact polygon aperture.

The curves are native geometry, not an enlargement or filter of a source PNG.
Coordinates and stroke widths use page pixels; output uses --factor samples per
page pixel. A second, lighter drawing decision supplies the double-line style.
"""
import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw


def offset_polygon(points, distance):
    """Offset a clockwise (image-coordinate) convex aperture outwards."""
    lines = []
    for a, b in zip(points, points[1:] + points[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        if not length:
            raise ValueError('Repeated polygon point')
        lines.append(((a[0] + distance * dy / length,
                       a[1] - distance * dx / length), (dx, dy)))
    vertices = []
    for i, (b, v) in enumerate(lines):
        a, u = lines[i - 1]
        cross = u[0] * v[1] - u[1] * v[0]
        if abs(cross) < 1e-8:
            raise ValueError('Adjacent edges must intersect')
        t = ((b[0]-a[0])*v[1] - (b[1]-a[1])*v[0]) / cross
        vertices.append((a[0] + t*u[0], a[1] + t*u[1]))
    return vertices


def frame(size, aperture, factor=2):
    if factor < 2:
        raise ValueError('At least two samples per page pixel are required')
    # Integrate the analytic stroke area at 2x the final pixel density.
    sampling = factor * 2
    result = Image.new('RGBA', (size[0]*sampling, size[1]*sampling))
    vertices = offset_polygon(aperture, 8)
    # Hand-defined, low-frequency stroke decisions; no grain or random jitter.
    decisions = [(0, -0.65, 0.45, 2.8, 235),
                 (2.2, 0.45, -0.55, 0.85, 128)]
    for pass_no, (offset, bend_a, bend_b, width, alpha) in enumerate(decisions):
        overlay = Image.new('RGBA', result.size)
        draw = ImageDraw.Draw(overlay)
        for edge, (a, b) in enumerate(zip(vertices, vertices[1:]+vertices[:1])):
            dx, dy = b[0]-a[0], b[1]-a[1]
            length = math.hypot(dx, dy)
            ux, uy = dx/length, dy/length
            nx, ny = uy, -ux
            # A slight overshoot is visible at each architectural corner.
            overshoot = 2.5 if pass_no == 0 else 4.0
            count = max(80, math.ceil(length * 2))
            left, right = [], []
            for j in range(count+1):
                t = j/count
                distance = -overshoot + t*(length+2*overshoot)
                bend = 3*(1-t)**2*t*bend_a + 3*(1-t)*t*t*bend_b
                if edge % 2:
                    bend = -bend
                cx = a[0] + ux*distance + nx*(offset+bend)
                cy = a[1] + uy*distance + ny*(offset+bend)
                pressure = 0.62 + 0.38*math.sin(math.pi*(0.1+0.8*t))
                radius = width*pressure/2
                left.append(((cx+nx*radius)*sampling, (cy+ny*radius)*sampling))
                right.append(((cx-nx*radius)*sampling, (cy-ny*radius)*sampling))
            draw.polygon(left+right[::-1], fill=(25, 25, 25, alpha))
        result = Image.alpha_composite(result, overlay)
    return result.resize((size[0]*factor, size[1]*factor), Image.Resampling.LANCZOS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--width', type=int, required=True)
    parser.add_argument('--height', type=int, required=True)
    parser.add_argument('--aperture', required=True, help='JSON clockwise polygon in page pixels')
    parser.add_argument('--factor', type=int, default=2)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    image = frame((args.width, args.height), json.loads(args.aperture), args.factor)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('xb') as stream:
        image.save(stream, format='PNG', dpi=(300*args.factor, 300*args.factor))


if __name__ == '__main__':
    main()
