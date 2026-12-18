"""Edit an existing native stack and publish an honest local composition proof.

Previews never write. Saves retain native artwork, frozen creation snapshots and
the remembered Layers stack; print validation runs on the native operands first.
"""
import copy
import io
import json
import math
from pathlib import Path
import re
import uuid
import xml.etree.ElementTree as ET

from PIL import Image
import yaml

from render import xml
from render.assets import resolve as asset_path
from render.edit import save_page, validate_page_change
from render.quality import asset_node
from . import planning
from .composition import atomic_bytes, render_preview
from .layer_editor import load, revision
from .window_render import managed, mode


def parts(doc, identifier):
    remembered = mode(doc, identifier) == 'composition'
    return [n for n in managed(doc, identifier)
            if n.get('description') != 'true'
            and n.get('layersDisabled' if remembered else 'disabled', 'true' if remembered else 'false') != 'true']


def state(root, page, window):
    _, before, doc = load(root, page, window)
    layers = []
    for n in parts(doc, f'P{page}W{window}'):
        layers.append({'key': n.get('key'), 'name': n.get('label', n.get('id')),
                       'image': n.get('image'), 'x': float(n.get('x', 0)),
                       'y': float(n.get('y', 0)), 'scale': float(n.get('scale', 1)),
                       'rotation': float(n.get('rotation', 0)),
                       'uniform': 'scaleX' not in n.attrib and 'scaleY' not in n.attrib})
    return {'revision': revision(before), 'layers': layers}


def _serialize(doc, before):
    pattern = rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>'
    frozen = {(ET.fromstring(n).get('source'), ET.fromstring(n).get('sha256')): n
              for n in re.findall(pattern, before, re.S)}
    return re.sub(pattern, lambda m: frozen.get(
        (ET.fromstring(m[0]).get('source'), ET.fromstring(m[0]).get('sha256')), m[0]),
        xml.serialize(doc).encode(), flags=re.S)


def _append_catalogs(root, previous, output, digest, identifier, views, receipt, token):
    """Append local provenance only where the previous proof is catalogued."""
    writes = {}
    style = output.split('/')[1]
    for path in (root/'04_objects').glob('*/*.yaml'):
        raw = path.read_bytes()
        catalog = yaml.safe_load(raw) or {}
        if not any(v.get('image') == previous for v in catalog.get('styles', {}).get(style, {}).values() if isinstance(v, dict)):
            continue
        key = Path(output).stem
        entry = {'image': output, 'sha256': digest, 'native_size': receipt['native_size'],
                 'canonical': False, 'status': 'working-LOCAL-native-transform',
                 'referenced_in': [{'page': receipt['page'], 'window': identifier}],
                 'provenance': {'type': 'LOCAL-native-XML-assembly', 'recipe': receipt['record'],
                                'actual_model_calls': 0, 'raster_views': receipt['raster_views'],
                                'TTF_operations': receipt['TTF_operations']}}
        block = ''.join('    '+line+'\n' for line in yaml.safe_dump({key: entry}, allow_unicode=True, sort_keys=False).splitlines()).encode()
        needle = f'  {style}:\n'.encode()
        assert needle in raw
        writes[path] = raw.replace(needle, needle+block, 1)
        graph = path.with_name('lineage.xml')
        if not graph.is_file():
            continue
        original = graph.read_bytes()
        document = ET.fromstring(original)
        ev = 'ev-native-transform-'+token
        target = 'img-native-transform-'+token
        evidence = ET.Element('record', id=ev, source=receipt['record'],
                              sha256=revision(receipt['encoded']), locator='whole-file')
        ET.SubElement(evidence, 'excerpt').text = 'Actual LOCAL XML assembly of retained native views; no MODEL. Transforms, hashes and original editable TTF recorded.'
        nodes = []
        image = ET.Element('image', id=target, source=output, sha256=digest,
                           width=str(receipt['native_size'][0]), height=str(receipt['native_size'][1]),
                           style=style, scope='support', evidence=ev, entry=key)
        ET.SubElement(image, 'label').text = key
        nodes.append(image)
        known = {n.get('source'): n.get('id') for n in document.findall('nodes/image')}
        edges = []
        for i, view in enumerate(views):
            source = view.get('image')
            if not source:
                continue
            parent = known.get(source)
            if parent is None:
                parent = f'img-native-transform-input-{token}-{i}'
                with Image.open(asset_path(root, source)) as im:
                    width, height = im.size
                n = ET.Element('image', id=parent, source=source, sha256=revision(asset_path(root, source).read_bytes()),
                               width=str(width), height=str(height), style=style, scope='support', evidence=ev)
                ET.SubElement(n, 'label').text = Path(source).stem
                ET.SubElement(n, 'note').text = 'Observed existing LOCAL operand only; no inferred generation ancestry.'
                nodes.append(n); known[source] = parent
            edge = ET.Element('edge', id=f'edge-native-transform-{token}-{i}',
                              attrib={'from': parent, 'to': target}, role='source', certainty='documented', evidence=ev)
            ET.SubElement(edge, 'note').text = 'Actual native XML raster view. Editable TTF operations are separately recorded in the assembly.'
            edges.append(edge)
        changed = original
        for tag, items in [('evidence', [evidence]), ('nodes', nodes), ('edges', edges)]:
            marker = f'</{tag}>'.encode()
            changed = changed.replace(marker, b'\n'+b'\n'.join(ET.tostring(n) for n in items)+b'\n'+marker, 1)
        writes[graph] = changed
    return writes


def edit(root, page, window, body, *, preview=False, max_size=1200):
    if not isinstance(body, dict) or set(body) != {'revision', 'changes'}:
        raise ValueError('Zadej revision a změny transformací vložených vrstev.')
    changes = body['changes']
    if not isinstance(changes, list) or not 1 <= len(changes) <= 64:
        raise ValueError('Zadej 1 až64 změn vložených vrstev.')
    root = Path(root).resolve()
    with planning.locked(root):
        path, before, doc = load(root, page, window)
        if body['revision'] != revision(before):
            raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov vložené vrstvy.', [page])
        identifier = f'P{page}W{window}'
        panel = doc.find(f"windows/window[@id='{identifier}']")
        native = parts(doc, identifier)
        allowed = {n.get('key'): n for n in native}
        seen = set()
        for change in changes:
            if not isinstance(change, dict) or not {'key'} < change.keys() or set(change)-{'key','x','y','scale','rotation'}:
                raise ValueError('Změna vyžaduje key a posun, měřítko nebo otočení.')
            key = change['key']
            if not isinstance(key, str) or key not in allowed or key in seen:
                raise ValueError('Vyber jednu z vložených vrstev, každou nejvýše jednou.')
            seen.add(key)
            n = allowed[key]
            for field, value in change.items():
                if field == 'key':
                    continue
                limit = 100 if field == 'scale' else 36000 if field == 'rotation' else 100000
                if type(value) not in (int,float) or not math.isfinite(value) or abs(value)>limit or (field=='scale' and value<=0):
                    raise ValueError('Neplatný posun, měřítko nebo otočení.')
                if field == 'scale' and ('scaleX' in n.attrib or 'scaleY' in n.attrib):
                    raise ValueError('Vrstva má nezávislá měřítka os.')
                n.set(field, str(value))
        for n in managed(doc, identifier):
            n.set('disabled', str(n not in native).lower())
        for n in native:
            n.set('layersDisabled','false')
        panel.set('renderMode','layers')
        from .workspace import window_shape
        bounds = [math.floor(v) if i<2 else math.ceil(v) for i,v in enumerate(window_shape(panel)['bounds'])]
        if preview:
            return render_preview(root,path,_serialize(doc,before),crop=bounds,max_size=max_size,image_format='PNG')
        # A flattened300PPI proof must never conceal a deficient native operand.
        validate_page_change(root,path,_serialize(doc,before),before=before)
        from .composition_variants import authored_source
        previous = authored_source(xml.parse(before), identifier)
        style = previous.split('/')[1] if previous else 'foglar'
        folder = Path(previous).parent if previous else Path(f'03_composition/{style}/local')
        token = uuid.uuid4().hex[:16]
        relative = (folder/f'{identifier}-LOCAL-transform-{token}.png').as_posix()
        output = root/relative
        art = copy.deepcopy(doc)
        art.find('render')[:] = [copy.deepcopy(n) for n in native]
        encoded = render_preview(root,path,_serialize(art,before),crop=bounds,max_size=0,image_format='PNG')
        digest = revision(encoded)
        with Image.open(io.BytesIO(encoded)) as im:
            size = list(im.size)
        record_path = root/f'00_draft/archive/composition-transforms/{identifier}-{token}/assembly.json'
        record = {'operation':'LOCAL native XML transform assembly', 'actual_model_calls':0,
                  'page':path.relative_to(root).as_posix(), 'window':identifier, 'output':relative,
                  'sha256':digest, 'native_size':size, 'raster_views':sum(bool(n.get('image')) for n in native),
                  'TTF_operations':sum(n.find('text') is not None for n in native), 'frame_paper_excluded':True,
                  'views':[ET.tostring(n,encoding='unicode') for n in native],
                  'source_hashes':{n.get('image'):revision(asset_path(root, n.get('image')).read_bytes()) for n in native if n.get('image')},
                  'changes':changes, 'record':record_path.relative_to(root).as_posix()}
        receipt = (json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode()
        metadata = _append_catalogs(root,previous,relative,digest,identifier,native,{**record,'encoded':receipt},token)
        for n in managed(doc,identifier):
            n.set('disabled','true')
        panel.set('renderMode','composition')
        card = ET.Element('layer', key=f'{identifier}-LOCAL-transform-{token}', id=f'{identifier}-LOCAL-transform-{token}',
                          window=identifier,image=relative,x=str(bounds[0]),y=str(bounds[1]),scale='1',
                          anchor='top_left',disabled='false',layersDisabled='true',kind='panel',label='Kompozice — upravené vložené vrstvy')
        ET.SubElement(card,'nativeSize',width=str(size[0]),height=str(size[1]))
        for tag in ('clip','clipPolygon'):
            if panel.find('geometry/'+tag) is not None:
                card.append(copy.deepcopy(panel.find('geometry/'+tag)))
        render = doc.find('render')
        previous_card = next((n for n in render if n.get('window')==identifier and n.get('image')==previous),None)
        if previous_card is not None and previous_card.get('blendMode'):
            card.set('blendMode',previous_card.get('blendMode'))
        frame = next((n for n in render if n.get('window')==identifier and n.get('image','').startswith('04_objects/frames/')),None)
        index = list(render).index(previous_card)+1 if previous_card is not None else list(render).index(frame) if frame is not None else len(render)
        render.insert(index,card)
        generation = panel.find('generation'); generation.set('output','/my-red-star/'+relative)
        composition = generation.find('composition')
        selected = composition.find(f"selected[@style='{style}']")
        if selected is None:
            selected = ET.SubElement(composition,'selected',style=style)
        selected.set('source','/my-red-star/'+relative)
        from render.composition_snapshot import retained
        if retained(root):
            snapshot = ET.SubElement(composition,'snapshot',source='/my-red-star/'+relative,sha256=digest)
            snapshot.append(copy.deepcopy(panel.find('geometry')))
            ET.SubElement(snapshot,'description').text = f"LOCAL XML assembly: {record['raster_views']} native raster views and {record['TTF_operations']} editable TTF operations; no frame/paper or MODEL. {record['record']}"
            scene = ET.SubElement(snapshot,'scene')
            for i,n in enumerate(native):
                if n.get('image'):
                    ET.SubElement(scene,'object',id=f'LOCAL-view-{i}',type='reference',source='/my-red-star/'+n.get('image'))
            ET.SubElement(snapshot,'generation',output='/my-red-star/'+relative)
        quality = doc.find('printQuality')
        if quality is None:
            quality = ET.SubElement(doc,'printQuality',minimumPpi='300',reservePpi='600',generationPpi='600')
        quality.append(asset_node(digest,{'path':relative,'output_px':size,'samples_per_output_pixel':[1.,1.],
                                        'operation':'observed','evidence':record['record']}))
        proposed = _serialize(doc,before)
        snapshots = {p:p.read_bytes() if p.exists() else None for p in metadata}
        written = []
        try:
            atomic_bytes(output,encoded); atomic_bytes(record_path,receipt)
            png = render_preview(root,path,proposed,max_size=0)
            save_page(root,path,proposed,before=before)
            for p,data in metadata.items():
                if (p.read_bytes() if p.exists() else None)!=snapshots[p]:
                    raise ValueError('Katalog se mezitím změnil.')
                atomic_bytes(p,data); written.append(p)
            atomic_bytes(root/f'06_print/page{page}.png',png)
        except Exception:
            for p in written:
                if p.read_bytes()==metadata[p]:
                    atomic_bytes(p,snapshots[p])
            if path.read_bytes()==proposed:
                atomic_bytes(path,before)
            output.unlink(missing_ok=True);record_path.unlink(missing_ok=True)
            raise
        return {'status':'saved','revision':revision(proposed),'image':relative}
