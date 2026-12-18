"""One current Foglar drawing and two independently visible watercolor washes.

Canonical role bindings live on ordered XML render layers. Generation remains in
the existing workers; reads and previews never generate or modify canonical data.
"""
import copy
import json
import math
from pathlib import Path

from PIL import Image
import yaml

from render import xml
from render.edit import save_page, validate_page_change
from . import planning
from .composition import render_preview, atomic_bytes
from .composition_variants import catalog, find
from .layer_editor import load, revision
from .object_style import safe_path
from . import lazura_types

ROLES = ('foglar', 'lazura-ai', 'lazura-python')
LABELS = dict(zip(ROLES, ('Foglar', 'Lazura · OpenAI', 'Lazura · Python')))


def nodes(doc, identifier, role, wash_type=None):
    return [n for n in doc.findall('render/layer') if n.get('window') == identifier
            and n.get('compositionRole') == role and n.get('lazuraSourceMode') != 'layers'
            and (wash_type is None or lazura_types.of(n) == wash_type)]


def drawing(root, doc, identifier, *, source=None):
    source = source or next(g['current'] for g in catalog(root, doc, identifier) if g['style'] == 'foglar')
    if not source:
        return None
    existing = [n for n in doc.findall('render/layer') if n.get('window') == identifier and n.get('image') == source]
    if existing:
        return next((n for n in existing if n.get('disabled') != 'true'), existing[0])
    # Read-only proposed placement, matching the shared composition selector.
    panel = doc.find(f"windows/window[@id='{identifier}']")
    position, size = panel.find('geometry/position'), panel.find('geometry/size')
    with Image.open(xml.confined(root, source)) as image:
        width, height = image.size
    import xml.etree.ElementTree as ET
    layer = ET.Element('layer', key=identifier+'-foglar', id=identifier+'-foglar', window=identifier,
        image=source, x=position.get('x'), y=position.get('y'), anchor='top_left', disabled='true',
        scale=str(max(float(size.get('width'))/width, float(size.get('height'))/height)))
    ET.SubElement(layer, 'nativeSize', width=str(width), height=str(height))
    for tag in ('clip', 'clipPolygon'):
        if panel.find('geometry/'+tag) is not None:
            layer.append(copy.deepcopy(panel.find('geometry/'+tag)))
    return layer


def display_drawing(root, doc, identifier):
    from .composition_variants import authored_source
    source = authored_source(doc, identifier)
    matches = [n for n in doc.findall('render/layer') if n.get('window') == identifier
               and n.get('image') == source and n.get('description') != 'true']
    return next((n for n in reversed(matches) if n.get('disabled') != 'true'), matches[-1] if matches else None)


def drawing_state(root, doc, identifier):
    from .preview_cache import image_key
    layer = display_drawing(root, doc, identifier)
    source = layer.get('image') if layer is not None else None
    style = source.split('/')[1] if source else None
    available = bool(source) and xml.confined(root,source).is_file()
    return {'available':available, 'enabled':available and layer.get('disabled') != 'true',
            'style':style, 'label':{'foglar':'Foglar','storyboard':'Storyboard','watercolor':'Watercolor'}.get(style,'Kresba'),
            'image':source, 'version':image_key(xml.confined(root,source)) if available else None,
            'name':Path(source).name if source else '',
            'keys':[layer.get('key')] if layer is not None else [],
            'reason':f'Chybí soubor kompozice z XML: {source}' if source and not available else ''}


def job_records(root, page, window):
    from .composition_jobs import records as composition_records, status
    from . import lazura_store
    sources = [(composition_records(root), False), (lazura_store.records(root), True)]
    for source, wash in sources:
        for path, job in source:
            if ((job['page'], job['window']) != (page, window) or not job.get('component_mode')
                    or job.get('decision') in ('discarded', 'superseded')
                    or job.get('source_mode', 'composition') != 'composition'):
                continue
            if wash:
                from .lazura import pair_published
                if not pair_published(root, job):
                    continue
            role = 'foglar' if not wash else 'lazura-ai' if job['style'] == 'lazura' else 'lazura-python'
            current = lazura_store.status(path, job) if wash else status(path, job)
            if wash and job['style'] == 'lazura':
                if current['status'] == 'running':
                    current['stage'] = job.get('stage', 'openai')
                elif current['status'] == 'ready':
                    generated = lazura_store.read(path.parent/'result.json')['result']
                    current.update({key:generated[key] for key in ('python_job','python_error') if key in generated})
            if wash and current['status'] == 'ready':
                generated = lazura_store.read(path.parent/'result.json')['result']
                current.update({key:generated[key] for key in ('integration','integration_error') if key in generated})
            if role == 'foglar' and current['status'] == 'ready':
                output = json.loads((path.parent/'result.json').read_text())['result']['output']
                _, _, doc = load(root, page, window)
                if not any(n.get('image') == output and n.get('window') == f'P{page}W{window}'
                           for n in doc.findall('render/layer')):
                    continue
            yield role, path.parent, job, current


def stale_reason(root, base, layers, doc):
    if base is None:
        return 'Nejdřív vytvoř kresbu Foglar.'
    source = base.get('image')
    digest = revision(safe_path(Path(root), source).read_bytes())
    if any(n.get('compositionSource') != source or n.get('compositionSourceHash') != digest for n in layers):
        return 'Lazura patří k předchozí kresbě. Vygeneruj ji pro aktuální Foglar.'
    if all(n.get('lazuraSourceMode') == 'composition' for n in layers):
        from render.lazura_source import composition_hash
        # Typed bindings remain usable after checkout without local job archives.
        current = composition_hash(root, doc, base.get('window'), source)
        return '' if all(n.get('lazuraSourceHash') == current for n in layers) else 'Umístění nebo zdroj kompozice se změnily.'
    from .lazura import job_folder, registration
    try:
        current = registration(xml.layer_object(base).to_metadata())
        for layer in layers:
            folder = job_folder(root,layer.get('compositionJob'))
            from .lazura_store import read
            manifest = read(folder/'inputs/manifest.json')
            if registration(manifest['registration']) != current:
                return 'Umístění kresby se změnilo. Vygeneruj lazuru pro aktuální Foglar.'
    except (ValueError, OSError, KeyError):
        return 'Chybí archiv podkladů této lazury.'
    return ''


def state(root, page, window, wash_type='soft'):
    wash_type = lazura_types.validate(wash_type)
    _, before, doc = load(root, page, window)
    identifier = f'P{page}W{window}'
    base = drawing(root, doc, identifier)
    components = []
    for role in ROLES:
        layers = [base] if role == 'foglar' and base is not None else nodes(doc, identifier, role, wash_type)
        reason = stale_reason(root, base, layers, doc) if role != 'foglar' and layers else ''
        components.append({'role':role, 'label':LABELS[role], 'available':bool(layers),
            'enabled':bool(layers) and any(n.get('disabled') != 'true' for n in layers),
            'image':layers[0].get('image') if layers else None,
            'job':layers[0].get('compositionJob') if layers else None,
            'reason':reason, 'keys':[n.get('key') for n in layers]})
    jobs = []
    for role, folder, job, current in job_records(root, page, window):
        if role != 'foglar' and lazura_types.of(job) != wash_type and current['status'] != 'running':
            continue
        current.update(component=role, selected=any(c['job'] == job['id'] for c in components))
        jobs.append(current)
    plan = {'available':False, 'reason':'Nejdřív vytvoř Lazuru · OpenAI s plánem XML.'}
    ai = next(c for c in components if c['role'] == 'lazura-ai')
    if ai['job']:
        from .lazura import job_folder, result_record
        from .lazura_python import plan_info
        try:
            folder = job_folder(root, ai['job'])
            _, result = result_record(root, page, window, folder)
            plan = plan_info(root, page, window, folder, result)
            if base is None or result.get('source') != base.get('image'):
                plan = {'available':False, 'reason':'XML plán patří k předchozí kresbě Foglar.'}
        except (ValueError, OSError) as exc:
            plan = {'available':False, 'reason':str(exc)}
    smoothing = {'available':False, 'reason':'Nejdřív použij hotovou Lazuru · OpenAI.'}
    if ai['job']:
        from .lazura_smoothing import source_info
        try:
            folder = job_folder(root, ai['job'])
            _, result = result_record(root, page, window, folder)
            smoothing = source_info(root, page, window, folder, result)
            if base is None or result.get('source') != base.get('image') or ai['reason']:
                smoothing = {'available':False, 'reason':ai['reason'] or 'AI lazura patří k předchozí kresbě Foglar.'}
        except (ValueError, OSError) as exc:
            smoothing['reason'] = str(exc)
    return {'revision':revision(before), 'wash_type':wash_type, 'components':components, 'jobs':sorted(jobs, key=lambda j:j['created']),
            'drawing':drawing_state(root,doc,identifier),
            'python_plan':plan, 'python_source':smoothing}


def generate(service, page, window, body):
    if (not isinstance(body, dict) or not {'revision','component'} <= set(body)
            or set(body) - {'revision','component','inputMode','washType'} or body['component'] not in ROLES
            or body.get('inputMode', 'references') not in ('references', 'composition')
            or ('inputMode' in body and body['component'] != 'foglar')
            or ('washType' in body and body['component'] == 'foglar')):
        raise ValueError('Vyber jednu složku a aktuální revision.')
    wash_type = lazura_types.validate(body.get('washType','soft'))
    root = service.root
    _, before, doc = load(root, page, window)
    from render.protection import assert_unlocked
    assert_unlocked(doc, f'P{page}W{window}')
    if body['revision'] != revision(before):
        raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov detail.', [page])
    role = body['component']
    if role == 'foglar':
        if body.get('inputMode') == 'composition':
            current = drawing_state(root, doc, f'P{page}W{window}')
            if not current['available']:
                raise ValueError(current['reason'] or 'Okno nemá v XML uloženou kompozici pro přímý převod.')
            source = current['image']
            inputs = {'composition':{'image':source, 'sha256':revision(safe_path(Path(root),source).read_bytes())}}
        else:
            from .composition_references import items
            refs = [{'key':r['key'], 'image':r['image']} for r in items(root, doc, f'P{page}W{window}')]
            inputs = {'layers':refs}
        return service.create_composition(page, window, {'style':'foglar', 'async':True, 'component_mode':True,
            'carousel':{'revision':body['revision'], **inputs}})
    base = drawing(root, doc, f'P{page}W{window}')
    if base is None:
        raise ValueError('Nejdřív vytvoř kresbu Foglar.')
    if role == 'lazura-ai':
        from .lazura import start
        return start(root, {**service.image_env, **service.env}, page, window,
            {'revision':body['revision'], 'image':base.get('image'), 'component_mode':True, 'washType':wash_type})
    current = state(root, page, window, wash_type)
    if not current['python_source']['available']:
        raise ValueError(current['python_source']['reason'])
    ai = next(c for c in current['components'] if c['role'] == 'lazura-ai')
    from .lazura_smoothing import run
    from .lazura import job_folder
    from .lazura_store import write, read
    result = run(root, page, window, {'revision':body['revision'], 'job':ai['job']})
    folder = job_folder(root, result['job']['id'])
    record = read(folder/'job.json'); record['component_mode'] = True
    write(folder/'job.json', record)
    return result


def enter_composition(doc, identifier, keep):
    from .window_render import mode, managed, remember_layers
    if mode(doc, identifier) == 'layers':
        remember_layers(doc, identifier)
    for node in managed(doc, identifier):
        if node not in keep and not node.get('compositionRole'):
            node.set('disabled','true')
    doc.find(f"windows/window[@id='{identifier}']").set('renderMode','composition')


def ensure_drawing(root, doc, identifier):
    base = drawing(root, doc, identifier)
    if base is None:
        raise ValueError('Nejdřív vytvoř kresbu Foglar.')
    render = doc.find('render')
    if base not in list(render):
        frame = next((n for n in render if n.get('window') == identifier and n.get('image','').startswith('04_objects/frames/')), None)
        render.insert(list(render).index(frame) if frame is not None else len(render), base)
    base.set('compositionRole','foglar')
    return base


def archive_role(doc, identifier, role, wash_type=None):
    for node in nodes(doc, identifier, role, wash_type):
        node.set('disabled','true')
        for attr in ('compositionRole','compositionJob','compositionSource','compositionSourceHash'):
            if node.get('lazuraSourceMode') and attr in ('compositionSource', 'compositionSourceHash'):
                continue
            node.attrib.pop(attr, None)


def import_wash(root, doc, identifier, role, folder, job, result, base):
    from .lazura import registration, prepare
    from .lazura_store import read, wash_path
    manifest = read(folder/'inputs/manifest.json')
    source = base.get('image')
    if manifest['source'] != source or revision(safe_path(root, source).read_bytes()) != manifest['source_sha256']:
        raise ValueError('Návrh lazury patří k jiné kresbě Foglar.')
    # Also compare placement, not just the byte hash.
    _, before, _ = load(root, job['page'], job['window'])
    _, _, current = prepare(root, job['page'], job['window'], {'revision':revision(before),'image':source}, {})
    if registration(manifest['registration']) != current['registration']:
        raise ValueError('Umístění kresby se od návrhu lazury změnilo.')
    paths = ([xml.confined(root, p) for p in result['maps']]
             if role == 'lazura-python' and not result.get('wash_sha256') else [wash_path(root, folder, result)])
    hashes = {}
    if role == 'lazura-python' and not result.get('wash_sha256'):
        recipe_output = xml.read(paths[0].parent/(manifest['plan_id']+'-manifest.xml'))
        if recipe_output.get('planSha256') != result['python_plan_sha256']:
            raise ValueError('Python mapy neodpovídají uloženému XML plánu.')
        hashes = {n.get('image'):n.get('sha256') for n in recipe_output}
    from render.resolution import _store_record
    records, created = {}, []
    metadata = xml.layer_object(base).to_metadata()
    with Image.open(xml.confined(root, source)) as original:
        source_size = original.size
    for index, path in enumerate(paths, 1):
        raw = path.read_bytes()
        expected = (result.get('wash_sha256') or hashes.get(path.name)) if role == 'lazura-python' else result['sampling']['sha256']
        if revision(raw) != expected:
            raise ValueError('PNG lazury se po generování změnil. Návrh nebyl použit.')
        with Image.open(path) as image:
            size = image.size
        if list(size) != manifest['output_px']:
            raise ValueError('Lazura nemá rozměry uloženého plánu.')
        from .lazura_assets import existing_or_install
        relative = existing_or_install(root, job['page'], job['window'], raw, 'composition', result, python=role == 'lazura-python')
        target = safe_path(root, relative)
        evidence = {'path':relative, 'output_px':list(size), 'operation':'fit',
            'samples_per_output_pixel':[1,1],
            'evidence':('procedural-native-raster-from-XML-curves; plan-sha256='+result.get('python_plan_sha256','')
                        if role == 'lazura-python' else 'decoded-api-response-registered-crop-and-luminance-coverage; job='+job['id'])}
        if role == 'lazura-ai' or result.get('method') == 'gentle-alpha-smoothing-v1':
            evidence['samples_per_output_pixel'] = result['sampling']['samples_per_output_pixel']
            evidence['returned_px'] = result['sampling']['returned_px']
            evidence['evidence'] = result['sampling'].get('evidence', evidence['evidence'])
        _store_record(root, target, evidence)
        factor = size[0] / source_size[0]
        props = {k:copy.deepcopy(v) for k,v in metadata.items() if k in
            ('position','anchor','scale','rotation_deg','flip_x','flip_y','clip','clip_polygon','clip_feather_px')}
        props['scale'] = [v/factor for v in props['scale']] if isinstance(props['scale'],list) else props['scale']/factor
        if isinstance(props['anchor'],list):
            props['anchor'] = [v*factor for v in props['anchor']]
        props['native_size'] = list(size)
        key = f'{identifier}-{role}-{job["id"]}-{index:02d}'
        layer = xml.write_layer(doc.find('render'), {'key':key, 'id':key, 'png':relative, 'disabled':True, 'metadata':props})
        layer.attrib.update(window=identifier, compositionRole=role, compositionJob=job['id'],
            compositionSource=source, compositionSourceHash=manifest['source_sha256'])
        from render.lazura_source import composition_hash
        layer.set('lazuraSourceMode', 'composition')
        layer.set('lazuraSourceHash', composition_hash(root, doc, identifier, source))
        layer.set('lazuraType', lazura_types.of(job))
        created.append(layer)
    # Both washes sit below unchanged linework, in an explicit deterministic order.
    render = doc.find('render')
    stack = nodes(doc, identifier, 'lazura-ai') + nodes(doc, identifier, 'lazura-python')
    for node in stack:
        render.remove(node)
    index = list(render).index(base)
    for node in stack:
        render.insert(index, node); index += 1
    return created, records


def save(root, page, window, body):
    if (not isinstance(body,dict) or not {'revision','component'} <= body.keys()
            or set(body)-{'revision','component','enabled','job','washType'} or body['component'] not in ROLES
            or ('washType' in body and body['component'] == 'foglar')
            or ('enabled' not in body and 'job' not in body)):
        raise ValueError('Zadej revision, component a enabled nebo job nového návrhu.')
    wash_type = lazura_types.validate(body.get('washType','soft'))
    if 'enabled' in body and type(body['enabled']) is not bool:
        raise ValueError('enabled musí být boolean.')
    root = Path(root).resolve()
    with planning.locked(root):
        path, before, doc = load(root, page, window)
        if revision(before) != body['revision']:
            raise planning.ResourceConflict('page_changed','Stránka se změnila. Obnov detail.',[page])
        identifier, role = f'P{page}W{window}', body['component']
        selected = nodes(doc, identifier, role, wash_type if role != 'foglar' else None)
        if role == 'foglar' and not selected:
            fallback = drawing(root, doc, identifier)
            selected = [fallback] if fallback is not None else []
        enabled = body.get('enabled', bool(selected) and any(n.get('disabled') != 'true' for n in selected))
        records = {}
        if body.get('job'):
            candidate = next(((folder,job,current) for r,folder,job,current in job_records(root,page,window)
                              if r == role and job['id'] == body['job']
                              and (role == 'foglar' or lazura_types.of(job) == wash_type)),None)
            if candidate is None or candidate[2]['status'] != 'ready':
                raise ValueError('Návrh této složky ještě není hotový nebo nepatří tomuto oknu.')
            folder, job, _ = candidate
            if role == 'foglar':
                result = json.loads((folder/'result.json').read_text())['result']
            else:
                from .lazura_store import read
                result = read(folder/'result.json')['result']
            if not selected or selected[0].get('compositionJob') != job['id']:
                archive_role(doc, identifier, role, wash_type if role != 'foglar' else None)
                if role == 'foglar':
                    item = find(root, doc, identifier, result['output'])
                    if item['style'] != 'foglar':
                        raise ValueError('Tlačítko Foglar přijímá jen kresbu Foglar.')
                    layer = next((n for n in doc.findall('render/layer') if n.get('key') == item['layer_key']), None)
                    if layer is None:
                        raise ValueError('Nová kresba nemá renderovou vrstvu.')
                    layer.set('compositionRole',role); layer.set('compositionJob',job['id'])
                    selected = [layer]
                    # Keep each component independently; incompatible older washes stay archived/off.
                    for wash in nodes(doc, identifier,'lazura-ai') + nodes(doc,identifier,'lazura-python'):
                        wash.set('disabled','true')
                    panel = doc.find(f"windows/window[@id='{identifier}']")
                    panel.find('generation').set('output','/my-red-star/'+item['image'])
                    composition = panel.find('generation/composition')
                    choice = composition.find("selected[@style='foglar']")
                    if choice is None:
                        import xml.etree.ElementTree as ET
                        choice = ET.SubElement(composition,'selected',style='foglar')
                    choice.set('source','/my-red-star/'+item['image'])
                else:
                    base = ensure_drawing(root,doc,identifier)
                    selected, records = import_wash(root,doc,identifier,role,folder,job,result,base)
        if not selected:
            raise ValueError('Tato složka ještě není vygenerovaná.')
        base = ensure_drawing(root,doc,identifier)
        if role != 'foglar' and enabled:
            reason = stale_reason(root,base,selected,doc)
            if reason:
                raise ValueError(reason)
            base.set('blendMode','multiply')
        enter_composition(doc,identifier,[base,*selected])
        for node in selected:
            node.set('compositionRole',role)
            node.set('disabled',str(not enabled).lower())
        from render.quality import update_page
        images = [n.get('image') for n in selected]
        update_page(doc,root,only=images)
        proposed = xml.serialize(doc).encode()
        png = render_preview(root,path,proposed)
        cat_path = safe_path(root,'04_objects/lazura/lazura.yaml')
        old_catalog = cat_path.read_bytes() if cat_path.exists() else None
        new_catalog = None
        if records:
            data = yaml.safe_load(old_catalog) if old_catalog else {'subject':'lazura','styles':{}}
            data.setdefault('styles',{}).setdefault('lazura',{}).update(records)
            new_catalog = yaml.safe_dump(data,allow_unicode=True,sort_keys=False).encode()
        save_page(root,path,proposed,before=before)
        try:
            if new_catalog is not None:
                if (cat_path.read_bytes() if cat_path.exists() else None) != old_catalog:
                    raise planning.ResourceConflict('catalog_changed','Katalog lazur se mezitím změnil.',[page])
                planning.atomic(cat_path,new_catalog)
            atomic_bytes(xml.confined(root,f'06_print/page{page}.png'),png)
        except Exception:
            if path.read_bytes() == proposed:
                validate_page_change(root,path,before,before=before)
                atomic_bytes(path,before)
            if new_catalog is not None and cat_path.exists() and cat_path.read_bytes() == new_catalog:
                if old_catalog is None:
                    cat_path.unlink()
                else:
                    planning.atomic(cat_path,old_catalog)
            raise
        if role == 'foglar' and body.get('job'):
            # A selected but hidden drawing is still the current version; the
            # legacy pending-proposal gate must allow the next deliberate run.
            from .composition_jobs import write
            record = json.loads((folder/'job.json').read_text())
            record['decision'] = 'component-selected'; write(folder/'job.json',record)
        return state(root,page,window,wash_type)


def preview(root,page,window,view='composite',max_size=1800,image_format='WEBP',wash_type='soft'):
    wash_type = lazura_types.validate(wash_type)
    if view not in ('composite', *ROLES) or type(max_size) is not int or not 64 <= max_size <= 1800:
        raise ValueError('Neplatný náhled kompozice.')
    path,before,doc = load(root,page,window)
    identifier = f'P{page}W{window}'
    if view != 'composite':
        doc.find(f"windows/window[@id='{identifier}']").set('renderMode', 'composition')
        selected = [drawing(root,doc,identifier)] if view == 'foglar' else nodes(doc,identifier,view,wash_type)
        selected = [n for n in selected if n is not None]
        if not selected:
            raise FileNotFoundError('Tato složka ještě není vygenerovaná.')
        from .window_render import managed
        for node in managed(doc,identifier):
            node.set('disabled',str(node not in selected).lower())
        for node in doc.findall('render/layer'):
            if node.get('window') == identifier and node.get('lazuraSourceMode'):
                node.set('disabled', str(node not in selected).lower())
        for node in selected:
            if node not in list(doc.find('render')):
                doc.find('render').append(node)
            node.set('disabled','false')
    from .workspace import window_shape
    bounds = window_shape(doc.find(f"windows/window[@id='{identifier}']"))['bounds']
    crop = [math.floor(bounds[0]),math.floor(bounds[1]),math.ceil(bounds[2]),math.ceil(bounds[3])]
    return render_preview(Path(root),path,xml.serialize(doc).encode(),crop=crop,max_size=max_size,image_format=image_format)
