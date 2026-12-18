"""Detached AI washes: XML job state, canonical PNGs and automatic page layers."""
import argparse
import base64
from datetime import datetime, timezone
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import uuid

from PIL import Image, ImageChops, ImageOps

from render import xml
from render.quality import read_policy
from . import planning
from .lazura_store import status, worker_lease, write, read, exists, records, wash_path
from .composition_variants import find
from .image_resolution import choose_size, require_no_upscale
from .layer_editor import load, revision
from .object_style import png, safe_path
from .openai_usage import request as openai_request
from . import lazura_types
from .images import ImageAPIError

PROMPT = Path(__file__).resolve().parents[1] / 'prompts/lazura-ai.md'


def registration(metadata):
    """Placement only; visibility, pigment blending and editorial notes are independent."""
    return {k: v for k, v in metadata.items() if k not in {'version', 'kind', 'notes', 'blend_mode', 'opacity'}}


def directory(root):
    from render.cache import path
    return path(root, 'lazura')


def pair_published(root, job):
    """A paired Python proposal is visible only after its AI parent finishes."""
    if not job.get('paired'):
        return True
    try:
        return 'result' in read(job_folder(root, job['ai_job'])/'result.json')
    except (OSError, ValueError):
        return False


def jobs(root, page, window):
    result = []
    for path, job in records(root):
        if (job['page'], job['window']) == (page, window) and pair_published(root, job):
            current = status(path, job)
            current['source_mode'] = job.get('source_mode', 'composition')
            if current['status'] == 'running':
                current['stage'] = job.get('stage', 'openai')
            if current['status'] == 'ready':
                base = f'/page/{page}/window/{window}/lazura/image?job={job["id"]}&kind='
                current.update(wash_url=base + 'wash', preview_url=base + 'preview')
                generated = read(path.parent / 'result.json')['result']
                current.update({key:generated[key] for key in ('integration', 'integration_error') if key in generated})
                if job['style'] == 'lazura':
                    current.update({key:generated[key] for key in ('python_job','python_error') if key in generated})
                if job['style'] == 'lazura' and job.get('source_mode', 'composition') != 'layers':
                    from .lazura_python import plan_info
                    current['python_plan'] = plan_info(root, page, window, path.parent, generated)
                    if generated.get('python_plan_sha256'):
                        current['plan_url'] = f'/page/{page}/window/{window}/lazura/plan?job={job["id"]}'
                elif job['style'] != 'lazura':
                    current['ai_job'] = job.get('ai_job')
            result.append(current)
    return sorted(result, key=lambda j: j['created'])


def state(root, page, window):
    _, before, _ = load(root, page, window)
    return {'revision': revision(before), 'jobs': jobs(root, page, window)}


def prepare(root, page, window, body, env):
    if (not isinstance(body, dict) or set(body) - {'revision', 'image', 'component_mode', 'sourceMode', 'pythonMethod', 'washType'}
            or 'revision' not in body):
        raise ValueError('Zadej revision a zdroj lazury.')
    wash_type = lazura_types.validate(body.get('washType', 'soft'))
    if wash_type == 'splattered' and body.get('pythonMethod') == 'xml-plan':
        raise ValueError('Rozprskaná lazura používá pythonMethod=smooth.')
    if body.get('pythonMethod', 'smooth') not in ('smooth', 'xml-plan'):
        raise ValueError('Python metoda musí být smooth nebo xml-plan.')
    source_mode = body.get('sourceMode', 'composition')
    if source_mode not in ('composition', 'layers'):
        raise ValueError('Zdroj lazury musí být composition nebo layers.')
    _, before, doc = load(root, page, window)
    if body['revision'] != revision(before):
        raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov detail před generováním.', [page])
    identifier = f'P{page}W{window}'
    policy = read_policy(doc)
    ppi = max(600, policy['generation'], policy['minimum'], policy['reserve'])
    from render.lazura_source import layers_hash, export_layers, composition_hash
    if source_mode == 'layers':
        if 'image' in body:
            raise ValueError('Zdroj layers používá uložené vrstvy, nikoli image kompozice.')
        fingerprint = layers_hash(root, doc, identifier)
        factor = max(1, math.ceil(ppi / float(doc.get('dpi', '300'))))
        raw, placement = export_layers(root, doc, identifier, factor)
        if layers_hash(root, doc, identifier) != fingerprint:
            raise planning.ResourceConflict('layers_changed', 'Obrazové vrstvy se během exportu změnily.', [page])
        source_name = 'layers:' + identifier
        scale = placement['scale']
    else:
        if 'image' not in body:
            raise ValueError('Zadej image vybrané kompozice.')
        find(root, doc, identifier, body['image'])
        from render.assets import resolve
        source = resolve(root, safe_path(root, body['image']))
        raw = source.read_bytes()
        source_name = body['image']
        image = png(raw)
        layer = next((n for n in doc.findall('render/layer')
                      if n.get('window') == identifier and n.get('image') == body['image']
                      and n.get('description') != 'true'), None)
        geometry = doc.find(f"windows/window[@id='{identifier}']/geometry/size")
        scale = max(float(geometry.get('width')) / image.width, float(geometry.get('height')) / image.height)
        placement = {'scale': scale}
        if layer is not None:
            metadata = xml.layer_object(layer).to_metadata()
            from render.resolution import axis_stretch
            scale = max(axis_stretch(image, metadata))
            placement = registration(metadata)
        fingerprint = composition_hash(root, doc, identifier, source_name)
    image = png(raw)
    if image.getchannel('A').getbbox() is None:
        raise ValueError('Kompozice je prázdná.')
    factor = scale * ppi / float(doc.get('dpi'))
    target = [math.ceil(image.width * factor), math.ceil(image.height * factor)]
    model = env.get('OPENAI_IMAGE_MODEL', 'gpt-image-2.5-sunburst').strip()
    quality = env.get('OPENAI_IMAGE_QUALITY', 'high').strip()
    if not model or quality not in {'low', 'medium', 'high', 'xhigh', 'max', 'auto'}:
        raise ValueError('Neplatný image model nebo quality.')
    api_size = choose_size([v + 32 for v in target], model, env.get('OPENAI_IMAGE_SIZE', ''))
    canvas = list(map(int, api_size.split('x')))
    left, top = [(canvas[i] - target[i]) // 2 for i in range(2)]
    box = [left, top, left + target[0], top + target[1]]
    style_reference = {}
    if wash_type == 'splattered':
        reference = xml.confined(root, lazura_types.REFERENCE)
        if not reference.is_file():
            raise ValueError('Chybí pigmentový vzor P12W2 pro rozprskanou lazuru.')
        reference_raw = reference.read_bytes()
        png(reference_raw)
        style_reference = {'path': lazura_types.REFERENCE, 'sha256': revision(reference_raw)}
    prompt = (PROMPT if wash_type == 'soft' else lazura_types.prompt_path(wash_type)).read_text() + (
        f'\n\nZávazné plátno výstupu: {api_size} px. Kresba je rovnoměrně umístěná '
        f'v obdélníku {box} (x0,y0,x1,y1). Zachovej přesnou registraci. '
        'Vně obdélníku nech čistou bílou. Vrať pouze šedotónovou lazuru bez kresby.\n')
    return before, raw, {'source': source_name, 'source_sha256': revision(raw),
        'source_mode': source_mode, 'source_fingerprint': fingerprint, 'wash_type': wash_type,
        **({'style_reference': style_reference} if style_reference else {}),
        'revision': revision(before), 'registration': placement, 'source_px': list(image.size),
        'output_px': target, 'api_size': api_size, 'source_box': box,
        'generation_ppi': ppi, 'model': model, 'quality': quality, 'prompt': prompt}


def start(root, env, page, window, body):
    root = Path(root).resolve()
    wash_type = lazura_types.validate(body.get('washType', 'soft'))
    with planning.locked(root):
        _, _, document = load(root, page, window)
        from render.protection import assert_unlocked
        assert_unlocked(document, f'P{page}W{window}')
        running = next((j for j in jobs(root, page, window) if j['status'] == 'running'), None)
        if running:
            previous = body.get('image', f'layers:P{page}W{window}')
            if (running.get('source_mode', 'composition') != body.get('sourceMode', 'composition')
                    or running['previous'] != previous or lazura_types.of(running) != wash_type):
                raise planning.ResourceConflict('planning_busy', 'Jiná lazura se právě vytváří.')
            if body.get('component_mode'):
                if running['style'] != 'lazura':
                    raise planning.ResourceConflict('planning_busy','Jiná lazura se právě vytváří.')
                record_path = job_folder(root,running['id'])/'job.json'
                record = read(record_path); record['component_mode'] = True; write(record_path,record)
            return {'status': 'accepted', 'job': running}
        before, source, request = prepare(root, page, window, body, env)
        if not env.get('OPENAI_API_KEY', '').strip():
            raise ValueError('OPENAI_API_KEY není nastaven; generování nebylo spuštěno.')
        identifier = uuid.uuid4().hex
        request.update(python_method=body.get('pythonMethod', 'smooth'), plan_id=f'P{page}W{window}-lazura-{identifier[:8]}')
        if request['python_method'] == 'xml-plan':
            model = env.get('ORCHESTRATOR_MODEL', '').strip()
            if not model:
                raise ValueError('Nastav ORCHESTRATOR_MODEL pro XML plán; žádné AI volání nebylo spuštěno.')
            tokens = int(env.get('ORCHESTRATOR_MAX_OUTPUT_TOKENS', '24000'))
            if not 1 <= tokens <= 100000:
                raise ValueError('Neplatný limit výstupu XML plánu.')
            request.update(text_model=model, plan_max_output_tokens=tokens)
        folder = safe_path(root, f'cache/lazura/ai-{identifier}')
        inputs = folder / 'inputs'
        inputs.mkdir(parents=True)
        (inputs / 'linework.png').write_bytes(source)
        if request.get('style_reference'):
            ref = request['style_reference']
            raw_reference = xml.confined(root, ref['path']).read_bytes()
            if revision(raw_reference) != ref['sha256']:
                raise ValueError('Pigmentový vzor se během přípravy změnil; generování nebylo spuštěno.')
            (inputs / 'style-reference.png').write_bytes(raw_reference)
        source_id = request['source']
        if request['source_mode'] == 'layers' and request['python_method'] == 'xml-plan':
            request['source'] = (inputs / 'linework.png').relative_to(root).as_posix()
        (inputs / 'page.xml').write_bytes(before)
        (inputs / 'prompt.txt').write_text(request.pop('prompt'))
        request['prompt_sha256'] = revision((inputs / 'prompt.txt').read_bytes())
        write(inputs / 'manifest.json', {**request, 'method': 'ai-watercolor-wash',
              'archived': datetime.now(timezone.utc).isoformat()})
        job = {'id': identifier, 'page': page, 'window': window, 'style': 'lazura',
               'previous': source_id, 'source_mode': request['source_mode'], 'wash_type': wash_type,
               'created': datetime.now(timezone.utc).isoformat(), 'storage': 'xml'}
        if body.get('component_mode'):
            job['component_mode'] = True
        write(folder / 'job.json', job)
        child_env = {k: v for k, v in os.environ.items() if not k.startswith(('OPENAI_', 'ORCHESTRATOR_'))}
        child_env.update(env)
        child_env['PYTHONPYCACHEPREFIX'] = str(root/'cache/python')
        try:
            with (folder / 'worker.log').open('w') as log:
                child = subprocess.Popen([sys.executable, '-m', 'orchestrator.lazura', str(root), identifier],
                    cwd=Path(__file__).resolve().parents[1], env=child_env, stdin=subprocess.DEVNULL,
                    stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            job['pid'] = child.pid
            write(folder / 'job.json', job)
            threading.Thread(target=child.wait, daemon=True).start()
        except OSError:
            write(folder / 'result.json', {'error': {'message': 'Proces generování lazury se nepodařilo spustit.'}})
            raise
        return {'status': 'accepted', 'job': status(folder / 'job.json', job)}


def generate(root, folder, env, client_factory=None):
    inputs = folder / 'inputs'
    request = read(inputs / 'manifest.json')
    raw = (inputs / 'linework.png').read_bytes()
    prompt = (inputs / 'prompt.txt').read_text()
    if revision(raw) != request['source_sha256'] or revision(prompt.encode()) != request['prompt_sha256']:
        raise ValueError('Archiv vstupů se změnil; generování nebylo spuštěno.')
    style_reference = request.get('style_reference')
    if style_reference:
        style_raw = (inputs / 'style-reference.png').read_bytes()
        if revision(style_raw) != style_reference['sha256']:
            raise ValueError('Archiv pigmentového vzoru se změnil; generování nebylo spuštěno.')
        style_image = png(style_raw)
        paper = Image.new('RGBA', style_image.size, 'white')
        paper.alpha_composite(style_image)
        ImageOps.grayscale(paper).save(inputs / 'style-guide.png')
    source = png(raw)
    canvas = tuple(map(int, request['api_size'].split('x')))
    target = tuple(request['output_px'])
    box = request['source_box']
    reference = Image.new('RGBA', canvas, 'white')
    reference.alpha_composite(source.resize(target, Image.Resampling.LANCZOS), box[:2])
    reference.save(inputs / 'reference-guide.png')
    if client_factory is None:
        from openai import OpenAI
        client_factory = OpenAI
    client = client_factory(api_key=env['OPENAI_API_KEY'], max_retries=0)
    try:
        from contextlib import ExitStack
        with ExitStack() as attachments:
            images = [attachments.enter_context((inputs / 'reference-guide.png').open('rb'))]
            if style_reference:
                images.append(attachments.enter_context((inputs / 'style-guide.png').open('rb')))
            response = openai_request(root, client.images.edit, model=request['model'], quality=request['quality'],
                size=request['api_size'], image=images, prompt=prompt, n=1, output_format='png')
    except Exception as exc:
        raise ImageAPIError(exc) from None
    finally:
        client.close()
    if not getattr(response, 'data', None) or not getattr(response.data[0], 'b64_json', None):
        raise ValueError('OpenAI nevrátil obrázek lazury.')
    returned_bytes = base64.b64decode(response.data[0].b64_json, validate=True)
    returned = png(returned_bytes)
    require_no_upscale(returned.size, canvas)
    if abs(returned.width / returned.height - canvas[0] / canvas[1]) > 1 / canvas[1]:
        raise ValueError('OpenAI změnil poměr stran; původní kresba zůstala zachovaná.')
    wash = returned.resize(canvas, Image.Resampling.LANCZOS).crop(box)
    # The model supplies pigment coverage on white. White is unpainted, not a
    # silhouette inferred from the source; original linework is never recolored.
    coverage = ImageChops.multiply(ImageOps.invert(ImageOps.grayscale(wash)), wash.getchannel('A'))
    if not coverage.getbbox():
        raise ValueError('OpenAI vrátil prázdnou lazuru.')
    pigment = Image.new('RGBA', target, (0, 0, 0, 0))
    pigment.putalpha(coverage)
    import io
    encoded = io.BytesIO()
    pigment.save(encoded, format='PNG', dpi=(request['generation_ppi'],) * 2)
    job = read(folder / 'job.json')
    from .lazura_assets import install
    output = install(root, job['page'], job['window'], encoded.getvalue(), request.get('source_mode', 'composition'),
                     wash_type=lazura_types.of(request))
    # Screen proof only: never certify the enlarged source drawing as new detail.
    paper = Image.new('RGBA', target, 'white')
    paper.alpha_composite(pigment)
    linework = Image.new('RGBA', target, 'white')
    linework.alpha_composite(source.resize(target, Image.Resampling.LANCZOS))
    preview = ImageChops.multiply(paper.convert('RGB'), linework.convert('RGB'))
    preview.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
    preview.save(folder / 'preview.png')
    # Sampling describes this PNG, never improved detail in the source drawing.
    sampling = {'output_px': list(target), 'returned_px': list(returned.size),
        'api_canvas': list(canvas), 'source_box': box,
        'sha256': revision(encoded.getvalue()),
        'samples_per_output_pixel': [min(1, returned.size[i] / canvas[i]) for i in range(2)],
        'evidence': 'decoded-api-response-registered-crop-and-luminance-coverage'}
    write(folder / 'sampling.json', sampling)
    result = {'output': output,
            'source': request['source'], 'source_sha256': request['source_sha256'],
            'source_mode': request.get('source_mode', 'composition'),
            'wash_type': lazura_types.of(request),
            'source_fingerprint': request.get('source_fingerprint'),
            'integration': 'not-activated', 'output_px': list(target),
            'generation_ppi': request['generation_ppi'], 'sampling': sampling, 'visual_review_required': True}
    write(folder/'ai-result.json', {'result': result})
    if request.get('python_method', 'xml-plan') == 'xml-plan':
        from .lazura_python import ask_plan
        try:
            result['python_plan_sha256'] = ask_plan(root, folder, env, client_factory)
        except Exception as exc:
            # Preserve historical explicit XML planning without discarding its image.
            result['python_plan_error'] = str(exc) if isinstance(exc, ValueError) else 'XML plán se nepodařilo připravit; obrazová lazura zůstává zachovaná.'
    else:
        result['python_method'] = 'smooth'
        # Keep the paid canonical image if local post-processing fails.
        job = read(folder/'job.json')
        job['stage'] = 'python'; write(folder/'job.json', job)
        from .lazura_smoothing import from_ai
        try:
            filtered = from_ai(root, folder, result)
            result['python_job'] = filtered['job']['id']
        except Exception as exc:
            result['python_error'] = 'AI lazura je zachovaná, místní vyhlazení se nepodařilo: ' + str(exc)
    return result


def source_input(root, folder, request):
    """Read the worker input or reproduce it from unchanged canonical sources."""
    cached = Path(folder) / 'inputs/linework.png'
    if cached.exists():
        raw = cached.read_bytes()
    elif request.get('source_mode', 'composition') == 'composition':
        from render.assets import resolve
        raw = resolve(root, request['source']).read_bytes()
    else:
        job = read(Path(folder) / 'job.json')
        _, _, doc = load(root, job['page'], job['window'])
        from render.lazura_source import export_layers
        factor = max(1, math.ceil(request['generation_ppi'] / float(doc.get('dpi', '300'))))
        raw, _ = export_layers(root, doc, f'P{job["page"]}W{job["window"]}', factor)
    if revision(raw) != request['source_sha256']:
        raise ValueError('Původní kresba nebo skladba vrstev se změnila.')
    return raw


def complete(root, folder, outcome):
    """Publish durable results and automatically bind completed PNGs to page XML."""
    if 'result' not in outcome:
        write(Path(folder) / 'result.json', outcome)
        return
    from .lazura_assets import publish
    job = read(Path(folder) / 'job.json')
    pending = [(Path(folder), job, outcome['result'])]
    child = outcome['result'].get('python_job')
    if child:
        child_folder = job_folder(root, child)
        child_job, child_result = result_record(root, job['page'], job['window'], child_folder)
        pending.append((child_folder, child_job, child_result))
    for current_folder, current_job, result in pending:
        try:
            result['xml_layer'] = publish(root, current_folder, current_job, result)
            result['integration'] = 'added-to-xml'
            result.pop('integration_error', None)
        except (ValueError, OSError, RuntimeError) as exc:
            # A stale source or a failed proof never discards the paid canonical PNG.
            result['integration'] = 'not-activated'
            result['integration_error'] = str(exc)
        if current_folder != Path(folder):
            write(current_folder / 'result.json', {'result': result})
    # Publish readiness last: polling must not stop before both XML layers exist.
    write(Path(folder) / 'result.json', outcome)
    from .lazura_store import cleanup
    for path, child_job in records(root):
        if child_job.get('ai_job') == job['id'] and exists(path.parent/'result.json'):
            cleanup(root, path.parent)


def job_folder(root, job):
    root = Path(root).resolve()
    if not isinstance(job, str) or not re.fullmatch(r'[a-f0-9]{32}', job):
        raise ValueError('Neplatná úloha lazury.')
    for parent in (directory(root), Path(root)/'artifacts/lazura'):
        for kind in ('ai', 'python'):
            folder = safe_path(Path(root), (parent/f'{kind}-{job}').relative_to(root).as_posix())
            if exists(folder / 'job.json'):
                return folder
    raise FileNotFoundError('Úloha lazury neexistuje.')


def result_record(root, page, window, folder):
    load(root, page, window)
    record = read(folder / 'job.json')
    if (record['page'], record['window']) != (page, window):
        raise FileNotFoundError('Lazura nepatří tomuto oknu.')
    if status(folder / 'job.json', record)['status'] != 'ready':
        raise FileNotFoundError('Lazura ještě není hotová.')
    return record, read(folder / 'result.json')['result']


def result_image(root, page, window, job, kind, *, max_size=0, image_format='PNG'):
    if kind not in {'wash', 'preview'}:
        raise ValueError('Neplatný obrázek lazury.')
    folder = job_folder(root, job)
    _, result = result_record(root, page, window, folder)
    path = folder / 'preview.png' if kind == 'preview' and (folder / 'preview.png').exists() else wash_path(root, folder, result)
    if (type(max_size) is not int or (max_size != 0 and not 64 <= max_size <= 1800)
            or image_format not in ('PNG', 'WEBP')):
        raise ValueError('Neplatná velikost nebo formát náhledu lazury.')
    if not max_size and image_format == 'PNG':
        return path.read_bytes()
    from .preview_images import thumbnail
    return thumbnail(root, path, max_size, image_format)


def result_plan(root, page, window, job):
    folder = job_folder(root, job)
    _, result = result_record(root, page, window, folder)
    raw = (folder / 'inputs/plan-python.xml').read_bytes()
    if revision(raw) != result.get('python_plan_sha256'):
        raise ValueError('XML plán neodpovídá uloženému AI volání.')
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('job')
    args = parser.parse_args()
    if not re.fullmatch(r'[a-f0-9]{32}', args.job):
        raise ValueError('Neplatná úloha lazury.')
    folder = safe_path(args.root, f'cache/lazura/ai-{args.job}')
    with worker_lease(folder):
        try:
            result = {'result': generate(args.root, folder, os.environ)}
        except ImageAPIError as exc:
            result = {'error': {'message': 'Generování lazury selhalo. ' + str(exc), **exc.details}}
        except ValueError as exc:
            result = {'error': {'message': str(exc)}}
        except Exception as exc:
            result = {'error': {'message': 'Generování lazury selhalo (' + type(exc).__name__ + '). Placené volání se automaticky neopakuje.',
                                'type': type(exc).__name__}}
        complete(args.root, folder, result)
    from .lazura_store import cleanup
    cleanup(args.root, folder)
    from .asset_storage import synchronize
    with planning.locked(args.root):
        synchronize(args.root)


if __name__ == '__main__':
    main()
