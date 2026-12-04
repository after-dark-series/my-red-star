#!/usr/bin/env python3
"""Remove an ImageGen-style #00FF00 chroma-key background.

Run via:

    make background

Configuration is read from root .env unless already exported.

Required env variables:
    BACKGROUND_INPUT_IMAGE
    BACKGROUND_OUTPUT_IMAGE

Paths resolve as:

    <ROOT>/<BACKGROUND_INPUT_IMAGE>
    <ROOT>/<BACKGROUND_OUTPUT_IMAGE>

Absolute paths are accepted as-is. Render settings are not used.

The nominal key is fixed to RGB(0,255,0) / #00FF00.

This script does soft chroma-key matting rather than a hard threshold:
- detects the actual green cluster produced near #00FF00,
- computes partial alpha on anti-aliased edges,
- removes green spill from hair and linework,
- writes a true RGBA PNG.

Only Pillow is required.
"""

from __future__ import annotations

import os
import statistics
import sys
from pathlib import Path
from typing import Iterable

from PIL import Image


NOMINAL_KEY = (0, 255, 0)
ENV_DIRNAME = "artifacts"
ENV_FILENAME = ".env"

GREEN_MIN = 180
GREEN_OVER_RED_MIN = 100
GREEN_OVER_BLUE_MIN = 100

FOREGROUND_GREEN_EXCESS = 8.0
ALPHA_TRANSPARENT_SNAP = 0.10
ALPHA_OPAQUE_SNAP = 0.97
MIN_RECOVERY_ALPHA = 0.06


def die(message: str, code: int = 1) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(code)


def _candidate_roots() -> Iterable[Path]:
    seen: set[Path] = set()
    starts = (
        Path.cwd(),
        Path(__file__).resolve().parent,
        Path(__file__).resolve().parent.parent,
    )
    for start in starts:
        for candidate in (start, *start.parents):
            candidate = candidate.resolve()
            if candidate not in seen:
                seen.add(candidate)
                yield candidate


def find_root() -> Path:
    explicit = os.getenv("PROJECT_ROOT")
    if explicit:
        root = Path(explicit).expanduser().resolve()
        if not root.exists():
            die(f"PROJECT_ROOT does not exist: {root}")
        return root

    for candidate in _candidate_roots():
        if (candidate / ENV_FILENAME).is_file():
            return candidate
        if (candidate / ENV_DIRNAME / ENV_FILENAME).is_file():
            return candidate
        if (candidate / "04_objects").is_dir() and (candidate / "render").is_dir():
            return candidate

    return Path.cwd().resolve()


ROOT = find_root()
PROJECT_ENV = ROOT / ENV_FILENAME
if not PROJECT_ENV.is_file():
    PROJECT_ENV = ROOT / ENV_DIRNAME / ENV_FILENAME


def load_env_file(path: Path) -> None:
    if not path.is_file():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()

        if not key:
            continue

        if (
            len(value) >= 2
            and value[0] == value[-1]
            and value[0] in {'"', "'"}
        ):
            value = value[1:-1]

        os.environ.setdefault(key, value)


load_env_file(PROJECT_ENV)


def require_env(name: str) -> str:
    value = os.getenv(name)
    if value is None or value == "":
        die(
            f"Missing required environment variable: {name}\n"
            f"Typical env file: {PROJECT_ENV}"
        )
    return value


def resolve_image_path(raw: str) -> Path:
    path = Path(raw)
    return path if path.is_absolute() else ROOT / path


def is_strong_key_green(r: int, g: int, b: int) -> bool:
    return (
        g >= GREEN_MIN
        and g - r >= GREEN_OVER_RED_MIN
        and g - b >= GREEN_OVER_BLUE_MIN
    )


def detect_actual_key(image: Image.Image) -> tuple[float, float, float, int]:
    rgb = image.convert("RGB")
    rs: list[int] = []
    gs: list[int] = []
    bs: list[int] = []

    width, height = rgb.size
    step = max(1, min(width, height) // 500)
    pixels = rgb.load()

    for y in range(0, height, step):
        for x in range(0, width, step):
            r, g, b = pixels[x, y]
            if is_strong_key_green(r, g, b):
                rs.append(r)
                gs.append(g)
                bs.append(b)

    if not rs:
        die(
            "no strong #00FF00-like chroma-key pixels were found; "
            "check that the source really has a green-screen background"
        )

    return (
        float(statistics.median(rs)),
        float(statistics.median(gs)),
        float(statistics.median(bs)),
        len(rs),
    )


def clamp8(value: float) -> int:
    return max(0, min(255, round(value)))


def remove_chroma_background(
    source: Image.Image,
) -> tuple[Image.Image, tuple[float, float, float], int]:
    src = source.convert("RGBA")
    width, height = src.size
    src_px = src.load()

    kr, kg, kb, sample_count = detect_actual_key(src)
    key_excess = kg - (kr + kb) / 2.0

    if key_excess <= FOREGROUND_GREEN_EXCESS:
        die(
            "detected green key has insufficient chroma separation; "
            f"detected RGB({kr:.1f},{kg:.1f},{kb:.1f})"
        )

    denominator = key_excess - FOREGROUND_GREEN_EXCESS

    out = Image.new("RGBA", src.size, (0, 0, 0, 0))
    out_px = out.load()

    transparent = 0

    for y in range(height):
        for x in range(width):
            r, g, b, original_alpha = src_px[x, y]

            neutral = (r + b) / 2.0
            green_excess = max(0.0, g - neutral)

            background_fraction = (
                (green_excess - FOREGROUND_GREEN_EXCESS) / denominator
            )
            background_fraction = max(0.0, min(1.0, background_fraction))
            alpha = 1.0 - background_fraction

            if alpha < ALPHA_TRANSPARENT_SNAP:
                alpha = 0.0
            elif alpha > ALPHA_OPAQUE_SNAP:
                alpha = 1.0

            alpha *= original_alpha / 255.0

            if alpha <= 0.0:
                out_px[x, y] = (0, 0, 0, 0)
                transparent += 1
                continue

            recovery_alpha = max(alpha, MIN_RECOVERY_ALPHA)

            fr = (r - (1.0 - alpha) * kr) / recovery_alpha
            fg = (g - (1.0 - alpha) * kg) / recovery_alpha
            fb = (b - (1.0 - alpha) * kb) / recovery_alpha

            out_px[x, y] = (
                clamp8(fr),
                clamp8(fg),
                clamp8(fb),
                clamp8(alpha * 255.0),
            )

    if transparent == 0:
        die("no transparent pixels were produced", code=2)

    return out, (kr, kg, kb), sample_count


def main() -> None:
    input_image = require_env("BACKGROUND_INPUT_IMAGE")
    output_image = require_env("BACKGROUND_OUTPUT_IMAGE")

    source_path = resolve_image_path(input_image)
    output_path = resolve_image_path(output_image)

    if not source_path.is_file():
        die(f"source not found: {source_path}")

    if output_path.suffix.lower() != ".png":
        die("BACKGROUND_OUTPUT_IMAGE must end with .png")

    with Image.open(source_path) as opened:
        source = opened.convert("RGBA")

    result, detected_key, sample_count = remove_chroma_background(source)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    result.save(output_path, format="PNG")

    alpha = result.getchannel("A")
    histogram = alpha.histogram()

    print("Background removal finished:")
    print(f"  source: {source_path}")
    print(f"  output: {output_path}")
    print("  nominal_key: RGB(0,255,0) / #00FF00")
    print(
        "  detected_key: "
        f"RGB({detected_key[0]:.0f},{detected_key[1]:.0f},{detected_key[2]:.0f})"
    )
    print(f"  key_samples: {sample_count}")
    print(f"  alpha_extrema: {alpha.getextrema()}")
    print(f"  transparent_pixels: {histogram[0]}")
    print(f"  fully_opaque_pixels: {histogram[255]}")
    print(f"  partial_alpha_pixels: {sum(histogram[1:255])}")


if __name__ == "__main__":
    main()
