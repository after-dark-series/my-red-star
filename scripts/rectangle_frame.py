"""Draw a plain rectangular frame from integer geometry at its native size.

No source raster is read or enlarged. Padding and ink are pixels at the supplied
size; their sum is the nine-slice inset. Does not apply to textured artwork.
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw


def rectangle(size, *, padding=4, ink=12):
    width, height = size
    if padding < 0 or ink < 1 or min(size) <= 2 * (padding + ink):
        raise ValueError('Frame must have positive ink and an open interior')
    image = Image.new('RGBA', size)
    ImageDraw.Draw(image).rectangle(
        (padding, padding, width-padding-1, height-padding-1),
        outline=(0, 0, 0, 255), width=ink)
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--width', type=int, required=True)
    parser.add_argument('--height', type=int, required=True)
    parser.add_argument('--padding', type=int, default=4)
    parser.add_argument('--ink', type=int, default=12)
    args = parser.parse_args()
    image = rectangle((args.width, args.height), padding=args.padding, ink=args.ink)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('xb') as stream:
        image.save(stream, format='PNG')


if __name__ == '__main__':
    main()
