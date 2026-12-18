"""Manifest-driven composition, single-object generation and decomposition stages."""
from __future__ import annotations

import argparse
import base64
import copy
from contextlib import ExitStack
from datetime import datetime, timezone
from dataclasses import replace
import importlib.util
import io
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps, ImageStat
import xml.etree.ElementTree as ET
import yaml

_spec = importlib.util.spec_from_file_location("_comic_generator", Path(__file__).with_name("images.py"))
gen = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = gen
_spec.loader.exec_module(gen)


def selected_entry(*, references: bool, composition_style=None):
    page, window = gen.env_positive_int("OPENAI_PAGE", minimum=0), gen.env_positive_int("OPENAI_WINDOW")
    manifest = gen.window_manifest_path(page, window)
    name = f"P{page}W{window}"
    data = gen.load_manifest(manifest)
    if name not in data:
        gen.fail(f"Missing {name} in {manifest}")
    return gen.validate_entry(manifest, name, data[name], resolve_sources=references,
                              composition_style=composition_style)


def api_settings(entry):
    model = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-2.5-sunburst").strip()
    quality = os.getenv("OPENAI_IMAGE_QUALITY", "high").strip().lower()
    size = gen.api_size_for_entry(entry, target_size=(entry.width + 32, entry.height + 32))
    if not model or quality not in {"low", "medium", "high", "xhigh", "max", "auto"}:
        gen.fail("Invalid OPENAI_IMAGE_MODEL or OPENAI_IMAGE_QUALITY")
    # A known canvas is necessary to invert the extraction padding exactly.
    if size == "auto":
        gen.fail("Decomposition needs an explicit supported OPENAI_IMAGE_SIZE, not auto")
    return model, quality, tuple(map(int, size.split("x")))


def canvas_geometry(source_size, api_size):
    # A gutter guarantees key samples even when a background fills the entire scene.
    scale = min((api_size[0] - 32) / source_size[0], (api_size[1] - 32) / source_size[1])
    scaled = tuple(max(1, round(value * scale)) for value in source_size)
    left, top = (api_size[0] - scaled[0]) // 2, (api_size[1] - scaled[1]) // 2
    return [left, top, left + scaled[0], top + scaled[1]]


def prepare_canvas(source, api_size, box):
    canvas = Image.new("RGBA", api_size, "white")
    scaled = source.resize((box[2] - box[0], box[3] - box[1]), Image.Resampling.LANCZOS)
    canvas.alpha_composite(scaled, (box[0], box[1]))
    return canvas


def restore_canvas(raw_bytes, api_size, box, original_size):
    with Image.open(io.BytesIO(raw_bytes)) as opened:
        image = opened.convert("RGBA")
    # Reject unexpected aspect ratios instead of silently cropping/rescaling the subject.
    if abs(image.width / image.height - api_size[0] / api_size[1]) > 1 / api_size[1]:
        gen.fail(f"Extraction returned incompatible canvas {image.size}; expected aspect {api_size}")
    from orchestrator.image_resolution import require_no_upscale
    require_no_upscale(image.size, api_size)
    require_no_upscale((box[2]-box[0], box[3]-box[1]), original_size)
    image = image.resize(api_size, Image.Resampling.LANCZOS)
    return image.crop(tuple(box)).resize(original_size, Image.Resampling.LANCZOS)


def extraction_prompt(entry, layer, api_size, box, background_prompt):
    descriptions = [{"Name": obj.name, "Description": obj.raw.get("Description", entry.raw.get("Description", "")),
                     **{key: obj.raw[key] for key in gen.INTERACTION_KEYS if key in obj.raw}}
                    for obj in entry.objects if obj.name in layer["Members"]]
    return f"""Extract exactly ONE layer from the attached approved composition.
Layer: {layer['Id']}. Retain these scene members together: {json.dumps(descriptions, ensure_ascii=False)}.
Camera context: {json.dumps(entry.raw.get('Camera'), ensure_ascii=False)}. Preserve the camera and interactions visible in the approved image; do not re-pose it to correct metadata. Referenced targets outside this layer are context only and must be removed.
Additional extraction instruction: {layer['Instruction']}
The explicit retained member list takes precedence over prose mentioning other objects.
Remove all other members and scenery. The attached composition is the authority for
identity, facial state, pose, geometry, material, style, lighting and visible details.
Do not reuse a standing avatar pose. Do not redraw the scene or add details.
Keep the exact {api_size[0]} x {api_size[1]} attachment canvas, position, orientation and scale.
The composition occupies rectangle {box}; the surrounding padding must become green.
Return an image, not coordinates. Never center, enlarge, crop or rearrange the retained content.
Preserve intentional white paint inside subjects. Replace empty paper/negative space
and removed objects with flat #00FF00, including holes between limbs.
Keep visible occlusion boundaries. Do not expose invented hidden anatomy. Reconstruct
only the minimal hidden continuation needed behind an existing foreground layer.
No frame, lettering, cast shadow on the key, checkerboard or opaque paper rectangle.
If several members are listed, preserve their mutual contact as one inseparable layer.
{'An entirely green image is allowed if this layer contains no painted marks.' if layer.get('AllowEmpty') else 'The requested layer must contain visible foreground.'}
{background_prompt}
"""


def compare_images(source, composed, entry, settings):
    """Advisory blurred pixel comparison within the final aperture, never an approval gate."""
    def on_white(image):
        bg = Image.new("RGBA", image.size, "white")
        bg.alpha_composite(image)
        return bg.convert("RGB")
    radius = settings.get("BlurRadius", 1.5)
    first, second = on_white(source), on_white(composed)
    diff = ImageChops.difference(first.filter(ImageFilter.GaussianBlur(radius)),
                                 second.filter(ImageFilter.GaussianBlur(radius)))
    rect, polygon = gen.local_visible_area(position=entry.position, clip=entry.clip,
                                          clip_polygon=entry.clip_polygon)
    geometry_warning = source.size != (entry.width, entry.height)
    if geometry_warning:
        # An independently edited composition is authoritative for extraction.
        # Its relationship to the current page is unknown: compare the whole source.
        rect, polygon = [0, 0, source.width, source.height], None
    mask = Image.new("L", source.size, 0)
    ImageDraw.Draw(mask).rectangle((rect[0], rect[1], rect[2] - 1, rect[3] - 1), fill=255)
    if polygon:
        poly_mask = Image.new("L", source.size, 0)
        ImageDraw.Draw(poly_mask).polygon([tuple(p) for p in polygon], fill=255)
        mask = ImageChops.multiply(mask, poly_mask)
    pixels = mask.histogram()[255]
    if not pixels:
        gen.fail("Comparison aperture has no pixels")
    maximum = ImageChops.lighter(ImageChops.lighter(*diff.split()[:2]), diff.split()[2])
    tolerance = settings.get("PixelTolerance", 20)
    changed = maximum.point(lambda p: 255 if p > tolerance else 0)
    fraction = ImageChops.multiply(changed, mask).histogram()[255] / pixels
    means = ImageStat.Stat(diff, mask).mean
    report = {"advisory_only": True, "geometry_warning": geometry_warning,
              "blur_radius": radius, "pixel_tolerance": tolerance,
              "changed_fraction": fraction, "mean_absolute_error": sum(means) / 3,
              "warn_above_fraction": settings.get("WarnAboveFraction", 0.08),
              "warning": fraction > settings.get("WarnAboveFraction", 0.08),
              "note": "Pixel similarity does not verify identity, gestures or semantic correctness."}
    return report, ImageChops.multiply(diff, Image.merge("RGB", (mask, mask, mask)))


def render_source(entry, layers):
    lines = ['"""Generated proposal; review comparison before integrating into the page sequence."""',
             'from importlib import import_module', 'RenderObject = import_module("render").RenderObject',
             'PAGE_SIZE = (1748, 2480)', 'DPI = 300', '', 'def draw():']
    for layer in layers:
        path = gen.resolve_project_path(layer["Output"], "layer.Output")
        lines += ['    (', f'        RenderObject({path.stem!r})',
                  f'        .set_png({path.relative_to(gen.ROOT).as_posix()!r})',
                  f'        .set_position({entry.position[0]}, {entry.position[1]})',
                  f'        .set_clip({entry.clip!r})']
        if entry.clip_polygon:
            lines.append(f'        .set_clip_polygon({entry.clip_polygon!r})')
        if entry.clip_feather_px:
            lines.append(f'        .set_clip_feather({entry.clip_feather_px!r})')
        lines += ['        .render()', '    )']
    return '\n'.join(lines) + '\n'


def catalog_updates(entry, staged, run):
    updates = {}
    for layer, clean in staged:
        output = gen.resolve_project_path(layer["Output"], "Output")
        subject, style = output.parts[-3:-1]
        catalog = gen.ROOT / '04_objects' / subject / f'{subject}.yaml'
        if catalog not in updates:
            data = yaml.safe_load(catalog.read_text()) if catalog.exists() else {
                'version': 2, 'name': subject, 'kind': 'object', 'path_base': 'repository', 'styles': {}}
            updates[catalog] = data
        with Image.open(clean) as image:
            alpha = image.getchannel('A')
            record = {'image': output.relative_to(gen.ROOT).as_posix(),
                      'description': layer['Instruction'], 'members': layer['Members'],
                      'native_size': list(image.size), 'alpha_bounds': alpha.getbbox(),
                      'alpha_extrema': list(alpha.getextrema()), 'sha256': gen.sha256_file(clean),
                      'provenance': {'type': 'composition-decomposition',
                                     'source_image': entry.output_path.relative_to(gen.ROOT).as_posix(),
                                     'source_sha256': gen.sha256_file(run / 'composition.png') if (run/'composition.png').exists() else None,
                                     'audit': run.relative_to(gen.ROOT).as_posix()}}
        if entry.creation:
            request = json.loads((run/'request.json').read_text())
            record['provenance'] = {'type':'draft-storyboard-generation','creation':entry.creation[layer['Members'][0]],
                                    'actual_inputs':request['actual_inputs'][layer['Id']], 'audit':run.relative_to(gen.ROOT).as_posix()}
        updates[catalog].setdefault('styles', {}).setdefault(style, {})[output.stem] = record
    return {path: yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=110)
            for path, data in updates.items()}


def decompose(args, *, before_publish=None, selected_layer=None, prepared_entry=None):
    # Only the existing composition is needed. Original avatar files may have moved.
    if prepared_entry is None:
        page, window = gen.env_positive_int('OPENAI_PAGE', minimum=0), gen.env_positive_int('OPENAI_WINDOW')
        manifest = gen.window_manifest_path(page, window)
        if manifest.suffix != '.xml' or not manifest.is_relative_to(gen.ROOT/'02_pages'):
            entry = selected_entry(references=False, composition_style=os.getenv('OPENAI_COMPOSITION_STYLE') or None)
        else:
            from orchestrator.decomposition import prepare
            _, _, entry = prepare(gen.ROOT, page, window, os.getenv('OPENAI_COMPOSITION_STYLE') or None,
                                  json.loads(os.environ['OPENAI_DECOMPOSITION_OBJECTS']) if os.getenv('OPENAI_DECOMPOSITION_OBJECTS') else None,
                                  os.getenv('OPENAI_DECOMPOSITION_IMAGE') or None)
    else:
        entry = prepared_entry
    from orchestrator.creation_inputs import enabled, bundle as creation_bundle
    fresh = enabled(gen.ROOT)
    if fresh and not entry.creation:
        gen.fail('Dekompozice vyžaduje samostatný draft/storyboard pro každou jednotku; starý PNG nelze odeslat.')
    plan = gen.validate_decomposition(entry.name, entry.raw)
    layers = plan['Layers']
    selected_layer = (os.getenv('OPENAI_DECOMPOSITION_LAYER', '').strip()
                      if selected_layer is None else selected_layer)
    if selected_layer:
        layers = [layer for layer in layers if layer['Id'] == selected_layer]
        if len(layers) != 1:
            gen.fail('OPENAI_DECOMPOSITION_LAYER must match exactly one XML decomposition layer Id')
    from render.assets import resolve as asset_path
    outputs = [gen.resolve_project_path(layer['Output'], 'Output') for layer in layers]
    output_versions = {path: gen.sha256_file(asset_path(gen.ROOT,path)) if asset_path(gen.ROOT,path).exists() else None for path in outputs}
    overwrite = args.overwrite or gen.env_bool('OPENAI_OVERWRITE')
    if not args.dry_run:
        for path in outputs:
            if asset_path(gen.ROOT,path).exists() and not overwrite:
                gen.fail(f'Refusing to overwrite {path}; use --overwrite explicitly')
        if not fresh and not asset_path(gen.ROOT,entry.output_path).is_file():
            gen.fail(f'Missing composition: {entry.output_path}. Run make composition first.')
        if not os.getenv('OPENAI_API_KEY', '').strip():
            gen.fail('OPENAI_API_KEY is missing; no request sent')
    size = (entry.width, entry.height)
    source = None
    source_checksum = None
    if asset_path(gen.ROOT,entry.output_path).is_file():
        source_bytes = asset_path(gen.ROOT,entry.output_path).read_bytes()
        import hashlib
        source_checksum = hashlib.sha256(source_bytes).hexdigest()
        if entry.source_sha256 and source_checksum != entry.source_sha256:
            gen.fail('PNG kompozice se po kontrole snapshotu změnilo; žádné OpenAI volání nebylo odesláno.')
        with Image.open(io.BytesIO(source_bytes)) as opened:
            source = opened.convert('RGBA')
        if source.size != size:
            print(f'NOTE: using actual composition canvas {source.size}, not Window.Size {size}; review page placement.')
        size = source.size
    model, quality, api_size = api_settings(replace(entry, width=size[0], height=size[1]))
    box = canvas_geometry(size, api_size)
    if box[2]-box[0] < size[0] or box[3]-box[1] < size[1]:
        gen.fail('Decomposition API canvas would downsample the source; increase OPENAI_IMAGE_SIZE')
    audit_root = gen.audit_root(entry) / 'decomposition'
    audit_root.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S-'), dir=audit_root))
    gen.copy_atomic(entry.manifest_path, run / ('manifest' + entry.manifest_path.suffix))
    if source is not None and not fresh:
        # Immutable source and the exact single attachment used by every layer.
        (run / 'composition.png').write_bytes(source_bytes)
        prepare_canvas(source, api_size, box).save(run / 'attachment.png')
    background_prompt = '' if fresh else (gen.ROOT / 'prompts/background.md').read_text()
    prompts = []
    input_bundles = {}
    frozen_attachments = {}
    for layer in layers:
        if fresh:
            inputs = creation_bundle(gen.ROOT, entry.creation[layer['Members'][0]],
                                     resolution={'output_px':[box[2]-box[0],box[3]-box[1]]})
            input_bundles[layer['Id']] = inputs
            frozen_attachments[layer['Id']] = []
            for index, ref in enumerate(inputs['references'],1):
                data = ref.local_path.read_bytes()
                import hashlib
                if hashlib.sha256(data).hexdigest() != ref.sha256:
                    gen.fail('Podklad se změnil před zmrazením příloh; žádné volání nebylo odesláno.')
                target = run / f"{layer['Id']}-input-{index:02d}.png"
                target.write_bytes(data)
                frozen_attachments[layer['Id']].append(target)
            prompt = inputs['prompt'] + f'\nVÝSTUP: plátno {api_size}, kresba podle storyboardu v obdélníku {box}; mimo obdélník a kolem samostatné jednotky plná RGB #00FF00, bílé vnitřní plochy ponech neprůhledné.'
        else:
            prompt = extraction_prompt(entry, layer, api_size, box, background_prompt)
        prompts.append(prompt)
        gen.write_text_atomic(run / f"{layer['Id']}.prompt.txt", prompt)
    request = {'stage': 'decomposition', 'entry': entry.name, 'model': model, 'quality': quality,
               'canvas': list(size), 'api_canvas': list(api_size), 'composition_rect': box,
               'composition': entry.raw['Output'], 'composition_present': source is not None,
               'composition_sha256': gen.sha256_file(entry.output_path) if source is not None else None,
               'attachment_sha256': gen.sha256_file(run / 'attachment.png') if source is not None and not fresh else None,
               'layers': layers, 'selected_layer': selected_layer or None, 'dry_run': args.dry_run}
    if fresh:
        request['recipe'] = 'draft-storyboard-v1'
        request['actual_inputs'] = {key:[{'path':r.manifest_path,'sha256':r.sha256} for r in b['references']] for key,b in input_bundles.items()}
        request['creations'] = entry.creation
    gen.write_json_atomic(run / 'request.json', request)
    print(f"[{entry.name}] {len(layers)} layers; audit: {run}")
    if args.dry_run:
        print('DRY RUN: plan validated; no API, cleanup or canon writes. ' +
              ('Draft/storyboard inputs only; a finished composition is not required.' if fresh else 'Composition is available.' if source is not None else 'Composition must be generated before execution.'))
        return run
    staged = []
    client = gen.import_openai_client()(api_key=os.environ['OPENAI_API_KEY'], max_retries=0)
    try:
        for layer, prompt in zip(layers, prompts):
            print(f"Extracting {layer['Id']}…", flush=True)
            with ExitStack() as stack:
                attachments = ([stack.enter_context(path.open('rb')) for path in frozen_attachments[layer['Id']]] if fresh
                               else [stack.enter_context((run/'attachment.png').open('rb'))])
                try:
                    response = gen.openai_request(client.images.edit, image=attachments, model=model, prompt=prompt, n=1,
                                                   quality=quality, size=f'{api_size[0]}x{api_size[1]}', output_format='png')
                except Exception as exc:
                    raise gen.ImageAPIError(exc) from None
            if not response.data or not getattr(response.data[0], 'b64_json', None):
                gen.fail(f"No image returned for {layer['Id']}; canon unchanged; audit: {run}")
            raw = base64.b64decode(response.data[0].b64_json, validate=True)
            (run / f"{layer['Id']}.raw.png").write_bytes(raw)
            key = run / f"{layer['Id']}.key.png"
            padded_clean = run / f"{layer['Id']}.clean-padded.png"
            clean = run / f"{layer['Id']}.png"
            restore_canvas(raw, api_size, [0, 0, *api_size], api_size).save(key)
            env = dict(os.environ, BACKGROUND_INPUT_IMAGE=str(key), BACKGROUND_OUTPUT_IMAGE=str(padded_clean),
                       PROJECT_ROOT=str(gen.ROOT))
            subprocess.run(['make', 'background'], cwd=gen.ROOT, env=env, check=True)
            restored = restore_canvas(padded_clean.read_bytes(), api_size, box, size)
            restored.paste((0, 0, 0, 0), mask=restored.getchannel('A').point(lambda a: 255 if a == 0 else 0))
            restored.save(clean)
            with Image.open(clean) as image:
                if image.mode != 'RGBA' or image.size != size:
                    gen.fail(f"Invalid cleaned canvas for {layer['Id']}")
                alpha = image.getchannel('A')
                if not alpha.getbbox() and not layer.get('AllowEmpty'):
                    gen.fail(f"Empty foreground for {layer['Id']}")
            staged.append((layer, clean))
    finally:
        client.close()
    composed = Image.new('RGBA', size)
    for _, clean in staged:
        with Image.open(clean) as image:
            composed.alpha_composite(image.convert('RGBA'))
    composed.save(run / 'recomposed.png')
    if source is not None:
        report, difference = compare_images(source, composed, entry, plan.get('Comparison', {}))
    else:
        report = {'advisory_only':True,'comparison_available':False,'changed_fraction':None,'warning':False}
        difference = Image.new('RGB',composed.size,'white')
    if selected_layer:
        report['scope'] = 'selected-layer-only'
        report['note'] = 'Partial extraction; missing scene content is intentional, not a reconstruction failure.'
    difference.save(run / 'difference.png')
    gen.write_json_atomic(run / 'comparison.json', report)
    if entry.manifest_path.suffix == '.xml':
        from render import xml
        from importlib import import_module
        node = xml.write_window(entry.name, entry.raw)
        render = ET.SubElement(node, 'render')
        for index, layer in enumerate(layers):
            obj = import_module('render').RenderObject(f"{entry.name}-{layer['Id']}")
            obj.set_png(layer['Output'].removeprefix(gen.PROJECT_PREFIX)).set_position(*entry.position).set_clip(entry.clip)
            if fresh: obj.set_creation(entry.creation[layer['Members'][0]])
            if abs(size[0]/entry.width - size[1]/entry.height) < 1e-9:
                obj.set_scale(entry.width/size[0])
            if entry.clip_polygon: obj.set_clip_polygon(entry.clip_polygon)
            if entry.clip_feather_px: obj.set_clip_feather(entry.clip_feather_px)
            xml.write_layer(render, {'key': str(index), 'id': obj.id, 'png': obj.png_path,
                                    'disabled': False, 'metadata': obj.metadata})
        gen.write_text_atomic(run / f'{entry.name}.xml', xml.serialize(node))
    else:
        gen.write_text_atomic(run / f'{entry.name}.py', render_source(entry, layers))
    if before_publish is not None:
        before_publish()
    for path, checksum in output_versions.items():
        current = gen.sha256_file(path) if path.exists() else None
        if current != checksum:
            gen.fail(f'Output changed during extraction: {path}; canon not published; audit: {run}')
    catalogs = catalog_updates(entry, staged, run)
    # All API calls, cleanup, validation and comparison finish before publishing anything.
    # Roll back a failed local publication, retaining the complete audit for diagnosis.
    files = {path: clean.read_bytes() for path, (_, clean) in zip(outputs, staged)}
    files.update({path: content.encode() for path, content in catalogs.items()})
    backups = {path: path.read_bytes() if path.exists() else None for path in files}
    if before_publish is not None:
        before_publish()
    published = []
    try:
        for path, data in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
                handle.write(data)
                temp = Path(handle.name)
            try:
                temp.replace(path)
                published.append(path)
            finally:
                temp.unlink(missing_ok=True)
    except Exception:
        for path in reversed(published):
            if backups[path] is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(backups[path])
        raise
    from render.resolution import record_extraction
    for output, layer in zip(outputs, layers):
        with Image.open(run / f"{layer['Id']}.raw.png") as returned:
            if fresh:
                from render.resolution import record_generated
                record_generated(gen.ROOT, output, returned.size, operation='fit')
            else:
                record_extraction(gen.ROOT, output, source_checksum, api_size, box, returned.size)
    gen.write_json_atomic(run / 'result.json', {'outputs': [str(p) for p in outputs],
                          'comparison': report, 'status': 'generated-needs-visual-review'})
    comparison_message = (f"Layers saved. Advisory changed fraction: {report['changed_fraction']:.1%}" if report['changed_fraction'] is not None else 'Layers saved. No previous composition was compared.')
    print(comparison_message +
          (' — WARNING: inspect comparison.' if report['warning'] else ' — inspect before integration.'))
    print(f'Preview, difference, report and layer proposal: {run}')
    print('Original composition and active page sources retained.')
    return run


def selected_object_entry():
    """Project one named member without resolving unrelated references or plans."""
    page, window = gen.env_positive_int('OPENAI_PAGE', minimum=0), gen.env_positive_int('OPENAI_WINDOW')
    name = f'P{page}W{window}'
    manifest = gen.window_manifest_path(page, window)
    raw = gen.active_entry(gen.expect_mapping(gen.load_manifest(manifest).get(name), name))
    selected = os.getenv('OPENAI_OBJECT', '').strip()
    if not selected:
        gen.fail('OPENAI_OBJECT is required: use an exact Objects.Name from the window manifest')
    from orchestrator.creation_inputs import enabled
    if enabled(gen.ROOT):
        from render import xml, creation
        doc = xml.read(manifest)
        candidates = [n for n in doc.findall('render/layer')
                      if n.get('window') == name and n.get('disabled') != 'true'
                      and creation.read(n) is not None
                      and (n.get('key') == selected or creation.read(n)['subject'] == selected)]
        if len(candidates) != 1:
            gen.fail('OPENAI_OBJECT musí určit právě jednu samostatnou XML vrstvu s draftem/storyboardem (použij její key).')
        recipe = creation.read(candidates[0])
        if recipe['kind'] not in ('character','prop','background'):
            gen.fail('Vybraná jednotka není samostatná postava, rekvizita ani pozadí.')
        selected = recipe['subject']
        raw['Objects'] = [{'Name': selected}]
    else:
        recipe = None
    objects = gen.expect_list(raw.get('Objects'), f'{name}.Objects')
    matches = [obj for obj in objects if isinstance(obj, dict) and obj.get('Name') == selected]
    if len(matches) != 1:
        gen.fail(f'OPENAI_OBJECT {selected!r} must match exactly one Objects.Name')
    output_value = os.getenv('OPENAI_OBJECT_OUTPUT', '').strip()
    if not output_value:
        gen.fail('OPENAI_OBJECT_OUTPUT is required: 04_objects/<subject>/<style>/PnWn-<subject>.png')
    if not Path(output_value).is_absolute():
        output_value = gen.PROJECT_PREFIX + output_value
    output = gen.resolve_project_path(output_value, 'OPENAI_OBJECT_OUTPUT')
    library = (gen.ROOT / '04_objects').resolve()
    if not output.is_relative_to(library):
        gen.fail('OPENAI_OBJECT_OUTPUT must be inside 04_objects')
    parts = output.relative_to(library).parts
    if len(parts) != 3:
        gen.fail('OPENAI_OBJECT_OUTPUT must use <subject>/<style>/<asset>.png')
    subject, style, filename = parts
    if not all(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', part) for part in (subject, style)):
        gen.fail('Object subject and style must use lowercase names separated by hyphens')
    if not re.fullmatch(rf'(?:{name}|{name.lower()})-{re.escape(subject)}(?:-\d{{2,}})?\.png', filename):
        gen.fail(f'Object filename must be {name.lower()}-{subject}.png or a numbered alternative')
    obj = copy.deepcopy(matches[0])
    if not gen.env_bool('OPENAI_OBJECT_USE_SOURCE', True):
        obj.pop('Source', None)
    projected = {'Output': gen.PROJECT_PREFIX + output.relative_to(gen.ROOT).as_posix(),
                 'Window': copy.deepcopy(raw.get('Window')),
                 'Objects': [obj], 'Composition': [
                     'Generate ONLY the selected object as one reusable isolated asset. '
                     'Other people or scenery mentioned in its description are directional context, '
                     'not additional subjects. Preserve the selected Appearance, Crop, Description '
                     'and Box on the full Window canvas. Do not crop or recenter the object. '
                     'No frame, lettering or scenery. Surroundings and gaps must be flat #00FF00 '
                     'for background cleanup. Preserve white paint inside the object.']}
    if 'Description' in raw:
        projected['Description'] = raw['Description']
    elif 'Camera' in raw:
        projected['Camera'] = copy.deepcopy(raw['Camera'])
    if recipe is not None:
        projected['Creation'] = recipe
        board = recipe['storyboard']
        projected['Window'] = {'Type':'rectangle','Position':{'X':0,'Y':0},
                               'Size':{'Width':board['width'],'Height':board['height']},
                               'Anchor':'top_left','Clip':[0,0,board['width'],board['height']]}
    # Targets remain scene names, but only the selected object's reference is loaded.
    names = {member['Name'] for member in objects
             if isinstance(member, dict) and isinstance(member.get('Name'), str)}
    return gen.validate_entry(manifest, name, projected, interaction_targets=names)


def fit_object_canvas(raw, size):
    """Preserve isolated artwork near any edge when API and window aspects differ."""
    from orchestrator.image_resolution import require_no_upscale
    with Image.open(io.BytesIO(raw)) as image:
        require_no_upscale(image.size, size, pad=True)
        return ImageOps.pad(image.convert('RGBA'), size, method=Image.Resampling.LANCZOS,
                            color=(0, 255, 0, 255), centering=(0.5, 0.5))


def generate_object(args):
    from render.assets import resolve as asset_path
    entry = selected_object_entry()
    output = entry.output_path
    overwrite = args.overwrite or gen.env_bool('OPENAI_OVERWRITE')
    subject, style = output.parts[-3:-1]
    catalog = output.parent.parent / f'{subject}.yaml'
    before = {path: path.read_bytes() if path.exists() else None for path in (output, catalog)}
    if asset_path(gen.ROOT,output).exists() and not overwrite and not args.dry_run:
        gen.fail(f'Refusing to overwrite {output}; set OPENAI_OVERWRITE=true')
    model = os.getenv('OPENAI_IMAGE_MODEL', 'gpt-image-2.5-sunburst').strip()
    quality = os.getenv('OPENAI_IMAGE_QUALITY', 'high').strip().lower()
    if not model or quality not in {'low', 'medium', 'high', 'xhigh', 'max', 'auto'}:
        gen.fail('Invalid OPENAI_IMAGE_MODEL or OPENAI_IMAGE_QUALITY')
    from orchestrator.image_resolution import asset_plan, protect_existing_canvas
    if overwrite and not args.dry_run:
        protect_existing_canvas(entry)
    resolution = asset_plan(entry)
    output_size = tuple(resolution['output_px'])
    api_size = gen.api_size_for_entry(entry)
    background_contract = ('Samostatný objekt: okolí a mezery plné RGB #00FF00 pro následný výřez; bílé vnitřní plochy ponech neprůhledné.'
                           if entry.raw.get('Creation') else (gen.ROOT / 'prompts/background.md').read_text())
    prompt = gen.build_prompt(entry) + '\n' + background_contract
    references = [(ref, 'object-identity') for ref in entry.references]
    context_value = os.getenv('OPENAI_OBJECT_CONTEXT_IMAGE', '').strip()
    if context_value and 'Creation' in entry.raw:
        gen.fail('Hotový obraz nelze připojit jako generační kontext. Uprav storyboard a draft vrstvy.')
    if context_value:
        if not Path(context_value).is_absolute():
            context_value = gen.PROJECT_PREFIX + context_value
        context = gen.inspect_reference(context_value, 'Scene context', 'OPENAI_OBJECT_CONTEXT_IMAGE')
        references.append((context, 'scene-context'))
        prompt += (f'\n\nAttachment {len(references)} is SCENE CONTEXT ONLY, not another depicted object. '
                   'Use the complete scene to understand the selected subject position, gaze target, '
                   'relative orientation, perspective and scale. Correct the selected object according '
                   'to Description using these spatial relationships. Do not copy an incorrect gaze '
                   'from the scene. Return ONLY the selected isolated object on green, never the scene, '
                   'other people, frames or context background. Identity comes from the selected '
                   'object description and its Source attachment, when present.\n')
    catalog_data = yaml.safe_load(before[catalog]) if before[catalog] is not None else {
        'version': 2, 'name': subject, 'kind': 'object', 'path_base': 'repository', 'styles': {}}
    gen.expect_mapping(catalog_data, str(catalog))
    styles = gen.expect_mapping(catalog_data.setdefault('styles', {}), 'catalog.styles')
    records = gen.expect_mapping(styles.setdefault(style, {}), f'catalog.styles.{style}')
    previous = gen.expect_mapping(records.get(output.stem, {}), 'catalog object record')
    root = gen.ROOT / 'cache/openai' / entry.name / 'object'
    root.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S-'), dir=root))
    gen.copy_atomic(entry.manifest_path, run / ('source-manifest' + entry.manifest_path.suffix))
    gen.write_text_atomic(run / 'selected.yaml', yaml.safe_dump({entry.name: entry.raw}, allow_unicode=True))
    gen.write_text_atomic(run / 'prompt.txt', prompt)
    attachments = []
    for i, (ref, role) in enumerate(references):
        target = run / f'attachment-{i + 1}.png'
        gen.copy_atomic(ref.local_path, target)
        if gen.sha256_file(target) != ref.sha256:
            gen.fail('Object reference changed during snapshot; no request sent')
        attachments.append({'path': target.name, 'source': str(ref.local_path), 'sha256': ref.sha256,
                            'role': role})
    request = {'stage': 'object', 'entry': entry.name, 'object': entry.objects[0].name,
               'endpoint': 'images.edit' if attachments else 'images.generate',
               'output': str(output), 'model': model, 'quality': quality, 'api_size': api_size,
               'canvas': list(output_size), 'raster_resolution': resolution, 'attachments': attachments, 'dry_run': args.dry_run}
    gen.write_json_atomic(run / 'request.json', request)
    print(f'[{entry.name}] Object: {entry.objects[0].name}; output: {output}; audit: {run}')
    if args.dry_run:
        print('DRY RUN: selected object validated; no API, cleanup, catalog or PNG writes.')
        return run
    key = os.getenv('OPENAI_API_KEY', '').strip()
    if not key:
        gen.fail('OPENAI_API_KEY is missing; no request sent')
    client = gen.import_openai_client()(api_key=key, max_retries=0)
    try:
        kwargs = dict(model=model, prompt=prompt, quality=quality, size=api_size, n=1, output_format='png')
        if attachments:
            with ExitStack() as stack:
                images = [stack.enter_context((run / item['path']).open('rb')) for item in attachments]
                response = gen.openai_request(client.images.edit, image=images, **kwargs)
        else:
            response = gen.openai_request(client.images.generate, **kwargs)
    finally:
        client.close()
    if not response.data or not getattr(response.data[0], 'b64_json', None):
        gen.fail(f'No object image returned; canon unchanged; audit: {run}')
    raw = base64.b64decode(response.data[0].b64_json, validate=True)
    key_image, clean = run / 'key.png', run / 'clean.png'
    (run / f'{entry.name}.response.raw.png').write_bytes(raw)
    fit_object_canvas(raw, output_size).save(key_image)
    subprocess.run(['make', 'background'], cwd=gen.ROOT, check=True,
                   env=dict(os.environ, BACKGROUND_INPUT_IMAGE=str(key_image),
                            BACKGROUND_OUTPUT_IMAGE=str(clean), PROJECT_ROOT=str(gen.ROOT)))
    with Image.open(clean) as image:
        if image.mode != 'RGBA' or image.size != output_size:
            gen.fail('Object cleanup returned invalid canvas or mode; canon unchanged')
        alpha = image.getchannel('A')
        if alpha.getextrema() != (0, 255):
            gen.fail('Object must have both transparent surroundings and opaque foreground; canon unchanged')
        record = dict(previous)
        record.update(image=output.relative_to(gen.ROOT).as_posix(),
                      description='\n'.join(entry.objects[0].raw[k] for k in ('Appearance', 'Crop', 'Description')
                                            if k in entry.objects[0].raw),
                      native_size=list(image.size), alpha_bounds=alpha.getbbox(),
                      alpha_extrema=list(alpha.getextrema()), sha256=gen.sha256_file(clean),
                      provenance={'type': 'yaml-to-object-openai',
                                  'source_manifest': entry.manifest_path.relative_to(gen.ROOT).as_posix(),
                                  'selected_object': entry.objects[0].name,
                                  'audit': run.relative_to(gen.ROOT).as_posix()})
    records[output.stem] = record
    files = {output: clean.read_bytes(), catalog: yaml.safe_dump(catalog_data, allow_unicode=True,
                                                               sort_keys=False, width=100).encode()}
    # Protect concurrent authoring and publish only after the complete clean result exists.
    for path, original in before.items():
        if (path.read_bytes() if path.exists() else None) != original:
            gen.fail(f'{path} changed during generation; canon not published; audit: {run}')
        if original is not None:
            (run / ('before.png' if path == output else 'before-catalog.yaml')).write_bytes(original)
    published = []
    try:
        for i, (path, data) in enumerate(files.items()):
            staged = run / f'publish-{i}'
            staged.write_bytes(data)
            gen.copy_atomic(staged, path)
            published.append(path)
    except Exception:
        for path in reversed(published):
            if before[path] is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(before[path])
        raise
    from render.resolution import record_generated
    with Image.open(io.BytesIO(raw)) as returned:
        record_generated(gen.ROOT, output, returned.size, operation='pad')
    gen.write_json_atomic(run / 'result.json', {'output': str(output), 'sha256': gen.sha256_file(output),
                                               'status': 'generated-needs-visual-review'})
    print(f'Object and catalog saved. Inspect {clean}; window manifest and page placement retained.')
    return run


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['composition', 'object', 'decomposition'])
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--overwrite', action='store_true')
    args = parser.parse_args(argv)
    args.dry_run = args.dry_run or gen.env_bool('OPENAI_DRY_RUN')
    if args.stage == 'composition':
        if str(Path(__file__).resolve().parents[1]) not in sys.path:
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from orchestrator.composition import generate
        generate(args, generator=gen)
    elif args.stage == 'object':
        generate_object(args)
    else:
        decompose(args)
    if not args.dry_run:
        from orchestrator.asset_storage import synchronize
        from orchestrator.planning import locked
        with locked(gen.ROOT):
            synchronize(gen.ROOT)


if __name__ == '__main__':
    try:
        main()
    except (gen.AppError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
