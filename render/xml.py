"""Declarative comic documents. No XML content is ever executed as Python.

Page XML owns story, window generation instructions and ordered raster layers.
Version 1 external window/paint documents remain readable for legacy imports.
The legacy manifest dictionary is an internal adapter for the image pipeline.
"""
from __future__ import annotations
import copy
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET


def default_source(root):
    """Canonical page directory, with compatibility for legacy workspaces."""
    return '02_pages' if any((Path(root) / '02_pages').glob('page[0-9]*.xml')) else 'render'


def page_source(root, page):
    """Resolve a page without depending on the shared runtime's directory."""
    root = Path(root)
    for name in (f'02_pages/page{page}.xml', f'render/page{page}.xml'):
        if (root / name).is_file():
            return root / name
    legacy = root / f'render/page{page}.py'
    return legacy if legacy.is_file() else root / f'02_pages/page{page}.xml'


def parse(data):
    if isinstance(data, bytes):
        data = data.decode('utf-8-sig')
    if '\x00' in data or '<!DOCTYPE' in data.upper() or '<!ENTITY' in data.upper():
        raise ValueError('XML DTDs and entities are not supported')
    return ET.fromstring(data)


def read(path): return parse(Path(path).read_bytes())


def serialize(element):
    element = copy.deepcopy(element)
    ET.indent(element, space='  ')
    return ET.tostring(element, encoding='unicode', xml_declaration=True) + '\n'


def serialize_preserving_snapshots(element, before, *, allow_new=False):
    """Edit live authoring data without reformatting immutable creation records."""
    raw = before.decode('utf-8') if isinstance(before, bytes) else before
    pattern = r'<snapshot\b[^>]*?(?:/>|>.*?</snapshot>)'
    originals = re.findall(pattern, raw, re.S)
    current = list(element.iter('snapshot'))
    if not allow_new and len(originals) != len(current):
        raise ValueError('Authoring metadata cannot add or remove creation snapshots.')
    if allow_new:
        from .edit import signature
        remaining = list(zip([signature(parse(raw)) for raw in originals], originals))
        replacements = []
        for node in current:
            key = signature(node)
            if remaining and remaining[0][0] == key:
                replacements.append(remaining.pop(0)[1])
            else:
                replacements.append(None)
        if remaining:
            raise ValueError('Existing creation snapshots cannot be removed or changed.')
        rendered = serialize(element)
        values = iter(replacements)
        def replace_new(match):
            original = next(values)
            return match.group(0) if original is None else original
        return re.sub(pattern, replace_new, rendered, flags=re.S)
    for original, node in zip(originals, current):
        from .edit import signature
        if signature(parse(original)) != signature(node):
            raise ValueError('Authoring metadata cannot alter a creation snapshot.')
    rendered = serialize(element)
    replacements = iter(originals)
    return re.sub(pattern, lambda _: next(replacements), rendered, flags=re.S)


def confined(root, value):
    root = Path(root).resolve()
    p = Path(value)
    if p.is_absolute() or '..' in p.parts:
        raise ValueError(f'Expected repository-relative path: {value}')
    result = (root / p).resolve()
    if not result.is_relative_to(root): raise ValueError(f'Path escapes repository: {value}')
    return result


def number(value):
    try:
        result = float(value) if any(c in value.lower() for c in '.e') else int(value)
    except (ValueError, AttributeError): raise ValueError(f'Invalid XML number: {value!r}')
    if not math.isfinite(result): raise ValueError('XML numbers must be finite')
    return result


def boolean(value):
    if value not in ('true', 'false'): raise ValueError(f'Invalid XML boolean: {value}')
    return value == 'true'


def text(value):
    if isinstance(value, bool): return str(value).lower()
    return str(value)


def check(node, attributes=(), children=()):
    unknown = set(node.attrib) - set(attributes)
    tags = {x.tag for x in node} - set(children)
    if unknown or tags: raise ValueError(f'Unknown XML fields on {node.tag}: {unknown | tags}')


def unique(node, tag):
    values = node.findall(tag)
    if len(values) > 1: raise ValueError(f'Duplicate {tag} in {node.tag}')
    return values[0] if values else None


# XML spelling -> internal image-pipeline spelling. Values remain human text.
CAMERA = {'view':'View', 'position':'Position', 'lookingToward':'LookingToward',
          'framing':'Framing', 'perspective':'Perspective', 'horizon':'Horizon',
          'pitchDownDegrees':'PitchDownDegrees', 'rollDegrees':'RollDegrees'}
ORIENTATION = {'torso':'Torso', 'head':'Head', 'shoulders':'Shoulders', 'movement':'Movement'}
GAZE = {'target':'Target', 'targetPart':'TargetPart', 'direction':'Direction'}
CONTACT = {'part':'Part', 'target':'Target', 'targetPart':'TargetPart', 'type':'Type'}
BOX = {'x':'X', 'y':'Y', 'width':'Width', 'height':'Height'}
STATUSES = {'planned', 'generated', 'approved', 'not-needed'}


def check_status(node):
    if node.get('status') is not None and node.get('status') not in STATUSES:
        raise ValueError(f'Invalid workflow status on {node.tag}: {node.get("status")}')


def attributes(node, mapping, numeric=()):
    check(node, mapping)
    return {mapping[k]: number(v) if k in numeric else v for k,v in node.attrib.items()}


def add_attributes(parent, tag, values, mapping):
    reverse = {v:k for k,v in mapping.items()}
    unknown = set(values) - set(reverse)
    if unknown: raise ValueError(f'Unmapped {tag} fields: {unknown}')
    return ET.SubElement(parent, tag, {reverse[k]:text(v) for k,v in values.items()})


def read_geometry(node):
    check(node, ['type','part','anchor','clipFeatherPx'], ['position','size','clip','clipPolygon'])
    result = { {'type':'Type','part':'Part','anchor':'Anchor','clipFeatherPx':'ClipFeatherPx'}[k]:
               number(v) if k == 'clipFeatherPx' else v for k,v in node.attrib.items() }
    for tag, mapping in [('position',{'x':'X','y':'Y'}),('size',{'width':'Width','height':'Height'})]:
        child = unique(node,tag)
        if child is not None: result[tag.title()] = attributes(child,mapping,mapping)
    clip = unique(node,'clip')
    if clip is not None:
        check(clip,['x0','y0','x1','y1']); result['Clip'] = [number(clip.attrib[k]) for k in ['x0','y0','x1','y1']]
    poly = unique(node,'clipPolygon')
    if poly is not None:
        check(poly,[],['point']); result['ClipPolygon'] = []
        for pt in poly:
            check(pt,['x','y']); result['ClipPolygon'].append([number(pt.attrib[k]) for k in ['x','y']])
    return result


def write_geometry(parent, values):
    node=ET.SubElement(parent,'geometry')
    for k,v in values.items():
        if k in ('Type','Part','Anchor','ClipFeatherPx'): node.set(k[0].lower()+k[1:],text(v))
        elif k == 'Position': add_attributes(node,'position',v,{'x':'X','y':'Y'})
        elif k == 'Size': add_attributes(node,'size',v,{'width':'Width','height':'Height'})
        elif k == 'Clip': ET.SubElement(node,'clip',dict(zip(['x0','y0','x1','y1'],map(text,v))))
        elif k == 'ClipPolygon':
            poly=ET.SubElement(node,'clipPolygon')
            for x,y in v: ET.SubElement(poly,'point',x=text(x),y=text(y))
        else: raise ValueError(f'Unknown geometry: {k}')


def window_manifest(node):
    check(node,['id','version','renderMode','protected'],['geometry','description','camera','scene','generation','render','notes','creation','protection'])
    from .protection import manifest as protection_manifest
    protection_manifest(node)
    if node.tag != 'window' or node.get('version') != '1': raise ValueError('Expected window XML version 1')
    if node.get('renderMode') not in (None, 'composition', 'layers'):
        raise ValueError('Window renderMode must be composition or layers')
    result={}
    from .creation import read as read_creation
    creation=read_creation(node)
    if creation is not None:
        result['Creation']=creation
        result['Description']=creation['draft']
    description=unique(node,'description')
    if description is not None:
        check(description)
        if not (description.text or '').strip():raise ValueError('Popis okna nesmí být prázdný.')
        if creation is None:result['Description']=description.text
    geo=unique(node,'geometry')
    if geo is not None: result['Window']=read_geometry(geo)
    camera=unique(node,'camera')
    if camera is not None: result['Camera']=attributes(camera,CAMERA,['pitchDownDegrees','rollDegrees'])
    scene=unique(node,'scene')
    if scene is not None:
        check(scene,[],['object']); result['Objects']=[]
        for obj in scene:
            check(obj,['id','source','type','disabled'],['box','description','appearance','crop','orientation','gaze','contacts'])
            value={ {'id':'Name','source':'Source','type':'Type','disabled':'Disabled'}[k]:
                    boolean(v) if k == 'disabled' else v for k,v in obj.attrib.items() }
            for tag in ('description','appearance','crop'):
                child=unique(obj,tag)
                if child is not None: check(child); value[tag.title()]=child.text or ''
            box=unique(obj,'box')
            if box is not None: value['Box']=attributes(box,BOX,BOX)
            for tag,mapping in [('orientation',ORIENTATION),('gaze',GAZE)]:
                child=unique(obj,tag)
                if child is not None: value[tag.title()]=attributes(child,mapping)
            contacts=unique(obj,'contacts')
            if contacts is not None:
                check(contacts,[],['contact']); value['Contacts']=[attributes(c,CONTACT) for c in contacts]
            result['Objects'].append(value)
    generation=unique(node,'generation')
    if generation is not None:
        check(generation,['output'],['composition','decomposition','bubbles','labels','sound'])
        if 'output' in generation.attrib: result['Output']=generation.get('output')
        composition=unique(generation,'composition')
        if composition is not None:
            check(composition,['status'],['instruction','selected','reference','snapshot']); check_status(composition); result['Composition']=[]
            from .composition_snapshot import read as read_snapshot
            snapshots = [read_snapshot(n, node.get('id')) for n in composition.findall('snapshot')]
            identities = [(n['Source'], n['Sha256']) for n in snapshots]
            if len(identities) != len(set(identities)):
                raise ValueError('Duplicitní snapshot kompozice a jejího SHA-256.')
            if snapshots:
                result['CompositionSnapshots'] = snapshots
            references = []
            for ref in composition.findall('reference'):
                check(ref, ['source'])
                source = ref.get('source', '')
                path = Path(source.removeprefix('/my-red-star/'))
                if (not source.startswith(('/my-red-star/04_objects/', '/my-red-star/cache/creation-inputs/')) or path.suffix.lower() != '.png'
                        or '..' in path.parts or source in references):
                    raise ValueError('Reference kompozice musí být jedinečný PNG v Objects.')
                references.append(source)
            if references:
                result['References'] = references
            seen_styles = set()
            for selected in composition.findall('selected'):
                check(selected, ['style','source'])
                if set(selected.attrib) != {'style','source'}:
                    raise ValueError('Vybraná verze kompozice vyžaduje style a source.')
                from .composition import validate_style, path_style
                style = validate_style(selected.get('style'))
                source = selected.get('source')
                if style in seen_styles or not source.startswith('/my-red-star/03_composition/') or path_style(source) != style or '..' in Path(source).parts or not source.endswith('.png'):
                    raise ValueError('Neplatná nebo duplicitní vybraná verze kompozice.')
                seen_styles.add(style)
            for instruction in composition.findall('instruction'):
                check(instruction); result['Composition'].append(instruction.text or '')
        decomposition=unique(generation,'decomposition')
        if decomposition is not None:
            check(decomposition,['canvas','background','status'],['comparison','layer'])
            check_status(decomposition)
            plan={k.title():v for k,v in decomposition.attrib.items() if k!='status'};plan['Layers']=[]
            comp=unique(decomposition,'comparison')
            if comp is not None:
                mapping={'blurRadius':'BlurRadius','pixelTolerance':'PixelTolerance','warnAboveFraction':'WarnAboveFraction'}
                plan['Comparison']=attributes(comp,mapping,mapping)
            for layer in decomposition.findall('layer'):
                check(layer,['id','output','allowEmpty'],['member','instruction'])
                item={ {'id':'Id','output':'Output','allowEmpty':'AllowEmpty'}[k]: boolean(v) if k=='allowEmpty' else v for k,v in layer.attrib.items() }
                item['Members']=[]
                for m in layer.findall('member'): check(m,['ref']);item['Members'].append(m.attrib['ref'])
                ins=unique(layer,'instruction')
                if ins is not None: check(ins);item['Instruction']=ins.text or ''
                plan['Layers'].append(item)
            result['Decomposition']=plan
        for tag,child_tag,mapping in [('bubbles','bubble',{'speaker':'Speaker','tail':'Tail','placement':'Placement'}),('labels','label',{'placement':'Placement'})]:
            group=unique(generation,tag)
            if group is not None:
                check(group,[],[child_tag]); result[tag.title()]=[]
                for child in group:
                    check(child,mapping,['text']);item={mapping[k]:v for k,v in child.attrib.items()}
                    content=unique(child,'text')
                    if content is not None:check(content);item['Text']=content.text or ''
                    result[tag.title()].append(item)
        sound=unique(generation,'sound')
        if sound is not None:
            check(sound,[],['text']); result['Sound']=[]
            for child in sound:check(child);result['Sound'].append(child.text or '')
    if 'Description' in result:
        if (camera is not None or node.find('notes') is not None
                or any(len(obj) for obj in node.findall('scene/object'))
                or node.find('generation/composition/instruction') is not None) and creation is None:
            raise ValueError('Okno s jediným description nesmí obsahovat oddělené pokyny kamery, objektů ani composition/instruction. Uprav celý popis okna.')
        result['Composition']=[result['Description']]
        result.setdefault('Objects',[])
    return {node.attrib['id']:result}


def write_window(identifier, entry):
    node=ET.Element('window',id=identifier,version='1')
    if 'Window' in entry: write_geometry(node,entry['Window'])
    if 'Creation' in entry:
        from .creation import write as write_creation
        write_creation(node,entry['Creation'])
    elif 'Description' in entry:ET.SubElement(node,'description').text=entry['Description']
    if 'Camera' in entry and 'Description' not in entry:add_attributes(node,'camera',entry['Camera'],CAMERA)
    if 'Objects' in entry:
        scene=ET.SubElement(node,'scene')
        for value in entry['Objects']:
            obj=ET.SubElement(scene,'object')
            for k,v in value.items():
                if 'Description' in entry and k not in ('Name','Source','Type','Disabled'):continue
                if k in ('Name','Source','Type','Disabled'):obj.set({'Name':'id','Source':'source','Type':'type','Disabled':'disabled'}[k],text(v))
                elif k=='Box':add_attributes(obj,'box',v,BOX)
                elif k in ('Description','Appearance','Crop'):ET.SubElement(obj,k.lower()).text=v
                elif k in ('Orientation','Gaze'):add_attributes(obj,k.lower(),v,ORIENTATION if k=='Orientation' else GAZE)
                elif k=='Contacts':
                    contacts=ET.SubElement(obj,'contacts')
                    for contact in v:add_attributes(contacts,'contact',contact,CONTACT)
                else:raise ValueError(f'Unknown object field {k}')
    generation=ET.SubElement(node,'generation')
    for k,v in entry.items():
        if k in ('Window','Camera','Objects','Description','Creation'):continue
        if k=='Output':generation.set('output',v)
        elif k=='Composition':
            if 'Description' in entry:continue
            group=generation.find('composition')
            if group is None: group=ET.SubElement(generation,'composition')
            for value in v:ET.SubElement(group,'instruction').text=value
        elif k=='References':
            group=generation.find('composition')
            if group is None: group=ET.SubElement(generation,'composition')
            for source in v: ET.SubElement(group,'reference',source=source)
        elif k=='CompositionSnapshots':
            from .composition_snapshot import write as write_snapshot
            group=generation.find('composition')
            if group is None: group=ET.SubElement(generation,'composition')
            for value in v:write_snapshot(group,identifier,value)
        elif k=='Decomposition':
            group=ET.SubElement(generation,'decomposition')
            for field,value in v.items():
                if field in ('Canvas','Background'):group.set(field.lower(),value)
                elif field=='Comparison':add_attributes(group,'comparison',value,{'blurRadius':'BlurRadius','pixelTolerance':'PixelTolerance','warnAboveFraction':'WarnAboveFraction'})
                elif field=='Layers':
                    for layer in value:
                        out=ET.SubElement(group,'layer')
                        for lk,lv in layer.items():
                            if lk in ('Id','Output','AllowEmpty'):out.set(lk[0].lower()+lk[1:],text(lv))
                            elif lk=='Members':
                                for member in lv:ET.SubElement(out,'member',ref=member)
                            elif lk=='Instruction':ET.SubElement(out,'instruction').text=lv
                            else:raise ValueError(f'Unknown decomposition layer field {lk}')
                else:raise ValueError(f'Unknown decomposition field {field}')
        elif k in ('Bubbles','Labels'):
            group=ET.SubElement(generation,k.lower())
            for value in v:
                out=ET.SubElement(group,'bubble' if k=='Bubbles' else 'label')
                for key,item in value.items():
                    if key=='Text':ET.SubElement(out,'text').text=item
                    elif key in ('Speaker','Tail','Placement'):out.set(key.lower(),item)
                    else:raise ValueError(f'Unknown text field {key}')
        elif k=='Sound':
            group=ET.SubElement(generation,'sound')
            for value in v:ET.SubElement(group,'text').text=value
        else:raise ValueError(f'Unknown manifest field {k}')
    return node


# Only uncommon effect dictionaries use a typed tree, never embedded code or JSON.
def write_value(parent, key, value):
    node=ET.SubElement(parent,'property',name=key)
    kind='null' if value is None else 'bool' if isinstance(value,bool) else 'number' if isinstance(value,(float,int)) else 'text' if isinstance(value,str) else 'list' if isinstance(value,list) else 'map'
    node.set('type',kind)
    if kind=='map':
        for k,v in value.items():write_value(node,k,v)
    elif kind=='list':
        for v in value:write_value(node,'item',v)
    elif kind!='null':node.text=text(value)


def read_value(node):
    check(node,['name','type'],['property']);kind=node.attrib['type']
    if kind=='map':
        keys=[x.attrib['name'] for x in node]
        if len(set(keys))!=len(keys):raise ValueError('Duplicate effect property')
        return {x.attrib['name']:read_value(x) for x in node}
    if kind=='list':return [read_value(x) for x in node]
    if len(node):raise ValueError('Scalar effect cannot contain children')
    if kind=='null':return None
    if kind=='bool':return boolean(node.text or '')
    if kind=='number':return number(node.text or '')
    if kind=='text':return node.text or ''
    raise ValueError(f'Unknown property type {kind}')


RENDER_SCALARS={'rotation':'rotation_deg','opacity':'opacity','brightness':'brightness','flipX':'flip_x','flipY':'flip_y',
 'blendMode':'blend_mode','clipFeather':'clip_feather_px','blur':'gaussian_blur_px',
 'blurUnder':'blur_under_px','description':'description_enabled','kind':'kind','notes':'notes',
 'silhouetteFill':'silhouette_fill','silhouetteAlphaGain':'silhouette_alpha_gain'}


def write_layer(parent, snapshot):
    node=ET.SubElement(parent,'layer',key=snapshot['key'],id=snapshot['id'])
    if snapshot['png'] is not None:node.set('image',snapshot['png'])
    if snapshot['disabled']:node.set('disabled','true')
    m=copy.deepcopy(snapshot['metadata']);m.pop('version',None)
    x,y=m.pop('position');node.set('x',text(x));node.set('y',text(y))
    a=m.pop('anchor')
    if isinstance(a,str):node.set('anchor',a)
    else:node.set('anchorX',text(a[0]));node.set('anchorY',text(a[1]))
    s=m.pop('scale')
    if isinstance(s,list):node.set('scaleX',text(s[0]));node.set('scaleY',text(s[1]))
    else:node.set('scale',text(s))
    for attr,field in RENDER_SCALARS.items():
        if field in m:node.set(attr,text(m.pop(field)))
    clip=m.pop('clip',None)
    if clip is not None:ET.SubElement(node,'clip',dict(zip(['x0','y0','x1','y1'],map(text,clip))))
    regions=m.pop('clip_regions',None)
    if regions is not None:
        out=ET.SubElement(node,'clipRegions')
        for region in regions:ET.SubElement(out,'clip',dict(zip(['x0','y0','x1','y1'],map(text,region))))
    poly=m.pop('clip_polygon',None)
    if poly is not None:
        out=ET.SubElement(node,'clipPolygon')
        for x,y in poly:ET.SubElement(out,'point',x=text(x),y=text(y))
    native=m.pop('native_size',None)
    if native is not None:ET.SubElement(node,'nativeSize',width=text(native[0]),height=text(native[1]))
    nine=m.pop('nine_slice',None)
    if nine is not None:ET.SubElement(node,'nineSlice',dict(zip(['width','height','left','top','right','bottom'],map(text,[*nine['size'],*nine['borders']]))))
    creation=m.pop('creation',None)
    if creation is not None:
        from .creation import write as write_creation
        write_creation(node,creation)
    if m:
        effects=ET.SubElement(node,'effects')
        for k,v in m.items():write_value(effects,k,v)
    return node


def layer_object(node):
    from importlib import import_module
    RenderObject=import_module('render.object').RenderObject
    check(node,{'key','id','window','image','disabled','layersDisabled','group','label','compositionRole','compositionJob','compositionSource','compositionSourceHash','lazuraSourceMode','lazuraSourceHash','lazuraAcceptedSourceHash','lazuraType','x','y','anchor','anchorX','anchorY','scale','scaleX','scaleY',*RENDER_SCALARS},['clip','clipRegions','clipPolygon','nativeSize','nineSlice','effects','text','rule','creation'])
    for name in ('group', 'label'):
        if name in node.attrib and (not node.get(name).strip() or len(node.get(name)) > 120):
            raise ValueError(f'Layer {name} must contain 1–120 characters.')
    source_mode = node.get('lazuraSourceMode')
    source_hash = node.get('lazuraSourceHash')
    accepted_hash = node.get('lazuraAcceptedSourceHash')
    if accepted_hash is not None and (source_mode is None or not re.fullmatch('[a-f0-9]{64}', accepted_hash)):
        raise ValueError('Výslovné použití lazury vyžaduje režim a platný hash přijatého podkladu.')
    if node.get('lazuraType') not in (None, 'soft', 'splattered'):
        raise ValueError('Typ lazury musí být soft nebo splattered.')
    if node.get('lazuraType') is not None and source_mode is None:
        raise ValueError('Typ lazury vyžaduje vazbu lazuraSourceMode.')
    if source_mode is not None or source_hash is not None:
        if source_mode not in ('composition', 'layers') or not re.fullmatch('[a-f0-9]{64}', source_hash or ''):
            raise ValueError('Lazura vyžaduje zdroj composition nebo layers a jeho platný hash.')
        image = Path(node.get('image', ''))
        if (not node.get('window') or not image.as_posix().startswith('03_composition/lazura/')
                or image.suffix != '.png' or not image.stem.endswith('-' + source_mode)):
            raise ValueError('Lazura patří do 03_composition/lazura a název musí končit -composition nebo -layers podle XML.')
        if source_mode == 'composition' and not node.get('compositionSource'):
            raise ValueError('Lazura composition musí odkazovat na zdrojovou kresbu.')
        if source_mode == 'layers' and node.get('compositionSource'):
            raise ValueError('Lazura layers se váže na skladbu vrstev, nikoli na jednu kompozici.')
    if node.get('compositionRole') not in (None, 'foglar', 'lazura-ai', 'lazura-python'):
        raise ValueError('Neplatná složka kompozice.')
    if node.get('compositionJob') is not None and not re.fullmatch('[a-f0-9]{32}', node.get('compositionJob')):
        raise ValueError('Neplatné ID generování složky kompozice.')
    if node.get('compositionSourceHash') is not None and not re.fullmatch('[a-f0-9]{64}', node.get('compositionSourceHash')):
        raise ValueError('Neplatný hash kresby pro lazuru.')
    if node.get('compositionSource') is not None:
        source = Path(node.get('compositionSource'))
        if source.is_absolute() or '..' in source.parts or not source.as_posix().startswith('03_composition/foglar/') or source.suffix != '.png':
            raise ValueError('Lazura musí odkazovat na kanonickou kresbu Foglar.')
    if 'layersDisabled' in node.attrib:
        boolean(node.get('layersDisabled'))
    obj=RenderObject(node.attrib['id'])
    from .creation import read as read_creation
    creation=read_creation(node)
    if creation is not None:obj.set_creation(creation)
    lettering=unique(node,'text')
    if lettering is not None:
        mapping={'font':'font','fontSize':'font_size','fill':'fill','align':'align',
                 'lineSpacing':'line_spacing','letterSpacing':'letter_spacing',
                 'strokeWidth':'stroke_width','strokeFill':'stroke_fill',
                 'inkWear':'ink_wear','inkSeed':'ink_seed'}
        style=attributes(lettering,mapping,['fontSize','lineSpacing','letterSpacing','strokeWidth','inkWear','inkSeed'])
        if 'image' in node.attrib:raise ValueError('Text cannot share a layer with an image')
        obj.set_text(lettering.text or '',**style)
    rule=unique(node,'rule')
    if rule is not None:
        style=attributes(rule,{'width':'width','thickness':'thickness','fill':'fill'},['width','thickness'])
        if 'image' in node.attrib:raise ValueError('Rule cannot share a layer with an image')
        if 'width' not in style:raise ValueError('Rule requires width')
        obj.set_rule(**style)
    if node.get('image'):obj.set_png(node.attrib['image'])
    obj.setDisabled(boolean(node.get('disabled','false')))
    obj.set_position(number(node.get('x','0')),number(node.get('y','0')))
    if 'anchorX' in node.attrib or 'anchorY' in node.attrib:
        if 'anchor' in node.attrib:raise ValueError('Conflicting anchors')
        obj.set_anchor([number(node.attrib['anchorX']),number(node.attrib['anchorY'])])
    else:obj.set_anchor(node.get('anchor','top_left'))
    if 'scaleX' in node.attrib or 'scaleY' in node.attrib:
        if 'scale' in node.attrib:raise ValueError('Conflicting scales')
        obj.set_scale([number(node.attrib['scaleX']),number(node.attrib['scaleY'])])
    else:obj.set_scale(number(node.get('scale','1')))
    setters={'rotation':'set_rotation','opacity':'set_opacity','brightness':'set_brightness','flipX':'set_flip_x','flipY':'set_flip_y','blendMode':'set_blend_mode','clipFeather':'set_clip_feather','blur':'set_blur','blurUnder':'set_blur_under','kind':'set_kind','notes':'set_notes','silhouetteFill':'set_silhouette_fill','silhouetteAlphaGain':'set_silhouette_alpha_gain'}
    for attr in RENDER_SCALARS:
        if attr not in node.attrib:continue
        value=node.attrib[attr]
        if attr=='description':
            if boolean(value):obj.enableDescription()
        else:
            value=boolean(value) if attr in ('flipX','flipY') else value if attr in ('kind','notes','blendMode','silhouetteFill') else number(value)
            getattr(obj,setters[attr])(value)
    if 'silhouetteAlphaGain' in node.attrib and 'silhouetteFill' not in node.attrib:
        raise ValueError('silhouetteAlphaGain requires silhouetteFill')
    clip=unique(node,'clip')
    if clip is not None:check(clip,['x0','y0','x1','y1']);obj.set_clip([number(clip.attrib[k]) for k in ['x0','y0','x1','y1']])
    regions=unique(node,'clipRegions')
    if regions is not None:
        check(regions,[],['clip']);boxes=[]
        for region in regions:
            check(region,['x0','y0','x1','y1'])
            boxes.append([number(region.attrib[k]) for k in ('x0','y0','x1','y1')])
        obj.set_clip_regions(boxes)
    poly=unique(node,'clipPolygon')
    if poly is not None:
        check(poly,[],['point']);points=[]
        for p in poly:check(p,['x','y']);points.append([number(p.attrib[k]) for k in ('x','y')])
        obj.set_clip_polygon(points)
    native=unique(node,'nativeSize')
    if native is not None:check(native,['width','height']);obj.set_native_size(number(native.attrib['width']),number(native.attrib['height']))
    nine=unique(node,'nineSlice')
    if nine is not None:
        check(nine,['width','height','left','top','right','bottom']);obj.set_nine_slice_size(number(nine.attrib['width']),number(nine.attrib['height']),borders=[number(nine.attrib[k]) for k in ('left','top','right','bottom')])
    effects=unique(node,'effects')
    if effects is not None:
        check(effects,[],['property']);props={x.attrib['name']:read_value(x) for x in effects}
        if len(props)!=len(effects):raise ValueError('Duplicate effect property')
        obj.set_properties(**props)
    return obj


def _legacy_page_documents(root,path,overrides=None):
    """Load page and window XML once; overrides are in-memory text, used by Marker."""
    root=Path(root).resolve();path=Path(path).resolve();documents={};overrides=overrides or {}
    def load(p):
        if not p.is_relative_to(root):raise ValueError('XML path escapes repository')
        if p not in documents:documents[p]=parse(overrides[p]) if p in overrides else read(p)
        return documents[p]
    page=load(path);check(page,['id','version','width','height','dpi'],['windows','render','paint','notes'])
    if page.tag!='page' or page.get('version')!='1':raise ValueError('Expected page XML version 1')
    windows={};group=unique(page,'windows')
    if group is not None:
        check(group,[],['window'])
        for ref in group:
            check(ref,['id','src']);identifier=ref.attrib['id']
            if identifier in windows:raise ValueError('Duplicate page window')
            p=confined(root,ref.attrib['src']);win=load(p)
            window_manifest(win)
            if win.get('id')!=identifier:raise ValueError('Window reference ID mismatch')
            windows[identifier]=(p,win)
    layers={}
    for identifier,(p,owner) in [(None,(path,page)),*windows.items()]:
        render=unique(owner,'render')
        if render is None:continue
        check(render,[],['layer'])
        for node in render:
            key=(identifier,node.attrib['key'])
            if key in layers:raise ValueError('Duplicate render layer key')
            layers[key]=(p,node)
    paint=unique(page,'paint');snapshots=[]
    if paint is None:raise ValueError('Page must define paint order')
    check(paint,[],['draw']);used=set()
    for i,draw in enumerate(paint):
        check(draw,['window','layer']);key=(draw.get('window'),draw.attrib['layer'])
        if key not in layers:raise ValueError(f'Unknown paint layer: {key}')
        if key in used:raise ValueError('Use independent layers for repeated paint passes')
        used.add(key);p,node=layers[key];obj=layer_object(node)
        match=re.fullmatch(r'P\d+W(\d+)',key[0] or '')
        snapshots.append({'key':str(i),'window':int(match[1]) if match else None,'object':obj,'path':p,'node':node})
    if used!=set(layers):raise ValueError('Every render layer must appear once in paint order (disabled included)')
    return page,documents,snapshots


def page_windows(page):
    """Validate a unified page and return its embedded windows in document order."""
    check(page, ['id', 'version', 'width', 'height', 'dpi', 'throughPage', 'status'],
          ['story', 'windows', 'render', 'notes', 'printCover', 'printQuality'])
    if page.tag != 'page' or page.get('version') != '2':
        raise ValueError('Expected unified page XML version 2')
    match = re.fullmatch(r'page(0|[1-9][0-9]*)', page.get('id', ''))
    if not match:
        raise ValueError('Page id must be pageN')
    first = int(match[1])
    last = number(page.get('throughPage', str(first)))
    if not isinstance(last, int) or last < first:
        raise ValueError('throughPage must be an integer at or after the first page')
    for field in ('width', 'height'):
        value = number(page.attrib[field])
        if not isinstance(value, int) or value <= 0:
            raise ValueError(f'Page {field} must be a positive integer')
    if number(page.get('dpi', '300')) <= 0:
        raise ValueError('Page dpi must be positive')
    check_status(page)
    from .cover_spec import read_spec
    read_spec(page)
    from .quality import read_policy
    read_policy(page)
    story = unique(page, 'story')
    if story is None:
        raise ValueError('Unified page must contain story')
    check(story, ['format', 'status', 'source', 'sourceHash', 'batch', 'part', 'parts', 'startPage'])
    check_status(story)
    for field in ('sourceHash',):
        if story.get(field) is not None and not re.fullmatch(r'[0-9a-f]{64}', story.get(field)):
            raise ValueError(f'Invalid story {field}')
    for field in ('part', 'parts', 'startPage'):
        if story.get(field) is not None and not re.fullmatch(r'[1-9][0-9]*', story.get(field)):
            raise ValueError(f'Invalid story {field}')
    if story.get('format') != 'markdown':
        raise ValueError('Story format must be markdown')
    group = unique(page, 'windows')
    render = unique(page, 'render')
    if group is None or render is None:
        raise ValueError('Unified page must contain windows and render')
    check(group, ['status', 'sourceHash'], ['window'])
    check_status(group)
    if group.get('sourceHash') is not None and not re.fullmatch(r'[0-9a-f]{64}', group.get('sourceHash')):
        raise ValueError('Invalid windows sourceHash')
    check(render, [], ['layer'])
    for layer in render:
        if 'layersDisabled' in layer.attrib:
            boolean(layer.get('layersDisabled'))
    result = {}
    for window in group:
        identifier = window.get('id', '')
        match = re.fullmatch(r'P(0|[1-9][0-9]*)W([1-9][0-9]*)', identifier)
        if not match or int(match[1]) != first:
            raise ValueError(f'Window {identifier} does not belong to {page.get("id")}')
        if identifier in result:
            raise ValueError(f'Duplicate window: {identifier}')
        if window.find('render') is not None:
            raise ValueError('Unified page layers belong in the page render list')
        window_manifest(window)
        result[identifier] = window
    return result


def manifest_document(node):
    """Internal generation contracts, from a page or a legacy window manifest."""
    if node.tag == 'window':
        return window_manifest(node)
    return {identifier: window_manifest(window)[identifier]
            for identifier, window in page_windows(node).items()}


def page_documents(root, path, overrides=None):
    """Load unified page data; each layer's XML position is its paint position."""
    root, path = Path(root).resolve(), Path(path).resolve()
    if not path.is_relative_to(root):
        raise ValueError('XML path escapes repository')
    overrides = overrides or {}
    page = parse(overrides[path]) if path in overrides else read(path)
    if page.get('version') != '2':
        return _legacy_page_documents(root, path, overrides)
    windows = page_windows(page)
    keys, snapshots = set(), []
    lazura_cache = {}
    for index, node in enumerate(page.find('render')):
        key = node.attrib['key']
        if not key.strip() or key in keys:
            raise ValueError(f'Duplicate or empty render layer key: {key!r}')
        keys.add(key)
        identifier = node.get('window')
        if identifier is not None and identifier not in windows:
            raise ValueError(f'Unknown layer window: {identifier}')
        window = int(identifier.split('W')[1]) if identifier else None
        obj = layer_object(node)
        if node.get('lazuraSourceMode') and not obj.disabled:
            from .lazura_source import compatible
            if not compatible(root, page, node, lazura_cache):
                obj.setDisabled(True)
        if identifier and obj.description_enabled:
            # Bind text to this loaded document, including Marker overrides and
            # custom RENDER_SOURCE, rather than reopening a canonical page path.
            obj._description_manifest = window_manifest(windows[identifier])
            obj._description_path = path
        snapshots.append({'key': str(index), 'window': window, 'object': obj,
                          'path': path, 'node': node})
    return page, {path: page}, snapshots


def page_namespace(root,path):
    page,_,snapshots=page_documents(root,path)
    from .filmstrip import windows
    def draw():
        for item in snapshots:item['object'].render()
    return {'PAGE_SIZE':(number(page.attrib['width']),number(page.attrib['height'])),'DPI':number(page.get('dpi','300')),'FRAME_WINDOWS':windows(page,path),'draw':draw}
