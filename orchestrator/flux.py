"""Flatten one XML window, edit it with BFL FLUX, and activate its watercolor."""
from __future__ import annotations

import argparse
import base64
import copy
from contextlib import contextmanager
import fcntl
import hashlib
import importlib
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time
from urllib.parse import urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler
import xml.etree.ElementTree as ET

from PIL import Image
from render import xml
from .composition import atomic_bytes

ROOT = Path(__file__).resolve().parents[1]
PROMPT = """Convert this exact assembled storyboard panel into a finished grayscale
watercolor illustration on white paper. Use translucent ink-gray washes, subtle
pigment granulation, soft wet-on-wet transitions, delicate dry-brush edges, and
reserved paper highlights. Unify every object and the environment in one coherent
hand-painted watercolor style with consistent light and atmospheric depth.
Preserve the exact composition, camera, crop, silhouettes, poses, proportions,
identities, clothing, object count, contacts, overlaps and negative space of the
input. Keep faceless characters faceless, without eyes, noses or mouths. Preserve
any existing facial features only where already drawn. Change only the medium;
do not redesign, move, add or remove scene elements. No color hues, photorealism,
3D rendering, heavy storyboard outlines, lettering, captions, borders or frames.
"""


def png_bytes(image, dpi=300):
    data = io.BytesIO()
    image.save(data, format='PNG', dpi=(dpi, dpi))
    return data.getvalue()


def preview(root, target, proposed, files, work):
    """Render a proposed page from private asset copies before publication."""
    renderer = importlib.import_module('render.print')
    objects = importlib.import_module('render.object')
    api = importlib.import_module('render')
    page, _, snapshots = xml.page_documents(root, target, {target: proposed})
    preview_root = work/'preview'
    for item in snapshots:
        obj = item['object']
        if obj.disabled or obj.description_enabled or not obj._png_path:
            continue
        source = xml.confined(root, obj.png_path)
        destination = preview_root/obj.png_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source in files:
            destination.write_bytes(files[source])
        else:
            shutil.copyfile(source, destination)
    old_objects_root, old_renderer_root = objects.ROOT, renderer.ROOT
    try:
        objects.ROOT = renderer.ROOT = preview_root
        dpi = float(page.get('dpi', '300'))
        with api.Page(size=(int(page.get('width')), int(page.get('height'))), dpi=dpi) as canvas:
            for item in snapshots:
                item['object'].render()
        return png_bytes(canvas.canvas, dpi)
    finally:
        objects.ROOT, renderer.ROOT = old_objects_root, old_renderer_root
        shutil.rmtree(preview_root, ignore_errors=True)


def positive_int(env, name):
    value = env.get(name, '')
    if not re.fullmatch(r'[1-9][0-9]*', value):
        raise ValueError(f'{name} must be an explicit positive integer')
    return int(value)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def frame(layer):
    return layer.get('image', '').startswith('04_objects/frames/')


def active(layer):
    return layer.get('disabled') != 'true'


def reject_existing(output, *, before_request=True):
    if output.exists() or output.is_symlink():
        state = ('no Flux request was sent' if before_request else
                 'the generated response remains in audit; the existing PNG was retained')
        raise ValueError(f'Flux composition already exists: {output}. Prompt engineer: '
                         f'this run cannot continue; {state}. '
                         'Review/archive the existing composition explicitly first.')


@contextmanager
def window_lock(root, identifier):
    from render.cache import lock_path
    path = lock_path(root, f'flux-{identifier}.lock')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError(f'{identifier}: another make flux is running; no request sent') from None
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def prepare(root, path, identifier, before, output):
    page, _, snapshots = xml.page_documents(root, path, {path: before})
    window = xml.page_windows(page).get(identifier)
    if window is None:
        raise ValueError(f'Missing {identifier} in {path}')
    geometry = window.find('geometry')
    position, size = geometry.find('position'), geometry.find('size')
    values = [float(position.get(k)) for k in ('x', 'y')] + [float(size.get(k)) for k in ('width', 'height')]
    if any(not v.is_integer() for v in values):
        raise ValueError('Flux window position and size must be integer page pixels')
    x, y, width, height = map(int, values)
    if width <= 0 or height <= 0 or x < 0 or y < 0 or x+width > int(page.get('width')) or y+height > int(page.get('height')):
        raise ValueError('Flux window must fit inside the page canvas')
    render = page.find('render')
    selected = [l for l in render if l.get('window') == identifier and active(l) and not frame(l)]
    if not selected or any(not l.get('image') or l.get('description') == 'true' for l in selected):
        raise ValueError(f'{identifier}: requires placed PNG artwork, not description placeholders')
    indices = [list(render).index(l) for l in selected]
    if any(active(l) and l not in selected for l in list(render)[min(indices):max(indices)+1]):
        raise ValueError('Selected layers interleave with other artwork/frames; flattening would change paint order')
    # Capture every active image used in input or final page to detect concurrent edits.
    assets = {}
    for item in snapshots:
        l = item['node']
        if active(l) and l.get('image') and l.get('description') != 'true':
            asset = xml.confined(root, l.get('image'))
            if not asset.is_file():
                raise ValueError(f'Missing artwork: {asset}')
            assets[asset] = digest(asset)
    renderer = importlib.import_module('render.print')
    api = importlib.import_module('render')
    old_root = renderer.ROOT
    try:
        renderer.ROOT = root
        with api.Page(size=(int(page.get('width')), int(page.get('height')))) as canvas:
            canvas.canvas = Image.new('RGBA', canvas.size)
            for item in snapshots:
                if item['node'] in selected:
                    canvas.draw(item['object'])
        bounds = canvas.canvas.getbbox()
        if bounds is None:
            raise ValueError('Selected window contains no visible artwork')
        if bounds[0] < x or bounds[1] < y or bounds[2] > x+width or bounds[3] > y+height:
            raise ValueError('Artwork crosses the window bounds; review window geometry/clips before flattening')
        source = Image.new('RGBA', (width, height), 'white')
        source.alpha_composite(canvas.canvas.crop((x, y, x+width, y+height)))
    finally:
        renderer.ROOT = old_root
    key = f'{identifier}_Flux'
    if any(l.get('key') == key or l.get('id') == key for l in render):
        raise ValueError(f'{key} already configured in XML; review it before generating')
    layer = ET.Element('layer', key=key, id=key, window=identifier, kind='object',
                       image=output.relative_to(root).as_posix(), x=str(x), y=str(y),
                       anchor='top_left', scale='1', notes='FLUX grayscale watercolor; source layers retained disabled')
    for tag in ('clip', 'clipPolygon'):
        node = geometry.find(tag)
        if node is not None:
            layer.append(copy.deepcopy(node))
    if geometry.get('clipFeatherPx'):
        layer.set('clipFeather', geometry.get('clipFeatherPx'))
    if layer.find('clip') is None and layer.find('clipPolygon') is None:
        ET.SubElement(layer, 'clip', x0=str(x), y0=str(y), x1=str(x+width), y1=str(y+height))
    render.insert(max(indices)+1, layer)
    for original in selected:
        original.set('disabled', 'true')
    generation = window.find('generation')
    generation.set('output', '/my-red-star/'+output.relative_to(root).as_posix())
    composition = generation.find('composition')
    if composition is None:
        composition = ET.SubElement(generation, 'composition')
    composition.set('status', 'generated')
    # Existing decomposition describes the old medium, never claim it decomposes this image.
    decomposition = generation.find('decomposition')
    if decomposition is not None:
        decomposition.set('status', 'planned')
    proposed = xml.serialize(page).encode()
    xml.page_documents(root, path, {path: proposed})
    return page, source, proposed, assets


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class BFLClient:
    """One paid POST, bounded polling, no automatic request retries or credential redirects."""
    def __init__(self, key, model='flux-2-pro', timeout=600):
        if not key:
            raise ValueError('Set BFL_API_KEY in .env or the environment')
        if model not in ('flux-2-pro', 'flux-2-pro-preview', 'flux-2-max', 'flux-2-flex'):
            raise ValueError('FLUX_MODEL must be flux-2-pro, flux-2-pro-preview, flux-2-max or flux-2-flex')
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError('FLUX_TIMEOUT must be a positive number of seconds')
        self.key, self.model, self.timeout = key, model, timeout
        self.opener = build_opener(NoRedirect)

    def request(self, url, payload=None, *, authenticated=True, timeout=60):
        parsed = urlparse(url)
        if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError('Flux returned an invalid HTTPS URL')
        if authenticated and not (parsed.hostname == 'bfl.ai' or parsed.hostname.endswith('.bfl.ai')):
            raise ValueError('Flux polling URL is outside bfl.ai; credentials were not sent')
        headers = {'accept': 'application/json'} if authenticated else {}
        if authenticated:
            headers['x-key'] = self.key
        data = None
        if payload is not None:
            data = json.dumps(payload).encode()
            headers['Content-Type'] = 'application/json'
        try:
            with self.opener.open(Request(url, data=data, headers=headers), timeout=timeout) as response:
                raw = response.read()
            return json.loads(raw) if authenticated else raw
        except Exception as exc:
            raise ValueError(f'Flux HTTP request failed ({type(exc).__name__}); no automatic retry') from None

    def edit(self, image, prompt):
        deadline = time.monotonic()+self.timeout
        submission = self.request(f'https://api.bfl.ai/v1/{self.model}', {
            'prompt': prompt, 'input_image': base64.b64encode(image).decode(), 'output_format': 'png',
        }, timeout=min(60, self.timeout))
        if not isinstance(submission, dict):
            raise ValueError('Flux returned a malformed submission response; no automatic retry')
        polling = submission.get('polling_url')
        if not isinstance(polling, str):
            raise ValueError('Flux response missing polling_url; no automatic retry')
        while True:
            remaining = deadline-time.monotonic()
            if remaining <= 0:
                raise ValueError('Flux polling timed out; remote task may still finish; no automatic retry')
            result = self.request(polling, timeout=min(60, remaining))
            if not isinstance(result, dict):
                raise ValueError('Flux returned a malformed polling response')
            status = result.get('status')
            if status == 'Ready':
                payload = result.get('result')
                sample = payload.get('sample') if isinstance(payload, dict) else None
                if not isinstance(sample, str):
                    raise ValueError('Flux Ready response missing result.sample')
                return self.request(sample, authenticated=False), submission.get('id')
            if status not in ('Pending', 'Reasoning', 'Generating'):
                # Only print known statuses, never response bodies or signed URLs.
                safe = status if status in ('Error', 'Failed', 'Request Moderated', 'Content Moderated', 'Task not found') else 'unknown status'
                raise ValueError(f'Flux generation failed: {safe}')
            time.sleep(min(1, remaining))


def run(root=ROOT, env=None, *, dry_run=False, client_factory=BFLClient):
    root = Path(root).resolve()
    env = os.environ if env is None else env
    page_num, window_num = positive_int(env, 'FLUX_PAGE'), positive_int(env, 'FLUX_WINDOW')
    identifier = f'P{page_num}W{window_num}'
    spread = '001' if page_num == 1 else f'{page_num//2*2:03d}_{page_num//2*2+1:03d}'
    output = xml.confined(root, f'03_composition/watercolor/{spread}/{identifier}_Flux.png')
    path = xml.confined(root, f'02_pages/page{page_num}.xml')
    reject_existing(output)  # Before credentials, rendering, client construction or any request.
    with window_lock(root, identifier):
        reject_existing(output)
        before = path.read_bytes()
        page, source, proposed, assets = prepare(root, path, identifier, before, output)
        printed = xml.confined(root, f'06_print/{page.get("id")}.png')
        print_before = digest(printed)
        audit_root = root/'cache/flux'/identifier
        audit_root.mkdir(parents=True, exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix='run-', dir=audit_root))
        (work/'before-page.xml').write_bytes(before)
        (work/'proposed-page.xml').write_bytes(proposed)
        reference = source.copy()
        reference.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
        (work/'input.png').write_bytes(png_bytes(reference))
        (work/'prompt.txt').write_text(PROMPT)
        # Validate the final page against the real renderer before any billable call.
        prepared = preview(root, path, proposed, {output: png_bytes(source)}, work)
        (work/'prepared-page.png').write_bytes(prepared)
        def unchanged():
            if path.read_bytes() != before or digest(printed) != print_before or any(digest(p) != h for p, h in assets.items()):
                raise ValueError(f'Page XML, print or source PNG changed; nothing published. Audit: {work}')
        unchanged()
        reject_existing(output)
        if dry_run:
            return {'status': 'dry-run', 'output': str(output.relative_to(root)), 'audit': str(work.relative_to(root))}
        client = client_factory(env.get('BFL_API_KEY', ''), env.get('FLUX_MODEL', 'flux-2-pro'), float(env.get('FLUX_TIMEOUT', '600')))
        result, request_id = client.edit((work/'input.png').read_bytes(), PROMPT)
        (work/'response.png').write_bytes(result)
        with Image.open(io.BytesIO(result)) as image:
            image.load()
            # API chooses a supported resolution; keep the exact XML canvas, without cropping.
            if abs(image.width/image.height/(source.width/source.height)-1) > 0.03:
                raise ValueError(f'Flux changed the aspect ratio; review {work}/response.png; nothing published')
            watercolor = image.convert('RGB').resize(source.size, Image.Resampling.LANCZOS)
        result = png_bytes(watercolor, float(page.get('dpi', '300')))
        (work/'composition.png').write_bytes(result)
        rendered = preview(root, path, proposed, {output: result}, work)
        (work/'page.png').write_bytes(rendered)
        from render.edit import validate_page_change
        validate_page_change(root,path,proposed,before=before,files={output:result})
        unchanged()
        reject_existing(output, before_request=False)
        output.parent.mkdir(parents=True, exist_ok=True)
        # Hard-link publication is atomic and cannot overwrite a competing destination.
        os.link(work/'composition.png', output)
        try:
            unchanged()
            atomic_bytes(path, proposed)
            atomic_bytes(printed, rendered)
        except Exception:
            if path.read_bytes() == proposed:
                atomic_bytes(path, before)
            if output.exists() and output.read_bytes() == result:
                output.unlink()
            raise
        summary = {'status': 'integrated', 'output': str(output.relative_to(root)),
                   'print': str(printed.relative_to(root)), 'audit': str(work.relative_to(root)), 'request_id': request_id}
        (work/'result.json').write_text(json.dumps(summary, indent=2)+'\n')
        return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true', help='Render/audit locally without an API request or page changes')
    args = parser.parse_args(argv)
    try:
        dry_setting = os.environ.get('FLUX_DRY_RUN', 'false')
        if dry_setting not in ('true', 'false'):
            raise ValueError('FLUX_DRY_RUN must be true or false')
        result = run(dry_run=args.dry_run or dry_setting == 'true')
    except (ValueError, OSError, KeyError, ET.ParseError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        raise SystemExit(1) from None
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
