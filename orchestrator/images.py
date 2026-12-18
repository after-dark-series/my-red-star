from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import json
import math
import os
import re
import shutil
import sys
import tempfile
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from PIL import Image, ImageOps
from orchestrator.image_resolution import asset_plan
from render.composition import OBJECT_STYLES


ROOT = Path(__file__).resolve().parent.parent
PROJECT_PREFIX = "/my-red-star/"
ENTRY_RE = re.compile(r"^P(?P<page>\d+)W(?P<window>\d+)$")

TOP_LEVEL_KEYS = {
    "Creation",
    "Description",
    "Camera",
    "Decomposition",
    "Output",
    "Window",
    "Objects",
    "Composition",
    "CompositionSnapshots",
    "References",
    "Bubbles",
    "Labels",
    "Sound",
}

WINDOW_KEYS = {
    "Type",
    "Part",
    "Position",
    "Size",
    "Anchor",
    "Clip",
    "ClipPolygon",
    "ClipFeatherPx",
}
WINDOW_REQUIRED_KEYS = {"Type", "Position", "Size", "Anchor", "Clip"}
POSITION_KEYS = {"X", "Y"}
SIZE_KEYS = {"Width", "Height"}

OBJECT_KEYS = {
    "Disabled",
    "Orientation",
    "Gaze",
    "Contacts",
    "Name",
    "Type",
    "Source",
    "Box",
    "Crop",
    "Appearance",
    "Description",
}
OBJECT_REQUIRED_KEYS = {"Name", "Box", "Description"}
CAMERA_TEXT_KEYS = {"View", "Position", "LookingToward", "Framing", "Perspective", "Horizon"}
CAMERA_ANGLE_LIMITS = {"PitchDownDegrees": (-90, 90), "RollDegrees": (-180, 180)}
INTERACTION_KEYS = ("Orientation", "Gaze", "Contacts")
BOX_KEYS = {"X", "Y", "Width", "Height"}
BUBBLE_KEYS = {"Speaker", "Text", "Tail", "Placement"}
LABEL_KEYS = {"Text", "Placement"}

# Legacy presets retained for compatibility; custom-size validation and pixel budgets
# are owned by image_resolution.py. PNG metadata does not establish print resolution.
API_SIZE_PRESETS: dict[str, tuple[int, int] | None] = {
    "1024x1024": (1024, 1024),
    "1024x1536": (1024, 1536),
    "1536x1024": (1536, 1024),
    "auto": None,
}

# Fail before the API call when an object's declared Box lies mostly outside
# the final panel aperture.
MIN_VISIBLE_BOX_RATIO = 0.30


class AppError(RuntimeError):
    """Expected configuration/manifest/API error shown without traceback."""


def safe_error_text(value):
    """Keep diagnostic messages, never credentials or authorization headers."""
    text = str(value)
    key = os.getenv('OPENAI_API_KEY', '').strip()
    if key:
        text = text.replace(key, '[redacted]')
    text = re.sub(r'sk-[A-Za-z0-9_-]+', '[redacted]', text)
    text = re.sub(r'(?i)(authorization\s*[:=]\s*)[^\r\n]+', r'\1[redacted]', text)
    return text[:2000]


class ImageAPIError(AppError):
    """Structured upstream failure; do not stringify SDK exceptions or headers."""
    def __init__(self, exc):
        self.details = {'upstream_type': type(exc).__name__}
        status = getattr(exc, 'status_code', None)
        if type(status) is int:
            self.details['upstream_status'] = status
        body = getattr(exc, 'body', None)
        if isinstance(body, dict) and isinstance(body.get('error'), dict):
            body = body['error']
        for key in ('code', 'param'):
            value = body.get(key) if isinstance(body, dict) else None
            if isinstance(value, str):
                self.details[key] = safe_error_text(value)
        request_id = getattr(exc, 'request_id', None)
        if isinstance(request_id, str):
            self.details['request_id'] = safe_error_text(request_id)
        message = body.get('message') if isinstance(body, dict) else None
        detail = safe_error_text(message) if isinstance(message, str) else type(exc).__name__
        super().__init__(f'OpenAI request failed: {detail}')


@dataclass(frozen=True)
class ReferenceImage:
    object_name: str
    manifest_path: str
    local_path: Path
    sha256: str
    size_bytes: int
    width: int
    height: int


@dataclass(frozen=True)
class SceneObject:
    name: str
    raw: dict[str, Any]
    reference: ReferenceImage | None


@dataclass(frozen=True)
class ValidatedEntry:
    name: str
    raw: dict[str, Any]
    manifest_path: Path
    output_path: Path
    width: int
    height: int
    position: tuple[int, int]
    clip: list[int | float]
    clip_polygon: list[list[int | float]] | None
    clip_feather_px: float
    objects: list[SceneObject]
    references: list[ReferenceImage]
    composition: list[str]
    scene_context: ReferenceImage | None = None
    composition_inputs: dict[str, Any] | None = None
    source_sha256: str | None = None
    creation: dict[str, Any] | None = None


def fail(message: str) -> None:
    raise AppError(message)


def expect_mapping(value: Any, where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        fail(f"{where} must be a mapping/object, got {type(value).__name__}")
    return value


def expect_list(value: Any, where: str) -> list[Any]:
    if not isinstance(value, list):
        fail(f"{where} must be a list, got {type(value).__name__}")
    return value


def expect_string(value: Any, where: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        fail(f"{where} must be a string, got {type(value).__name__}")
    if not allow_empty and not value.strip():
        fail(f"{where} must not be empty")
    return value


def expect_number(value: Any, where: str) -> int | float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        fail(f"{where} must be a number, got {value!r}")
    return value


def reject_unknown_keys(mapping: dict[str, Any], allowed: set[str], where: str) -> None:
    unknown = sorted(set(mapping) - allowed)
    if unknown:
        fail(
            f"Unknown field(s) in {where}: {', '.join(unknown)}. "
            "images.py is fail-closed: unknown YAML fields are never ignored."
        )


def require_keys(mapping: dict[str, Any], required: set[str], where: str) -> None:
    missing = sorted(required - set(mapping))
    if missing:
        fail(f"Missing required field(s) in {where}: {', '.join(missing)}")


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    value = raw.strip().lower()
    if value in {"1", "true", "yes", "on"}:
        return True
    if value in {"0", "false", "no", "off"}:
        return False
    fail(f"{name} must be true/false, got {raw!r}")


def env_positive_int(name: str, *, minimum: int = 1) -> int:
    expected = "a nonnegative integer" if minimum == 0 else "a positive integer"
    raw = os.getenv(name, "").strip()
    if not raw:
        fail(f"{name} is required")
    try:
        value = int(raw)
    except ValueError:
        fail(f"{name} must be {expected}, got {raw!r}")
    if value < minimum:
        fail(f"{name} must be {expected}, got {raw!r}")
    return value


def resolve_project_path(raw_path: str, where: str, *, root: Path | None = None) -> Path:
    root = ROOT if root is None else Path(root).resolve()
    raw_path = expect_string(raw_path, where)
    if not raw_path.startswith(PROJECT_PREFIX):
        fail(
            f"{where} must use a persistent /my-red-star/... path, "
            f"got {raw_path!r}"
        )

    candidate = (root / raw_path[len(PROJECT_PREFIX):]).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        fail(f"{where} escapes project root: {raw_path!r}")
    return candidate


def sha256_file(path: Path) -> str:
    from render.assets import resolve
    if path.is_relative_to(Path(ROOT)):
        path = resolve(ROOT, path)
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_reference(raw_path: str, object_name: str, where: str, *, root: Path | None = None) -> ReferenceImage:
    local_path = resolve_project_path(raw_path, where, root=root)
    from render.assets import resolve
    local_path = resolve(ROOT if root is None else root, local_path)
    if not local_path.is_file():
        fail(
            f"Missing required image for {where}\n"
            f"  YAML path: {raw_path}\n"
            f"  resolved:  {local_path}\n"
            "No OpenAI request was sent."
        )

    try:
        with Image.open(local_path) as image:
            width, height = image.size
    except Exception as exc:
        fail(
            f"Referenced file is not a readable image for {where}\n"
            f"  file: {local_path}\n"
            f"  error: {exc}"
        )

    return ReferenceImage(
        object_name=object_name,
        manifest_path=raw_path,
        local_path=local_path,
        sha256=sha256_file(local_path),
        size_bytes=local_path.stat().st_size,
        width=width,
        height=height,
    )


def validate_window(
    entry_name: str,
    value: Any,
) -> tuple[
    int,
    int,
    tuple[int, int],
    list[int | float],
    list[list[int | float]] | None,
    float,
]:
    window = expect_mapping(value, f"{entry_name}.Window")
    reject_unknown_keys(window, WINDOW_KEYS, f"{entry_name}.Window")
    require_keys(window, WINDOW_REQUIRED_KEYS, f"{entry_name}.Window")

    expect_string(window["Type"], f"{entry_name}.Window.Type")

    if "Part" in window:
        part = expect_string(window["Part"], f"{entry_name}.Window.Part")
        if part not in {"left", "right"}:
            fail(f"{entry_name}.Window.Part must be left or right, got {part!r}")

    position = expect_mapping(window["Position"], f"{entry_name}.Window.Position")
    reject_unknown_keys(position, POSITION_KEYS, f"{entry_name}.Window.Position")
    require_keys(position, POSITION_KEYS, f"{entry_name}.Window.Position")
    x = int(expect_number(position["X"], f"{entry_name}.Window.Position.X"))
    y = int(expect_number(position["Y"], f"{entry_name}.Window.Position.Y"))

    size = expect_mapping(window["Size"], f"{entry_name}.Window.Size")
    reject_unknown_keys(size, SIZE_KEYS, f"{entry_name}.Window.Size")
    require_keys(size, SIZE_KEYS, f"{entry_name}.Window.Size")
    width = int(expect_number(size["Width"], f"{entry_name}.Window.Size.Width"))
    height = int(expect_number(size["Height"], f"{entry_name}.Window.Size.Height"))
    if width <= 0 or height <= 0:
        fail(f"{entry_name}.Window.Size values must be positive")

    anchor = expect_string(window["Anchor"], f"{entry_name}.Window.Anchor")
    if anchor != "top_left":
        fail(
            f"{entry_name}.Window.Anchor={anchor!r} is not supported by images.py. "
            "Use top_left or extend the generator explicitly."
        )

    clip = expect_list(window["Clip"], f"{entry_name}.Window.Clip")
    if len(clip) != 4:
        fail(f"{entry_name}.Window.Clip must contain exactly 4 numbers")
    clip_numbers = [
        expect_number(item, f"{entry_name}.Window.Clip[{index}]")
        for index, item in enumerate(clip)
    ]

    clip_polygon: list[list[int | float]] | None = None
    if "ClipPolygon" in window and window["ClipPolygon"] is not None:
        raw_polygon = expect_list(window["ClipPolygon"], f"{entry_name}.Window.ClipPolygon")
        if len(raw_polygon) < 3:
            fail(f"{entry_name}.Window.ClipPolygon must contain at least 3 points")
        clip_polygon = []
        for index, point in enumerate(raw_polygon):
            pair = expect_list(point, f"{entry_name}.Window.ClipPolygon[{index}]")
            if len(pair) != 2:
                fail(f"{entry_name}.Window.ClipPolygon[{index}] must be [x, y]")
            clip_polygon.append(
                [
                    expect_number(pair[0], f"{entry_name}.Window.ClipPolygon[{index}][0]"),
                    expect_number(pair[1], f"{entry_name}.Window.ClipPolygon[{index}][1]"),
                ]
            )

    clip_feather_px = float(
        expect_number(
            window.get("ClipFeatherPx", 0.0),
            f"{entry_name}.Window.ClipFeatherPx",
        )
    )
    if clip_feather_px < 0:
        fail(f"{entry_name}.Window.ClipFeatherPx must be >= 0")

    return width, height, (x, y), clip_numbers, clip_polygon, clip_feather_px


def validate_box(entry_name: str, object_index: int, value: Any) -> dict[str, int | float]:
    where = f"{entry_name}.Objects[{object_index}].Box"
    box = expect_mapping(value, where)
    reject_unknown_keys(box, BOX_KEYS, where)
    require_keys(box, BOX_KEYS, where)

    result = {
        key: expect_number(box[key], f"{where}.{key}")
        for key in ("X", "Y", "Width", "Height")
    }
    if result["Width"] <= 0 or result["Height"] <= 0:
        fail(f"{where}.Width and Height must be positive")
    return result


def validate_bubbles(entry_name: str, value: Any) -> None:
    bubbles = expect_list(value, f"{entry_name}.Bubbles")
    for index, raw_bubble in enumerate(bubbles):
        where = f"{entry_name}.Bubbles[{index}]"
        bubble = expect_mapping(raw_bubble, where)
        reject_unknown_keys(bubble, BUBBLE_KEYS, where)
        require_keys(bubble, {"Speaker", "Text"}, where)
        expect_string(bubble["Speaker"], f"{where}.Speaker")
        expect_string(bubble["Text"], f"{where}.Text")
        if "Tail" in bubble:
            expect_string(bubble["Tail"], f"{where}.Tail", allow_empty=True)
        if "Placement" in bubble:
            expect_string(bubble["Placement"], f"{where}.Placement", allow_empty=True)


def validate_labels(entry_name: str, value: Any) -> None:
    labels = expect_list(value, f"{entry_name}.Labels")
    for index, raw_label in enumerate(labels):
        where = f"{entry_name}.Labels[{index}]"
        label = expect_mapping(raw_label, where)
        reject_unknown_keys(label, LABEL_KEYS, where)
        require_keys(label, {"Text"}, where)
        expect_string(label["Text"], f"{where}.Text")
        if "Placement" in label:
            expect_string(label["Placement"], f"{where}.Placement", allow_empty=True)


def local_visible_area(
    *,
    position: tuple[int, int],
    clip: list[int | float],
    clip_polygon: list[list[int | float]] | None,
) -> tuple[list[float], list[list[float]] | None]:
    """Convert page-coordinate clip geometry into window-local coordinates."""
    px, py = position
    local_clip = [
        float(clip[0]) - px,
        float(clip[1]) - py,
        float(clip[2]) - px,
        float(clip[3]) - py,
    ]
    local_polygon = None
    if clip_polygon is not None:
        local_polygon = [
            [float(point[0]) - px, float(point[1]) - py]
            for point in clip_polygon
        ]
    return local_clip, local_polygon


def polygon_area(points: list[tuple[float, float]]) -> float:
    if len(points) < 3:
        return 0.0
    return abs(
        sum(
            points[i][0] * points[(i + 1) % len(points)][1]
            - points[(i + 1) % len(points)][0] * points[i][1]
            for i in range(len(points))
        )
    ) / 2.0


def clip_polygon_to_rect(
    polygon: list[tuple[float, float]],
    rect: tuple[float, float, float, float],
) -> list[tuple[float, float]]:
    """Clip a polygon by an axis-aligned rectangle."""
    left, top, right, bottom = rect

    def clip_edge(points, inside, intersect):
        if not points:
            return []
        result = []
        previous = points[-1]
        previous_inside = inside(previous)
        for current in points:
            current_inside = inside(current)
            if current_inside:
                if not previous_inside:
                    result.append(intersect(previous, current))
                result.append(current)
            elif previous_inside:
                result.append(intersect(previous, current))
            previous = current
            previous_inside = current_inside
        return result

    points = polygon
    points = clip_edge(
        points,
        lambda p: p[0] >= left,
        lambda a, b: (
            left,
            a[1] + (b[1] - a[1]) * (left - a[0]) / (b[0] - a[0])
            if b[0] != a[0]
            else a[1],
        ),
    )
    points = clip_edge(
        points,
        lambda p: p[0] <= right,
        lambda a, b: (
            right,
            a[1] + (b[1] - a[1]) * (right - a[0]) / (b[0] - a[0])
            if b[0] != a[0]
            else a[1],
        ),
    )
    points = clip_edge(
        points,
        lambda p: p[1] >= top,
        lambda a, b: (
            a[0] + (b[0] - a[0]) * (top - a[1]) / (b[1] - a[1])
            if b[1] != a[1]
            else a[0],
            top,
        ),
    )
    points = clip_edge(
        points,
        lambda p: p[1] <= bottom,
        lambda a, b: (
            a[0] + (b[0] - a[0]) * (bottom - a[1]) / (b[1] - a[1])
            if b[1] != a[1]
            else a[0],
            bottom,
        ),
    )
    return points


def visible_box_ratio(
    box: dict[str, int | float],
    *,
    local_clip: list[float],
    local_clip_polygon: list[list[float]] | None,
) -> float:
    x = float(box["X"])
    y = float(box["Y"])
    width = float(box["Width"])
    height = float(box["Height"])
    box_rect = (x, y, x + width, y + height)

    if local_clip_polygon is not None:
        visible_polygon = [tuple(point) for point in local_clip_polygon]
    else:
        visible_polygon = [
            (local_clip[0], local_clip[1]),
            (local_clip[2], local_clip[1]),
            (local_clip[2], local_clip[3]),
            (local_clip[0], local_clip[3]),
        ]

    intersection = clip_polygon_to_rect(visible_polygon, box_rect)
    return polygon_area(intersection) / (width * height)


def active_entry(value: dict[str, Any]) -> dict[str, Any]:
    """Project enabled XML scene members without changing the saved scene or plan."""
    entry = copy.deepcopy(value)
    objects = expect_list(entry.get('Objects'), 'Objects')
    names, disabled = set(), set()
    for raw in objects:
        obj = expect_mapping(raw, 'Objects member')
        reject_unknown_keys(obj, OBJECT_KEYS, 'Objects member')
        name = expect_string(obj.get('Name'), 'Objects.Name')
        if name in names:
            fail(f'Duplicate object Name: {name!r}')
        names.add(name)
        if type(obj.get('Disabled', False)) is not bool:
            fail('Objects.Disabled must be boolean')
        if obj.get('Disabled', False):
            disabled.add(name)
    entry['Objects'] = [obj for obj in objects if obj['Name'] not in disabled]
    for obj in entry['Objects']:
        obj.pop('Disabled', None)
        if (isinstance(obj.get('Gaze'), dict) and isinstance(obj['Gaze'].get('Target'), str)
                and obj['Gaze']['Target'] in disabled):
            del obj['Gaze']
        if isinstance(obj.get('Contacts'), list):
            obj['Contacts'] = [c for c in obj['Contacts']
                               if not isinstance(c, dict) or not isinstance(c.get('Target'), str)
                               or c['Target'] not in disabled]
    if disabled and isinstance(entry.get('Decomposition'), dict):
        layers = expect_list(entry['Decomposition'].get('Layers'), 'Decomposition.Layers')
        kept = []
        for layer in layers:
            layer = expect_mapping(layer, 'Decomposition layer')
            members = expect_list(layer.get('Members'), 'Decomposition.Members')
            layer['Members'] = [member for member in members
                                if not isinstance(member, str) or member not in disabled]
            if not members or layer['Members']:
                kept.append(layer)
        entry['Decomposition']['Layers'] = kept
    return entry


def validate_decomposition(name: str, entry: dict[str, Any], *, root: Path | None = None) -> dict[str, Any]:
    """Validate a complete, ordered partition of scene members before any API call."""
    root = ROOT if root is None else Path(root).resolve()
    # Disabled references are not attachments, but must still never be overwritten.
    protected_sources = [obj['Source'] for obj in entry.get('Objects', [])
                         if isinstance(obj, dict) and 'Source' in obj]
    entry = active_entry(entry)
    where = f"{name}.Decomposition"
    plan = expect_mapping(entry.get("Decomposition"), where)
    reject_unknown_keys(plan, {"Canvas", "Background", "Layers", "Comparison"}, where)
    require_keys(plan, {"Canvas", "Background", "Layers"}, where)
    if plan["Canvas"] != "composition" or plan["Background"] != "#00FF00":
        fail(f'{where} requires Canvas: composition and Background: "#00FF00"')
    source = resolve_project_path(entry["Output"], f"{name}.Output", root=root)
    if not source.is_relative_to((root / "03_composition").resolve()):
        fail(f"{name}.Output must be in 03_composition for decomposition")
    layers = expect_list(plan["Layers"], f"{where}.Layers")
    if not layers:
        fail(f"{where}.Layers must not be empty")
    names = {obj["Name"] for obj in entry["Objects"]}
    used, ids, paths = set(), set(), set()
    inputs = {resolve_project_path(expect_string(source, 'Source'), 'Source', root=root)
              for source in protected_sources}
    for index, value in enumerate(layers):
        at = f"{where}.Layers[{index}]"
        layer = expect_mapping(value, at)
        reject_unknown_keys(layer, {"Id", "Members", "Instruction", "Output", "AllowEmpty"}, at)
        require_keys(layer, {"Id", "Members", "Instruction", "Output"}, at)
        layer_id = expect_string(layer["Id"], f"{at}.Id")
        if not re.fullmatch(r"[a-z][a-z0-9-]*", layer_id) or layer_id in ids:
            fail(f"{at}.Id must be a unique lowercase slug")
        ids.add(layer_id)
        members = expect_list(layer["Members"], f"{at}.Members")
        if not members:
            fail(f"{at}.Members must not be empty")
        for member in members:
            expect_string(member, f"{at}.Members")
            if member not in names or member in used:
                fail(f"{at}: unknown or repeated member {member!r}")
            used.add(member)
        expect_string(layer["Instruction"], f"{at}.Instruction")
        if "AllowEmpty" in layer and not isinstance(layer["AllowEmpty"], bool):
            fail(f"{at}.AllowEmpty must be boolean")
        path = resolve_project_path(layer["Output"], f"{at}.Output", root=root)
        try:
            parts = path.relative_to((root / "04_objects").resolve()).parts
        except ValueError:
            fail(f"{at}.Output must be in 04_objects/<subject>/<style>/")
        address = re.fullmatch(r'P([0-9]+)W([0-9]+)', name)
        valid_name = False
        if len(parts) == 3 and address:
            semantic = f'p{int(address[1])}w{int(address[2])}-{parts[0]}'
            legacy = f'{parts[0]}-p{int(address[1])}w{int(address[2])}'
            valid_name = bool(re.fullmatch('(?:'+re.escape(semantic)+'|'+re.escape(legacy)+'|'+re.escape(name+'-'+parts[0])+r')(?:-\d{2,})?\.png', parts[2]))
        if (len(parts) != 3 or not re.fullmatch(r"[a-z][a-z0-9-]*", parts[0])
                or parts[1] not in OBJECT_STYLES or not valid_name):
            fail(f"{at}.Output must use 04_objects/<subject>/<style>/p<page>w<window>-<subject>[-02].png (legacy filenames also accepted)")
        if path in paths or path in inputs or path == source:
            fail(f"{at}.Output collides with another output or an input reference")
        paths.add(path)
    if used != names:
        fail(f"{where}: members missing from Layers: {sorted(names - used)}")
    comparison = expect_mapping(plan.get("Comparison", {}), f"{where}.Comparison")
    reject_unknown_keys(comparison, {"BlurRadius", "PixelTolerance", "WarnAboveFraction"}, where)
    for field, default, maximum in (("BlurRadius", 1.5, 20), ("PixelTolerance", 20, 255),
                                    ("WarnAboveFraction", 0.08, 1)):
        value = expect_number(comparison.get(field, default), f"{where}.Comparison.{field}")
        if not math.isfinite(value) or not 0 <= value <= maximum:
            fail(f"{where}.Comparison.{field} must be between 0 and {maximum}")
    return plan


def validate_camera(value: Any, where: str) -> None:
    camera = expect_mapping(value, where)
    reject_unknown_keys(camera, CAMERA_TEXT_KEYS | set(CAMERA_ANGLE_LIMITS), where)
    require_keys(camera, {"View"}, where)
    for key, value in camera.items():
        if key in CAMERA_TEXT_KEYS:
            expect_string(value, f"{where}.{key}")
        else:
            angle = expect_number(value, f"{where}.{key}")
            low, high = CAMERA_ANGLE_LIMITS[key]
            if not math.isfinite(angle) or not low <= angle <= high:
                fail(f"{where}.{key} must be finite and between {low} and {high}")


def validate_interactions(obj: dict[str, Any], names: set[str], where: str) -> None:
    def target(value, at):
        name = expect_string(value, at)
        if name not in names:
            fail(f"{at} must reference an existing Objects.Name, got {name!r}")

    if "Orientation" in obj:
        orientation = expect_mapping(obj["Orientation"], f"{where}.Orientation")
        reject_unknown_keys(orientation, {"Torso", "Head", "Shoulders", "Movement"}, f"{where}.Orientation")
        if not orientation:
            fail(f"{where}.Orientation must not be empty")
        for key, value in orientation.items():
            expect_string(value, f"{where}.Orientation.{key}")
    if "Gaze" in obj:
        at = f"{where}.Gaze"
        gaze = expect_mapping(obj["Gaze"], at)
        reject_unknown_keys(gaze, {"Target", "TargetPart", "Direction"}, at)
        require_keys(gaze, {"Target"}, at)
        target(gaze["Target"], f"{at}.Target")
        for key in ("TargetPart", "Direction"):
            if key in gaze:
                expect_string(gaze[key], f"{at}.{key}")
    if "Contacts" in obj:
        for index, value in enumerate(expect_list(obj["Contacts"], f"{where}.Contacts")):
            at = f"{where}.Contacts[{index}]"
            contact = expect_mapping(value, at)
            fields = {"Part", "Target", "TargetPart", "Type"}
            reject_unknown_keys(contact, fields, at)
            require_keys(contact, fields, at)
            target(contact["Target"], f"{at}.Target")
            for key in fields - {"Target"}:
                expect_string(contact[key], f"{at}.{key}")


def validate_entry(
    manifest_path: Path,
    entry_name: str,
    raw_value: Any,
    *,
    resolve_sources: bool = True,
    interaction_targets: set[str] | None = None,
    root: Path | None = None,
    composition_style: str | None = None,
) -> ValidatedEntry:
    if not ENTRY_RE.match(entry_name):
        fail(
            f"Invalid top-level entry name {entry_name!r}; "
            "expected P<page>W<window>, for example P6W3"
        )

    entry = expect_mapping(raw_value, entry_name)
    reject_unknown_keys(entry, TOP_LEVEL_KEYS, entry_name)
    if 'Creation' in entry:
        from orchestrator.creation_inputs import manifest
        if 'Output' not in entry:
            # A layer-only window can own a fresh recipe without selecting old art.
            page_number = int(ENTRY_RE.match(entry_name).group('page'))
            first = page_number // 2 * 2
            entry = {**entry, 'Output':f'/my-red-star/03_composition/foglar/{first:03d}_{first+1:03d}/{entry_name}.png'}
        entry = manifest(ROOT if root is None else root, entry)
    require_keys(entry, {"Output", "Window", "Objects"}, entry_name)
    single_description = "Description" in entry
    if single_description:
        entry = copy.deepcopy(entry)
        entry['Description'] = expect_string(entry['Description'], f'{entry_name}.Description')
        entry['Composition'] = [entry['Description']]
        entry.pop('Camera', None)
        entry['Objects'] = [{key: value for key, value in expect_mapping(obj, 'Objects member').items()
                             if key in ('Name', 'Source', 'Type', 'Disabled')}
                            for obj in expect_list(entry['Objects'], f'{entry_name}.Objects')]
    else:
        require_keys(entry, {"Composition"}, entry_name)
    if str(entry.get('Output', '')).startswith('/my-red-star/03_composition/'):
        from render.composition import select_entry
        try:
            entry = select_entry(entry, composition_style)
        except ValueError as exc:
            fail(str(exc))
    unfiltered_entry = entry
    entry = active_entry(entry)
    if "Camera" in entry:
        validate_camera(entry["Camera"], f"{entry_name}.Camera")

    output_raw = expect_string(entry["Output"], f"{entry_name}.Output")
    output_path = resolve_project_path(output_raw, f"{entry_name}.Output", root=root)
    if output_path.suffix.lower() != ".png":
        fail(f"{entry_name}.Output must end in .png, got {output_raw!r}")

    width, height, position, clip, clip_polygon, clip_feather_px = validate_window(
        entry_name, entry["Window"]
    )

    raw_objects = expect_list(entry["Objects"], f"{entry_name}.Objects")
    if not raw_objects and not single_description:
        fail(f"{entry_name}.Objects must contain at least one enabled object")

    objects: list[SceneObject] = []
    references: list[ReferenceImage] = []
    names: set[str] = set()

    for index, raw_object in enumerate(raw_objects):
        where = f"{entry_name}.Objects[{index}]"
        obj = expect_mapping(raw_object, where)
        reject_unknown_keys(obj, OBJECT_KEYS, where)
        require_keys(obj, {"Name"} if single_description else OBJECT_REQUIRED_KEYS, where)

        name = expect_string(obj["Name"], f"{where}.Name")
        if name in names:
            fail(f"Duplicate object Name in {entry_name}: {name!r}")
        names.add(name)

        if "Type" in obj:
            expect_string(obj["Type"], f"{where}.Type")

        if not single_description:
            obj["Box"] = validate_box(entry_name, index, obj["Box"])

        for field in ("Crop", "Appearance", "Description"):
            if field in obj:
                expect_string(obj[field], f"{where}.{field}")

        reference: ReferenceImage | None = None
        if "Source" in obj:
            source = expect_string(obj["Source"], f"{where}.Source")
            if resolve_sources:
                reference = inspect_reference(source, name, f"{where}.Source", root=root)
                references.append(reference)

        objects.append(SceneObject(name=name, raw=obj, reference=reference))

    for index, source in enumerate(expect_list(entry.get('References', []), f'{entry_name}.References')):
        source = expect_string(source, f'{entry_name}.References[{index}]')
        if resolve_sources and not any(r.manifest_path == source for r in references):
            references.append(inspect_reference(source, f'podklad-{index+1}', 'References', root=root))

    for index, obj in enumerate(objects):
        validate_interactions(obj.raw, names if interaction_targets is None else interaction_targets,
                              f"{entry_name}.Objects[{index}]")

    composition_raw = expect_list(entry["Composition"], f"{entry_name}.Composition")
    composition: list[str] = []
    for index, item in enumerate(composition_raw):
        composition.append(expect_string(item, f"{entry_name}.Composition[{index}]"))
    if not composition:
        fail(f"{entry_name}.Composition must contain at least one line")

    if "Bubbles" in entry:
        validate_bubbles(entry_name, entry["Bubbles"])

    if "Labels" in entry:
        validate_labels(entry_name, entry["Labels"])

    if "Sound" in entry:
        sounds = expect_list(entry["Sound"], f"{entry_name}.Sound")
        for index, sound in enumerate(sounds):
            expect_string(sound, f"{entry_name}.Sound[{index}]")

    local_clip, local_clip_polygon = local_visible_area(
        position=position,
        clip=clip,
        clip_polygon=clip_polygon,
    )
    for index, obj in enumerate(objects):
        if single_description:
            continue
        ratio = visible_box_ratio(
            obj.raw["Box"],
            local_clip=local_clip,
            local_clip_polygon=local_clip_polygon,
        )
        if ratio < MIN_VISIBLE_BOX_RATIO:
            fail(
                f"{entry_name}.Objects[{index}] ({obj.name}) has only "
                f"{ratio * 100:.1f}% of its Box inside the final visible aperture; "
                f"minimum is {MIN_VISIBLE_BOX_RATIO * 100:.0f}%. "
                "Move or resize the Box in page YAML before generation. "
                "No OpenAI request was sent."
            )

    if len(references) > 16:
        fail(
            f"{entry_name} resolves to {len(references)} Source images; "
            "refusing to send more than 16 attachments."
        )

    if "Decomposition" in entry:
        validate_decomposition(entry_name, unfiltered_entry, root=root)

    validated = ValidatedEntry(
        name=entry_name,
        raw=entry,
        manifest_path=manifest_path,
        output_path=output_path,
        width=width,
        height=height,
        position=position,
        clip=clip,
        clip_polygon=clip_polygon,
        clip_feather_px=clip_feather_px,
        objects=objects,
        references=references,
        composition=composition,
    )
    if resolve_sources and 'Creation' not in entry:
        from orchestrator.foglar import attach_style_references
        validated = attach_style_references(validated, inspect_reference, root or ROOT)
    elif resolve_sources:
        # Storyboard first, style second, each person's own identity last.
        order = entry['References'] + [o['Source'] for o in entry['Objects'] if o.get('Source')]
        validated.references.sort(key=lambda r: order.index(r.manifest_path))
    return validated


def load_manifest(path: Path) -> dict[str, Any]:
    if not path.is_file():
        fail(f"Manifest does not exist: {path}")

    if path.suffix == '.xml':
        runtime_root = str(Path(__file__).resolve().parent.parent)
        if runtime_root not in sys.path:
            sys.path.insert(0, runtime_root)
        from render.xml import read, manifest_document
        return manifest_document(read(path))

    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        fail(f"Invalid YAML in {path}: {exc}")

    if not isinstance(data, dict) or not data:
        fail(f"Manifest must contain a non-empty top-level mapping: {path}")

    for key in data:
        if not isinstance(key, str):
            fail(f"Manifest top-level keys must be strings, got {key!r}")

    return data


def prompt_contract(entry: ValidatedEntry, *, reference_names: dict[str, str] | None = None) -> dict[str, Any]:
    attachment_number = {
        ref.manifest_path: index + 1
        for index, ref in enumerate(entry.references)
    }

    prompt_objects: list[dict[str, Any]] = []
    for obj in entry.objects:
        rendered: dict[str, Any] = {"Name": obj.name}

        # Type is kept as descriptive YAML metadata only. images.py does not
        # branch on it or infer hidden behavior from it.
        if "Type" in obj.raw:
            rendered["Type"] = obj.raw["Type"]

        if obj.reference is not None:
            rendered["Source"] = (
                {"File": reference_names[obj.reference.object_name]} if reference_names is not None else
                {"Attachment": attachment_number[obj.reference.manifest_path], "File": obj.reference.local_path.name}
            )

        if "Box" in obj.raw:
            rendered["Box"] = obj.raw["Box"]

        for field in ("Crop", "Appearance", "Description", *INTERACTION_KEYS):
            if field in obj.raw:
                rendered[field] = obj.raw[field]

        prompt_objects.append(rendered)

    local_clip, local_clip_polygon = local_visible_area(
        position=entry.position,
        clip=entry.clip,
        clip_polygon=entry.clip_polygon,
    )
    visible_area: dict[str, Any] = {"Clip": local_clip}
    if local_clip_polygon is not None:
        visible_area["ClipPolygon"] = local_clip_polygon

    return {
        **({'SceneContext': {
            **({'File': reference_names[entry.scene_context.object_name]} if reference_names is not None else
               {'Attachment': attachment_number[entry.scene_context.manifest_path], 'File': entry.scene_context.local_path.name}),
            'Role': 'Celý výsledný render okna; závazná geometrie pro převod výtvarného stylu.'
        }} if entry.scene_context else {}),
        **({"Camera": entry.raw["Camera"]} if "Camera" in entry.raw else {}),
        "WindowSize": {
            "Width": entry.width,
            "Height": entry.height,
        },
        "VisibleArea": visible_area,
        "Objects": prompt_objects,
        **({"Description": entry.raw['Description']} if 'Description' in entry.raw else
           {"Composition": entry.composition}),
    }


def build_prompt(entry: ValidatedEntry, *, reference_names: dict[str, str] | None = None, resolution=None) -> str:
    if entry.raw.get('Creation'):
        from orchestrator.creation_inputs import prompt
        from orchestrator.image_resolution import asset_plan
        return prompt(entry.raw['Creation'], entry.references, entry.raw['Output'], reference_names,
                      resolution=resolution or asset_plan(entry))
    attachment_lines: list[str] = []
    for index, ref in enumerate(entry.references, start=1):
        if ref.object_name.startswith(('style-primary:', 'style-interior:')):
            attachment_lines.append(f'- Attachment {index}: STYLOVÁ PŘEDLOHA ({ref.local_path.name}). '
                                    + ref.object_name + ' Obsah obrázku nevkládej do scény.')
            continue
        if ref is entry.scene_context:
            attachment_lines.append(f'- Attachment {index}: celý hotový obraz okna ({ref.local_path.name}), '
                                    'nikoli nový objekt scény.')
            continue
        names = [obj.name for obj in entry.objects
                 if obj.reference is not None and obj.reference.manifest_path == ref.manifest_path]
        role = ('Source pro objekt ' + ', '.join(names) if names else
                'povinný doplňkový podklad ' + ref.object_name)
        if reference_names is not None:
            attachment_lines.append(f'- Soubor "{reference_names[ref.object_name]}": {role}.')
        else:
            attachment_lines.append(
                f"- Attachment {index}: {role} "
                f"({ref.local_path.name})"
            )

    if not attachment_lines:
        attachment_lines.append("- Žádné Source přílohy.")

    contract_yaml = yaml.safe_dump(
        prompt_contract(entry, reference_names=reference_names),
        sort_keys=False,
        allow_unicode=True,
        width=120,
    ).strip()

    from render.composition import style_instruction
    medium = style_instruction(entry.raw['Output'], preserve_scene=bool(entry.scene_context))
    medium_priority = ('Dodrž cílové médium z úvodu tohoto zadání pro celý panel, včetně postav, vlasů a uší. '
                       'Odlišné médium reference nebo starší Appearance či označení storyboard jej nepřebíjí. '
                       'Identita, tvar, oblečení a stav obličeje podle referencí zůstávají závazné.' if medium else
                       'Zachovej médium, barevnost a stav obličeje podle Appearance a přiložených referencí; '
                       'neměň automaticky akvarel či realistický obraz na storyboard.')
    from orchestrator.image_resolution import asset_plan
    resolution = resolution or asset_plan(entry)
    reference_hint = (
        'Reference přiřazuj podle přesných názvů přiložených souborů uvedených v Source.File, '
        'nikoli podle pořadí nahrání.\n'
        if reference_names is not None else ''
    )
    context_instruction = (
        'PŘEVOD HOTOVÉHO RENDERU: Příloha SceneContext je hotový obraz okna — uložená kompozice nebo výsledný render vrstev. '
        'Překresli tento jediný hotový obraz v cílovém výtvarném médiu. Zachovej přesnou kameru, výřez, '
        'proporce, polohy, pózy, kontakty a překryvy všech jeho součástí. Nepřeskládávej scénu znovu. '
        'Pro geometrii má tento obraz přednost před přibližnými Box a staršími pokyny o sestavení scény. '
        'XML nadále určuje identitu objektů a stav obličeje. Nepřidávej rysy do prázdného obličeje. '
        'Měň pouze výtvarné médium; celá scéna a bílé plochy zůstávají zachované.\n'
        if entry.scene_context else ''
    )
    if 'Description' in entry.raw:
        isolated = str(entry.raw['Output']).startswith('/my-red-star/04_objects/')
        scope = (
            'Vygeneruj pouze vybraný objekt ze seznamu Objects na celém plátně okna. '
            'Ostatní postavy a prostředí v Description určují jen kontext jeho pózy a kontaktů. '
            'Nekresli je. Objekt neposouvej na střed ani těsně neořezávej. '
            'Okolí a mezery vyplň plochou #00FF00 pro odstranění pozadí; bílou uvnitř objektu zachovej.\n'
            if isolated else 'Vygeneruj jednu úplnou scénu podle Description.\n'
        )
        return f'''{medium}{context_instruction}{scope}
Výstup: jeden PNG panel {entry.name}, {resolution["output_px"][0]} × {resolution["output_px"][1]} px, rezerva {resolution["achieved_ppi"]:g} PPI.
Zachovej poměr stran {entry.width}:{entry.height}, bez rámečku a přidaných okrajů.
WindowSize a VisibleArea jsou technické rozměry a výsledný viditelný otvor v pixelech okna.
Důležité části scény umísti dovnitř tohoto otvoru; okolí polygonu bude oříznuté.
Description je JEDINÝ obsahový popis okna: určuje scénu, kameru, pózy, pohledy, kontakty i vztahy.
Objects obsahuje pouze identifikaci členů a přiřazení jejich obrazových podkladů. Není dalším zadáním póz.
Nevytvářej nápisy, bubliny, titulky, zvukové efekty ani watermarky.

ZÁVAZNOST PŘEDLOH
Všechny přiložené podklady jsou závazné ve své přidělené roli a uvedeném přiřazení. Source přiřazuje konkrétní objekt k příloze. Doplňkové reference upřesňují totožnost, vzhled a prostředí. Alternativní kresby téhož objektu nezakládají další postavy ani další scény.
POSTAVY: Zachovej totožnost, anatomické proporce, tělesnou stavbu, účes, oblečení a stav obličeje. Póza, ruce, nohy, natočení a pohled se řídí Description. Prázdnému obličeji nepřidávej rysy.
PEVNÉ PŘEDMĚTY A PROSTŘEDÍ: Zachovej skutečnou fyzickou geometrii, proporce, objemy, konstrukci, počet a uspořádání částí i charakteristické hrany, plochy a pukliny. Jiný úhel, perspektiva, měřítko nebo výřez může změnit promítnutý obrys, nikoli samotný objekt. Nízký skalní plácek se nesmí změnit ve vysokou stěnu. Stylizace neopravňuje k nahrazení předlohy jiným podobným objektem.
Původní rozměry samostatných příloh neurčují vzájemné měřítko postav. Sestav soudržný obraz, nikoli koláž.

PŘÍLOHY
{reference_hint}{chr(10).join(attachment_lines)}

ZADÁNÍ OKNA
```yaml
{contract_yaml}
```
{medium_priority}
{context_instruction}'''
    return f"""{medium}{context_instruction}Vygeneruj přesně jeden obrazový panel {entry.name}.
Cílový finální výstup je PNG o rozměrech {resolution["output_px"][0]} × {resolution["output_px"][1]} px (šířka × výška), rezerva {resolution["achieved_ppi"]:g} PPI.
WindowSize a Box níže jsou logické souřadnice sazby; celou kresbu vykresli proporcionálně ve vyšším rozlišení, nepřidávej okraje.
Zachovej poměr stran {entry.width}:{entry.height}; nepřidávej rámeček ani okraje.
Pokud generátor neumí tento počet pixelů, zachovej celou scénu v tomto poměru stran.
Finální rozměry ověří a upraví engine; textový pokyn sám přesný počet pixelů nezaručuje.

RENDERUJ POUZE OBJEKTY UVEDENÉ V SEZNAMU Objects.
Nerenderuj žádnou další osobu, objekt, prostředí, efekt ani text, který není výslovně uvedený v Objects.
Bubbles, Labels a Sound nejsou obrazový obsah a nesmějí se renderovat.
Nevytvářej bubliny, titulky, nápisy, zvukové efekty, panelové značky ani watermarky.

ZÁVAZNOST PŘEDLOH A POVOLENÉ ZMĚNY
Všechny přiložené podklady jsou závazné ve své přidělené roli. Každý obsahový podklad určuje konkrétní postavu, předmět nebo prostředí, které se má ve výsledku objevit. Source přímo přiřazuje objekt ke konkrétní příloze uvedené níže. Zachovej toto přiřazení i charakteristické znaky všech podkladů.
POSTAVY: Zachovej totožnost, anatomické proporce, tělesnou stavbu, účes, oblečení a stav obličeje. Podle zadání se může měnit póza, poloha rukou a nohou, natočení hlavy a těla i úhel pohledu. Přirozený pohyb kloubů a odpovídající změna záhybů oděvu nemění identitu postavy; nesmí se z ní stát jiný člověk.
PEVNÉ PŘEDMĚTY A PROSTŘEDÍ: Skála, židle, nábytek, stavba i terén musí zůstat týmž konkrétním objektem. Zachovej jejich fyzický tvar, proporce, objemy, konstrukci, počet a uspořádání částí i charakteristické plochy, hrany a pukliny. Mohou být zobrazené z jiného úhlu, v jiné perspektivě, měřítku nebo výřezu. Tím se smí změnit promítnutý obrys a viditelnost částí, nikoli skutečná geometrie nebo konstrukce. Židle nemůže dostat jiné opěradlo či nohy a nízký skalní plácek se nemůže změnit ve vysokou stěnu. Obecný popis scény ani zjednodušení kresby neopravňuje k nahrazení předlohy jiným podobným objektem.
Box určuje umístění a měřítko, Crop výřez; neopravňují k přepracování tvaru reference. Camera může změnit pohled na tentýž objekt, nikoli jeho fyzickou geometrii. Výslovná stylová reference určuje pouze způsob kresby; obsahové předlohy nadále určují totožnost a fyzickou podobu objektů. Výtvarné médium určuje cílový styl z úvodu, pokud je uvedený; jinak je zachovej podle reference.

Box používá souřadnice v pixelech cílového okna {entry.width} x {entry.height}, s počátkem [0,0] vlevo nahoře.
Box popisuje požadovanou oblast objektu v cílovém panelu. Dodrž přibližnou pozici a velikost objektů podle Box.
VisibleArea popisuje finální viditelný otvor panelu ve stejných lokálních souřadnicích. Pokud obsahuje ClipPolygon, vše mimo tento polygon bude při deterministickém renderu odstraněno. Důležité části všech objektů proto umísti dovnitř VisibleArea, zejména hlavy, ruce a hlavní akci.
Crop popisuje, jak má být objekt v panelu viditelný nebo oříznutý.
Appearance je závazný popis vzhledu.
Description je závazný stručný popis pózy nebo stavu objektu.
Camera určuje společnou kameru všech objektů, nikoli jejich otočení v Pythonu. PitchDownDegrees je sklon od vodorovného pohledu: 0 = vodorovně, +90 = kolmo dolů, -90 = kolmo vzhůru. RollDegrees je náklon obrazu; kladně po směru hodinových ručiček z pohledu čtenáře.
Orientation rozlišuje natočení trupu, hlavy, ramen a směr pohybu vůči scéně a kameře.
Gaze označuje pozorovaný Target a případně TargetPart a Direction; neznamená vzájemný pohled. U faceless postav vyjádři pohled natočením a záklonem hlavy bez přidaných rysů.
Contacts popisuje fyzické kontakty: Part tohoto objektu se dotýká TargetPart objektu Target způsobem Type. Prázdný seznam znamená žádný kontakt s jiným pojmenovaným objektem; vynechané Contacts nic o kontaktu neurčuje. Překryv v obraze není dotek.
V samostatném objektovém výstupu jsou cíle pohledu a kontaktů pouze kontext; nekresli cílové objekty, pokud nejsou v seznamu Objects. Camera a strukturované interakce určují pohled, umístění a u postav požadovanou pózu; mají přednost před obecnou prózou a původním úhlem reference, ale nemění fyzickou geometrii pevných objektů.
Composition popisuje vztahy mezi uvedenými objekty.
Výslovný seznam Objects má přednost před zmínkami o dalších objektech v popisech a instrukcích.

PŘÍLOHY
{reference_hint}{chr(10).join(attachment_lines)}

YAML KONTRAKT PRO GENEROVÁNÍ
```yaml
{contract_yaml}
```

{medium_priority}
{context_instruction}
Dodrž pouze tento kontrakt; nic dalšího do scény nepřidávej.
"""


def api_size_for_entry(entry: ValidatedEntry, *, configured: str | None = None,
                       target_size=None, model=None) -> str:
    from orchestrator.image_resolution import asset_plan, choose_size
    try:
        required = target_size or asset_plan(entry)['output_px']
        return choose_size(required, model or os.getenv('OPENAI_IMAGE_MODEL', 'gpt-image-2.5-sunburst'),
                           os.getenv('OPENAI_IMAGE_SIZE', '') if configured is None else configured)
    except ValueError as exc:
        fail(str(exc))


def audit_root(entry: ValidatedEntry) -> Path:
    raw = os.getenv("OPENAI_AUDIT_DIR", "cache/openai").strip()
    path = Path(raw)
    if not path.is_absolute():
        path = ROOT / path
    from render.composition import path_style
    style = path_style(entry.raw['Output'])
    return path / entry.name / style if style else path / entry.name


def write_text_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        delete=False,
    ) as handle:
        handle.write(text)
        temp_path = Path(handle.name)
    temp_path.replace(path)


def write_json_atomic(path: Path, data: Any) -> None:
    write_text_atomic(
        path,
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
    )


def copy_atomic(source: Path, destination: Path) -> None:
    from render.assets import resolve
    if source.is_relative_to(Path(ROOT)):
        source = resolve(ROOT, source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="wb",
        dir=destination.parent,
        delete=False,
    ) as handle:
        temp_path = Path(handle.name)

    try:
        shutil.copyfile(source, temp_path)
        temp_path.replace(destination)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", value)


def prepare_audit(
    entry: ValidatedEntry,
    *,
    prompt: str,
    model: str,
    quality: str,
    api_size: str,
) -> tuple[Path, dict[str, Any]]:
    directory = audit_root(entry)
    attachments_dir = directory / "attachments"
    attachments_dir.mkdir(parents=True, exist_ok=True)

    prompt_path = directory / f"{entry.name}.prompt.txt"
    request_path = directory / f"{entry.name}.request.json"
    write_text_atomic(prompt_path, prompt)

    attachment_records: list[dict[str, Any]] = []
    for index, ref in enumerate(entry.references, start=1):
        audit_name = f"{index:02d}_{safe_name(ref.object_name)}__{ref.local_path.name}"
        audit_copy = attachments_dir / audit_name
        copy_atomic(ref.local_path, audit_copy)

        copied_sha = sha256_file(audit_copy)
        if copied_sha != ref.sha256:
            fail(
                f"Audit attachment copy verification failed for {ref.object_name}: "
                "SHA-256 mismatch"
            )

        attachment_records.append(
            {
                "index": index,
                "object": ref.object_name,
                "role": (ref.object_name.split(':', 1)[0] if ref.object_name.startswith(('style-primary:', 'style-interior:'))
                         else "storyboard" if entry.raw.get('Creation') and ref.manifest_path.endswith('/storyboard.png')
                         else "style-primary" if entry.raw.get('Creation') and '/ink/' in ref.manifest_path
                         else "scene-context" if ref is entry.scene_context else "object-identity"),
                "yaml_path": ref.manifest_path,
                "source_path": str(ref.local_path.relative_to(ROOT)),
                "audit_copy": str(audit_copy.relative_to(ROOT)),
                "sha256": ref.sha256,
                "bytes": ref.size_bytes,
                "width": ref.width,
                "height": ref.height,
            }
        )

    endpoint = "images.edit" if attachment_records else "images.generate"
    request_record = {
        "entry": entry.name,
        "manifest": str(entry.manifest_path.relative_to(ROOT)),
        "endpoint": endpoint,
        "model": model,
        "quality": quality,
        "api_size": api_size,
        "raster_resolution": asset_plan(entry),
        "output_format": "png",
        "n": 1,
        "prompt_path": str(prompt_path.relative_to(ROOT)),
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "target_window_size": {
            "width": entry.width,
            "height": entry.height,
        },
        "output": str(entry.output_path.relative_to(ROOT)),
        "attachments": attachment_records,
    }
    write_json_atomic(request_path, request_record)
    return directory, request_record


def print_request_summary(
    entry: ValidatedEntry,
    request_record: dict[str, Any],
    prompt: str,
) -> None:
    print(f"Manifest: {entry.manifest_path}")
    print(f"Entry: {entry.name}")
    print(f"Endpoint: {request_record['endpoint']}")
    print(f"Model: {request_record['model']}")
    print(f"Quality: {request_record['quality']}")
    print(f"API size: {request_record['api_size']}")
    print(f"Window size: {entry.width}x{entry.height}")
    print(f"Prompt: {request_record['prompt_path']}")
    print(f"Prompt sha256: {request_record['prompt_sha256']}")
    print("Attachments:")

    if not request_record["attachments"]:
        print("  none")
    else:
        for item in request_record["attachments"]:
            print(
                f"  {item['index']}. {item['object']}\n"
                f"     source: {item['source_path']}\n"
                f"     audit:  {item['audit_copy']}\n"
                f"     sha256: {item['sha256']}\n"
                f"     bytes:  {item['bytes']}\n"
                f"     pixels: {item['width']}x{item['height']}"
            )

    print()
    print(f"[{entry.name}] EXACT PROMPT")
    print("-" * 80)
    print(prompt, end="" if prompt.endswith("\n") else "\n")
    print("-" * 80)


def save_generated_image(
    raw_bytes: bytes,
    entry: ValidatedEntry,
    audit_directory: Path,
    *, overwrite: bool = True,
) -> Path:
    raw_path = audit_directory / f"{entry.name}.response.raw.png"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_bytes(raw_bytes)

    try:
        with Image.open(raw_path) as image:
            image = image.convert("RGBA")
            from orchestrator.image_resolution import asset_plan, require_no_upscale
            plan = asset_plan(entry)
            target_size = tuple(plan['output_px'])
            require_no_upscale(image.size, target_size)
            raw_size = image.size
            fitted = ImageOps.fit(
                image,
                target_size,
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.5),
            )

            entry.output_path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                suffix=".png",
                dir=entry.output_path.parent,
                delete=False,
            ) as handle:
                temp_output = Path(handle.name)

            try:
                fitted.save(temp_output, format="PNG")
                if overwrite:
                    temp_output.replace(entry.output_path)
                else:
                    # Atomic create-only publication, including concurrent non-CLI writers.
                    os.link(temp_output, entry.output_path)
                from render.resolution import record_generated
                record_generated(ROOT, entry.output_path, raw_size, operation='fit')
            finally:
                if temp_output.exists():
                    temp_output.unlink()

    except FileExistsError:
        raise
    except Exception as exc:
        fail(
            f"OpenAI returned image bytes, but result processing failed "
            f"for {entry.name}: {exc}"
        )

    return raw_path


def openai_request(call, **kwargs):
    from orchestrator.openai_usage import request
    return request(ROOT, call, **kwargs)


def import_openai_client() -> Any:
    script_dir = Path(__file__).resolve().parent
    original_sys_path = list(sys.path)

    try:
        # Keep direct script invocation independent of local import search paths.
        sys.path = [
            item
            for item in sys.path
            if Path(item or ".").resolve() != script_dir
        ]
        from openai import OpenAI
    except ImportError as exc:
        fail(
            "OpenAI Python SDK is not installed in this environment.\n"
            "Run: make install\n"
            f"Import error: {exc}"
        )
    finally:
        sys.path = original_sys_path

    return OpenAI


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Generate one storyboard panel from the Objects YAML contract "
            "using OpenAI image generation/editing."
        )
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Validate YAML and Source files, write the audit prompt/request/"
            "attachment copies, and print the exact request without calling OpenAI."
        ),
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow replacement of an existing Output PNG.",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Show Python traceback for unexpected errors.",
    )
    return parser.parse_args(argv)


def window_manifest_path(page: int, window: int) -> Path:
    """Resolve global page/window numbers in the numbered pipeline."""
    if page < 0 or window < 1:
        fail("Page must be nonnegative and window must be positive")
    runtime_root = str(Path(__file__).resolve().parent.parent)
    if runtime_root not in sys.path:
        sys.path.insert(0, runtime_root)
    from render.xml import read, page_source
    page_path = page_source(ROOT, page)
    if page_path.suffix == '.xml' and page_path.is_file():
        if read(page_path).get('version') == '2':
            return page_path
    left_page = page - page % 2
    spread = "000" if page == 0 else "001" if page == 1 else f"{left_page:03d}_{left_page + 1:03d}"
    xml_path = (ROOT / "03_windows" / spread / f"P{page}W{window}.xml").resolve()
    if xml_path.is_file():
        return xml_path
    manifest_path = xml_path.with_suffix('.yaml')  # Legacy import compatibility.

    # The manifest extension is intentionally strict. Only .yaml is part of
    # the contract; .yml is not accepted as a fallback or alias.
    if not manifest_path.is_file():
        yml_path = manifest_path.with_suffix(".yml")
        if yml_path.is_file():
            fail(
                f"Manifest must use the .yaml extension, not .yml: {yml_path}. "
                f"Expected: {manifest_path}"
            )
        fail(f"Manifest does not exist: {manifest_path}")

    return manifest_path


def main(argv: list[str] | None = None, *, prepared_entry: ValidatedEntry | None = None) -> None:
    args = parse_args(sys.argv[1:] if argv is None else argv)

    page = env_positive_int("OPENAI_PAGE", minimum=0)
    window = env_positive_int("OPENAI_WINDOW")
    entry_name = f"P{page}W{window}"
    manifest_path = window_manifest_path(page, window)

    manifest = load_manifest(manifest_path)
    if entry_name not in manifest:
        fail(f"Requested entry {entry_name} does not exist in {manifest_path}")

    # Full YAML and Source preflight before OpenAI client construction.
    entry = prepared_entry or validate_entry(manifest_path, entry_name, manifest[entry_name],
                                            composition_style=os.getenv('OPENAI_COMPOSITION_STYLE') or None)
    from orchestrator.creation_inputs import enabled
    if enabled(ROOT) and 'Creation' not in entry.raw:
        fail('Nová kresba vyžaduje XML draft a storyboard; starou hotovou kresbu nelze použít jako zadání.')
    creation = None
    if prepared_entry is None and manifest_path.suffix == '.xml' and entry.output_path.is_relative_to(ROOT/'03_composition'):
        from render import xml, composition_snapshot
        before = manifest_path.read_bytes()
        document = xml.parse(before)
        if document.tag == 'page' and document.get('version') == '2':
            frozen = composition_snapshot.capture(ROOT, document, entry.name, entry.raw, entry.output_path)
            creation = (before, document, frozen)

    model = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-2.5-sunburst").strip()
    if not model:
        fail("OPENAI_IMAGE_MODEL must not be empty")

    quality = os.getenv("OPENAI_IMAGE_QUALITY", "high").strip().lower()
    if quality not in {"low", "medium", "high", "xhigh", "max", "auto"}:
        fail(f"OPENAI_IMAGE_QUALITY has unsupported value {quality!r}")

    api_size = api_size_for_entry(entry)
    overwrite = args.overwrite or env_bool("OPENAI_OVERWRITE", False)

    from render.assets import resolve as asset_path
    from render.assets import occupied
    if occupied(ROOT, entry.output_path) and not overwrite and not args.dry_run:
        fail(
            "Refusing to overwrite existing output:\n"
            f"  {entry.output_path}\n"
            "Set OPENAI_OVERWRITE=true or pass --overwrite."
        )

    if overwrite and not args.dry_run:
        from orchestrator.image_resolution import protect_existing_canvas
        try:
            protect_existing_canvas(entry)
        except ValueError as exc:
            fail(str(exc))
    prompt = build_prompt(entry)
    audit_directory, request_record = prepare_audit(
        entry,
        prompt=prompt,
        model=model,
        quality=quality,
        api_size=api_size,
    )

    print(f"OPENAI_PAGE: {page}")
    print(f"OPENAI_WINDOW: {window}")
    print_request_summary(entry, request_record, prompt)

    if args.dry_run:
        print(
            f"[{entry.name}] DRY RUN: validation and audit completed. "
            "No OpenAI request was sent."
        )
        return

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        fail(
            "OPENAI_API_KEY is missing from .env or the environment.\n"
            "No OpenAI request was sent."
        )

    OpenAI = import_openai_client()
    client = OpenAI(api_key=api_key, max_retries=0)

    print(f"[{entry.name}] Sending OpenAI {request_record['endpoint']} request...")

    try:
        request_kwargs: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "n": 1,
            "quality": quality,
            "size": api_size,
            "output_format": "png",
        }

        if request_record["attachments"]:
            with ExitStack() as stack:
                # Send the immutable audit copies. request.json therefore
                # describes the exact bytes uploaded to OpenAI.
                input_files = [
                    stack.enter_context((ROOT / item["audit_copy"]).open("rb"))
                    for item in request_record["attachments"]
                ]
                response = openai_request(client.images.edit, image=input_files, **request_kwargs)
        else:
            response = openai_request(client.images.generate, **request_kwargs)

    except Exception as exc:
        raise ImageAPIError(exc) from None
    finally:
        client.close()

    if not response.data:
        fail(
            f"OpenAI returned no image data for {entry.name}. "
            f"Audit data remains in: {audit_directory}"
        )

    b64_json = getattr(response.data[0], "b64_json", None)
    if not b64_json:
        fail(
            f"OpenAI returned an image response without b64_json for {entry.name}. "
            f"Audit data remains in: {audit_directory}"
        )

    try:
        raw_bytes = base64.b64decode(b64_json, validate=True)
    except Exception as exc:
        fail(f"OpenAI returned invalid base64 image data for {entry.name}: {exc}")

    raw_path = save_generated_image(raw_bytes, entry, audit_directory, overwrite=overwrite)

    response_record = {
        "entry": entry.name,
        "raw_response": str(raw_path.relative_to(ROOT)),
        "raw_response_sha256": sha256_file(raw_path),
        "raw_response_bytes": raw_path.stat().st_size,
        "output_png": str(entry.output_path.relative_to(ROOT)),
        "output_png_sha256": sha256_file(entry.output_path),
    }
    write_json_atomic(
        audit_directory / f"{entry.name}.response.json",
        response_record,
    )
    if creation is not None:
        from render.edit import save_page
        from render.quality import update_page
        before, document, frozen = creation
        composition_snapshot.record(ROOT, document, entry.name, entry.output_path, frozen)
        update_page(document, ROOT, only=[entry.output_path.relative_to(ROOT).as_posix()])
        save_page(ROOT, manifest_path, xml.serialize(document).encode(), before=before)

    print()
    print(f"[{entry.name}] SUCCESS")
    print(f"[{entry.name}] raw response: {raw_path.relative_to(ROOT)}")
    print(f"[{entry.name}] PNG: {entry.output_path.relative_to(ROOT)}")
    print(f"[{entry.name}] audit: {audit_directory.relative_to(ROOT)}")
    if prepared_entry is None:
        from orchestrator.asset_storage import synchronize
        from orchestrator.planning import locked
        with locked(ROOT):
            synchronize(ROOT)


if __name__ == "__main__":
    debug = "--debug" in sys.argv

    try:
        main()
    except AppError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)
    except KeyboardInterrupt:
        print("ERROR: Interrupted by user.", file=sys.stderr)
        raise SystemExit(130)
    except Exception as exc:
        if debug:
            raise
        print(
            f"ERROR: Unexpected failure: {type(exc).__name__}: {exc}\n"
            "Re-run with --debug to show the traceback.",
            file=sys.stderr,
        )
        raise SystemExit(3)
