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
request = json.loads((evidence/'request06.json').read_text())
original = Path('/Users/landrisek/.codex/generated_images/01a24671-bda3-7893-9057-8eeb58905716/exec-92fe868c-5bad-4737-a1b8-8a74859f3055.png')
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
    'date':'2026-12-05', 'status':'native-whole06-fuller-thighs-proposal-awaiting-author-review',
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
if not (evidence/'creation06.json').exists():
    openai_usage.add(root, '2026-12', {'calls':1, 'prompt_bytes':prompt.stat().st_size,
        'input_images':4, 'image_bytes':sum((root/i['path']).stat().st_size for i in request['actual_inputs'])})
    write('creation06.json', creation)
else: assert json.loads((evidence/'creation06.json').read_text()) == creation
_store_record(root, dest, {'path':dest.relative_to(root).as_posix(), 'output_px':size,
    'returned_px':size, 'operation':'observed', 'samples_per_output_pixel':[1,1],
    'evidence':erel+'/creation06.json actual native whole output unchanged.'})

write('visual-review06.json', {'review': 'manual-native-whole-image', 'requested_layout': 'First of latest two = side-by-side04, recreated from TEXT plus original canons; no04 image supplied.', 'Adela_thighs': 'Near thigh has visibly fuller broad upper/middle contours tapering to normal knee; far thigh coherent behind it. Femur lengths, ordinary shins/feet and connected pelvis maintained. Stronger foreground perspective than04 makes exact isolated width comparison uncertain.', 'Adela_joint_landmarks_approx_native': {'near_hip': [480, 868], 'near_knee': [794, 514], 'near_ankle': [921, 928], 'far_hip': 'partly occluded', 'far_knee': [859, 466], 'far_ankle': [1044, 864]}, 'Adela_navel_count': 1, 'hands': 'Exactly two own arms/hands each. Adela one relaxed hand strokes Daniel hair, other rests beside her near hip; no inverted wrist visible. Daniel two hands hold one open book.', 'contact': 'Author-preferred nearly parallel bodies/heads supported on folded clothes, not claimed head-on-belly. Previous internal contact concern superseded by author layout choice.', 'Daniel_face': 'Same native D15 own face supplied directly; fuller lower face/chin/nose, modest eyes and square glasses. Exactly18, exact new likeness awaiting author review.', 'figure_scale': 'Near Adela somewhat larger by foreground perspective; heads and joint chains coherent, both sets of feet fit native canvas. No standardized head-count test for reclined/foreshortened people.', 'style': 'Coherent pen whole with hop-row background, broad quiet skin areas; native unchanged.', 'uncertainty': 'Manual visual QA and approximate landmarks, not calibrated physiology or author exact-pixel approval.'})

page = root/'02_pages/page16.xml'
before = page.read_bytes()
assert before == (evidence/'before-page16.xml').read_bytes(), 'Concurrent target page update: reload before writing.'
doc = xml.parse(before)
old_nodes = {n.get('key'):signature(n) for n in doc.findall('render/layer')}
old_snaps = re.findall(rb'<snapshot\b.*?</snapshot>', before, re.S)
live_before, dpi = page_proof(root, page, before)
before_source = authored_source(doc, 'P16W5')
panel = doc.find("windows/window[@id='P16W5']")
key = 'P16W5-reading-first-layout-fuller-thighs-proposal06'
rel = dest.relative_to(root).as_posix()
render = doc.find('render')
assert not any(n.get('key') == key for n in render)
node = ET.Element('layer', key=key, id=key, window='P16W5', image=rel, x='908',
    y=str(1651+(505-1024*758/1536)/2), scale=str(758/1536), anchor='top_left',
    kind='panel', disabled='true', layersDisabled='true', compositionRole='foglar',
    label='Návrh06 — první poloha vedle sebe, plnější stehna Adély')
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
(evidence/'page16-proposal06-OFF.xml').write_bytes(proposed)

stage = deepcopy(doc)
stage.find("windows/window[@id='P16W5']").set('renderMode','composition')
for layer in stage.findall('render/layer'):
    if layer.get('window') == 'P16W5' and layer.get('key') != 'P16W5-rest-frame':
        layer.set('disabled', 'false' if layer.get('key') == key else 'true')
staged = xml.serialize(stage).encode()
validate_page_change(root,page,staged,before=proposed)
frame_audit = audit_frames(root,page,documents={page:staged},required_windows=('P16W5',))
proof,_ = page_proof(root,page,staged)
out = root/'exports/P16W5-Adela-Daniel-reading/P16W5-first-layout-fuller-thighs-proposal06.png'
out.parent.mkdir(parents=True,exist_ok=True)
proof.crop((892,1635,1682,2172)).save(out)
(evidence/'page16-staged-proposal06.xml').write_bytes(staged)
write('placement06.json', {
    'window':'P16W5','key':key,'image':rel,'x':908,'y':float(node.get('y')),'scale':758/1536,
    'clip':[908,1651,1666,2156],'disabled':True,'layersDisabled':True,
    'live_RGBA_unchanged':True,'all_old_rendernodes_exact':True,'all_old_frozen_RAW_exact':True,
    'old_snapshot_count':len(old_snaps),'new_actual_MODEL_snapshots':1,
    'actual_MODEL_snapshot_inputs':4,'new_LOCAL_snapshots':0,'native_sampling_ppi':300/(758/1536),
    'framed_preview':out.relative_to(root).as_posix(),
})
write('frame-audit06.json', frame_audit)
write('quality-audit06.json', audit_page(root,page,documents={page:staged}))
assert any(not item['active'] and item['image']==rel for g in catalog(root,doc,'P16W5') for item in g['items'])
print(json.dumps({'native':rel,'sha256':sha(dest),'size':size,'mode':mode,'OFF_card':key,'preview':out.relative_to(root).as_posix(),'live_RGBA_exact':True},ensure_ascii=False))
