"""One baked wash over the saved Layers stack, independent of composition washes."""
import copy
import json
from pathlib import Path

from PIL import Image

from render import xml
from render.edit import save_page, validate_page_change
from render.lazura_source import layers_hash, layers, mode
from . import lazura, planning
from .composition import atomic_bytes, render_preview
from .layer_editor import load, revision
from .lazura_store import read, wash_path
from . import lazura_types


def nodes(doc, identifier, role=None, wash_type=None):
    return [n for n in doc.findall('render/layer')
            if n.get('window') == identifier and n.get('lazuraSourceMode') == 'layers'
            and (role is None or n.get('compositionRole', 'lazura-ai') == role)
            and (wash_type is None or lazura_types.of(n) == wash_type)]


def state(root, page, window, wash_type='soft'):
    wash_type = lazura_types.validate(wash_type)
    _, before, doc = load(root, page, window)
    identifier = f'P{page}W{window}'
    reason = ''
    try:
        fingerprint = layers_hash(root, doc, identifier)
    except (OSError, ValueError) as exc:
        reason, fingerprint = str(exc), None
    current = {}
    for role in ('lazura-ai', 'lazura-python'):
        found = nodes(doc, identifier, role, wash_type)
        current[role] = found[-1] if found else None
    all_jobs = lazura.jobs(root, page, window)
    layer_jobs = [job for job in all_jobs if job.get('source_mode') == 'layers'
                  and job['style'] in ('lazura', 'lazura-python')]
    jobs = []
    for job in all_jobs:
        if job.get('source_mode') != 'layers' or job['style'] not in ('lazura', 'lazura-python'):
            continue
        if lazura_types.of(job) != wash_type and job['status'] != 'running':
            continue
        role = 'lazura-ai' if job['style'] == 'lazura' else 'lazura-python'
        node = current[role]
        jobs.append(dict(job, component=role, selected=node is not None and node.get('compositionJob') == job['id']))
    for job in jobs:
        if job['status'] == 'ready':
            try:
                manifest = read(lazura.job_folder(root, job['id']) / 'inputs/manifest.json')
                job['source_matches'] = manifest.get('source_fingerprint') == fingerprint
            except (OSError, ValueError):
                job['source_matches'] = False
    def binding(node):
        stale = node is not None and node.get('lazuraSourceHash') != fingerprint
        return {'available':node is not None, 'enabled':node is not None and node.get('disabled') != 'true',
                'image':node.get('image') if node is not None else None,
                'job':node.get('compositionJob') if node is not None else None,
                'keys':[node.get('key')] if node is not None else [],
                'reason':reason or ('Lazura vznikla ze starší skladby Layers.' if stale else '')}
    # The generation picker must not hide saved layers of the other artistic
    # type. Return its latest AI/Python bindings even when disabled or stale.
    other_washes = []
    for other_type in lazura_types.TYPES:
        if other_type == wash_type:
            continue
        for role in ('lazura-ai', 'lazura-python'):
            found = nodes(doc, identifier, role, other_type)
            if found:
                other_washes.append(dict(binding(found[-1]), role=role, wash_type=other_type))
    source = {'available':False, 'reason':'Nejdřív použij hotovou Lazuru · OpenAI.'}
    ai = current['lazura-ai']
    if ai is not None and ai.get('compositionJob'):
        from .lazura_smoothing import source_info
        try:
            folder = lazura.job_folder(root, ai.get('compositionJob'))
            _, result = lazura.result_record(root,page,window,folder)
            source = source_info(root,page,window,folder,result)
        except (ValueError, OSError) as exc:
            source['reason'] = str(exc)
    return {'revision': revision(before), 'source_mode': 'layers', 'wash_type': wash_type, 'source_available': bool(fingerprint),
            'source_reason': reason, 'busy': any(j['status'] == 'running' for j in all_jobs),
            'jobs': jobs, 'lazura':binding(current['lazura-ai']), 'python':binding(current['lazura-python']),
            'other_washes':other_washes,
            'latest_job':layer_jobs[-1] if layer_jobs else None,
            'python_source':source}


def generate(service, page, window, body):
    if (not isinstance(body, dict) or not {'revision', 'component', 'sourceMode'} <= body.keys()
            or set(body) - {'revision', 'component', 'sourceMode', 'washType'}
            or body['sourceMode'] != 'layers' or body['component'] not in ('lazura-ai','lazura-python')):
        raise ValueError('Lazura Layers vyžaduje revision, sourceMode=layers a component lazury.')
    wash_type = lazura_types.validate(body.get('washType', 'soft'))
    if body['component'] == 'lazura-python':
        current = state(service.root,page,window,wash_type)
        if not current['python_source']['available']:
            raise ValueError(current['python_source']['reason'])
        from .lazura_smoothing import run
        return run(service.root,page,window,{'revision':body['revision'], 'job':current['lazura']['job']})
    return lazura.start(service.root, {**service.image_env, **service.env}, page, window,
                        {'revision': body['revision'], 'sourceMode': 'layers', 'washType':wash_type})


def save(root, page, window, body):
    if (not isinstance(body, dict) or not {'revision', 'component', 'sourceMode'} <= body.keys()
            or set(body) - {'revision', 'component', 'sourceMode', 'enabled', 'job', 'washType'}
            or body['sourceMode'] != 'layers' or body['component'] not in ('lazura-ai','lazura-python')
            or ('job' not in body and 'enabled' not in body)
            or ('enabled' in body and type(body['enabled']) is not bool)):
        raise ValueError('Zadej revision, sourceMode=layers, component lazury a enabled nebo job.')
    wash_type = lazura_types.validate(body.get('washType', 'soft'))
    root = Path(root).resolve()
    with planning.locked(root):
        path, before, doc = load(root, page, window)
        if revision(before) != body['revision']:
            raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov Layers.', [page])
        identifier = f'P{page}W{window}'
        role = body['component']
        fingerprint = layers_hash(root, doc, identifier)
        current = nodes(doc, identifier, role, wash_type)
        current = current[-1] if current else None
        enabled = body.get('enabled', current is not None and current.get('disabled') != 'true')
        if body.get('job') and (current is None or current.get('compositionJob') != body['job']):
            folder = lazura.job_folder(root, body['job'])
            job, result = lazura.result_record(root, page, window, folder)
            manifest = read(folder / 'inputs/manifest.json')
            expected_style = 'lazura' if role == 'lazura-ai' else 'lazura-python'
            if job.get('source_mode') != 'layers' or job['style'] != expected_style:
                raise ValueError('Tato lazura vznikla pro Composition, nikoli pro Layers.')
            if lazura_types.of(job) != wash_type:
                raise ValueError('Vybraný návrh má jiný typ lazury.')
            if manifest.get('source_fingerprint') != fingerprint:
                raise ValueError('Skladba Layers se od generování změnila. Návrh zůstal v archivu.')
            lazura.source_input(root, folder, manifest)
            wash = wash_path(root, folder, result)
            raw = wash.read_bytes()
            if revision(raw) != result['sampling']['sha256']:
                raise ValueError('PNG lazury se po generování změnil.')
            with Image.open(wash) as image:
                size = image.size
            if list(size) != manifest['output_px'] or manifest['generation_ppi'] < 600:
                raise ValueError('Lazura nemá uložené tiskové rozlišení.')
            from .lazura_assets import existing_or_install
            from render.resolution import _store_record
            relative = existing_or_install(root, page, window, raw, 'layers', result, python=role == 'lazura-python')
            _store_record(root, root / relative, {'path': relative, 'output_px': list(size),
                'returned_px': result['sampling']['returned_px'], 'operation': 'fit',
                'samples_per_output_pixel': result['sampling']['samples_per_output_pixel'],
                'evidence': result['sampling'].get('evidence', 'decoded-api-response-registered-crop-and-luminance-coverage; job=' + job['id'])})
            props = copy.deepcopy(manifest['registration'])
            factor = size[0] / manifest['source_px'][0]
            props['scale'] /= factor
            props['native_size'] = list(size)
            props['blend_mode'] = 'multiply'
            for node in nodes(doc, identifier, role, wash_type):
                node.set('disabled', 'true')
            render = doc.find('render')
            key = f'{identifier}-{role}-layers-{job["id"]}'
            current = xml.write_layer(render, {'key': key, 'id': key, 'png': relative,
                                               'disabled': True, 'metadata': props})
            current.attrib.update(window=identifier, compositionJob=job['id'],
                                  lazuraSourceMode='layers', lazuraSourceHash=fingerprint, lazuraType=wash_type)
            if role == 'lazura-python':
                current.set('compositionRole', role)
            render.remove(current)
            stack = layers(doc, identifier) + nodes(doc, identifier)
            index = max(list(render).index(n) for n in stack if n is not current) + 1
            render.insert(index, current)
        if current is None:
            raise ValueError('Lazura pro Layers ještě není vygenerovaná.')
        if enabled and current.get('lazuraSourceHash') != fingerprint:
            raise ValueError('Lazura vznikla ze starší skladby Layers.')
        if enabled and mode(doc, identifier) != 'layers':
            from .window_render import managed
            for node in managed(doc, identifier):
                node.set('disabled', node.get('layersDisabled', 'true'))
            doc.find(f"windows/window[@id='{identifier}']").set('renderMode', 'layers')
        current.set('disabled', str(not enabled).lower())
        from render.quality import update_page
        update_page(doc, root, only=[current.get('image')])
        proposed = xml.serialize(doc).encode()
        proof = render_preview(root, path, proposed)
        # Assets may be edited outside the page lock while the proof is rendering.
        if layers_hash(root, doc, identifier) != fingerprint:
            raise planning.ResourceConflict('layers_changed', 'Vrstvy se při ukládání změnily.', [page])
        save_page(root, path, proposed, before=before)
        try:
            atomic_bytes(xml.confined(root, f'06_print/page{page}.png'), proof)
        except Exception:
            if path.read_bytes() == proposed:
                validate_page_change(root, path, before, before=before)
                from .composition import atomic_bytes as restore_bytes
                restore_bytes(path, before)
            raise
        return state(root, page, window, wash_type)
