"""Prepare and stitch registered ImageGen tiles without enlarging returned pixels.

Generation is performed separately with the built-in ImageGen tool. This module
only needs Pillow; plans and evidence live beside scratch images, not in canon.
"""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rgba(path):
    with Image.open(path) as image:
        return image.convert("RGBA")


def binary(alpha):
    return alpha.point(lambda value: 255 if value else 0)


def silhouette_iou(a, b):
    a = a.point(lambda v: 255 if v > 128 else 0)
    b = b.point(lambda v: 255 if v > 128 else 0)
    intersection = ImageChops.darker(a, b).histogram()[255]
    union = ImageChops.lighter(a, b).histogram()[255]
    return intersection / union if union else 1.0


def fit_native(raw, size):
    if raw.width < size[0] or raw.height < size[1]:
        raise ValueError(f"Native image {raw.size} is smaller than required {size}; refusing upscale")
    # Uniform fitting preserves geometry. Padding is measured in the evidence.
    fitted = ImageOps.contain(raw, size, Image.Resampling.LANCZOS)
    patch = Image.new("RGBA", size)
    offset = ((size[0] - fitted.width) // 2, (size[1] - fitted.height) // 2)
    patch.paste(fitted, offset)
    return patch, {"raw_size": list(raw.size), "fitted_size": list(fitted.size),
                   "padding_offset": list(offset), "placed_size": list(size)}


def seam(old, new):
    """Binary ownership mask: take new pixels to the right of a cheapest path.

    Dynamic programming allows a path to move one column per row. Hard ownership
    avoids averaging two misregistered pencil lines into a double stroke.
    """
    def white(image):
        backing = Image.new("RGBA", image.size, "white")
        return Image.alpha_composite(backing, image).convert("RGB")

    color = ImageChops.difference(white(old), white(new)).convert("L")
    alpha = ImageChops.difference(old.getchannel("A"), new.getchannel("A"))
    cost = ImageChops.add(color, alpha, scale=2).tobytes()
    width, height = old.size
    bias = [abs(x - (width - 1) / 2) * .01 for x in range(width)]
    previous = [cost[x] + bias[x] for x in range(width)]
    back = bytearray(width * height)
    for y in range(1, height):
        current = []
        for x in range(width):
            parent = x
            if x and previous[x - 1] < previous[parent]:
                parent = x - 1
            if x + 1 < width and previous[x + 1] < previous[parent]:
                parent = x + 1
            back[y * width + x] = parent - x + 1
            current.append(previous[parent] + cost[y * width + x] + bias[x])
        previous = current
    path = [0] * height
    path[-1] = min(range(width), key=previous.__getitem__)
    for y in range(height - 1, 0, -1):
        path[y - 1] = path[y] + back[y * width + path[y]] - 1
    mask = Image.new("L", old.size)
    draw = ImageDraw.Draw(mask)
    for y, x in enumerate(path):
        draw.line((x, y, width - 1, y), fill=255)
    return mask


def edge_mask(old, new, widths, occupied=None):
    """Intersect ownership masks along left, top, right and bottom bands."""
    width, height = old.size
    take = Image.new("L", old.size, 255)
    bands = [((0, 0, widths[0], height), None),
             ((0, 0, width, widths[1]), Image.Transpose.TRANSPOSE),
             ((width - widths[2], 0, width, height), Image.Transpose.FLIP_LEFT_RIGHT),
             ((0, height - widths[3], width, height), Image.Transpose.ROTATE_270)]
    inverse = {Image.Transpose.ROTATE_270: Image.Transpose.ROTATE_90}
    for box, transform in bands:
        if box[2] <= box[0] or box[3] <= box[1]:
            continue
        area = occupied.crop(box) if occupied is not None else None
        if area is not None and area.getbbox() is None:
            continue
        a, b = old.crop(box), new.crop(box)
        if transform is not None:
            a, b = a.transpose(transform), b.transpose(transform)
        mask = seam(a, b)
        if transform is not None:
            mask = mask.transpose(inverse.get(transform, transform))
        if area is not None:
            mask = ImageChops.lighter(mask, ImageChops.invert(area))
        take.paste(ImageChops.darker(take.crop(box), mask), box[:2])
    return take


def plan_tiles(source, columns, rows, overlap):
    bounds = source.getchannel("A").getbbox()
    if bounds is None:
        raise ValueError("Source is fully transparent")
    left, top, right, bottom = bounds
    if columns < 1 or rows < 1 or columns > right - left or rows > bottom - top or overlap < 1:
        raise ValueError("Grid must have positive nonempty cells and overlap >= 1 source pixel")
    tiles = []
    for row in range(rows):
        for column in range(columns):
            core = [left + column * (right-left) // columns,
                    top + row * (bottom-top) // rows,
                    left + (column+1) * (right-left) // columns,
                    top + (row+1) * (bottom-top) // rows]
            box = [max(0, core[0]-overlap), max(0, core[1]-overlap),
                   min(source.width, core[2]+overlap), min(source.height, core[3]+overlap)]
            if source.crop(box).getchannel("A").getbbox() is not None:
                tiles.append({"id": f"r{row+1}c{column+1}", "core": core, "box": box})
    return tiles


def prepare(args):
    source_path = args.source.resolve()
    source = rgba(source_path)
    if args.factor < 1:
        raise ValueError("Factor must be a positive integer")
    tiles = plan_tiles(source, args.columns, args.rows, args.overlap)
    args.work.mkdir(parents=True, exist_ok=False)
    for tile in tiles:
        source.crop(tile["box"]).save(args.work / (tile["id"] + "-reference.png"))
    plan = {"version": 1, "source": str(source_path), "source_sha256": digest(source_path),
            "source_size": list(source.size), "factor": args.factor, "columns": args.columns,
            "rows": args.rows, "overlap": args.overlap, "tiles": tiles}
    (args.work / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    print(f"Prepared {len(tiles)} references in {args.work}; generate each <id>-raw.png separately")


def publish(output, canvas, report):
    sidecar = output.with_suffix(".json")
    if output.exists() or sidecar.exists():
        raise ValueError(f"Output already exists: {output} or {sidecar}; choose a new output")
    output.parent.mkdir(parents=True, exist_ok=True)
    # Normalize invisible RGB without changing opaque white interiors.
    canvas.paste((0, 0, 0, 0), mask=ImageChops.invert(binary(canvas.getchannel("A"))))
    with output.open("xb") as stream:
        canvas.save(stream, format="PNG")
    report.update(output_size=list(canvas.size), output_sha256=digest(output),
                  method="uniform downsample only; minimum-error overlap ownership; no print certification")
    with sidecar.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(output)


def assemble(args):
    plan = json.loads((args.work / "plan.json").read_text())
    source = rgba(plan["source"])
    if plan["version"] != 1 or digest(plan["source"]) != plan["source_sha256"]:
        raise ValueError("Source changed since preparation, or unsupported plan")
    if plan["source_size"] != list(source.size) or type(plan["factor"]) is not int or plan["factor"] < 1:
        raise ValueError("Invalid source size or factor")
    factor = plan["factor"]
    expected = plan_tiles(source, plan["columns"], plan["rows"], plan["overlap"])
    if plan["tiles"] != expected:
        raise ValueError("Tile geometry changed; prepare a new workspace instead")
    canvas = Image.new("RGBA", (source.width * factor, source.height * factor))
    occupied = Image.new("L", canvas.size)
    coverage = Image.new("L", source.size)
    records = []
    for tile in expected:
        raw_path = args.work / (tile["id"] + "-raw.png")
        raw = rgba(raw_path)
        x0, y0, x1, y1 = tile["box"]
        size = ((x1-x0)*factor, (y1-y0)*factor)
        patch, record = fit_native(raw, size)
        reference_alpha = source.crop(tile["box"]).getchannel("A")
        record["generated_silhouette_iou"] = silhouette_iou(
            reference_alpha, patch.getchannel("A").resize(reference_alpha.size, Image.Resampling.BOX))
        if args.alpha in ("source", "source-fill"):
            # Style-only edits of white-paper artwork may return transparent
            # white interiors. Keep the approved mask and fill its RGB with
            # white before applying the new native pencil strokes.
            source_alpha = reference_alpha.resize(size, Image.Resampling.LANCZOS)
            if args.alpha == "source-fill":
                # Keep native graphite overshoots outside the original outline,
                # while restoring any erased white subject interior underneath.
                paper = Image.new("RGBA", size, "white")
                paper.putalpha(source_alpha)
                patch = Image.alpha_composite(paper, patch)
            else:
                patch = Image.alpha_composite(Image.new("RGBA", size, "white"), patch)
                patch.putalpha(source_alpha)
        iou = silhouette_iou(reference_alpha, patch.getchannel("A").resize(reference_alpha.size, Image.Resampling.BOX))
        if iou < args.min_iou:
            raise ValueError(f"{tile['id']}: silhouette IoU {iou:.3f} < {args.min_iou}")
        box = tuple(v * factor for v in tile["box"])
        old = canvas.crop(box)
        left = min(size[0], (tile["core"][0] + plan["overlap"] - x0) * factor)
        top = min(size[1], (tile["core"][1] + plan["overlap"] - y0) * factor)
        mask = edge_mask(old, patch, (left, top, 0, 0), occupied.crop(box))
        canvas.paste(Image.composite(patch, old, mask), box[:2])
        occupied.paste(255, box)
        coverage.paste(255, tuple(tile["box"]))
        records.append(dict(tile, **record, raw_sha256=digest(raw_path), silhouette_iou=iou))
        print(f"{tile['id']}: {raw.size} -> {size}, silhouette IoU {iou:.3f}")
    if ImageChops.subtract(binary(source.getchannel("A")), coverage).getbbox():
        raise ValueError("Source artwork is not fully covered")
    publish(args.output or args.work / "assembled.png", canvas,
            {"plan": plan, "tiles": records, "alpha": args.alpha})


def repair(args):
    canvas, raw = rgba(args.input), rgba(args.image)
    x0, y0, x1, y1 = args.box
    if not (0 <= x0 < x1 <= canvas.width and 0 <= y0 < y1 <= canvas.height):
        raise ValueError("Repair box must be inside the assembled canvas (output pixels)")
    size = (x1-x0, y1-y0)
    if not 0 < args.band < min(size) / 2:
        raise ValueError("Repair band must be positive and smaller than half the patch")
    old = canvas.crop(tuple(args.box))
    if args.alpha == "white":
        if old.getchannel("A").getextrema()[0] < 250:
            raise ValueError("White backing is only valid inside an opaque subject")
        raw = Image.alpha_composite(Image.new("RGBA", raw.size, "white"), raw)
    patch, record = fit_native(raw, size)
    if args.alpha == "source":
        # RGB must contain paper/subject color before reusing the exterior mask.
        patch = Image.alpha_composite(Image.new("RGBA", size, "white"), patch)
        patch.putalpha(old.getchannel("A"))
    iou = silhouette_iou(old.getchannel("A"), patch.getchannel("A"))
    if iou < args.min_iou:
        raise ValueError(f"Repair silhouette IoU {iou:.3f} < {args.min_iou}")
    mask = edge_mask(old, patch, (args.band,) * 4)
    # Keep the outermost ring unchanged so the repair cannot create a new hard edge.
    ImageDraw.Draw(mask).rectangle((0, 0, size[0]-1, size[1]-1), outline=0)
    canvas.paste(Image.composite(patch, old, mask), (x0, y0))
    publish(args.output, canvas, dict(record, input=str(args.input.resolve()),
            input_sha256=digest(args.input), raw=str(args.image.resolve()),
            raw_sha256=digest(args.image), box=args.box, band=args.band,
            alpha=args.alpha, silhouette_iou=iou))


def unit_interval(value):
    result = float(value)
    if not 0 <= result <= 1:
        raise argparse.ArgumentTypeError("Must be between 0 and 1")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_parser = commands.add_parser("prepare", help="Cut source into overlapping references")
    prepare_parser.add_argument("--source", type=Path, required=True)
    prepare_parser.add_argument("--work", type=Path, required=True, help="New scratch directory")
    prepare_parser.add_argument("--factor", type=int, required=True)
    prepare_parser.add_argument("--columns", type=int, required=True)
    prepare_parser.add_argument("--rows", type=int, required=True)
    prepare_parser.add_argument("--overlap", type=int, default=12, help="Margin on each side in source pixels")
    prepare_parser.set_defaults(run=prepare)
    assemble_parser = commands.add_parser("assemble", help="Stitch <id>-raw.png files using plan.json")
    assemble_parser.add_argument("--work", type=Path, required=True)
    assemble_parser.add_argument("--output", type=Path)
    assemble_parser.add_argument("--alpha", choices=("generated", "source", "source-fill"), default="generated",
                                help="Generated alpha, exact source mask, or source white fill with generated overshoots")
    assemble_parser.add_argument("--min-iou", type=unit_interval, default=.83)
    assemble_parser.set_defaults(run=assemble)
    repair_parser = commands.add_parser("repair", help="Insert one generated seam repair")
    repair_parser.add_argument("--input", type=Path, required=True)
    repair_parser.add_argument("--image", type=Path, required=True)
    repair_parser.add_argument("--output", type=Path, required=True)
    repair_parser.add_argument("--box", type=int, nargs=4, required=True, metavar=("X0", "Y0", "X1", "Y1"))
    repair_parser.add_argument("--band", type=int, required=True, help="Overlap band in output pixels")
    repair_parser.add_argument("--alpha", choices=("generated", "source", "white"), default="generated")
    repair_parser.add_argument("--min-iou", type=unit_interval, default=.93)
    repair_parser.set_defaults(run=repair)
    args = parser.parse_args()
    try:
        args.run(args)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"Slicer: {exc}\n")


if __name__ == "__main__":
    main()
