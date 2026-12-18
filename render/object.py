"""A placed composition, object or mask PNG; no embedded bitmap data."""
from __future__ import annotations

from copy import deepcopy
import math
import re
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
ANCHORS = {"top_left", "top_center", "top_right", "center_left", "center",
           "center_right", "bottom_left", "bottom_center", "bottom_right"}
STANDARD_FIELDS = {"version", "kind", "position", "anchor", "scale", "rotation_deg",
                   "opacity", "flip_x", "flip_y", "blend_mode", "clip", "clip_polygon", "clip_regions",
                   "clip_feather_px", "gaussian_blur_px", "blur_under_px", "native_size",
                   "notes", "image", "png_path", "id", "disabled", "nine_slice", "description", "description_enabled",
                   "silhouette_fill", "silhouette_alpha_gain", "brightness", "creation"}


def number(value, name, *, minimum=None, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if ((minimum is not None and value < minimum)
            or (maximum is not None and value > maximum)):
        raise ValueError(f"{name} is outside the supported range")
    return value


def coordinates(value, count, name):
    if not isinstance(value, (list, tuple)) or len(value) != count:
        raise ValueError(f"{name} must contain {count} coordinates")
    return [number(v, name) for v in value]


def rectangle(value):
    if value is None:
        return None
    result = coordinates(value, 4, "clip")
    if result[2] <= result[0] or result[3] <= result[1]:
        raise ValueError("clip must have positive width and height")
    return result


def polygon(value):
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or len(value) < 3:
        raise ValueError("clip_polygon must contain at least three points")
    return [coordinates(point, 2, "clip_polygon") for point in value]


def identifier(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Instance id must be a nonempty string")
    return value


class RenderObject:
    def __init__(self, id: str):
        self.id = identifier(id)
        self._png_path = None
        self._text = None
        self._rule = None
        self._description_manifest = None
        self._description_path = None
        self.disabled = False
        self._metadata = {"version": 1, "kind": "object", "position": [0, 0],
                          "anchor": "top_left", "scale": 1.0, "rotation_deg": 0.0,
                          "opacity": 1.0, "flip_x": False, "flip_y": False,
                          "blend_mode": "normal", "clip": None, "clip_polygon": None,
                          "clip_feather_px": 0.0, "gaussian_blur_px": 0.0, "blur_under_px": 0.0}

    @property
    def png_path(self) -> str:
        if self._png_path is None:
            raise ValueError(f"Object {self.id!r} has no PNG; use set_png()")
        return self._png_path

    @property
    def metadata(self) -> dict:
        return self.to_metadata()

    @property
    def text_enabled(self) -> bool:
        return self._text is not None

    @property
    def text_spec(self) -> dict | None:
        return deepcopy(self._text)

    @property
    def is_frame(self) -> bool:
        return bool(self._png_path and self._png_path.startswith('04_objects/frames/'))

    @property
    def rule_enabled(self) -> bool:
        return self._rule is not None

    @property
    def rule_spec(self) -> dict | None:
        return deepcopy(self._rule)

    def set_rule(self, width, **style):
        if self._png_path or self.text_enabled or self.description_enabled or 'native_size' in self._metadata or 'nine_slice' in self._metadata:
            raise ValueError('Rule cannot share a layer with another source, nativeSize or nineSlice')
        from .lines import validate
        self._rule = validate(width, **style)
        return self

    def set_text(self, content, **style):
        if self._png_path or self.rule_enabled or self.description_enabled or 'native_size' in self._metadata or 'nine_slice' in self._metadata:
            raise ValueError('Text cannot share a layer with an image, description, nativeSize or nineSlice')
        from .text import validate
        self._text = validate(content, **style)
        return self

    @property
    def description(self) -> str | None:
        if not self.description_enabled:
            return None
        from .description import description_text
        return description_text(self, ROOT)

    @property
    def description_enabled(self) -> bool:
        return self._metadata.get("description_enabled", False)

    def enableDescription(self) -> RenderObject:
        """Render this object's YAML description instead of its PNG, in call order."""
        if self.text_enabled or self.rule_enabled:
            raise ValueError('Text or rule cannot share a layer with a description')
        return self._set("description_enabled", True)

    def to_metadata(self) -> dict:
        return deepcopy(self._metadata)

    def instance(self, new_id: str) -> RenderObject:
        clone = RenderObject(new_id)
        clone._png_path = self._png_path
        clone._text = self.text_spec
        clone._rule = self.rule_spec
        clone._metadata = self.to_metadata()
        clone._description_manifest = deepcopy(self._description_manifest)
        clone._description_path = self._description_path
        clone.disabled = self.disabled
        return clone

    def render(self, page=None) -> RenderObject:
        """Paint now, on the explicit page or the page active in this context."""
        from .page import Page, current_page

        target = current_page() if page is None else page
        if not isinstance(target, Page):
            raise TypeError("render(page=...) expects a Page")
        target.draw(self)
        return self

    def _set(self, key, value):
        self._metadata[key] = deepcopy(value)
        return self

    def set_png(self, path: str | Path) -> RenderObject:
        if self.text_enabled or self.rule_enabled:
            raise ValueError('Text or rule cannot share a layer with an image')
        raw = str(path)
        candidate = PurePosixPath(raw)
        if ("\\" in raw or candidate.is_absolute() or ".." in candidate.parts
                or not candidate.parts or candidate.parts[0] not in {"03_composition", "04_objects", "05_masks"}
                or candidate.suffix.lower() != ".png"):
            raise ValueError("PNG must be a repository-relative 03_composition, 04_objects or 05_masks PNG path without traversal")
        try:
            (ROOT / raw).resolve().relative_to((ROOT / candidate.parts[0]).resolve())
        except ValueError as exc:
            raise ValueError(f"PNG path escapes {candidate.parts[0]}") from exc
        self._png_path = candidate.as_posix()
        return self

    def set_position(self, x, y): return self._set("position", coordinates([x, y], 2, "position"))

    def set_anchor(self, anchor):
        if isinstance(anchor, str):
            if anchor not in ANCHORS:
                raise ValueError(f"Unknown anchor: {anchor}")
        else:
            anchor = coordinates(anchor, 2, "anchor")
        return self._set("anchor", anchor)

    def set_scale(self, scale):
        values = coordinates(scale, 2, "scale") if isinstance(scale, (list, tuple)) else [number(scale, "scale")]
        if any(value <= 0 for value in values):
            raise ValueError("scale must be positive")
        return self._set("scale", values if len(values) == 2 else values[0])

    def set_rotation(self, degrees): return self._set("rotation_deg", number(degrees, "rotation"))
    def set_opacity(self, opacity): return self._set("opacity", number(opacity, "opacity", minimum=0, maximum=1))
    def set_brightness(self, value): return self._set("brightness", number(value, "brightness", minimum=-1, maximum=1))

    def _boolean(self, name, value):
        if not isinstance(value, bool):
            raise ValueError(f"{name} must be a boolean")
        return self._set(name, value)

    def set_flip_x(self, value): return self._boolean("flip_x", value)
    def set_flip_y(self, value): return self._boolean("flip_y", value)

    def set_blend_mode(self, mode):
        if mode not in ("normal", "multiply"):
            raise ValueError("Blend mode must be normal or multiply")
        return self._set("blend_mode", mode)

    def set_silhouette_fill(self, color):
        """Paint source alpha in a constant color without changing its geometry."""
        if not isinstance(color, str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
            raise ValueError('Silhouette fill must use #RRGGBB')
        return self._set('silhouette_fill', color)

    def set_silhouette_alpha_gain(self, gain):
        return self._set('silhouette_alpha_gain', number(gain, 'silhouette alpha gain', minimum=1, maximum=255))

    def set_clip(self, clip): return self._set("clip", rectangle(clip))
    def set_clip_regions(self, regions):
        if regions is not None and (not isinstance(regions, (list, tuple)) or not 1 <= len(regions) <= 64):
            raise ValueError('clip_regions must contain 1–64 rectangles')
        if regions is not None and any(region is None for region in regions):
            raise ValueError('clip_regions requires rectangles')
        return self._set('clip_regions', None if regions is None else [rectangle(region) for region in regions])
    def set_clip_polygon(self, points): return self._set("clip_polygon", polygon(points))
    def set_clip_feather(self, pixels): return self._set("clip_feather_px", number(pixels, "clip feather", minimum=0))
    def set_blur(self, pixels): return self._set("gaussian_blur_px", number(pixels, "blur", minimum=0))
    def set_blur_under(self, pixels): return self._set("blur_under_px", number(pixels, "blur under", minimum=0))

    def set_native_size(self, width, height):
        if self.text_enabled or self.rule_enabled:
            raise ValueError('Text or rule cannot use nativeSize; dimensions come from its content')
        if any(isinstance(v, bool) or not isinstance(v, int) or v <= 0 for v in (width, height)):
            raise ValueError("native_size must contain two positive integers")
        return self._set("native_size", [width, height])

    def set_nine_slice_size(self, width, height, *, borders):
        """Resize a rectangular PNG without stretching its corners or border thickness.

        borders is [left, top, right, bottom] in native pixels. Ordinary scale,
        flips and rotation are applied afterwards. Use native polygon PNGs for
        diagonal frames; nine-slicing is intended for rectangular artwork.
        """
        if self.text_enabled or self.rule_enabled:
            raise ValueError('Text or rule cannot use nineSlice')
        values = [width, height, *coordinates(borders, 4, "borders")]
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in values):
            raise ValueError("Nine-slice size and borders must be non-negative integers")
        left, top, right, bottom = borders
        if width <= left + right or height <= top + bottom:
            raise ValueError("Nine-slice target must have a positive interior")
        return self._set("nine_slice", {"size": [width, height], "borders": list(borders)})

    def setDisabled(self, disabled=True):
        """Keep this instance in the composition while optionally skipping its draw."""
        if not isinstance(disabled, bool):
            raise ValueError("disabled must be a boolean")
        self.disabled = disabled
        return self

    def set_kind(self, kind): return self._set("kind", identifier(kind))

    def set_notes(self, notes):
        if not isinstance(notes, str):
            raise ValueError("notes must be a string")
        return self._set("notes", notes)

    def set_creation(self, value):
        from .creation import validate
        return self._set('creation', validate(value))

    def set_properties(self, **properties):
        """Inline effects (effect/corner_crumple) and production notes as Python values."""
        if "effect_ref" in properties:
            raise ValueError("effect_ref is no longer supported; use inline effect and corner_crumple properties")
        if {"order", "windows", "clip_presets"}.intersection(properties):
            raise ValueError("Use render() call order and explicit clip setters; no window geometry or order metadata")
        conflicts = STANDARD_FIELDS.intersection(properties)
        if conflicts:
            raise ValueError(f"Use typed setters for standard fields: {', '.join(sorted(conflicts))}")
        self._metadata.update(deepcopy(properties))
        return self
