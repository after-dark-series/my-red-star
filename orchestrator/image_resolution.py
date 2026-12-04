"""Plan real pixel budgets before image API calls; never invent detail by upscaling."""
import math
import os
import re
from pathlib import Path
import xml.etree.ElementTree as ET


def asset_plan(entry, *, ppi=None):
    dpi = 300.0
    policy = None
    path = Path(entry.manifest_path)
    if path.suffix == '.xml' and path.is_file():
        page = ET.parse(path).getroot()
        if page.tag == 'page':
            dpi = float(page.get('dpi', '300'))
            from render.quality import read_policy
            policy = read_policy(page)
    from render.composition import OBJECT_STYLES
    style = next((s for s in OBJECT_STYLES if f'/{s}/' in str(entry.output_path)), 'storyboard')
    requested = ppi if ppi is not None else os.getenv('OPENAI_ASSET_PPI', '')
    floor = max(600, policy['generation'], policy['minimum']) if policy else 600
    default = max(floor, policy['reserve']) if policy else floor
    target = float(requested or default)
    if not math.isfinite(target) or target < floor or not math.isfinite(dpi) or dpi <= 0:
        raise ValueError(f'OPENAI_ASSET_PPI must be finite and at least {floor:g} DPI for all new artwork, '
                         'including storyboard; page DPI must be positive')
    # An integer ratio keeps exact window aspect and uniform XML scaling.
    factor = max(1, math.ceil(target / dpi))
    return {'page_dpi': dpi, 'target_ppi': target, 'achieved_ppi': factor*dpi,
            'factor': factor, 'output_px': [entry.width*factor, entry.height*factor],
            'style': style}


def custom_model(model):
    return model == 'gpt-image-2' or model.startswith(('gpt-image-2-', 'gpt-image-2.5-'))


def valid_size(size):
    w, h = size
    return (w > 0 and h > 0 and w % 16 == h % 16 == 0 and max(w,h) <= 3840
            and max(w,h) <= 3*min(w,h) and 655360 <= w*h <= 8294400)


def choose_size(required, model, configured='', *, presets=((1024,1024),(1536,1024),(1024,1536))):
    required = tuple(required)
    configured = configured.strip().lower()
    if configured:
        match = re.fullmatch(r'(\d+)x(\d+)', configured)
        if not match:
            raise ValueError('OPENAI_IMAGE_SIZE must be explicit WIDTHxHEIGHT; auto cannot guarantee resolution')
        size = tuple(map(int, match.groups()))
        if not (valid_size(size) if custom_model(model) else size in presets):
            raise ValueError(f'Unsupported OPENAI_IMAGE_SIZE {configured} for {model}')
        if any(size[i] < required[i] for i in range(2)):
            raise ValueError(f'OPENAI_IMAGE_SIZE {configured} is below required {required}; no upscaling allowed')
        return configured
    if custom_model(model):
        # Minimal API canvas covering the target. A narrow/wide panel is generated
        # in the nearest supported canvas then cropped, never enlarged.
        candidates = [(w,h) for w in range(max(16, math.ceil(required[0]/16)*16),3841,16)
                      for h in range(max(16, math.ceil(required[1]/16)*16),3841,16)
                      if valid_size((w,h))]
    else:
        candidates = [s for s in presets if all(s[i] >= required[i] for i in range(2))]
    if not candidates:
        raise ValueError(f'{model}: required {required[0]}x{required[1]} exceeds supported image canvas; '
                         'split the artwork or reduce its planned physical size. No request sent; quality is not lowered.')
    ratio = required[0]/required[1]
    size = min(candidates, key=lambda s: (s[0]*s[1], abs(math.log((s[0]/s[1])/ratio))))
    return f'{size[0]}x{size[1]}'


def require_no_upscale(raw_size, output_size, *, pad=False):
    factor = (min if pad else max)(output_size[i]/raw_size[i] for i in range(2))
    if factor > 1 + 1e-9:
        raise ValueError(f'Image returned {raw_size}, below required {output_size}; '
                         'refusing to upscale and claim print resolution. Raw response retained for review.')


def protect_existing_canvas(entry):
    """A resolution change needs a new variant, never a silent resized replacement."""
    from PIL import Image, UnidentifiedImageError
    if not entry.output_path.exists():
        return
    try:
        with Image.open(entry.output_path) as image:
            current = image.size
    except UnidentifiedImageError:
        return  # normal overwrite validation owns corrupt/non-image outputs
    desired = tuple(asset_plan(entry)['output_px'])
    if current != desired:
        raise ValueError(f'Existing canvas {current} differs from planned {desired}. '
                         'Use a new output variant and explicitly bind its scale; existing placements are retained.')
