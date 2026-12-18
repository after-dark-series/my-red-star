from __future__ import annotations

import math
import os
import re
import runpy
import sys
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageChops, ImageDraw, ImageFilter


ROOT = Path(__file__).resolve().parent.parent
PROJECT_ENV = ROOT / ".env"


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or value == "":
        raise RuntimeError(
            f"Missing required environment variable: {name}\n"
            f"Expected it to be exported before running the renderer.\n"
            f"Typical env file: {PROJECT_ENV}"
        )
    return value


def _number(value, *, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RuntimeError(f"{label} must be a number, got {value!r}")
    return float(value)


def _parse_xy(value, *, label: str) -> tuple[float, float]:
    if isinstance(value, list) and len(value) == 2:
        return _number(value[0], label=f"{label}[0]"), _number(
            value[1], label=f"{label}[1]"
        )
    raise RuntimeError(f"{label} must be [x,y]")


def _parse_scale(value) -> tuple[float, float]:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        scale = float(value)
        if scale <= 0:
            raise RuntimeError("scale must be > 0")
        return scale, scale
    if isinstance(value, list) and len(value) == 2:
        sx = _number(value[0], label="scale[0]")
        sy = _number(value[1], label="scale[1]")
        if sx <= 0 or sy <= 0:
            raise RuntimeError("scale values must be > 0")
        return sx, sy
    raise RuntimeError("scale must be a number or [scale_x, scale_y]")


def _named_anchor(name: str, width: int, height: int) -> tuple[float, float]:
    anchors = {
        "top_left": (0.0, 0.0),
        "top_center": (width / 2.0, 0.0),
        "top_right": (float(width), 0.0),
        "center_left": (0.0, height / 2.0),
        "center": (width / 2.0, height / 2.0),
        "center_right": (float(width), height / 2.0),
        "bottom_left": (0.0, float(height)),
        "bottom_center": (width / 2.0, float(height)),
        "bottom_right": (float(width), float(height)),
    }
    try:
        return anchors[name]
    except KeyError as exc:
        raise RuntimeError(
            f"Unknown named anchor {name!r}; expected one of: "
            + ", ".join(anchors)
        ) from exc


def _parse_anchor(metadata: dict, width: int, height: int) -> tuple[float, float]:
    value = metadata["anchor"]
    if isinstance(value, str):
        return _named_anchor(value, width, height)
    if isinstance(value, list) and len(value) == 2:
        return _parse_xy(value, label="anchor")
    raise RuntimeError(
        "anchor must be a named anchor string or [x,y]"
    )


def _apply_opacity(image: Image.Image, opacity: float) -> Image.Image:
    opacity = max(0.0, min(1.0, opacity))
    if opacity == 1.0:
        return image
    image = image.copy()
    alpha = image.getchannel("A")
    alpha = alpha.point(lambda value: round(value * opacity))
    image.putalpha(alpha)
    return image


def _gaussian_blur_preserve_alpha(image: Image.Image, radius: float) -> Image.Image:
    """Blur layer colors without expanding its silhouette/alpha mask.

    Pillow's normal RGBA GaussianBlur blurs alpha too, which makes transparent
    object edges spread outward and visually thickens black outlines.  Work in
    premultiplied-alpha RGBa mode so edge colors blur correctly, then restore
    the original alpha channel exactly.
    """
    if radius <= 0.0:
        return image
    original_alpha = image.getchannel("A")
    premultiplied = image.convert("RGBa")
    blurred = premultiplied.filter(ImageFilter.GaussianBlur(radius=radius)).convert("RGBA")
    blurred.putalpha(original_alpha)
    return blurred


def _apply_brightness(image: Image.Image, value: float) -> Image.Image:
    """Mix RGB toward white/black; keep the source silhouette and coverage exact."""
    if not math.isfinite(value) or not -1 <= value <= 1:
        raise ValueError('Brightness must be between -1 and 1')
    if value == 0:
        return image
    lut = [round(c + (255 - c) * value if value > 0 else c * (1 + value)) for c in range(256)]
    rgb = image.convert('RGB').point(lut * 3).convert('RGBA')
    rgb.putalpha(image.getchannel('A'))
    return rgb


def _nine_slice(source: Image.Image, config: dict) -> Image.Image:
    """Keep native corners and perpendicular edge widths while changing size."""
    width, height = config["size"]
    left, top, right, bottom = config["borders"]
    sw, sh = source.size
    if sw <= left + right or sh <= top + bottom:
        raise RuntimeError("Nine-slice borders leave no interior in the source PNG")
    if (width, height) == source.size:
        return source
    output = Image.new("RGBA", (width, height))
    sx, sy = [0, left, sw - right, sw], [0, top, sh - bottom, sh]
    dx, dy = [0, left, width - right, width], [0, top, height - bottom, height]
    for row in range(3):
        for col in range(3):
            size = (dx[col + 1] - dx[col], dy[row + 1] - dy[row])
            if not all(size):
                continue
            tile = source.crop((sx[col], sy[row], sx[col + 1], sy[row + 1]))
            if tile.size != size:
                tile = tile.resize(size, Image.Resampling.LANCZOS)
            output.paste(tile, (dx[col], dy[row]))
    return output


def _transform_layer(
    source: Image.Image,
    metadata: dict,
) -> tuple[Image.Image, tuple[float, float]]:
    image = source.convert("RGBA")
    fill = metadata.get('silhouette_fill')
    if fill is not None:
        if not isinstance(fill, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', fill):
            raise ValueError('Silhouette fill must use #RRGGBB')
        alpha = image.getchannel('A')
        gain = _number(metadata.get('silhouette_alpha_gain', 1), label='silhouette_alpha_gain')
        if not 1 <= gain <= 255:
            raise ValueError('Silhouette alpha gain must be between 1 and 255')
        if gain != 1:
            alpha = alpha.point(lambda a: min(255, round(a * gain)))
        image = Image.new('RGBA', image.size, fill)
        image.putalpha(alpha)
    image = _apply_brightness(image, _number(metadata.get('brightness', 0), label='brightness'))
    if metadata.get("nine_slice") is not None:
        image = _nine_slice(image, metadata["nine_slice"])
    source_w, source_h = image.size
    anchor_x, anchor_y = _parse_anchor(metadata, source_w, source_h)

    flip_x = bool(metadata.get("flip_x", False))
    flip_y = bool(metadata.get("flip_y", False))
    if flip_x:
        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        anchor_x = source_w - anchor_x
    if flip_y:
        image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        anchor_y = source_h - anchor_y

    scale_x, scale_y = _parse_scale(metadata.get("scale", 1.0))
    scaled_w = max(1, round(source_w * scale_x))
    scaled_h = max(1, round(source_h * scale_y))
    if (scaled_w, scaled_h) != image.size:
        image = image.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)
    anchor_x *= scaled_w / source_w
    anchor_y *= scaled_h / source_h

    rotation_deg = _number(metadata.get("rotation_deg", 0.0), label="rotation_deg")
    if rotation_deg != 0.0:
        # Rotate around the explicit layer anchor. A padded square keeps the anchor
        # at a known center; after rotation we crop transparent padding and carry
        # the anchor through that crop.
        far_x = max(anchor_x, scaled_w - anchor_x)
        far_y = max(anchor_y, scaled_h - anchor_y)
        radius = max(1, int(math.ceil(math.hypot(far_x, far_y))) + 2)
        side = radius * 2 + 1
        padded = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        paste_x = round(radius - anchor_x)
        paste_y = round(radius - anchor_y)
        padded.alpha_composite(image, dest=(paste_x, paste_y))
        rotated = padded.rotate(
            rotation_deg,
            resample=Image.Resampling.BICUBIC,
            expand=False,
            center=(radius, radius),
        )
        bbox = rotated.getbbox()
        if bbox is None:
            image = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
            anchor_x = 0.0
            anchor_y = 0.0
        else:
            image = rotated.crop(bbox)
            anchor_x = radius - bbox[0]
            anchor_y = radius - bbox[1]

    gaussian_blur_px = _number(metadata.get("gaussian_blur_px", 0.0), label="gaussian_blur_px")
    if gaussian_blur_px < 0.0:
        raise RuntimeError("gaussian_blur_px must be >= 0.0")
    if gaussian_blur_px > 0.0:
        image = _gaussian_blur_preserve_alpha(image, gaussian_blur_px)

    opacity = _number(metadata.get("opacity", 1.0), label="opacity")
    if not 0.0 <= opacity <= 1.0:
        raise RuntimeError("opacity must be between 0.0 and 1.0")
    image = _apply_opacity(image, opacity)

    blend_mode = str(metadata.get("blend_mode", "normal")).lower()
    if blend_mode not in ("normal", "multiply"):
        raise RuntimeError(
            f"Unsupported blend_mode={blend_mode!r}; expected normal or multiply."
        )

    return image, (anchor_x, anchor_y)


def _parse_clip(metadata: dict) -> tuple[int, int, int, int] | None:
    value = metadata.get("clip")
    if value is None:
        return None
    if not isinstance(value, list) or len(value) != 4:
        raise RuntimeError("clip must be null or [left, top, right, bottom]")
    return tuple(int(round(_number(v, label="clip value"))) for v in value)  # type: ignore[return-value]


def _parse_clip_polygon(metadata: dict) -> tuple[tuple[int, int], ...] | None:
    value = metadata.get("clip_polygon")
    if value is None:
        return None
    if not isinstance(value, list) or len(value) < 3:
        raise RuntimeError("clip_polygon must be null or a list of at least 3 [x,y] points")
    points: list[tuple[int, int]] = []
    for index, point in enumerate(value):
        x, y = _parse_xy(point, label=f"clip_polygon[{index}]")
        points.append((int(round(x)), int(round(y))))
    return tuple(points)


def _parse_clip_regions(metadata: dict):
    value = metadata.get('clip_regions')
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or not 1 <= len(value) <= 64:
        raise RuntimeError('clip_regions must contain 1–64 rectangles')
    return tuple(_parse_clip({'clip': list(region)}) for region in value)


def _region_mask(size, regions, offset_x, offset_y):
    mask = Image.new('L', size, 0)
    draw = ImageDraw.Draw(mask)
    for left, top, right, bottom in regions:
        if right > left and bottom > top:
            draw.rectangle((left + offset_x, top + offset_y,
                            right + offset_x - 1, bottom + offset_y - 1), fill=255)
    return mask


def _parse_clip_feather(metadata: dict) -> float:
    value = _number(metadata.get("clip_feather_px", 0.0), label="clip_feather_px")
    if value < 0.0:
        raise RuntimeError("clip_feather_px must be >= 0.0")
    return value


def _raster_clip_mask(
    size: tuple[int, int],
    *,
    page_left: int,
    page_top: int,
    canvas_size: tuple[int, int],
    clip: tuple[int, int, int, int] | None,
    clip_polygon: tuple[tuple[int, int], ...] | None,
    feather_px: float,
    clip_regions=None,
) -> Image.Image | None:
    if clip_polygon is None and clip_regions is None and feather_px <= 0.0:
        return None

    width, height = size
    if feather_px <= 0.0:
        mask = Image.new("L", size, 255)
        if clip_polygon is not None:
            mask = Image.new('L', size, 0)
            shifted = [(px - page_left, py - page_top) for px, py in clip_polygon]
            ImageDraw.Draw(mask).polygon(shifted, fill=255)
        if clip_regions is not None:
            mask = ImageChops.multiply(mask, _region_mask(size, clip_regions, -page_left, -page_top))
        return mask

    padding = max(2, int(math.ceil(feather_px * 3.0)))
    padded_size = (width + (padding * 2), height + (padding * 2))
    offset_x = padding - page_left
    offset_y = padding - page_top

    masks: list[Image.Image] = []
    if clip_regions is not None:
        masks.append(_region_mask(padded_size, clip_regions, offset_x, offset_y))
    if clip is not None:
        clip_left, clip_top, clip_right, clip_bottom = clip
        rect_mask = Image.new("L", padded_size, 0)
        ImageDraw.Draw(rect_mask).rectangle(
            (
                clip_left + offset_x,
                clip_top + offset_y,
                clip_right + offset_x - 1,
                clip_bottom + offset_y - 1,
            ),
            fill=255,
        )
        masks.append(rect_mask)

    if clip_polygon is not None:
        polygon_mask = Image.new("L", padded_size, 0)
        shifted = [(px + offset_x, py + offset_y) for px, py in clip_polygon]
        ImageDraw.Draw(polygon_mask).polygon(shifted, fill=255)
        masks.append(polygon_mask)

    if not masks:
        page_mask = Image.new("L", padded_size, 0)
        ImageDraw.Draw(page_mask).rectangle(
            (
                offset_x,
                offset_y,
                canvas_size[0] + offset_x - 1,
                canvas_size[1] + offset_y - 1,
            ),
            fill=255,
        )
        masks.append(page_mask)

    mask = masks[0]
    for next_mask in masks[1:]:
        mask = ImageChops.multiply(mask, next_mask)

    mask = mask.filter(ImageFilter.GaussianBlur(radius=feather_px))
    return mask.crop((padding, padding, padding + width, padding + height))


def _composite_clipped(
    canvas: Image.Image,
    layer: Image.Image,
    x: int,
    y: int,
    clip: tuple[int, int, int, int] | None,
    clip_polygon: tuple[tuple[int, int], ...] | None = None,
    clip_feather_px: float = 0.0,
    blend_mode: str = "normal",
    clip_regions=None,
) -> None:
    clip_left, clip_top, clip_right, clip_bottom = clip or (0, 0, canvas.width, canvas.height)
    left = max(0, x, clip_left)
    top = max(0, y, clip_top)
    right = min(canvas.width, x + layer.width, clip_right)
    bottom = min(canvas.height, y + layer.height, clip_bottom)
    if right <= left or bottom <= top:
        return

    source_box = (left - x, top - y, right - x, bottom - y)
    piece = layer.crop(source_box)

    mask = _raster_clip_mask(
        piece.size,
        page_left=left,
        page_top=top,
        canvas_size=canvas.size,
        clip=clip,
        clip_polygon=clip_polygon,
        feather_px=clip_feather_px,
        clip_regions=clip_regions,
    )
    if mask is not None:
        piece.putalpha(ImageChops.multiply(piece.getchannel("A"), mask))
        if piece.getchannel("A").getbbox() is None:
            return

    if blend_mode == "multiply":
        backdrop = canvas.crop((left, top, right, bottom))
        source_rgb = piece.convert("RGB")
        multiplied = ImageChops.multiply(source_rgb, backdrop.convert("RGB"))
        # Blend only where a backdrop exists, then do ordinary source-over.
        # This also preserves source color on a transparent export canvas.
        blended = Image.composite(multiplied, source_rgb, backdrop.getchannel("A"))
        blended.putalpha(piece.getchannel("A"))
        piece = blended
    elif blend_mode != "normal":
        raise RuntimeError(f"Unsupported blend_mode={blend_mode!r}")
    canvas.alpha_composite(piece, dest=(left, top))



def _blur_under_region(
    canvas: Image.Image,
    *,
    radius: float,
    clip: tuple[int, int, int, int] | None,
    clip_polygon: tuple[tuple[int, int], ...] | None = None,
    clip_regions=None,
) -> None:
    """Blur already-composited page content inside one shared mask.

    This is intended for a glass/focus effect: background layers are rendered
    normally, this pass blurs the flattened content once, and later layers
    (for example the in-focus character) stay sharp.
    """
    if radius <= 0.0:
        return

    clip_left, clip_top, clip_right, clip_bottom = clip or (
        0,
        0,
        canvas.width,
        canvas.height,
    )
    left = max(0, clip_left)
    top = max(0, clip_top)
    right = min(canvas.width, clip_right)
    bottom = min(canvas.height, clip_bottom)
    if right <= left or bottom <= top:
        return

    original = canvas.crop((left, top, right, bottom))
    blurred = original.filter(ImageFilter.GaussianBlur(radius=radius))

    if clip_polygon is None and clip_regions is None:
        canvas.paste(blurred, (left, top))
        return

    mask = _raster_clip_mask(original.size, page_left=left, page_top=top, canvas_size=canvas.size,
                             clip=clip, clip_polygon=clip_polygon, clip_regions=clip_regions, feather_px=0)
    composited = Image.composite(blurred, original, mask)
    canvas.paste(composited, (left, top))


def _load_corner_crumple_config(metadata: dict) -> dict:
    inline_config = metadata.get("corner_crumple")
    if not isinstance(inline_config, dict):
        raise RuntimeError("corner_crumple effect requires an inline corner_crumple object")
    config = inline_config.copy()

    for key in ("clip", "clip_polygon", "clip_regions", "clip_feather_px", "strength", "light_strength"):
        if key in metadata and metadata[key] is not None:
            config[key] = metadata[key]

    return config


def _parse_corner_crumple_creases(config: dict) -> list[dict]:
    raw_creases: list[dict] = []
    corners = config.get("corners")
    if isinstance(corners, dict):
        for corner_name, corner in corners.items():
            if not isinstance(corner, dict):
                raise RuntimeError(f"corner_crumple.corners.{corner_name} must be an object")
            if corner.get("enabled", True) is False:
                continue
            creases = corner.get("creases", [])
            if not isinstance(creases, list):
                raise RuntimeError(f"corner_crumple.corners.{corner_name}.creases must be a list")
            for crease_index, crease in enumerate(creases):
                if not isinstance(crease, dict):
                    raise RuntimeError(
                        f"corner_crumple.corners.{corner_name}.creases[{crease_index}] "
                        "must be an object"
                    )
                raw_creases.append(crease)
    else:
        creases = config.get("creases", [])
        if not isinstance(creases, list):
            raise RuntimeError("corner_crumple.creases must be a list")
        raw_creases = [crease for crease in creases if isinstance(crease, dict)]
        if len(raw_creases) != len(creases):
            raise RuntimeError("corner_crumple creases must be objects")

    parsed: list[dict] = []
    for index, crease in enumerate(raw_creases):
        line = crease.get("line")
        if not isinstance(line, list) or len(line) != 2:
            raise RuntimeError(f"corner_crumple crease {index}.line must be two [x,y] points")
        x1, y1 = _parse_xy(line[0], label=f"corner_crumple crease {index}.line[0]")
        x2, y2 = _parse_xy(line[1], label=f"corner_crumple crease {index}.line[1]")
        center = _parse_xy(crease.get("center"), label=f"corner_crumple crease {index}.center")
        radius = _number(crease.get("radius_px"), label=f"corner_crumple crease {index}.radius_px")
        sigma = _number(crease.get("sigma_px"), label=f"corner_crumple crease {index}.sigma_px")
        displacement = _number(
            crease.get("displacement_px"),
            label=f"corner_crumple crease {index}.displacement_px",
        )
        light = _number(crease.get("light_px"), label=f"corner_crumple crease {index}.light_px")
        sign = _number(crease.get("displacement_sign", 1.0), label="displacement_sign")
        if radius <= 0.0 or sigma <= 0.0:
            raise RuntimeError("corner_crumple radius_px and sigma_px must be > 0")
        line_dx = x2 - x1
        line_dy = y2 - y1
        line_len = math.hypot(line_dx, line_dy)
        if line_len <= 0.0:
            raise RuntimeError("corner_crumple crease line length must be > 0")
        tx = line_dx / line_len
        ty = line_dy / line_len
        parsed.append(
            {
                "p1": (x1, y1),
                "p2": (x2, y2),
                "center": center,
                "radius": radius,
                "sigma": sigma,
                "displacement": displacement,
                "light": light,
                "sign": sign,
                "tx": tx,
                "ty": ty,
                "nx": -ty,
                "ny": tx,
                "len": line_len,
            }
        )
    return parsed


def _corner_crumple_bounds(
    canvas_size: tuple[int, int],
    clip: tuple[int, int, int, int] | None,
    clip_polygon: tuple[tuple[int, int], ...] | None,
    creases: list[dict],
    clip_regions=None,
) -> tuple[int, int, int, int]:
    bounds: list[tuple[int, int, int, int]] = []
    if clip_regions is not None:
        bounds.extend(clip_regions)
    if clip is not None:
        bounds.append(clip)
    if clip_polygon is not None:
        xs = [point[0] for point in clip_polygon]
        ys = [point[1] for point in clip_polygon]
        bounds.append((min(xs), min(ys), max(xs), max(ys)))
    if not bounds:
        for crease in creases:
            cx, cy = crease["center"]
            radius = crease["radius"] + abs(crease["displacement"]) + 4
            bounds.append(
                (
                    int(math.floor(cx - radius)),
                    int(math.floor(cy - radius)),
                    int(math.ceil(cx + radius)),
                    int(math.ceil(cy + radius)),
                )
            )
    left = max(0, min(bound[0] for bound in bounds))
    top = max(0, min(bound[1] for bound in bounds))
    right = min(canvas_size[0], max(bound[2] for bound in bounds))
    bottom = min(canvas_size[1], max(bound[3] for bound in bounds))
    return left, top, right, bottom


def _corner_crumple_values(
    x: float,
    y: float,
    creases: list[dict],
    *,
    strength: float,
    light_strength: float,
) -> tuple[float, float, float, float]:
    displacement_x = 0.0
    displacement_y = 0.0
    shade = 0.0
    energy = 0.0

    for crease in creases:
        center_x, center_y = crease["center"]
        radius_distance = math.hypot(x - center_x, y - center_y)
        if radius_distance > crease["radius"]:
            continue

        gate = math.cos((radius_distance / crease["radius"]) * math.pi / 2.0) ** 2
        p1_x, p1_y = crease["p1"]
        vx = x - p1_x
        vy = y - p1_y
        along_line = vx * crease["tx"] + vy * crease["ty"]
        padding = max(50.0, crease["sigma"] * 3.0)
        if along_line < -padding or along_line > crease["len"] + padding:
            continue

        along_gate = 1.0
        if along_line < 0.0:
            along_gate = max(0.0, 1.0 + (along_line / padding))
        elif along_line > crease["len"]:
            along_gate = max(0.0, 1.0 - ((along_line - crease["len"]) / padding))

        normal_distance = vx * crease["nx"] + vy * crease["ny"]
        band = (
            math.exp(-(normal_distance * normal_distance) / (2 * crease["sigma"] * crease["sigma"]))
            * gate
            * along_gate
        )
        displacement_x += crease["sign"] * crease["nx"] * crease["displacement"] * strength * band
        displacement_y += crease["sign"] * crease["ny"] * crease["displacement"] * strength * band

        side = max(-1.0, min(1.0, normal_distance / (crease["sigma"] * 0.85)))
        shade += crease["light"] * light_strength * band * (-side)
        core_sigma = crease["sigma"] * 0.18
        core = (
            math.exp(-(normal_distance * normal_distance) / (2 * core_sigma * core_sigma))
            * gate
            * along_gate
        )
        shade -= crease["light"] * light_strength * 0.55 * core
        energy = max(energy, band)

    return displacement_x, displacement_y, shade, energy


def _sample_bilinear(image: Image.Image, x: float, y: float) -> tuple[int, int, int, int]:
    x = max(0.0, min(image.width - 1.0, x))
    y = max(0.0, min(image.height - 1.0, y))
    x0 = int(math.floor(x))
    y0 = int(math.floor(y))
    x1 = min(image.width - 1, x0 + 1)
    y1 = min(image.height - 1, y0 + 1)
    fx = x - x0
    fy = y - y0
    pixels = image.load()
    p00 = pixels[x0, y0]
    p10 = pixels[x1, y0]
    p01 = pixels[x0, y1]
    p11 = pixels[x1, y1]
    return tuple(
        int(
            round(
                p00[index] * (1 - fx) * (1 - fy)
                + p10[index] * fx * (1 - fy)
                + p01[index] * (1 - fx) * fy
                + p11[index] * fx * fy
            )
        )
        for index in range(4)
    )


def _apply_corner_crumple_region(canvas: Image.Image, metadata: dict) -> None:
    config = _load_corner_crumple_config(metadata)
    creases = _parse_corner_crumple_creases(config)
    if not creases:
        return

    strength = _number(config.get("strength", 1.0), label="corner_crumple.strength")
    light_strength = _number(
        config.get("light_strength", 1.0),
        label="corner_crumple.light_strength",
    )
    opacity = _number(metadata.get("opacity", 1.0), label="opacity")
    if strength < 0.0 or light_strength < 0.0:
        raise RuntimeError("corner_crumple strength values must be >= 0")
    if not 0.0 <= opacity <= 1.0:
        raise RuntimeError("opacity must be between 0.0 and 1.0")
    strength *= opacity
    light_strength *= opacity

    blend_mode = str(metadata.get("blend_mode", "normal")).lower()
    if blend_mode != "normal":
        raise RuntimeError(
            f"Unsupported blend_mode={blend_mode!r}; corner_crumple supports normal only."
        )

    clip = _parse_clip(config)
    clip_polygon = _parse_clip_polygon(config)
    clip_regions = _parse_clip_regions(config)
    clip_feather_px = _parse_clip_feather(config)
    left, top, right, bottom = _corner_crumple_bounds(
        canvas.size,
        clip,
        clip_polygon,
        creases,
        clip_regions,
    )
    if right <= left or bottom <= top:
        return

    source = canvas.copy()
    result = source.crop((left, top, right, bottom))
    mask = _raster_clip_mask(
        result.size,
        page_left=left,
        page_top=top,
        canvas_size=canvas.size,
        clip=clip,
        clip_polygon=clip_polygon,
        feather_px=clip_feather_px,
        clip_regions=clip_regions,
    )
    if mask is None:
        mask = Image.new("L", result.size, 255)
    source_pixels = source.load()
    result_pixels = result.load()
    mask_pixels = mask.load()

    for local_y in range(result.height):
        page_y = top + local_y
        for local_x in range(result.width):
            page_x = left + local_x
            mask_value = mask_pixels[local_x, local_y]
            if mask_value == 0:
                continue

            displacement_x, displacement_y, shade, energy = _corner_crumple_values(
                page_x,
                page_y,
                creases,
                strength=strength,
                light_strength=light_strength,
            )
            if energy <= 0.001:
                continue

            sample_x = page_x - displacement_x
            sample_y = page_y - displacement_y
            if (
                sample_x < left
                or sample_x >= right
                or sample_y < top
                or sample_y >= bottom
                or mask_pixels[int(sample_x - left), int(sample_y - top)] == 0
            ):
                sampled = source_pixels[page_x, page_y]
            else:
                sampled = _sample_bilinear(source, sample_x, sample_y)

            original = source_pixels[page_x, page_y]
            local_blend = min(1.0, energy * 1.45) * (mask_value / 255.0)
            red = int(original[0] * (1 - local_blend) + sampled[0] * local_blend)
            green = int(original[1] * (1 - local_blend) + sampled[1] * local_blend)
            blue = int(original[2] * (1 - local_blend) + sampled[2] * local_blend)
            result_pixels[local_x, local_y] = (
                max(0, min(255, int(red + shade))),
                max(0, min(255, int(green + shade))),
                max(0, min(255, int(blue + shade))),
                original[3],
            )

    canvas.alpha_composite(result, dest=(left, top))


def render_object(canvas: Image.Image, obj) -> None:
    """Render one independent instance from a composition or object PNG."""
    if obj.disabled:
        return
    if obj.text_enabled:
        from .text import rasterize
        _render_source(canvas, rasterize(obj.text_spec), obj.to_metadata())
        return
    if obj.rule_enabled:
        from .lines import rasterize
        _render_source(canvas, rasterize(obj.rule_spec), obj.to_metadata())
        return
    if obj.description_enabled:
        from .description import description_source

        source, metadata = description_source(obj, ROOT)
        _render_source(canvas, source, metadata)
        return
    from .paper import SOURCE as paper_source, enabled as paper_enabled
    if obj.png_path == paper_source and not paper_enabled(ROOT):
        return
    logical_path = (ROOT / obj.png_path).resolve()
    if not any(logical_path.is_relative_to((ROOT / directory).resolve())
               for directory in ("03_composition", "04_objects", "05_masks")):
        raise RuntimeError(f"Object {obj.id}: PNG must be inside 03_composition/, 04_objects/ or 05_masks/: {obj.png_path}")
    from .assets import resolve
    png_path = resolve(ROOT, obj.png_path)
    if not png_path.is_file():
        if obj.png_path.startswith('05_masks/'):
            from .masks import ensure
            ensure(ROOT, obj.png_path)
    if not png_path.is_file():
        raise RuntimeError(f"Object {obj.id}: canonical PNG does not exist: {obj.png_path}")
    _render_png(canvas, png_path, obj.to_metadata(), f"object {obj.id}")


def _render_png(canvas: Image.Image, png_path: Path, metadata: dict, label: str) -> None:
    if "effect_ref" in metadata:
        raise RuntimeError(f"effect_ref is no longer supported: {label}; define corner_crumple inline")
    with Image.open(png_path) as source_file:
        source = source_file.convert("RGBA")

    expected_size = metadata.get("native_size")
    if expected_size is not None:
        if not isinstance(expected_size, list) or len(expected_size) != 2:
            raise RuntimeError(f"native_size must be [width,height]: {label}")
        native_size = (int(expected_size[0]), int(expected_size[1]))
        if source.size != native_size:
            raise RuntimeError(
                f"PNG native size mismatch for {png_path}: "
                f"got {source.size}, expected {native_size}"
            )

    _render_source(canvas, source, metadata)


def _render_source(canvas: Image.Image, source: Image.Image, metadata: dict) -> None:
    effect = metadata.get("effect")
    if effect is not None:
        if not isinstance(effect, str):
            raise RuntimeError("effect must be a string")
        if effect.lower() == "corner_crumple":
            _apply_corner_crumple_region(canvas, metadata)
            return
        raise RuntimeError(f"Unsupported effect={effect!r}")

    transformed, transformed_anchor = _transform_layer(source, metadata)
    position = _parse_xy(metadata.get("position", [0, 0]), label="position")
    paste_x = round(position[0] - transformed_anchor[0])
    paste_y = round(position[1] - transformed_anchor[1])
    clip = _parse_clip(metadata)
    clip_polygon = _parse_clip_polygon(metadata)
    clip_regions = _parse_clip_regions(metadata)
    clip_feather_px = _parse_clip_feather(metadata)

    blur_under_px = _number(metadata.get("blur_under_px", 0.0), label="blur_under_px")
    if blur_under_px < 0.0:
        raise RuntimeError("blur_under_px must be >= 0.0")
    if blur_under_px > 0.0:
        _blur_under_region(
            canvas,
            radius=blur_under_px,
            clip=clip,
            clip_polygon=clip_polygon,
            clip_regions=clip_regions,
        )

    _composite_clipped(
        canvas,
        transformed,
        paste_x,
        paste_y,
        clip,
        clip_polygon,
        clip_feather_px,
        str(metadata.get("blend_mode", "normal")).lower(),
        clip_regions=clip_regions,
    )


def load_page(page_name: str, source: str | None = None):
    """Read a declarative XML page; Python sources are legacy compatibility only."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    if not re.fullmatch(r"page(?:0|[1-9][0-9]*)", page_name):
        raise RuntimeError(f"Invalid page name: {page_name!r}; expected pageN")
    from render.xml import default_source
    source_root = (ROOT / (source or default_source(ROOT))).resolve()
    if not source_root.is_relative_to(ROOT.resolve()):
        raise RuntimeError("RENDER_SOURCE must be inside the repository")
    xml_path = (source_root / f"{page_name}.xml").resolve()
    if not xml_path.is_relative_to(source_root):
        raise RuntimeError("Page source must stay inside RENDER_SOURCE")
    if xml_path.is_file():
        from render.xml import page_namespace
        return page_namespace(ROOT, xml_path)
    source_path = (source_root / f"{page_name}.py").resolve()
    if not source_path.is_relative_to(source_root):
        raise RuntimeError("Page source must stay inside RENDER_SOURCE")
    if not source_path.is_file():
        raise RuntimeError(f"Python page source does not exist: {source_path}")
    namespace = runpy.run_path(str(source_path))
    if not callable(namespace.get("draw")):
        raise RuntimeError(f"Page source must define draw(): {source_path}")
    return namespace


def render_page(*, name=None, source_dir=None, output_dir=None, preflight=None) -> tuple[Path, list]:
    from .page import DEFAULT_PAGE_SIZE, Page

    render_output = output_dir if output_dir is not None else os.getenv("RENDER_OUTPUT", "").strip() or "06_print"
    render_page_name = name or _require_env("RENDER_PAGE")
    render_source = source_dir if source_dir is not None else os.getenv("RENDER_SOURCE")
    output_path = ROOT / render_output / f"{render_page_name}.png"
    source = load_page(render_page_name, render_source)
    page = Page(
        render_page_name,
        size=source.get("PAGE_SIZE", DEFAULT_PAGE_SIZE),
        dpi=source.get("DPI", 300),
        frame_windows=source.get('FRAME_WINDOWS'),
    )
    with page:
        source["draw"]()
    # The cover starts as an intentionally blank canvas for later uploads.
    if not page.drawn_objects and render_page_name != 'page0':
        raise RuntimeError(
            "No enabled render layers found; the page may still be planned.\n"
            f"  page: {render_page_name}\n"
        )

    mode = preflight if preflight is not None else os.getenv('RENDER_PREFLIGHT', 'warn').strip().lower()
    if mode not in ('warn', 'strict'):
        raise ValueError('RENDER_PREFLIGHT must be warn or strict')
    from .resolution import audit_page
    from .xml import default_source
    page_xml = ROOT / (render_source or default_source(ROOT)) / f'{render_page_name}.xml'
    if page_xml.is_file():
        report = audit_page(ROOT, page_xml)
        if not report['print_quality_pass']:
            print(f"PRINT PREFLIGHT: {len(report['failures'])} failures, "
                  f"{len(report['metadata_failures'])} XML data failures")
            for failure in report['failures'] + report['metadata_failures']:
                print(f'  {failure}')
            if mode == 'strict':
                raise RuntimeError('Print preflight failed; previous PNG retained. See errors above.')
    elif mode == 'strict':
        raise RuntimeError('Strict print preflight requires a declarative XML page')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    import tempfile
    with tempfile.NamedTemporaryFile(dir=output_path.parent, suffix='.png', delete=False) as stream:
        temporary = Path(stream.name)
    try:
        page.canvas.save(temporary, dpi=(page.dpi, page.dpi))
        temporary.replace(output_path)
    finally:
        temporary.unlink(missing_ok=True)
    return output_path, page.drawn_objects


def main() -> None:
    output_path, objects = render_page()
    print("Rendered page successfully:")
    print(f"  output: {output_path}")
    print("  draw calls:")
    for index, obj in enumerate(objects, start=1):
        print(
            f"    {index:02d}  {obj.id} -> "
            + ("text" if obj.text_enabled else "rule" if obj.rule_enabled else "description" if obj.description_enabled else obj.png_path)
        )


if __name__ == "__main__":
    main()
