"""Canonical whole-window washes and automatic, guarded XML integration."""
import copy
from pathlib import Path

from PIL import Image
from render import xml
from render import assets
from .composition import render_preview, atomic_bytes
from . import lazura_types


def install(root, page, window, raw, source_mode, *, python=False, wash_type='soft'):
    if source_mode not in ('composition', 'layers'):
        raise ValueError('Neplatný zdroj lazury.')
    spread = '000' if page == 0 else '001' if page == 1 else f'{page//2*2:03d}_{page//2*2+1:03d}'
    wash_type = lazura_types.validate(wash_type)
    prefix = f'P{page}W{window}' + ('-splattered' if wash_type == 'splattered' else '') + ('-python' if python else '')
    for variant in range(1, 100001):
        suffix = '' if variant == 1 else f'-{variant:02d}'
        relative = f'03_composition/lazura/{spread}/{prefix}{suffix}-{source_mode}.png'
        target = xml.confined(root, relative)
        if assets.occupied(root, target):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with target.open('xb') as out:
                out.write(raw)
            return relative
        except FileExistsError:
            continue
    raise ValueError('Pro toto okno je příliš mnoho variant lazury.')


def existing_or_install(root, page, window, raw, source_mode, result, *, python=False):
    """A completed worker already owns one canonical PNG; imports must reuse it."""
    output = result.get('output', '')
    if output.startswith('03_composition/lazura/'):
        path = assets.resolve(root, output)
        if path.read_bytes() != raw:
            raise ValueError('Kanonický PNG lazury se změnil.')
        return output
    return install(root, page, window, raw, source_mode, python=python, wash_type=lazura_types.of(result))


def publish(root, folder, job, result):
    """Add one completed wash without switching modes or overwriting other edits."""
    from . import planning
    from .lazura_store import read, wash_path
    from .layer_editor import load, revision
    from render.edit import save_page, validate_page_change
    from render.lazura_source import layers_hash, composition_hash, layers, geometry
    from render.quality import update_page
    from render.resolution import _store_record

    root, folder = Path(root).resolve(), Path(folder)
    page, window = job['page'], job['window']
    identifier = f'P{page}W{window}'
    role = 'lazura-python' if job['style'] == 'lazura-python' else 'lazura-ai'
    request = read(folder/'inputs/manifest.json')
    wash_type = lazura_types.of(request)
    source_mode = request.get('source_mode', 'composition')
    sampling = result['sampling']
    if 'returned_px' not in sampling and not (
            role == 'lazura-python' and request.get('python_method') == 'authored-xml'
            and sampling.get('evidence', '').startswith('procedural-native-raster-from-XML-curves')):
        raise ValueError('Lazuře chybí rozměry odpovědi API nebo doložený nativní geometrický plán.')
    image_path = wash_path(root, folder, result)
    raw = image_path.read_bytes()
    if revision(raw) != sampling['sha256']:
        raise ValueError('PNG lazury se po generování změnil.')
    with Image.open(image_path) as image:
        size = image.size
    if list(size) != request['output_px'] or request['generation_ppi'] < 600:
        raise ValueError('Lazura nemá uložené tiskové rozlišení.')

    with planning.locked(root):
        path, before, doc = load(root, page, window)
        render = doc.find('render')
        same = next((n for n in render if n.get('window') == identifier
                     and n.get('compositionJob') == job['id']
                     and n.get('lazuraSourceMode') == source_mode), None)
        if same is not None:
            return same.get('key')

        def fingerprint():
            return (layers_hash(root, doc, identifier) if source_mode == 'layers'
                    else composition_hash(root, doc, identifier, request['source']))

        current_hash = fingerprint()
        if current_hash != request.get('source_fingerprint'):
            raise ValueError('Podklady se během generování změnily. Hotový PNG zůstal v lazurách; do změněné stránky nebyl vložen.')
        existing = [n for n in render if n.get('window') == identifier
                    and n.get('lazuraSourceMode') == source_mode
                    and n.get('compositionRole', 'lazura-ai') == role
                    and lazura_types.of(n) == wash_type]
        enabled = any(n.get('disabled') != 'true' for n in existing)
        for old in existing:
            old.set('disabled', 'true')
            if source_mode == 'composition':
                old.attrib.pop('compositionRole', None)

        relative = existing_or_install(root, page, window, raw, source_mode, result,
                                       python=role == 'lazura-python')
        record = {'path':relative, 'output_px':list(size), 'operation':'fit',
            'samples_per_output_pixel':sampling['samples_per_output_pixel'],
            'evidence':sampling.get('evidence', 'decoded-api-response-and-registered-transform')}
        # Procedural XML maps have native samples, without an API response size.
        if 'returned_px' in sampling:
            record['returned_px'] = sampling['returned_px']
        _store_record(root, root/relative, record)
        bounds, polygon = geometry(doc, identifier)
        props = {'position':list(bounds[:2]), 'anchor':'top_left', 'scale':1, 'clip':bounds}
        if polygon:
            props['clip_polygon'] = polygon
        props.update(copy.deepcopy(request['registration']))
        factor = size[0] / request['source_px'][0]
        props['scale'] = ([value/factor for value in props['scale']] if isinstance(props['scale'], list)
                          else props['scale']/factor)
        if isinstance(props['anchor'], list):
            props['anchor'] = [value*factor for value in props['anchor']]
        props['native_size'] = list(size)
        if source_mode == 'layers':
            props['blend_mode'] = 'multiply'
        key = f'{identifier}-{role}-{source_mode}-{job["id"]}'
        node = xml.write_layer(render, {'key':key, 'id':key, 'png':relative,
                                       'disabled':not enabled, 'metadata':props})
        node.attrib.update(window=identifier, compositionRole=role, compositionJob=job['id'],
                           lazuraSourceMode=source_mode, lazuraSourceHash=current_hash, lazuraType=wash_type)
        node.set('label', f'{lazura_types.LABELS[wash_type]} lazura · ' + ('Python' if role == 'lazura-python' else 'OpenAI'))
        render.remove(node)
        if source_mode == 'composition':
            node.set('compositionSource', request['source'])
            node.set('compositionSourceHash', request['source_sha256'])
            base = next((n for n in render if n.get('window') == identifier
                         and n.get('image') == request['source']), None)
            if enabled and base is not None:
                base.set('blendMode', 'multiply')
            barrier = base if base is not None else next((n for n in render if n.get('window') == identifier), None)
            render.insert(list(render).index(barrier) if barrier is not None else len(render), node)
        else:
            stack = layers(doc, identifier) + [n for n in render if n.get('window') == identifier
                    and n.get('lazuraSourceMode') == 'layers']
            index = max(list(render).index(n) for n in stack) + 1
            render.insert(index, node)
        update_page(doc, root, only=[relative])
        proposed = xml.serialize(doc).encode()
        proof = render_preview(root, path, proposed)
        if fingerprint() != current_hash:
            raise planning.ResourceConflict('source_changed', 'Podklady se při ukládání lazury změnily.', [page])
        save_page(root, path, proposed, before=before)
        try:
            atomic_bytes(xml.confined(root, f'06_print/page{page}.png'), proof)
        except Exception:
            if path.read_bytes() == proposed:
                validate_page_change(root, path, before, before=before)
                from .composition import atomic_bytes as restore_bytes
                restore_bytes(path, before)
            raise
        return key
