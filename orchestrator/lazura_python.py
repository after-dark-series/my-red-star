"""AI-authored geometric XML recipes and local rendering through render.lazura."""
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import uuid
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops

from render.lazura import validate_plan, generate as render_plan
from . import planning
from .lazura_store import write, read, worker_lease, wash_path
from .layer_editor import load, revision
from .object_style import png, safe_path
from .openai_usage import request as openai_request

PROMPT = Path(__file__).resolve().parents[1] / 'prompts/lazura-python-plan.md'


def checked_plan(raw, request, root):
    try:
        plan = validate_plan(raw, root=root)
    except ET.ParseError:
        raise ValueError('AI nevrátila platný dokument XML.') from None
    expected = {'id': request['plan_id'], 'width': str(request['output_px'][0]),
                'height': str(request['output_px'][1]), 'rasterScale': '1', 'textureMode': 'diffuse'}
    if any(plan.get(key) != value for key, value in expected.items()):
        raise ValueError('AI plán změnil rozměry, registraci nebo identitu lazury.')
    refs = plan.findall('reference')
    if (len(refs) != 1 or refs[0].get('image') != request['source']
            or refs[0].get('sha256') != request['source_sha256'] or plan.findall('alphaShape')):
        raise ValueError('AI plán musí odkazovat pouze na původní kresbu a její přesný hash.')
    return plan


def ask_plan(root, folder, env, client_factory=None):
    inputs = folder / 'inputs'
    request = read(inputs / 'manifest.json')
    model = request.get('text_model', '').strip()
    if not model:
        raise ValueError('Pro XML plán nastav ORCHESTRATOR_MODEL.')
    target = tuple(request['output_px'])
    source = png((inputs / 'linework.png').read_bytes())
    for name, image in [('plan-linework-guide.png', source.resize(target, Image.Resampling.LANCZOS)),
                        ('plan-wash-guide.png', png(wash_path(root, folder).read_bytes()))]:
        guide = Image.new('RGBA', target, 'white'); guide.alpha_composite(image)
        guide.save(inputs / name)
    (inputs / 'lazura-ai.png').write_bytes(wash_path(root, folder).read_bytes())
    prompt = PROMPT.read_text() + '\n\nZávazné parametry:\n' + json.dumps({
        key: request[key] for key in ('plan_id', 'output_px', 'source', 'source_sha256')}, ensure_ascii=False)
    (inputs / 'plan.prompt.txt').write_text(prompt)
    content = [{'type': 'input_text', 'text': prompt}]
    for name in ('plan-linework-guide.png', 'plan-wash-guide.png'):
        encoded = base64.b64encode((inputs / name).read_bytes()).decode()
        content.append({'type': 'input_image', 'image_url': 'data:image/png;base64,' + encoded})
    if client_factory is None:
        from openai import OpenAI
        client_factory = OpenAI
    client = client_factory(api_key=env['OPENAI_API_KEY'], max_retries=0)
    try:
        response = openai_request(root, client.responses.create, model=model, store=False,
            max_output_tokens=request.get('plan_max_output_tokens', 24000),
            input=[{'role': 'user', 'content': content}])
    except Exception:
        raise ValueError('AI volání pro XML plán selhalo. Obrazová lazura zůstává zachovaná.') from None
    finally:
        client.close()
    if hasattr(response, 'model_dump_json'):
        (inputs / 'plan.response.json').write_text(response.model_dump_json(indent=2))
    raw = getattr(response, 'output_text', '')
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError('AI nevrátila XML s geometrií map.')
    encoded = raw.encode()
    (inputs / 'plan.response.xml').write_bytes(encoded)
    if getattr(response, 'status', 'completed') != 'completed':
        raise ValueError('AI vrátila nedokončený XML plán.')
    checked_plan(encoded, request, root)
    # Publish only a complete validated plan. Keep the verbatim response too.
    planning.atomic(inputs / 'plan-python.xml', encoded)
    return revision(encoded)


def plan_info(root, page, window, folder, result):
    """Read-only eligibility: source pixels, registration and plan must still match."""
    try:
        expected = result.get('python_plan_sha256')
        if not expected:
            raise ValueError(result.get('python_plan_error') or 'Chybí XML plán z AI volání. Nejprve vytvoř Lazuru · AI.')
        raw = (folder / 'inputs/plan-python.xml').read_bytes()
        if revision(raw) != expected:
            raise ValueError('XML plán se změnil od AI volání; je nutná nová kontrola.')
        request = read(folder / 'inputs/manifest.json')
        checked_plan(raw, request, root)
        from .lazura import prepare, registration
        _, before, _ = load(root, page, window)
        source_body = {'revision': revision(before), 'sourceMode': request.get('source_mode', 'composition')}
        if source_body['sourceMode'] == 'composition':
            source_body['image'] = request['source']
        _, _, current = prepare(root, page, window, source_body, {})
        for key in ('source_sha256', 'source_px', 'output_px', 'registration'):
            saved = registration(request[key]) if key == 'registration' else request[key]
            if json.loads(json.dumps(current[key])) != saved:
                raise ValueError('Kresba, umístění nebo rozlišení se změnily od návrhu XML. Vytvoř novou Lazuru · AI.')
        if request.get('source_fingerprint') and request['source_fingerprint'] != current['source_fingerprint']:
            raise ValueError('Skladba vrstev se změnila od návrhu XML. Vytvoř novou Lazuru · AI.')
        return {'available': True, 'sha256': expected, 'reason': ''}
    except (ValueError, OSError, KeyError) as exc:
        return {'available': False, 'reason': str(exc)}


def run(root, page, window, body):
    """Only consumes stored XML. This operation never constructs an OpenAI client."""
    if not isinstance(body, dict) or set(body) != {'revision', 'job', 'plan_sha256'}:
        raise ValueError('Zadej revision, job a plan_sha256 uloženého XML plánu.')
    root = Path(root).resolve()
    with planning.locked(root):
        _, before, _ = load(root, page, window)
        if body['revision'] != revision(before):
            raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov detail před vykreslením.', [page])
        from .lazura import job_folder, result_record
        ai_folder = job_folder(root, body['job'])
        job, result = result_record(root, page, window, ai_folder)
        if job['style'] != 'lazura':
            raise ValueError('Vyber AI návrh s původním XML plánem.')
        info = plan_info(root, page, window, ai_folder, result)
        if not info['available']:
            raise ValueError(info['reason'])
        if body['plan_sha256'] != info['sha256']:
            raise planning.ResourceConflict('plan_changed', 'XML plán se změnil. Obnov detail před vykreslením.', [page])
        identifier = uuid.uuid4().hex
        folder = safe_path(root, f'cache/lazura/python-{identifier}')
        inputs = folder / 'inputs'; inputs.mkdir(parents=True)
        # Immutable input archive exists before the renderer is invoked.
        for source, name in [(ai_folder / 'inputs/linework.png', 'linework.png'),
                             (wash_path(root, ai_folder, result), 'lazura-ai.png'),
                             (ai_folder / 'inputs/plan-python.xml', 'plan-python.xml'),
                             (ai_folder / 'inputs/prompt.txt', 'prompt.txt'),
                             (ai_folder / 'inputs/plan-linework-guide.png', 'plan-linework-guide.png'),
                             (ai_folder / 'inputs/plan-wash-guide.png', 'plan-wash-guide.png'),
                             (ai_folder / 'inputs/plan.prompt.txt', 'plan.prompt.txt')]:
            (inputs / name).write_bytes(source.read_bytes())
        write(inputs/'manifest.json', read(ai_folder/'inputs/manifest.json'))
        (inputs / 'page.xml').write_bytes(before)
        record = {'id': identifier, 'page': page, 'window': window, 'style': 'lazura-python',
                  'created': datetime.now(timezone.utc).isoformat(), 'previous': job['previous'], 'ai_job': job['id'],
                  'source_mode': job.get('source_mode', 'composition')}
        write(folder / 'job.json', record)
        output = safe_path(root, f'exports/lazura/python-{identifier}')
        with worker_lease(folder):
            try:
                manifest = render_plan(inputs / 'plan-python.xml', output, root=root)
                plan = checked_plan((inputs / 'plan-python.xml').read_bytes(),
                                    read(inputs / 'manifest.json'), root)
                combined = output / (plan.get('id') + '.png')
                (folder / 'wash.png').write_bytes(combined.read_bytes())
                pigment = png(combined.read_bytes())
                linework = Image.new('RGBA', pigment.size, 'white')
                linework.alpha_composite(png((inputs / 'linework.png').read_bytes()).resize(pigment.size, Image.Resampling.LANCZOS))
                paper = Image.new('RGBA', pigment.size, 'white'); paper.alpha_composite(pigment)
                preview = ImageChops.multiply(paper.convert('RGB'), linework.convert('RGB'))
                preview.thumbnail((1800, 1800), Image.Resampling.LANCZOS); preview.save(folder / 'preview.png')
                # An external editor does not share our lock: never certify a stale run.
                if load(root, page, window)[1] != before or not plan_info(root, page, window, ai_folder, result)['available']:
                    raise planning.ResourceConflict('page_changed', 'Podklady se při vykreslování změnily. Náhled zůstal v archivu.', [page])
                generated = {'output': (folder / 'wash.png').relative_to(root).as_posix(), 'integration': 'not-activated',
                    'wash_sha256': revision((folder / 'wash.png').read_bytes()),
                    'python_plan_sha256': info['sha256'], 'ai_job': job['id'],
                    'maps': [(output / n.get('image')).relative_to(root).as_posix() for n in manifest],
                    'method': 'procedural-curves-seeded-pigment-no-imagegen', 'visual_review_required': True}
                write(folder / 'result.json', {'result': generated})
            except Exception as exc:
                write(folder / 'result.json', {'error': {'message': str(exc)}})
                raise
        return {'status': 'generated', 'job': record, **generated}
