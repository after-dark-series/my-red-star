"""Deterministic, fitted panel descriptions using a bundled Czech-capable font."""
from functools import lru_cache
from pathlib import Path
import re
import unicodedata

from PIL import Image, ImageDraw, ImageFont
import yaml

FONT = Path(__file__).with_name("fonts") / "LiberationSans-Regular.ttf"


def description_text(obj, root):
    """Resolve content only; Scene text never changes layer placement or draw order."""
    instance_id = re.sub(r"-instance-\d+$", "", obj.id)
    match = re.fullmatch(r"(P(0|[1-9]\d*)W([1-9]\d*))(?:-(.+))?", instance_id)
    if not match:
        raise ValueError(f"Object {obj.id}: enableDescription() requires a PnWn-subject id")
    window_id, page, _, subject_id = match.groups()
    page = int(page)
    left = page - page % 2
    spread = "001" if page == 1 else f"{left:03d}_{left + 1:03d}"
    from render.xml import page_source
    unified = page_source(root, page)
    data = obj._description_manifest
    if data is None and unified.suffix == '.xml' and unified.is_file():
        from render.xml import read, manifest_document
        node = read(unified)
        if node.get('version') == '2':
            data = manifest_document(node)
    directory = (root / "03_windows").resolve()
    path = (directory / spread / f"{window_id}.xml").resolve()
    if not path.exists():
        path = path.with_suffix('.yaml')  # Legacy fixtures/imports only.
    if data is not None:
        path = obj._description_path or unified
    elif not path.is_relative_to(directory) or not path.is_file():
        raise ValueError(f"Object {obj.id}: missing window manifest: {path}")
    elif path.suffix == '.xml':
        from render.xml import read, window_manifest
        data = window_manifest(read(path))
    else:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    entry = data.get(window_id) if isinstance(data, dict) else None
    if not isinstance(entry, dict):
        raise ValueError(f"Object {obj.id}: missing {window_id} entry in {path}")

    def normalized_path(value):
        return value.removeprefix("/my-red-star/") if isinstance(value, str) else None

    def text(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Object {obj.id}: missing or empty Description in {path}")
        return value.strip()

    png = obj._png_path
    if isinstance(entry.get('Description'), str):
        return text(entry['Description'])
    if subject_id in (None, "composition") or (png and png == normalized_path(entry.get("Output"))):
        lines = entry.get("Composition")
        if not isinstance(lines, list) or not lines:
            raise ValueError(f"Object {obj.id}: missing Composition in {path}")
        return "\n".join(text(line) for line in lines)

    objects = entry.get("Objects", [])
    if not isinstance(objects, list) or any(not isinstance(item, dict) for item in objects):
        raise ValueError(f"Object {obj.id}: invalid Objects in {path}")
    plan = entry.get("Decomposition") or {}
    layers = plan.get("Layers", []) if isinstance(plan, dict) else []
    # Prefer the actual output path, then the stable layer ID. Grouped layers
    # display their members' descriptions, not extraction instructions.
    matching = [layer for layer in layers if isinstance(layer, dict) and
                ((png and normalized_path(layer.get("Output")) == png)
                 or Path(str(layer.get("Output", ""))).stem == instance_id)]
    source_matches = [item for item in objects if png and normalized_path(item.get("Source")) == png]
    if not matching and source_matches:
        if len(source_matches) != 1:
            raise ValueError(f"Object {obj.id}: ambiguous matching Source in {path}")
        return text(source_matches[0].get("Description"))
    if not matching:
        matching = [layer for layer in layers if isinstance(layer, dict) and layer.get("Id") == subject_id]
    if matching:
        if len(matching) != 1:
            raise ValueError(f"Object {obj.id}: ambiguous description layer in {path}")
        members = matching[0].get("Members", [])
        if not isinstance(members, list) or not members:
            raise ValueError(f"Object {obj.id}: missing layer Members in {path}")
        descriptions = []
        for member in members:
            candidates = [item for item in objects if item.get("Name") == member]
            if len(candidates) != 1:
                raise ValueError(f"Object {obj.id}: missing or ambiguous member {member!r} in {path}")
            descriptions.append(text(candidates[0].get("Description")))
        return "\n".join(descriptions)

    normalize = lambda value: re.sub(r"[^a-z0-9]", "", str(value).lower())
    candidates = [item for item in objects if normalize(item.get("Name")) == normalize(subject_id)]
    if len(candidates) != 1:
        raise ValueError(f"Object {obj.id}: missing or ambiguous matching object in {path}")
    return text(candidates[0].get("Description"))


@lru_cache(maxsize=128)
def _font(size):
    # BASIC avoids host-dependent availability of the optional RAQM engine.
    return ImageFont.truetype(str(FONT), size, layout_engine=ImageFont.Layout.BASIC)


def _wrap(text, font, width):
    """Preserve explicit paragraph breaks; split overlong words without loss."""
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if font.getlength(candidate) <= width:
                line = candidate
                continue
            if line:
                lines.append(line)
            line = ""
            for character in word:
                if line and font.getlength(line + character) > width:
                    lines.append(line)
                    line = ""
                line += character
        lines.append(line)
    return "\n".join(lines)


def _interior_rectangle(mask):
    """Largest axis-aligned rectangle inside a rasterized polygon, O(w*h).

    Descriptions must remain legible in sloped/concave panels, rather than
    placing text in the bounding box and clipping off letters afterwards.
    """
    width, height = mask.size
    pixels = mask.tobytes()
    heights = [0] * (width + 1)
    best, area = None, 0
    for y in range(height):
        row = pixels[y * width:(y + 1) * width]
        stack = []
        for x in range(width + 1):
            heights[x] = heights[x] + 1 if x < width and row[x] else 0
            start = x
            while stack and stack[-1][1] > heights[x]:
                left, h = stack.pop()
                candidate_area = (x - left) * h
                if candidate_area > area:
                    best, area = (left, y + 1 - h, x, y + 1), candidate_area
                start = left
            if not stack or stack[-1][1] < heights[x]:
                stack.append((start, heights[x]))
    if best is None:
        raise ValueError("Description clip has no usable interior")
    return best


def _paint_text(size, text, points=None):
    image = Image.new("RGBA", size, "white")
    bounds = (0, 0, *size)
    if points:
        mask = Image.new("L", size)
        ImageDraw.Draw(mask).polygon(points, fill=255)
        bounds = _interior_rectangle(mask)
    left, top, right, bottom = bounds
    padding = max(1, round(min(right - left, bottom - top) * 0.05))
    width, height = right - left - 2 * padding, bottom - top - 2 * padding
    if min(width, height) <= 0:
        raise ValueError("Description panel is too small for text")
    draw = ImageDraw.Draw(image)
    text = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n")).strip()

    def layout(font_size):
        font = _font(font_size)
        wrapped = _wrap(text, font, width)
        spacing = max(1, round(font_size * 0.2))
        bbox = draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=spacing, align="center")
        return wrapped, font, spacing, bbox

    low, high, best = 1, max(1, height * 2), None
    while low <= high:
        mid = (low + high) // 2
        candidate = layout(mid)
        x0, y0, x1, y1 = candidate[3]
        if x1 - x0 <= width and y1 - y0 <= height:
            best = candidate
            low = mid + 1
        else:
            high = mid - 1
    if best is None:
        raise ValueError("Description is too long to fit in this panel even at 1 px")
    wrapped, font, spacing, (x0, y0, x1, y1) = best
    x = left + padding + (width - (x1 - x0)) / 2 - x0
    y = top + padding + (height - (y1 - y0)) / 2 - y0
    draw.multiline_text((x, y), wrapped, font=font, fill="black", spacing=spacing, align="center")
    return image


def description_source(obj, root):
    """Return a text raster and its placement without requiring generated art.

    Clips are page-local panel geometry, so descriptions there remain upright
    and do not inherit artwork-specific offsets, scales, rotations or flips.
    Without clips, a description behaves like a normally placed raster object.
    """
    metadata = obj.metadata
    clip, points = metadata.get("clip"), metadata.get("clip_polygon")
    if clip or points:
        if points:
            xs, ys = zip(*points)
            bounds = [min(xs), min(ys), max(xs), max(ys)]
            if clip:
                bounds = [max(clip[0], bounds[0]), max(clip[1], bounds[1]),
                          min(clip[2], bounds[2]), min(clip[3], bounds[3])]
        else:
            bounds = clip
        left, top, right, bottom = map(round, bounds)
        size = (right - left, bottom - top)
        if min(size) <= 0:
            raise ValueError(f"Object {obj.id}: description clip has no usable interior")
        local_points = [(round(x) - left, round(y) - top) for x, y in points] if points else None
        metadata.update(position=[left, top], anchor="top_left", scale=1.0,
                        rotation_deg=0.0, flip_x=False, flip_y=False)
    else:
        local_points = None
        size = metadata.get("native_size")
        if size is None:
            try:
                path = (root / obj.png_path).resolve()
            except ValueError as exc:
                raise ValueError(f"Object {obj.id}: description needs set_clip(), "
                                 "set_native_size() or a PNG to determine its size") from exc
            if not any(path.is_relative_to((root / folder).resolve())
                       for folder in ("03_composition", "04_objects", "05_masks")):
                raise ValueError(f"Object {obj.id}: PNG path escapes its asset directory")
            if obj.png_path.startswith('05_masks/') and not path.is_file():
                from .masks import ensure
                ensure(root, obj.png_path)
            with Image.open(path) as source:
                size = source.size
        size = metadata.get("nine_slice", {}).get("size", size)
    # Fit directly to the final size instead of nine-slicing the text itself.
    metadata.pop("nine_slice", None)
    metadata.pop("effect", None)
    return _paint_text(tuple(size), description_text(obj, root), local_points), metadata
