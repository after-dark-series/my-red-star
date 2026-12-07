from pathlib import Path
from copy import deepcopy
import hashlib, json, re, shutil, sys, xml.etree.ElementTree as ET
from PIL import Image, ImageChops

root = Path('/Users/landrisek/workspace/my-red-star')
sys.path.insert(0, str(root))
from render import xml
from render.edit import signature, save_page, validate_page_change
from render.quality import update_page
from render.resolution import _store_record, audit_page
from render.composition_snapshot import record
from render.coverage import audit_frames
from orchestrator.proof_cache import page_proof
from orchestrator.composition_variants import catalog, authored_source
from orchestrator import openai_usage

evidence = Path(__file__).parent
erel = evidence.relative_to(root).as_posix()
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(name, value): (evidence/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')
request = json.loads((evidence/'request05.json').read_text())
original = Path('/Users/landrisek/.codex/generated_images/01a24671-bda3-7893-9057-8eeb58905716/exec-c63c2a2c-7719-4d93-81bb-39c251815a2d.png')
dest = root/request['planned_output']
if dest.exists(): assert dest.read_bytes() == original.read_bytes()
else: shutil.copyfile(original, dest)
with Image.open(dest) as im: size, mode = list(im.size), im.mode
assert size == [1536, 1024]
assert len(request['actual_inputs']) == 4
for item in request['actual_inputs']: assert sha(root/item['path']) == item['sha256']
prompt = root/request['actual_prompt']
assert sha(prompt) == request['prompt_sha256']
creation = {
    'date':'2026-12-05', 'status':'native-whole05-proposal-awaiting-author-review',
    'actual_builtin_calls':1, 'actual_direct_input_uses':4,
    'actual_inputs':request['actual_inputs'], 'actual_prompt':request['actual_prompt'],
    'prompt_sha256':sha(prompt), 'native_output':dest.relative_to(root).as_posix(),
    'native_original':str(original), 'native_sha256':sha(dest), 'native_size':size, 'mode':mode,
    'native_byteexact_copy':True, 'previous_person_scene_candidate_input':False,
    'previous_environment_or_garment_prop_image_input':False,
    'native_retouch_resize_alpha_repair':False, 'usage_recorded':True,
    'author_approved_exact_new_pixels':False, 'global_canon_promoted':False,
    'production_print_approved':False,
}
if not (evidence/'creation05.json').exists():
    openai_usage.add(root, '2026-12', {'calls':1, 'prompt_bytes':prompt.stat().st_size,
        'input_images':4, 'image_bytes':sum((root/i['path']).stat().st_size for i in request['actual_inputs'])})
    write('creation05.json', creation)
else: assert json.loads((evidence/'creation05.json').read_text()) == creation
_store_record(root, dest, {'path':dest.relative_to(root).as_posix(), 'output_px':size,
    'returned_px':size, 'operation':'observed', 'samples_per_output_pixel':[1,1],
    'evidence':erel+'/creation05.json actual native whole output unchanged.'})

write('visual-review05.json', {
    'review':'manual-native-whole-image',
    'Adela_navel_count':1, 'Daniel_face':'Closer to directly supplied D15 native head: substantial lower face/chin/nose, square glasses, modest eyes. Exact apparent likeness/age awaits author review; no canon change.',
    'contact':'Daniel crown/back of head at Adela near-side upper abdomen, below black top; her separate navel visible to image-right. His shoulders/back rest on ground.',
    'Adela_torso':'Continuous shoulder/ribcage/abdomen/pelvis into two raised thighs; one navel at approx [759,442].',
    'Adela_legs':'Two raised knees approx [1138,89] and [1230,100], descending own shins to staggered grounded bare feet. Projected femurs, shins and hip connections coherent; hidden joints not calibrated.',
    'Daniel_proportions':'Comparable head size to Adela at near foreground, fuller adult lower face, shoulders/neck coherent, one bent leg and one extended foreground leg. Extended foreground leg exits lower native canvas; not claimed full uncropped figures.',
    'hands':'Daniel own two hands on one book; Adela both hands returned gently at his hair, rather than one hand beside hip. No wrist inversion visible.',
    'style':'Whole coherent pen drawing with hop rows/baskets and lightly textured light paper; broader background than sparse text requested. No local raster retouch.',
    'uncertainty':'Manual visual comparison and approximate landmarks, no calibrated physiological or exact pixel/author approval.',
    'not_used_as_next_MODEL_input':True,
})

page = root/'02_pages/page16.xml'
before = page.read_bytes()
assert before == (evidence/'before-page16.xml').read_bytes(), 'Concurrent target page update: reload before writing.'
doc = xml.parse(before)
old_nodes = {n.get('key'):signature(n) for n in doc.findall('render/layer')}
old_snaps = re.findall(rb'<snapshot\b.*?</snapshot>', before, re.S)
live_before, dpi = page_proof(root, page, before)
before_source = authored_source(doc, 'P16W5')
panel = doc.find("windows/window[@id='P16W5']")
key = 'P16W5-reading-D15-face-one-navel-proposal05'
rel = dest.relative_to(root).as_posix()
render = doc.find('render')
assert not any(n.get('key') == key for n in render)
node = ET.Element('layer', key=key, id=key, window='P16W5', image=rel, x='908',
    y=str(1651+(505-1024*758/1536)/2), scale=str(758/1536), anchor='top_left',
    kind='panel', disabled='true', layersDisabled='true', compositionRole='foglar',
    label='Návrh05 — jediný pupík, Danielova kanonická tvář a čtení na břiše')
ET.SubElement(node, 'clip', x0='908', y0='1651', x1='1666', y1='2156')
ET.SubElement(node, 'nativeSize', width='1536', height='1024')
frame = next(n for n in render if n.get('key') == 'P16W5-rest-frame')
render.insert(list(render).index(frame), node)
frozen_panel = ET.Element('window', id='P16W5', version='1')
frozen_panel.append(deepcopy(panel.find('geometry')))
ET.SubElement(frozen_panel, 'description').text = prompt.read_text()
scene = ET.SubElement(frozen_panel, 'scene')
for index, item in enumerate(request['actual_inputs'], 1):
    ET.SubElement(scene, 'object', id=f'actual-input-{index}', source='/my-red-star/'+item['path'], type='reference')
ET.SubElement(frozen_panel, 'generation', output='/my-red-star/'+rel)
frozen = xml.window_manifest(frozen_panel)['P16W5']
record(root, doc, 'P16W5', dest, frozen)
update_page(doc, root, only=[rel])
proposed = xml.serialize(doc).encode()
assert all(raw in proposed for raw in old_snaps), 'Old frozen RAW changed'
assert all(signature(next(n for n in doc.findall('render/layer') if n.get('key') == k)) == value for k,value in old_nodes.items())
assert authored_source(doc,'P16W5') == before_source
live_after, _ = page_proof(root, page, proposed)
assert ImageChops.difference(live_before.convert('RGBA'), live_after.convert('RGBA')).getbbox() is None
validate_page_change(root,page,proposed,before=before)
save_page(root,page,proposed,before=before)
(evidence/'page16-proposal05-OFF.xml').write_bytes(proposed)

stage = deepcopy(doc)
stage.find("windows/window[@id='P16W5']").set('renderMode','composition')
for layer in stage.findall('render/layer'):
    if layer.get('window') == 'P16W5' and layer.get('key') != 'P16W5-rest-frame':
        layer.set('disabled', 'false' if layer.get('key') == key else 'true')
staged = xml.serialize(stage).encode()
validate_page_change(root,page,staged,before=proposed)
frame_audit = audit_frames(root,page,documents={page:staged},required_windows=('P16W5',))
proof,_ = page_proof(root,page,staged)
out = root/'exports/P16W5-Adela-Daniel-reading/P16W5-one-navel-D15-face-proposal05.png'
out.parent.mkdir(parents=True,exist_ok=True)
proof.crop((892,1635,1682,2172)).save(out)
(evidence/'page16-staged-proposal05.xml').write_bytes(staged)
write('placement05.json', {
    'window':'P16W5','key':key,'image':rel,'x':908,'y':float(node.get('y')),'scale':758/1536,
    'clip':[908,1651,1666,2156],'disabled':True,'layersDisabled':True,
    'live_RGBA_unchanged':True,'all_old_rendernodes_exact':True,'all_old_frozen_RAW_exact':True,
    'old_snapshot_count':len(old_snaps),'new_actual_MODEL_snapshots':1,
    'actual_MODEL_snapshot_inputs':4,'new_LOCAL_snapshots':0,'native_sampling_ppi':300/(758/1536),
    'framed_preview':out.relative_to(root).as_posix(),
})
write('frame-audit05.json', frame_audit)
write('quality-audit05.json', audit_page(root,page,documents={page:staged}))
assert any(not item['active'] and item['image']==rel for g in catalog(root,doc,'P16W5') for item in g['items'])
print(json.dumps({'native':rel,'sha256':sha(dest),'size':size,'mode':mode,'OFF_card':key,'preview':out.relative_to(root).as_posix(),'live_RGBA_exact':True},ensure_ascii=False))
