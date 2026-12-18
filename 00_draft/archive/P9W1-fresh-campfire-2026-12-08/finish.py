"""Publish honest P9W1 provenance and verify the pending proposal."""
from pathlib import Path
import collections,copy,hashlib,json,re,time,xml.etree.ElementTree as ET
import yaml
from PIL import Image,ImageChops
from render import xml,text
from render.assets import resolve
from render.edit import validate_page_change
from render.resolution import audit_page
from render.coverage import audit_frames
from orchestrator.planning import locked,ResourceConflict
from orchestrator.asset_storage import synchronize
from orchestrator.object_lineage import load_lineage
from orchestrator.proof_cache import page_proof
from orchestrator.composition_variants import select

R=Path.cwd();TASK='P9W1-fresh-campfire-2026-12-08';A=R/'00_draft/archive'/TASK;E=R/'exports'/TASK;P=R/'02_pages/page9.xml';q=json.loads((A/'request01.json').read_text())
ART='P9W1-fresh-shared-guitar-whole01';BAL='P9W1-fresh-shared-guitar-balloon01';TTF='P9W1-fresh-shared-guitar-dialogue01';BNAME='04_objects/bublina/foglar/P9W1-fresh-shared-guitar-balloon-LOCAL03.png'
def sha(b):return hashlib.sha256(b).hexdigest()
def js(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def delta(a,b):return ImageChops.difference(a.convert('RGBA'),b.convert('RGBA')).getbbox(alpha_only=False)
def transact(fn):
 for attempt in range(120):
  try:
   with locked(R):return fn()
  except ResourceConflict as ex:
   if ex.code!='planning_busy' or attempt==119:raise
   time.sleep(1)
def entry(record,record_name,parents,kind):
 return dict(image=record['output'],sha256=record['sha256'],native_size=record['native_size'],canonical=False,status='working-source-unapproved',referenced_in=[dict(page='02_pages/page9.xml',window='P9W1',active=False,role=kind)],provenance=dict(type=record['operation'],record=str((A/record_name).relative_to(R)),shared_creation_id=TASK+'-'+record_name.removesuffix('.json'),actual_model_calls=record.get('actual_model_calls',0),actual_direct_image_uses=record.get('actual_image_inputs',0),parent_images=parents),review=dict(author_requested=True,exact_new_pixels_author_reviewed=False,activated=False,global_main_character_canon_changed=False,production_print_approved=False))
def metadata():
 records={name:json.loads((A/name).read_text()) for name in ('creation01.json','white-creation02.json','geometry-creation02.json','balloon-creation03.json')}
 raw=entry(records['creation01.json'],'creation01.json',[n['path'] for n in q['inputs']],'new-whole-scene-candidate');white=entry(records['white-creation02.json'],'white-creation02.json',[q['raw']],'new-whole-scene-candidate');counts={}
 for subject in ('camp-girl','daniel','spike','petra','adela','workday-refs','bublina'):
  path=R/'04_objects'/subject/(subject+'.yaml');before=yaml.safe_load(path.read_text());doc=copy.deepcopy(before);styles=doc.setdefault('styles',{}).setdefault('foglar',{})
  if subject=='workday-refs':names=[entry(records['geometry-creation02.json'],'geometry-creation02.json',[records['geometry-creation02.json']['pen_parent']],'actual-geometry-pen-input')]
  elif subject=='bublina':names=[entry(records['balloon-creation03.json'],'balloon-creation03.json',[],'new-procedural-balloon-candidate')]
  else:names=[raw,white]
  for item in names:
   key=Path(item['image']).stem;assert key not in styles;styles[key]=copy.deepcopy(item)
  for key in before.keys()-{'styles'}:assert before[key]==doc[key]
  for style,items in before['styles'].items():
   for key,item in items.items():assert item==doc['styles'][style][key]
  path.write_text(yaml.safe_dump(doc,allow_unicode=True,sort_keys=False,width=100));counts[subject]=len(names)
 graphpath=R/'04_objects/camp-girl/lineage.xml';tree=ET.parse(graphpath);graph=tree.getroot();old=copy.deepcopy(graph);scope=graph.find('scope');scope.set('lastPage','9');ET.SubElement(scope,'page',source='02_pages/page9.xml')
 evidence=graph.find('evidence');nodes=graph.find('nodes');edges=graph.find('edges')
 for name,record in records.items():
  key='p9w1-'+name.removesuffix('.json');n=ET.SubElement(evidence,'record',id=key,source=str((A/name).relative_to(R)),sha256=sha((A/name).read_bytes()),locator='whole-file');ET.SubElement(n,'excerpt').text=record['operation']
 def image(name,evidence_id,own_entry=None):
  existing=next((n for n in nodes if n.tag=='image' and n.get('source')==name),None)
  if existing is not None:return existing.get('id')
  used={n.get('id') for n in nodes};i=1
  while 'image-'+str(i) in used:i+=1
  size=Image.open(resolve(R,name)).size;attrs=dict(id='image-'+str(i),source=name,sha256=sha(resolve(R,name).read_bytes()),width=str(size[0]),height=str(size[1]),style='foglar',scope='chapter',evidence=evidence_id)
  if own_entry:attrs['entry']=own_entry
  n=ET.SubElement(nodes,'image',**attrs);ET.SubElement(n,'label').text=Path(name).stem;return n.get('id')
 def edge(parent,child,role,ev):
  ids={n.get('id') for n in edges};i=1
  while 'edge-'+str(i) in ids:i+=1
  n=ET.SubElement(edges,'edge',id='edge-'+str(i),**{'from':parent,'to':child},role=role,certainty='documented',evidence=ev);ET.SubElement(n,'note').text='Actual recorded input/parent only; no previous whole scene or local actor cutout input.'
 geo=image(q['inputs'][4]['path'],'p9w1-geometry-creation02');pen=next(n.get('id') for n in nodes if n.get('source')==records['geometry-creation02.json']['pen_parent']);edge(pen,geo,'source','p9w1-geometry-creation02')
 model=image(q['raw'],'p9w1-creation01',Path(q['raw']).stem)
 for ref in q['inputs']:edge(image(ref['path'],'p9w1-creation01'),model,'source','p9w1-creation01')
 prompt=ET.SubElement(nodes,'prompt',id='prompt-p9w1-creation01',origin='recorded',source=q['prompt'],sha256=q['prompt_sha256'],evidence='p9w1-creation01');ET.SubElement(prompt,'label').text='P9W1 actual fresh shared-guitar prompt';ET.SubElement(prompt,'text').text=(R/q['prompt']).read_text().rstrip();edge(prompt.get('id'),model,'prompt','p9w1-creation01')
 white_id=image(q['white'],'p9w1-white-creation02',Path(q['white']).stem);edge(model,white_id,'parent','p9w1-white-creation02');image(BNAME,'p9w1-balloon-creation03')
 for tag in ('nodes','edges','evidence','references'):
  for prior in old.find(tag):
   match=graph.find(tag).find(f"{prior.tag}[@id='{prior.get('id')}']") if prior.get('id') else next(n for n in graph.find(tag) if n.attrib==prior.attrib)
   assert ET.tostring(prior)==ET.tostring(match)
 ET.indent(tree,space='  ');tree.write(graphpath,encoding='utf-8',xml_declaration=True);valid=load_lineage(R,graphpath);synchronize(R)
 js(A/'metadata-publication.json',dict(catalog_new_entries=counts,new_graph_nodes=len(nodes)-len(old.find('nodes')),new_graph_edges=len(edges)-len(old.find('edges')),new_graph_evidence=len(evidence)-len(old.find('evidence')),old_graph_nodes_edges_references_preserved=True,lineage_validation='PASS',warnings=valid.get('warnings',[]),actual_builtin_calls=1,actual_direct_files=5,global_usage_counted_once=True,old_catalog_entries_and_main_master_fields_exact=True))
if not (A/'metadata-publication.json').exists():transact(metadata)
print('METADATA_AND_LINEAGE_PASS',flush=True)

before=(A/'before-publication-page9.xml').read_bytes();now=P.read_bytes();doc=xml.parse(now)
SNAP=rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>';LAYER=rb'<layer\b[^>]*?/>|<layer\b[^>]*>.*?</layer>';WINDOW=rb'<window\b[^>]*>.*?</window>'
oldsnaps=collections.Counter(m.group() for m in re.finditer(SNAP,before,re.S));newsnaps=collections.Counter(m.group() for m in re.finditer(SNAP,now,re.S));assert not oldsnaps-newsnaps;assert sum(newsnaps.values())==sum(oldsnaps.values())+2
def layers(data):
 part=data[data.rfind(b'<render'):data.rfind(b'</render>')];return {ET.fromstring(m.group()).get('key'):m.group() for m in re.finditer(LAYER,part,re.S)}
ol,nl=layers(before),layers(now);assert all(nl[k]==v for k,v in ol.items());assert set(nl)-set(ol)=={ART,BAL,TTF}
oldwindows={ET.fromstring(m.group()).get('id'):m.group() for m in re.finditer(WINDOW,before,re.S)}
for m in re.finditer(WINDOW,now,re.S):
 if ET.fromstring(m.group()).get('id')!='P9W1':assert m.group()==oldwindows[ET.fromstring(m.group()).get('id')]
for key in (ART,BAL,TTF):assert doc.find(f"render/layer[@key='{key}']").get('disabled')==doc.find(f"render/layer[@key='{key}']").get('layersDisabled')=='true'
assert doc.find(f"render/layer[@key='{BAL}']").get('image')==BNAME
raw=Image.open(resolve(R,q['raw'])).convert('RGBA');white=Image.open(resolve(R,q['white'])).convert('RGBA');assert raw.size==white.size;assert ImageChops.difference(raw.getchannel('A'),white.getchannel('A')).getbbox() is None
def dark(im):
 rr,gg,bb=im.convert('RGB').split();return ImageChops.lighter(rr,ImageChops.lighter(gg,bb)).point(lambda v:255 if v<=96 else 0)
assert ImageChops.difference(dark(raw),dark(white)).getbbox() is None
assert sha((R/q['prompt']).read_text().rstrip().encode())==q['prompt_sha256']
for n in q['inputs']:assert sha(resolve(R,n['path']).read_bytes())==n['sha256']
for name in ('creation01.json','white-creation02.json','geometry-creation02.json','balloon-creation03.json'):
 n=json.loads((A/name).read_text());assert sha(resolve(R,n['output']).read_bytes())==n['sha256']
geo=json.loads((A/'geometry-creation02.json').read_text());board=Image.open(resolve(R,geo['output'])).convert('RGBA');pen=Image.open(resolve(R,geo['pen_parent'])).convert('RGBA');x,y=geo['pen_xy'];assert delta(board.crop((x,y,x+pen.width,y+pen.height)),pen) is None
assert delta(page_proof(R,P,now)[0],page_proof(R,P,before)[0]) is None
virtual=copy.deepcopy(doc)
for n in virtual.findall('render/layer'):
 if n.get('window')=='P9W1' and not n.get('image','').startswith('04_objects/frames/'):
  value='false' if n.get('key') in (ART,BAL,TTF) else 'true';n.set('disabled',value);n.set('layersDisabled',value)
  if n.get('key') in (BAL,TTF):n.attrib.pop('layersDisabled')
virtual_bytes=xml.serialize(virtual).encode();validate_page_change(R,P,virtual_bytes,before=now);proof=page_proof(R,P,virtual_bytes)[0]
assert delta(proof.crop((66,75,1682,820)),Image.open(E/'P9W1-fresh-shared-guitar-proposal03.png')) is None
diff=delta(proof,page_proof(R,P,now)[0]);assert diff and diff[0]>=66 and diff[1]>=75 and diff[2]<=1682 and diff[3]<=820
composition=copy.deepcopy(virtual);select(R,composition,'P9W1',q['white']);composition.find("windows/window[@id='P9W1']").set('renderMode','composition');composition_bytes=xml.serialize(composition).encode();validate_page_change(R,P,composition_bytes,before=virtual_bytes);assert delta(proof,page_proof(R,P,composition_bytes)[0]) is None
assert not audit_frames(R,P,documents={P:virtual_bytes},required_windows=('P9W1',));quality=audit_page(R,P,documents={P:virtual_bytes});assert quality['print_quality_pass'];js(A/'draft-quality.json',quality)
source=next(n for n in quality['layers'] if n['layer']==ART);assert source['minimum_effective_ppi']>=300
original=xml.parse(before).find("render/layer[@key='P9W1-bubble-spike-text']");new=doc.find(f"render/layer[@key='{TTF}']");assert ET.tostring(original.find('text'))==ET.tostring(new.find('text'));assert original.get('scale')==new.get('scale')
shape=Image.open(resolve(R,BNAME)).convert('RGBA');spec=new.find('text');glyph=text.rasterize(text.validate(spec.text,font=spec.get('font'),font_size=int(spec.get('fontSize')),fill=spec.get('fill'),align=spec.get('align'),line_spacing=int(spec.get('lineSpacing'))));mask=Image.new('L',shape.size);mask.paste(glyph.getchannel('A'),(round((float(new.get('x'))-176)*2),round((float(new.get('y'))-90)*2)));assert ImageChops.subtract(mask,shape.getchannel('A').point(lambda v:255 if v>=250 else 0)).getbbox() is None
plan=json.loads((A/'proposal-selection-plan.json').read_text());plan.update(shared_lettering_remove_layersDisabled_on_activation=[BAL,TTF],balloon_source=BNAME,preview=str((E/'P9W1-fresh-shared-guitar-proposal03.png').relative_to(R)));js(A/'proposal-selection-plan.json',plan)
baseline=json.loads((A/'baseline.json').read_text());other=[p for p,digest in baseline['page_sha256'].items() if p!='02_pages/page9.xml' and sha((R/p).read_bytes())!=digest]
js(A/'visual-review.json',dict(status='PASS-assistant-only',seven_coherent_adults=True,original_own_Daniel15_Spike03_head04_Petra03_Adela11_used=True,same_rear_girl_own_canon=True,same_seat_order_clothes_and_night=True,one_shared_guitar_three_owned_hands=True,Daniel_left_cuffed_hand_frets_right_hand_lap=True,Petra_intact_skirt=True,scene_native_unchanged_after_single_generation=True,tail03_uses_empty_space_left_of_Spike_head=True,precise_lip_tip_registration_claimed=False,new_author_pixel_review_pending=True))
js(A/'verification-final.json',dict(status='COMPLETE-fresh-P9W1-proposal-pending-author-selection',actual_builtin_calls=1,actual_direct_image_files=5,old_whole_P8W4_or_P9W1_scene_inputs=0,new_actor_cutouts_or_head_pastes=0,new_scene_raster_views=1,native_size=list(raw.size),actual_scene_alpha_grid_dark_support_exact_after_once_white_base=True,original_reference_SHA_exact=True,all_old_live_render_RAW_and_page_RGBA_exact=True,all_old_frozen_RAW_exact=True,old_frozen_snapshots=sum(oldsnaps.values()),new_actual_model_and_white_snapshots=2,all_other_window_RAW_exact=True,old_selected_composition_retained=True,new_candidate_OFF_BOTH=True,activated=False,dialogue_and_font_scale_exact=True,lettering_glyphfit='PASS',lettering_tail03_no_actor_pixel_edit=True,Layers_equals_actual_Composition_RGBA=True,frame_and_both_saveguards='PASS',whole_page_min300='PASS',new_source_effective_ppi=source['minimum_effective_ppi'],whole600reserve_certified=False,exact_new_pixels_author_reviewed=False,production_print_approved=False,global_main_canons_changed=False,other_page_XML_changes_during_task=other,other_pages_written_by_task=False,preview=str((E/'P9W1-fresh-shared-guitar-proposal03.png').relative_to(R)),prompt_index='prompts/'+TASK+'/index.md',canonical_page_sha256=sha(now)))
print('VERIFIED_ONE_FRESH_SCENE',source['minimum_effective_ppi'],'PPI',flush=True)
