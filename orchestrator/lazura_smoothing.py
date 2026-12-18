"""A conservative, local alpha-only alternative to an archived AI wash."""
import copy
from datetime import datetime, timezone
from pathlib import Path
import uuid

from PIL import Image, ImageChops, ImageFilter

from render.lazura_source import composition_hash, layers_hash
from . import planning
from .lazura_store import write, read, worker_lease, wash_path
from .layer_editor import load, revision
from .object_style import safe_path
from .lazura_types import of as wash_type_of

METHOD = 'gentle-alpha-smoothing-v1'


def smooth(image, ppi=600):
    """Retain 80% of the source and bound changes to six alpha levels of 255."""
    if ppi < 600:
        raise ValueError('Lazura vyžaduje nejméně 600 PPI.')
    result = image.convert('RGBA').copy()
    original = result.getchannel('A')
    kernel = min(9, max(3, round(3 * ppi / 600) | 1))
    radius = .45 * ppi / 600
    filtered = original.filter(ImageFilter.MedianFilter(kernel)).filter(ImageFilter.GaussianBlur(radius))
    mixed = Image.blend(original, filtered, .20)
    increase = ImageChops.subtract(mixed, original).point(lambda value: min(value, 6))
    decrease = ImageChops.subtract(original, mixed).point(lambda value: min(value, 6))
    alpha = ImageChops.subtract(ImageChops.add(original, increase), decrease)
    # Preserve truly unpainted paper; no pigment may spread beyond the source.
    alpha = ImageChops.multiply(alpha, original.point(lambda value: 255 if value else 0))
    result.putalpha(alpha)
    return result, {'method':METHOD, 'median_px':kernel, 'blur_px':radius,
                    'filtered_fraction':.20, 'max_alpha_change':6, 'generation_ppi':ppi}


def source_info(root, page, window, folder, result):
    try:
        manifest = read(folder/'inputs/manifest.json')
        _, _, doc = load(root, page, window)
        identifier = f'P{page}W{window}'
        mode = manifest.get('source_mode', 'composition')
        current = (layers_hash(root, doc, identifier) if mode == 'layers'
                   else composition_hash(root, doc, identifier, manifest['source']))
        if manifest.get('source_fingerprint') != current:
            raise ValueError('Kresba nebo skladba vrstev se změnila. Vytvoř novou Lazuru · OpenAI.')
        from .lazura import source_input
        source_input(root, folder, manifest)
        path = wash_path(root, folder, result)
        raw = path.read_bytes()
        if revision(raw) != result['sampling']['sha256']:
            raise ValueError('AI lazura se po generování změnila.')
        with Image.open(path) as image:
            if list(image.size) != manifest['output_px'] or manifest['generation_ppi'] < 600:
                raise ValueError('Lazura nemá uložené tiskové rozlišení.')
        return {'available':True, 'sha256':revision(raw), 'reason':'', 'method':METHOD}
    except (ValueError, OSError, KeyError) as exc:
        return {'available':False, 'reason':str(exc), 'method':METHOD}


def run(root, page, window, body):
    if not isinstance(body, dict) or set(body) != {'revision', 'job'}:
        raise ValueError('Zadej revision a job původní AI lazury.')
    root = Path(root).resolve()
    with planning.locked(root):
        _, before, _ = load(root, page, window)
        if revision(before) != body['revision']:
            raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov detail.', [page])
        from .lazura import job_folder, result_record
        ai_folder = job_folder(root, body['job'])
        ai_job, result = result_record(root, page, window, ai_folder)
        if ai_job['style'] != 'lazura':
            raise ValueError('Vyber původní AI lazuru.')
        generated = _create(root, page, window, ai_folder, ai_job, result, before)
    from .lazura import complete, job_folder
    folder = job_folder(root, generated['job']['id'])
    complete(root, folder, {'result': {k:v for k,v in generated.items() if k not in ('job', 'status')}})
    from .lazura_store import cleanup
    cleanup(root, folder)
    from .asset_storage import synchronize
    with planning.locked(root):
        synchronize(root)
    return {'status':'generated', 'job':generated['job'], **read(folder/'result.json')['result']}


def from_ai(root, folder, result):
    """Continue the detached AI worker without publishing a half-finished pair."""
    root = Path(root).resolve()
    job = read(folder/'job.json')
    with planning.locked(root):
        _, before, _ = load(root, job['page'], job['window'])
        return _create(root, job['page'], job['window'], folder, job, result, before, paired=True)


def _create(root, page, window, ai_folder, ai_job, result, before, *, paired=False):
    info = source_info(root, page, window, ai_folder, result)
    if not info['available']:
        raise ValueError(info['reason'])
    manifest = read(ai_folder/'inputs/manifest.json')
    manifest['python_method'] = 'smooth'
    identifier = uuid.uuid4().hex
    folder = safe_path(root, f'cache/lazura/python-{identifier}')
    inputs = folder/'inputs'; inputs.mkdir(parents=True)
    from .lazura import source_input
    (inputs/'linework.png').write_bytes(source_input(root, ai_folder, manifest))
    write(inputs/'manifest.json', manifest)
    (inputs/'page.xml').write_bytes(before)
    job = {'id':identifier, 'page':page, 'window':window, 'style':'lazura-python',
           'created':datetime.now(timezone.utc).isoformat(), 'previous':ai_job['previous'],
           'source_mode':ai_job.get('source_mode', 'composition'), 'ai_job':ai_job['id'],
           'wash_type':wash_type_of(ai_job),
           'component_mode':True, 'method':METHOD, 'storage':'xml'}
    if paired:
        job['paired'] = True
        job['component_mode'] = ai_job.get('component_mode', False)
    write(folder/'job.json', job)
    with worker_lease(folder):
        try:
            with Image.open(wash_path(root, ai_folder, result)) as source:
                painted, settings = smooth(source, manifest['generation_ppi'])
            write(inputs/'smoothing.json', {**settings, 'source_sha256':info['sha256']})
            import io
            encoded = io.BytesIO()
            painted.save(encoded, format='PNG', dpi=(manifest['generation_ppi'],)*2)
            from .lazura_assets import install
            output = install(root, page, window, encoded.getvalue(), job['source_mode'], python=True,
                             wash_type=job['wash_type'])
            with Image.open(inputs/'linework.png') as original:
                linework = Image.new('RGBA', painted.size, 'white')
                linework.alpha_composite(original.convert('RGBA').resize(painted.size, Image.Resampling.LANCZOS))
            paper = Image.new('RGBA', painted.size, 'white'); paper.alpha_composite(painted)
            preview = ImageChops.multiply(paper.convert('RGB'), linework.convert('RGB'))
            preview.thumbnail((1800,1800), Image.Resampling.LANCZOS); preview.save(folder/'preview.png')
            if load(root,page,window)[1] != before or not source_info(root,page,window,ai_folder,result)['available']:
                raise planning.ResourceConflict('page_changed','Podklady se při vyhlazování změnily.',[page])
            raw = encoded.getvalue()
            sampling = copy.deepcopy(result['sampling']); sampling['sha256'] = revision(raw)
            sampling['evidence'] = METHOD + '; inherited-from-ai-sha256=' + info['sha256']
            generated = {'output':output,
                'source':result['source'], 'source_sha256':result['source_sha256'],
                'source_fingerprint':manifest['source_fingerprint'], 'source_mode':job['source_mode'],
                'wash_type':job['wash_type'],
                'integration':'not-activated', 'wash_sha256':revision(raw), 'sampling':sampling,
                'ai_job':ai_job['id'], 'ai_wash_sha256':info['sha256'], 'method':METHOD,
                'output_px':list(painted.size), 'generation_ppi':manifest['generation_ppi'],
                'settings':settings, 'visual_review_required':True}
            write(folder/'result.json', {'result':generated})
        except Exception as exc:
            write(folder/'result.json', {'error':{'message':str(exc)}})
            raise
    return {'status':'generated', 'job':job, **generated}
