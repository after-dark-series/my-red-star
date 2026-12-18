"""XML print policy and hash-bound raster measurements; placement is never cached."""
from __future__ import annotations
import math
from pathlib import PurePosixPath
import re
import xml.etree.ElementTree as ET

PAIRS = {'output_px': ('width', 'height'), 'returned_px': ('returnedWidth', 'returnedHeight'),
         'samples_per_output_pixel': ('samplesX', 'samplesY'), 'api_canvas': ('apiWidth', 'apiHeight')}
SCALARS = {'path': 'image', 'operation': 'operation', 'evidence': 'evidence', 'parent_sha256': 'parentSha256'}
ATTRS = {'sha256', *SCALARS.values(), *(a for pair in PAIRS.values() for a in pair),
         'sourceX0', 'sourceY0', 'sourceX1', 'sourceY1'}


def _positive(value, label, integer=False):
    number = float(value)
    if not math.isfinite(number) or number <= 0 or (integer and not number.is_integer()):
        raise ValueError(f'{label} must be positive' + (' integer' if integer else ''))
    return int(number) if integer else number


def read_asset(node):
    if node.tag != 'asset' or len(node) or set(node.attrib)-ATTRS:
        raise ValueError('Invalid print-quality asset attributes/children')
    for key in ('image','sha256','width','height','samplesX','samplesY','evidence','operation'):
        if key not in node.attrib:
            raise ValueError(f'printQuality asset requires {key}')
    image = PurePosixPath(node.get('image'))
    if not image.parts or image.is_absolute() or '..' in image.parts or image.parts[0] not in ('03_composition','04_objects','05_masks') or image.suffix != '.png':
        raise ValueError('printQuality asset image must be a canonical PNG path')
    for key in ('sha256','parentSha256'):
        if node.get(key) is not None and not re.fullmatch('[0-9a-f]{64}',node.get(key)):
            raise ValueError(f'Invalid printQuality {key}')
    record = {name: node.get(attr) for name,attr in SCALARS.items() if node.get(attr) is not None}
    for name, attrs in PAIRS.items():
        if any(node.get(attr) is not None for attr in attrs):
            if not all(node.get(attr) is not None for attr in attrs):
                raise ValueError(f'Incomplete printQuality {name}')
            record[name] = [_positive(node.get(a),a,integer=name!='samples_per_output_pixel') for a in attrs]
    if any(v>1 for v in record['samples_per_output_pixel']):
        raise ValueError('Sample density cannot exceed one; interpolation cannot add source samples')
    box = ['sourceX0','sourceY0','sourceX1','sourceY1']
    if any(node.get(k) is not None for k in box):
        if not all(node.get(k) is not None for k in box): raise ValueError('Incomplete source box')
        values = [float(node.get(k)) for k in box]
        if any(not math.isfinite(v) or v<0 for v in values) or values[2]<=values[0] or values[3]<=values[1]:
            raise ValueError('Invalid source box')
        record['source_box'] = values
    if record['operation'] not in ('observed','fit','pad','registered-extraction','alpha-mask','color-normalization'):
        raise ValueError('Unsupported raster sampling operation')
    return record


def asset_node(digest, record):
    node = ET.Element('asset',sha256=digest)
    for name, attr in SCALARS.items():
        if name in record: node.set(attr,str(record[name]))
    for name, attrs in PAIRS.items():
        if name in record:
            for attr,value in zip(attrs,record[name]): node.set(attr,format(value,'.15g'))
    for attr,value in zip(('sourceX0','sourceY0','sourceX1','sourceY1'),record.get('source_box',[])):
        node.set(attr,str(value))
    read_asset(node)
    return node


def read_policy(page):
    nodes=page.findall('printQuality')
    if len(nodes)>1: raise ValueError('Duplicate printQuality')
    if not nodes: return {'minimum':300.,'reserve':600.,'generation':600.,'enforce_on_commit':False,'assets':{},'declared':False}
    node=nodes[0]
    if set(node.attrib)-{'minimumPpi','reservePpi','generationPpi','enforceOnCommit'}: raise ValueError('Unknown printQuality attribute')
    minimum=_positive(node.get('minimumPpi','300'),'minimumPpi')
    if minimum < 300: raise ValueError('minimumPpi must be at least 300')
    reserve=_positive(node.get('reservePpi',str(minimum)),'reservePpi')
    if reserve<minimum: raise ValueError('reservePpi cannot be below minimumPpi')
    generation=_positive(node.get('generationPpi','600'),'generationPpi')
    if generation<600: raise ValueError('generationPpi must be at least 600')
    enforce=node.get('enforceOnCommit','false')
    if enforce not in ('true','false'): raise ValueError('enforceOnCommit must be true or false')
    assets={}
    for child in node:
        record=read_asset(child);path=record['path']
        if path in assets: raise ValueError(f'Duplicate printQuality image: {path}')
        assets[path]=(child.get('sha256'),record)
    return {'minimum':minimum,'reserve':reserve,'generation':generation,'enforce_on_commit':enforce=='true','assets':assets,'declared':True}


def update_page(page, root, *, registry=None, only=None):
    """Measure actual files into XML; never infer native history for older assets.

    This explicit registration does not modify any image or rendered placement.
    Audits only read: changing a PNG behind an existing record is a test failure.
    """
    from .resolution import read_registry, sampling
    registry=read_registry(root) if registry is None else registry
    policy=read_policy(page)
    block=page.find('printQuality')
    if block is None:
        block=ET.Element('printQuality',minimumPpi='300',reservePpi='600',generationPpi='600')
        page.insert(0,block)
    paths={l.get('image') for l in page.findall('render/layer') if l.get('image')}
    if only: paths=set(only)
    for path in sorted(paths):
        from .assets import resolve
        if not resolve(root, path).is_file(): continue
        measured=sampling(root,root/path,registry)
        previous=policy['assets'].get(path)
        record=registry.get(measured['sha256'])
        if previous and previous[0]==measured['sha256'] and previous[1]['output_px']==measured['native_px']:
            if record is None or (previous[1]['operation']==record['operation'] and previous[1]['samples_per_output_pixel']==record['samples_per_output_pixel']):
                continue
        if record is None:
            record={'path':path,'output_px':measured['native_px'],
                    'samples_per_output_pixel':[1.,1.], 'operation':'observed',
                    'evidence':'current-file-grid; historical-resampling-unknown'}
        else:
            record=dict(record,path=path)
        if previous:
            old=next(n for n in block if n.get('image')==path);block.remove(old)
        block.append(asset_node(measured['sha256'],record))
    return block
