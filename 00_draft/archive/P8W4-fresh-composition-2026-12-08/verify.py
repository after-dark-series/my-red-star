from pathlib import Path
import json,hashlib,xml.etree.ElementTree as ET
from PIL import Image
from render.assets import resolve
R=Path.cwd();TASK='P8W4-fresh-composition-2026-12-08';A=R/'00_draft/archive'/TASK;E=R/'exports'/TASK
def sha(b):return hashlib.sha256(b).hexdigest()
def js(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
import copy,re,collections
from PIL import ImageChops
from render import xml
from render.edit import validate_page_change
from render.resolution import audit_page
from render.coverage import audit_frames
from orchestrator.proof_cache import page_proof
from orchestrator import images
P=R/'02_pages/page8.xml';prior=(A/'before-publication-page8.xml').read_bytes();now=P.read_bytes();doc=xml.parse(now);oldoc=xml.parse(prior);key='P8W4-fresh-seven-person-campfire-whole01';wid='P8W4';q=json.loads((A/'scene-request01.json').read_text());SNAP=rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>';LAYER=rb'<layer\b[^>]*?/>|<layer\b[^>]*>.*?</layer>'
oldsnaps=collections.Counter(m.group() for m in re.finditer(SNAP,prior,re.S));newsnaps=collections.Counter(m.group() for m in re.finditer(SNAP,now,re.S));assert not oldsnaps-newsnaps;assert sum(newsnaps.values())==sum(oldsnaps.values())+2
def layers(data):
 part=data[data.rfind(b'<render'):data.rfind(b'</render>')];return {ET.fromstring(m.group()).get('key'):m.group() for m in re.finditer(LAYER,part,re.S)}
oldlayers=layers(prior);newlayers=layers(now);assert all(newlayers[k]==v for k,v in oldlayers.items());assert set(newlayers)-set(oldlayers)=={key};candidate=doc.find(f"render/layer[@key='{key}']");assert candidate.get('disabled')==candidate.get('layersDisabled')=='true';assert candidate.find('clipPolygon') is None and candidate.find('mask') is None
def meaningful_bytes(node):
 node=copy.deepcopy(node)
 for child in node.iter():
  if child.text is not None and not child.text.strip():child.text=None
  if child.tail is not None and not child.tail.strip():child.tail=None
 return ET.tostring(node)
for ow,w in zip(oldoc.findall('windows/window'),doc.findall('windows/window')):
 if w.get('id')!=wid:assert meaningful_bytes(ow)==meaningful_bytes(w)
 else:
  assert ET.tostring(ow.find('geometry'))==ET.tostring(w.find('geometry'));assert ow.find('generation').get('output')==w.find('generation').get('output');assert [n.attrib for n in ow.findall('generation/composition/selected')]==[n.attrib for n in w.findall('generation/composition/selected')]
for filename in ('girl-creation01.json','scene-creation01.json'):
 rec=json.loads((A/filename).read_text());assert sha(resolve(R,rec['output']).read_bytes())==rec['sha256'];assert sha((R/rec['prompt']).read_text().rstrip().encode())==rec['actual_prompt_sha256']
 for inp in rec['direct_inputs']:assert sha(resolve(R,inp['path']).read_bytes())==inp['sha256']
def dark(pic):
 rr,gg,bb=pic.convert('RGB').split();return ImageChops.lighter(rr,ImageChops.lighter(gg,bb)).point(lambda v:255 if v<=96 else 0)
for filename in ('girl-white-creation02.json','scene-white-creation02.json'):
 rec=json.loads((A/filename).read_text());raw=Image.open(resolve(R,rec['parent'])).convert('RGBA');white=Image.open(resolve(R,rec['output'])).convert('RGBA');assert raw.size==white.size;assert ImageChops.difference(raw.getchannel('A'),white.getchannel('A')).getbbox(alpha_only=False) is None;assert ImageChops.difference(dark(raw),dark(white)).getbbox(alpha_only=False) is None
for filename in ('girl-board04.json','spike-board01.json'):
 rec=json.loads((A/filename).read_text());board=Image.open(resolve(R,rec['output'])).convert('RGBA')
 for parent in rec['parents']:
  pic=Image.open(resolve(R,parent['path'])).convert('RGBA');x,y=parent['xy'];assert ImageChops.difference(board.crop((x,y,x+pic.width,y+pic.height)),pic).getbbox(alpha_only=False) is None
crop=json.loads((A/'girl-original-identity-crop01.json').read_text());assert sha(resolve(R,crop['parent']).read_bytes())==crop['parent_sha256'];assert ImageChops.difference(Image.open(resolve(R,crop['parent'])).convert('RGBA').crop(crop['crop_box']),Image.open(resolve(R,crop['output'])).convert('RGBA')).getbbox(alpha_only=False) is None
head=json.loads((A/'girl-own-head03.json').read_text());assert ImageChops.difference(Image.open(resolve(R,head['parent'])).convert('RGBA').crop(head['crop_box']),Image.open(resolve(R,head['output'])).convert('RGBA')).getbbox(alpha_only=False) is None
geo=json.loads((A/'scene-geometry01.json').read_text());board=Image.open(resolve(R,geo['output'])).convert('RGBA');pen=Image.open(resolve(R,geo['pen_parent'])).convert('RGBA');x,y=geo['pen_xy'];assert ImageChops.difference(board.crop((x,y,x+pen.width,y+pen.height)),pen).getbbox(alpha_only=False) is None
draft=copy.deepcopy(doc)
for n in draft.findall('render/layer'):
 if n.get('window')==wid and not n.get('image','').startswith('04_objects/frames/'):n.set('disabled','false' if n.get('key')==key else 'true');n.set('layersDisabled','false' if n.get('key')==key else 'true')
d=xml.serialize(draft).encode();validate_page_change(R,P,now,before=prior);validate_page_change(R,P,d,before=now);live=page_proof(R,P,now)[0];assert ImageChops.difference(live,page_proof(R,P,prior)[0]).getbbox(alpha_only=False) is None;preview=page_proof(R,P,d)[0];diff=ImageChops.difference(preview,live);box=diff.getbbox(alpha_only=False);assert box and box[0]>=66 and box[1]>=1635 and box[2]<=1682 and box[3]<=2380
assert ImageChops.difference(preview.crop((66,1635,1682,2380)),Image.open(E/'P8W4-fresh-whole-composition-proposal01.png').convert('RGBA')).getbbox(alpha_only=False) is None
active=[n for n in draft.findall('render/layer') if n.get('window')==wid and n.get('disabled')!='true' and not n.get('image','').startswith('04_objects/frames/')];assert len(active)==1 and active[0].get('key')==key
assert not audit_frames(R,P,documents={P:d},required_windows=(wid,));quality=audit_page(R,P,documents={P:d});baseline_quality=audit_page(R,P);js(A/'draft-quality.json',quality);js(A/'baseline-quality.json',baseline_quality);row=next(n for n in quality['layers'] if n['layer']==key);assert row['minimum_effective_ppi']>=300
window=doc.find("windows/window[@id='P8W4']");entry=images.validate_entry(P,wid,xml.window_manifest(window)[wid],root=R,composition_style='foglar');assert any('camp-girl-canon-white-LOCAL02' in n.manifest_path for n in entry.references);prompt=images.build_prompt(entry);assert 'Jedna NOVÁ společná' in prompt
baseline=json.loads((A/'baseline.json').read_text());other=[p for p,digest in baseline['page_sha256'].items() if p!='02_pages/page8.xml' and sha((R/p).read_bytes())!=digest]
js(A/'visual-review.json',dict(status='PASS-assistant-only',fresh_whole_shared_perspective=True,seven_people=True,Spike_alone_plays_one_guitar=True,Daniel_own_glasses_check_shirt_bare_feet_own_hands_lap=True,Petra_intact_skirt_scarf=True,Adela_shorts_left_anklet=True,rear_girl_own_short_bob_dark_tee_skirt_canon=True,no_figure_masks_or_pasted_head_parts=True,no_dialogue=True,new_pixels_author_review_pending=True))
js(A/'verification-final.json',dict(status='COMPLETE-new-rear-girl-canon-and-wholly-fresh-P8W4-proposal',actual_builtin_calls=2,actual_direct_image_uses=7,girl_canon_calls=1,girl_canon_direct_files=2,fresh_whole_scene_calls=1,fresh_whole_scene_direct_files=5,whole_prior_scene_or_current_patchwork_direct_inputs_to_fresh_scene=0,girl_indirect_original06_own_crop_ancestry_documented=True,new_whole_scene_not_cutout_assembly=True,actual_single_scene_raster_in_proposed_window=1,new_bodypart_masks=0,new_head_pastes=0,new_global_main_character_canons=0,new_rear_girl_working_canon='04_objects/camp-girl/foglar/camp-girl-canon-white-LOCAL02.png',all_actual_native_input_SHA_and_board_RGBA_valid=True,white_native_grid_alpha_dark_support_exact=True,all_old_render_RAW_and_live_page_RGBA_exact=True,all_old_frozen_RAW_exact=True,old_frozen_snapshots=sum(oldsnaps.values()),new_actual_creation_snapshots=2,all_other_window_data_exact_except_XML_indentation=True,old_selected_composition_and_native_sources_retained=True,new_candidate_OFF_BOTH=True,activated=False,new_current_plan_and_sources_use_original_canons_and_rear_girl=True,wordless_preserved=True,new_source_effective_ppi=row['minimum_effective_ppi'],draft_window_min300_and_frame_and_guard='PASS',full_draft_print_quality_pass=quality['print_quality_pass'],baseline_print_quality_pass=baseline_quality['print_quality_pass'],whole600reserve_certified=False,exact_new_pixels_author_reviewed=False,production_print_approved=False,other_page_XML_changes_during_task=other,other_pages_written_by_task=False,preview=str((E/'P8W4-fresh-whole-composition-proposal01.png').relative_to(R)),prompt_index='prompts/'+TASK+'/index.md',canonical_page_sha256=sha(now)))
print('VERIFIED_SINGLE_WHOLE_SCENE',row['minimum_effective_ppi'],'PPI; full draft',quality['print_quality_pass'],flush=True)
