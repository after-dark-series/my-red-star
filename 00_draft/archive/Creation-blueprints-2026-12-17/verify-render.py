from pathlib import Path
import hashlib,io,json,re
from PIL import Image,ImageChops
from render import xml,creation
from render.edit import render_signature
from orchestrator.composition import render_preview
root=Path.cwd();archive=root/'00_draft/archive/Creation-blueprints-2026-12-17';records=[]
for p in (root/'02_pages').glob('page*.xml'):
 before=(archive/p.name).read_bytes();after=p.read_bytes();doc=xml.parse(after)
 assert render_signature(xml.parse(before))==render_signature(doc),p
 assert re.findall(rb'<snapshot\b[^>]*?(?:/>|>.*?</snapshot>)',before,re.S)==re.findall(rb'<snapshot\b[^>]*?(?:/>|>.*?</snapshot>)',after,re.S),p
 for node in [*doc.findall('windows/window'),*doc.findall('render/layer')]:assert creation.read(node) is not None
for n in [1,9,10,29,32]:
 p=root/f'02_pages/page{n}.xml';before=(archive/p.name).read_bytes();after=p.read_bytes()
 a=Image.open(io.BytesIO(render_preview(root,p,before))).convert('RGBA');b=Image.open(io.BytesIO(render_preview(root,p,after))).convert('RGBA')
 assert a.size==b.size and a.tobytes()==b.tobytes(),n
 records.append(dict(page=n,rgba_exact=True,sha256=hashlib.sha256(b.tobytes()).hexdigest(),size=b.size));print('RGBA exact',n,flush=True)
(archive/'render-verification.json').write_text(json.dumps(dict(all_29_painted_structures_exact=True,all_29_snapshots_raw_exact=True,all_units_have_creation=True,full_rgba=records),indent=2)+'\n')
