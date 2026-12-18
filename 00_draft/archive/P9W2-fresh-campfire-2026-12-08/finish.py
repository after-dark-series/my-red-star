"""Record three independent attempts, author feedback, and final pending art."""
from pathlib import Path
import collections,copy,hashlib,json,re,time,xml.etree.ElementTree as ET
import yaml
from PIL import Image,ImageChops,ImageDraw,ImageFont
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

R=Path.cwd();TASK='P9W2-fresh-campfire-2026-12-08';A=R/'00_draft/archive'/TASK;E=R/'exports'/TASK;P=R/'02_pages/page9.xml';WID='P9W2';q=json.loads((A/'request03.json').read_text());ART='P9W2-fresh-canon-faces-whole03';BAD='P9W2-fresh-close-guitar-whole01';plans=json.loads((A/'lettering-placement01.json').read_text())['plans'];ACTIVE={ART}|{p[k] for p in plans for k in ('balloon_key','ttf_key')}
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
FILES=['geometry-creation01.json','creation01.json','white-creation02.json','face-board-creation02.json','body-board-creation02.json','creation03.json','creation05.json','white-creation06.json','balloon-petra-creation01.json','balloon-adela-creation01.json']
records={name:json.loads((A/name).read_text()) for name in FILES}
def parents(rec):
 if rec.get('direct_inputs'):return [n['path'] for n in rec['direct_inputs']]
 if rec.get('parents'):return [n['path'] for n in rec['parents']]
 return [rec[k] for k in ('parent','pen_parent') if rec.get(k)]
def entry(filename):
 rec=records[filename];status='changes-requested' if filename in ('creation01.json','white-creation02.json') else 'internal-QA-unplaced' if filename=='creation03.json' else 'working-source-unapproved'
 return dict(image=rec['output'],sha256=rec['sha256'],native_size=rec['native_size'],canonical=False,status=status,referenced_in=[dict(page='02_pages/page9.xml',window=WID,active=False,role='new-whole-scene-candidate' if filename=='white-creation06.json' else 'actual-source-history')],provenance=dict(type=rec['operation'],record=str((A/filename).relative_to(R)),shared_creation_id=TASK+'-'+filename.removesuffix('.json'),actual_model_calls=rec.get('actual_model_calls',0),actual_direct_image_uses=rec.get('actual_image_inputs',0),parent_images=parents(rec)),review=dict(author_requested=True,exact_new_pixels_author_reviewed=False,activated=False,global_main_character_canon_changed=False,production_print_approved=False,feedback_record=str((A/'author-feedback01.json').relative_to(R)) if status=='changes-requested' else str((A/'assistant-review03.json').relative_to(R)) if status=='internal-QA-unplaced' else None))
def metadata():
 graphpath=R/'04_objects/camp-girl/lineage.xml';backups={graphpath:graphpath.read_bytes()};counts={}
 try:
  for subject in ('camp-girl','daniel','spike','petra','adela','workday-refs','bublina'):
   path=R/'04_objects'/subject/(subject+'.yaml');backups[path]=path.read_bytes();before=yaml.safe_load(backups[path]);doc=copy.deepcopy(before);styles=doc.setdefault('styles',{}).setdefault('foglar',{})
   names=['creation01.json','white-creation02.json','creation03.json','creation05.json','white-creation06.json'] if subject=='camp-girl' else ['geometry-creation01.json','face-board-creation02.json','body-board-creation02.json'] if subject=='workday-refs' else ['balloon-petra-creation01.json','balloon-adela-creation01.json'] if subject=='bublina' else ['white-creation06.json']
   for name in names:
    item=entry(name);key=Path(item['image']).stem;assert key not in styles;styles[key]=item
   for key in before.keys()-{'styles'}:assert before[key]==doc[key]
   for style,items in before['styles'].items():
    for key,item in items.items():assert item==doc['styles'][style][key]
   path.write_text(yaml.safe_dump(doc,allow_unicode=True,sort_keys=False,width=100));counts[subject]=len(names)
  tree=ET.ElementTree(ET.fromstring(backups[graphpath]));graph=tree.getroot();old=copy.deepcopy(graph);evidence=graph.find('evidence');nodes=graph.find('nodes');edges=graph.find('edges')
  for name in FILES+['author-feedback01.json','assistant-review03.json']:
   rec=json.loads((A/name).read_text());n=ET.SubElement(evidence,'record',id='p9w2-'+name.removesuffix('.json'),source=str((A/name).relative_to(R)),sha256=sha((A/name).read_bytes()),locator='whole-file');ET.SubElement(n,'excerpt').text=rec.get('operation') or rec.get('author_message') or rec.get('reason')
  def image(name,ev,own_entry=None):
   existing=next((n for n in nodes if n.tag=='image' and n.get('source')==name),None)
   if existing is not None:return existing.get('id')
   used={n.get('id') for n in nodes};i=1
   while 'image-'+str(i) in used:i+=1
   size=Image.open(resolve(R,name)).size;attrs=dict(id='image-'+str(i),source=name,sha256=sha(resolve(R,name).read_bytes()),width=str(size[0]),height=str(size[1]),style='foglar',scope='chapter' if own_entry else 'support',evidence=ev)
   if own_entry:attrs['entry']=own_entry
   n=ET.SubElement(nodes,'image',**attrs);ET.SubElement(n,'label').text=Path(name).stem;return n.get('id')
  def edge(parent,child,role,ev,note):
   used={n.get('id') for n in edges};i=1
   while 'edge-'+str(i) in used:i+=1
   n=ET.SubElement(edges,'edge',id='edge-'+str(i),**{'from':parent,'to':child},role=role,certainty='documented',evidence=ev);ET.SubElement(n,'note').text=note
  for filename in ('geometry-creation01.json','face-board-creation02.json','body-board-creation02.json'):
   rec=records[filename];ev='p9w2-'+filename.removesuffix('.json');child=image(rec['output'],ev)
   for name in parents(rec):edge(image(name,ev),child,'source',ev,'Native own-canon crop/whole pixels or actual NONCHAR pen at recorded coordinates; no prior whole scene pixels, no resampling.')
  for filename in ('creation01.json','creation03.json','creation05.json'):
   rec=records[filename];ev='p9w2-'+filename.removesuffix('.json');child=image(rec['output'],ev,Path(rec['output']).stem)
   for ref in rec['direct_inputs']:edge(image(ref['path'],ev),child,'source',ev,'One actual directly attached file of this independent builtin call. No earlier attempt or whole scene input.')
   n=ET.SubElement(nodes,'prompt',id='prompt-'+ev,origin='recorded',source=rec['prompt'],sha256=rec['actual_prompt_sha256'],evidence=ev);ET.SubElement(n,'label').text='Actual '+ev;ET.SubElement(n,'text').text=(R/rec['prompt']).read_text().rstrip();edge(n.get('id'),child,'prompt',ev,'Exact actual prompt, preserved with own independent call.')
  for filename in ('white-creation02.json','white-creation06.json'):
   rec=records[filename];ev='p9w2-'+filename.removesuffix('.json');child=image(rec['output'],ev,Path(rec['output']).stem);edge(image(rec['parent'],ev),child,'parent',ev,'Once-only96/240, same whole native grid/alpha/dark support; no actor cutout/head paste.')
  for filename in ('balloon-petra-creation01.json','balloon-adela-creation01.json'):image(records[filename]['output'],'p9w2-'+filename.removesuffix('.json'))
  for tag in ('nodes','edges','evidence','references'):
   for prior in old.find(tag):
    match=graph.find(tag).find(f"{prior.tag}[@id='{prior.get('id')}']") if prior.get('id') else next(n for n in graph.find(tag) if n.attrib==prior.attrib)
    assert ET.tostring(prior)==ET.tostring(match)
  ET.indent(tree,space='  ');tree.write(graphpath,encoding='utf-8',xml_declaration=True);valid=load_lineage(R,graphpath);synchronize(R)
  js(A/'metadata-publication.json',dict(catalog_new_entries=counts,new_graph_nodes=len(nodes)-len(old.find('nodes')),new_graph_edges=len(edges)-len(old.find('edges')),new_graph_evidence=len(evidence)-len(old.find('evidence')),old_graph_nodes_edges_references_preserved=True,lineage_validation='PASS',warnings=valid.get('warnings',[]),actual_builtin_calls=3,actual_direct_files=15,global_usage_counted_once_per_call=True,old_catalog_entries_and_main_master_fields_exact=True,author_feedback_first_candidate_only=True,second_candidate_assistant_QA_only=True,final_new_pixel_approval_pending=True))
 except Exception:
  for path,data in backups.items():path.write_bytes(data)
  raise
if not (A/'metadata-publication.json').exists():transact(metadata)
print('ACTUAL_CREATIONS_AND_FEEDBACK_RECORDED',flush=True)

before=(A/'before-publication02-page9.xml').read_bytes();now=P.read_bytes();doc=xml.parse(now);SNAP=rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>';LAYER=rb'<layer\b[^>]*?/>|<layer\b[^>]*>.*?</layer>';WINDOW=rb'<window\b[^>]*>.*?</window>'
oldsnaps=collections.Counter(m.group() for m in re.finditer(SNAP,before,re.S));newsnaps=collections.Counter(m.group() for m in re.finditer(SNAP,now,re.S));assert not oldsnaps-newsnaps;assert sum(newsnaps.values())==sum(oldsnaps.values())+2
def layers(data):
 part=data[data.rfind(b'<render'):data.rfind(b'</render>')];return {ET.fromstring(m.group()).get('key'):m.group() for m in re.finditer(LAYER,part,re.S)}
ol,nl=layers(before),layers(now);assert all(nl[k]==v for k,v in ol.items() if k!=BAD);assert set(nl)-set(ol)=={ART};a,b=ET.fromstring(ol[BAD]),ET.fromstring(nl[BAD]);a.attrib.pop('label');b.attrib.pop('label');assert ET.tostring(a)==ET.tostring(b)
oldwindows={ET.fromstring(m.group()).get('id'):m.group() for m in re.finditer(WINDOW,before,re.S)}
for m in re.finditer(WINDOW,now,re.S):
 if ET.fromstring(m.group()).get('id')!=WID:assert m.group()==oldwindows[ET.fromstring(m.group()).get('id')]
for key in ACTIVE:assert doc.find(f"render/layer[@key='{key}']").get('disabled')==doc.find(f"render/layer[@key='{key}']").get('layersDisabled')=='true'
assert doc.find(f"render/layer[@key='{ART}']").find('clipPolygon') is None
for filename in FILES:
 rec=records[filename];assert sha(resolve(R,rec['output']).read_bytes())==rec['sha256']
 if rec.get('direct_inputs'):
  assert sha((R/rec['prompt']).read_text().rstrip().encode())==rec['actual_prompt_sha256']
  for ref in rec['direct_inputs']:assert sha(resolve(R,ref['path']).read_bytes())==ref['sha256']
def dark(im):
 rr,gg,bb=im.convert('RGB').split();return ImageChops.lighter(rr,ImageChops.lighter(gg,bb)).point(lambda v:255 if v<=96 else 0)
for filename in ('white-creation02.json','white-creation06.json'):
 rec=records[filename];raw=Image.open(resolve(R,rec['parent'])).convert('RGBA');white=Image.open(resolve(R,rec['output'])).convert('RGBA');assert raw.size==white.size;assert ImageChops.difference(raw.getchannel('A'),white.getchannel('A')).getbbox() is None;assert ImageChops.difference(dark(raw),dark(white)).getbbox() is None
for filename in ('face-board-creation02.json','body-board-creation02.json'):
 rec=records[filename];board=Image.open(resolve(R,rec['output'])).convert('RGBA')
 for parent in rec['parents']:
  source=Image.open(resolve(R,parent['path'])).convert('RGBA')
  if parent.get('crop_box'):source=source.crop(parent['crop_box'])
  x,y=parent['xy'];assert delta(board.crop((x,y,x+source.width,y+source.height)),source) is None
geo=records['geometry-creation01.json'];board=Image.open(resolve(R,geo['output'])).convert('RGBA');pen=Image.open(resolve(R,geo['pen_parent'])).convert('RGBA');x,y=geo['pen_xy'];assert delta(board.crop((x,y,x+pen.width,y+pen.height)),pen) is None
assert delta(page_proof(R,P,now)[0],page_proof(R,P,before)[0]) is None
virtual=copy.deepcopy(doc)
for n in virtual.findall('render/layer'):
 if n.get('window')==WID and not n.get('image','').startswith('04_objects/frames/'):
  value='false' if n.get('key') in ACTIVE else 'true';n.set('disabled',value);n.set('layersDisabled',value)
  if n.get('key') in ACTIVE and n.get('group')=='lettering':n.attrib.pop('layersDisabled')
vb=xml.serialize(virtual).encode();validate_page_change(R,P,vb,before=now);proof=page_proof(R,P,vb)[0];assert delta(proof.crop((66,855,856,1600)),Image.open(E/'P9W2-fresh-canon-faces-proposal03.png')) is None
diff=delta(proof,page_proof(R,P,now)[0]);assert diff and diff[0]>=66 and diff[1]>=855 and diff[2]<=856 and diff[3]<=1600
comp=copy.deepcopy(virtual);select(R,comp,WID,q['white']);comp.find(f"windows/window[@id='{WID}']").set('renderMode','composition');cb=xml.serialize(comp).encode();validate_page_change(R,P,cb,before=vb);assert delta(proof,page_proof(R,P,cb)[0]) is None
assert not audit_frames(R,P,documents={P:vb},required_windows=(WID,));quality=audit_page(R,P,documents={P:vb});assert quality['print_quality_pass'];js(A/'draft-quality.json',quality);ppi=next(n['minimum_effective_ppi'] for n in quality['layers'] if n['layer']==ART)
for plan in plans:
 original=doc.find(f"render/layer[@key='P9W2-bubble-{plan['speaker']}-text']");new=doc.find(f"render/layer[@key='{plan['ttf_key']}']");assert original.find('text').attrib==new.find('text').attrib and original.find('text').text==new.find('text').text and original.get('scale')==new.get('scale')
 shape=Image.open(resolve(R,plan['image'])).convert('RGBA');mask=shape.getchannel('A').copy();ImageDraw.floodfill(mask,(round((plan['center'][0]-plan['origin'][0])*2),round((plan['center'][1]-plan['origin'][1])*2)),0);assert mask.getbbox() is None
 spec=new.find('text');glyph=text.rasterize(text.validate(spec.text,font=spec.get('font'),font_size=int(spec.get('fontSize')),fill=spec.get('fill'),align=spec.get('align'),line_spacing=int(spec.get('lineSpacing'))));mask=Image.new('L',shape.size);mask.paste(glyph.getchannel('A'),(round((float(new.get('x'))-plan['origin'][0])*2),round((float(new.get('y'))-plan['origin'][1])*2)));assert ImageChops.subtract(mask,shape.getchannel('A').point(lambda v:255 if v>=250 else 0)).getbbox() is None
# Exact already approved neighboring art remains intact.
assert delta(page_proof(R,P,now)[0].crop((66,75,1682,820)),Image.open(R/'exports/P9W1-author-approved-2026-12-08/P9W1-approved-active.png')) is None
p8=R/'02_pages/page8.xml';assert delta(page_proof(R,p8,p8.read_bytes())[0].crop((66,1635,1682,2380)),Image.open(R/'exports/P8W4-author-approved-2026-12-08/P8W4-approved-active.png')) is None
js(A/'visual-review-final.json',dict(status='new-proposal-author-likeness-review-pending',first_candidate_author_changes_requested=True,second_candidate_assistant_QA_only=True,final_original_faces_given_primary_conditioning=True,Spike_own04_front_quarter_angle=True,Daniel_own15_shorter_face_square_glasses=True,Petra_Adela_distinct_original_face_references=True,qualitative_improvement_observed=True,exact_face_pixel_identity_claimed=False,allfive_visible_cast_and_same_clothes_night_seats=True,Daniel_looks_briefly_toward_Spike_while_holding_phrase=True,Spike_near_heel_support_hand_not_fully_exposed=True,no_actor_pixel_repairs=True))
baseline=json.loads((A/'baseline.json').read_text());other=[p for p,digest in baseline['page_sha256'].items() if p!='02_pages/page9.xml' and sha((R/p).read_bytes())!=digest]
js(A/'verification-final.json',dict(status='COMPLETE-fresh-canon-face-P9W2-proposal-after-author-feedback',actual_builtin_calls=3,actual_direct_image_files=15,all_three_calls_independent_from_original_canons=True,previous_attempt_or_whole_scene_inputs=0,new_actor_cutouts_or_head_pastes=0,actual_native_size=records['creation05.json']['native_size'],two_actual_once_white_derivatives=True,no_white04_was_created=True,reference_input_SHA_and_native_board_pixels_exact=True,source_alpha_grid_dark_support_exact=True,old_live_page_RGBA_exact=True,old_render_RAW_exact_except_rejected_candidate_label=True,old_frozen_RAW_exact=True,old_frozen_before_final=sum(oldsnaps.values()),new_model_white_snapshots_final=2,new_model_white_snapshots_whole_task=4,unplaced_second_model_no_page_snapshot=True,other_window_RAW_exact=True,new_candidate_OFF_BOTH=True,activated=False,original_two_dialogues_font_scale_exact=True,two_balloons_connected_and_glyphfit='PASS',Layers_equals_actual_Composition_RGBA=True,frame_and_both_saveguards='PASS',whole_page_min300='PASS',final_source_effective_ppi=ppi,whole600reserve_certified=False,author_likeness_review_pending=True,exact_new_pixels_author_reviewed=False,production_print_approved=False,global_main_canons_changed=False,approved_P8W4_and_P9W1_framed_RGBA_exact=True,other_page_XML_changes_during_task=other,other_pages_written_by_task=False,preview=str((E/'P9W2-fresh-canon-faces-proposal03.png').relative_to(R)),prompt_index='prompts/'+TASK+'/index.md',canonical_page_sha256=sha(now)))
print('FINAL_CANON_FACE_PROPOSAL_VERIFIED',ppi,'PPI',flush=True)
