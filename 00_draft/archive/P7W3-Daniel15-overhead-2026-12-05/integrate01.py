from pathlib import Path
from copy import deepcopy
import hashlib,json,re,shutil,sys,textwrap,xml.etree.ElementTree as ET
import yaml
from PIL import Image,ImageChops
root=Path('/Users/landrisek/workspace/my-red-star');sys.path.insert(0,str(root))
from render import xml
from render.edit import signature,validate_page_change,save_page
from render.quality import update_page
from render.resolution import _store_record,audit_page
from render.coverage import audit_frames
from render.composition_snapshot import record
from orchestrator.proof_cache import page_proof
from orchestrator.composition_variants import catalog
from orchestrator.openai_usage import add
e=Path(__file__).parent;erel=e.relative_to(root).as_posix()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(n,v):(e/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
q=json.loads((e/'request01.json').read_text());source=q['planned_output'];dest=root/source
original=Path('/Users/landrisek/.codex/generated_images/01a24671-bda3-7893-9057-8eeb58905716/exec-aaeca1b2-4aa7-402c-a3fe-adb2ceedd23b.png')
if dest.exists():assert dest.read_bytes()==original.read_bytes()
else:shutil.copyfile(original,dest)
with Image.open(dest) as im:size,mode=list(im.size),im.mode
assert size==[1536,1024]
for inp in q['actual_inputs']:assert sha(root/inp['path'])==inp['sha256']
assert sha(root/q['actual_prompt'])==q['prompt_sha256']
c={'date':'2026-12-05','status':'native-overhead-whole01-proposal-awaiting-author-review',
 'actual_builtin_calls':1,'actual_direct_input_uses':5,'actual_inputs':q['actual_inputs'],
 'actual_prompt':q['actual_prompt'],'prompt_sha256':q['prompt_sha256'],'native_output':source,
 'native_original':str(original),'native_sha256':sha(dest),'native_size':size,'mode':mode,
 'native_byteexact_copy':True,'previous_person_scene_candidate_input':False,
 'native_retouch_resize_alpha_repair':False,'usage_recorded':True,
 'author_approved_exact_new_pixels':False,'global_canon_promoted':False,'production_print_approved':False}
if not (e/'creation01.json').exists():
 add(root,'2026-12',{'calls':1,'prompt_bytes':(root/q['actual_prompt']).stat().st_size,
  'input_images':5,'image_bytes':sum((root/i['path']).stat().st_size for i in q['actual_inputs'])})
 write('creation01.json',c)
else:assert json.loads((e/'creation01.json').read_text())==c
_store_record(root,dest,{'path':source,'output_px':size,'returned_px':size,'operation':'observed',
 'samples_per_output_pixel':[1,1],'evidence':erel+'/creation01.json actual native whole overhead output unchanged.'})
write('visual-review01.json',{'review':'manual-native-whole-image',
 'camera':'Clear straight-down overhead: cot/mattress top, pillow top, trunk lid/towel, floorboards, no side elevation cot legs.',
 'continuity':'Head and pillow LEFT, bent knees/barefeet RIGHT, dry scuffs on anatomical RIGHT/image BOTTOM, clean left toward TOP wall. Cot beside same canvas wall and trunk/towel beyond head.',
 'Daniel':'Whole body visible, own square glasses and tousled hair, smooth young adult face; exact likeness/apparent18 age awaits author review.',
 'pose':'Two coherent flexed hip-thigh-knee-shin-ankle chains; knees returned somewhat apart/foreshortened in overhead projection. Both feet lie on mattress. No standing head-count judgment.',
 'approximate_native_landmarks':{'head_crown':[194,482],'chin':[442,497],'pelvis':[872,508],
  'far_knee':[1105,337],'far_ankle':[1240,425],'far_toes':[1353,443],
  'near_knee':[1098,524],'near_ankle':[1245,587],'near_toes':[1356,606]},
 'hands':'Exactly two own hands/arms, both relaxed beside torso; no care staff/extra hands.',
 'wardrobe':'Opaque white full-coverage briefs, bare feet, glasses. No garment removal or native retouch.',
 'uncertainty':'Manual visible-joint inspection, occluded lengths uncalibrated; not physiological or author pixel approval.',
 'scope':'New camera proposal, not new global identity canon.'})

page=root/'02_pages/page7.xml';before=page.read_bytes();doc=xml.parse(before)
assert doc.find("windows/window[@id='P7W3']") is None,'P7W3 already exists; inspect concurrent changes.'
(e/'write-before-page7.xml').write_bytes(before)
oldnodes={n.get('key'):signature(n) for n in doc.findall('render/layer')}
def subtree_bytes(node):
 node=deepcopy(node);node.tail=None
 return ET.tostring(node)
oldwindows={n.get('id'):subtree_bytes(n) for n in doc.findall('windows/window')}
oldsnaps=re.findall(rb'<snapshot\b.*?</snapshot>',before,re.S)
oldwindowraw=re.findall(rb'<window\b[^>]*>.*?</window>',before,re.S)
def freeze_old_windows(raw):
 for frozen in oldwindowraw:
  identifier=re.search(rb'\bid="([^"]+)"',frozen).group(1)
  matches=[part for part in re.findall(rb'<window\b[^>]*>.*?</window>',raw,re.S)
   if re.search(rb'\bid="([^"]+)"',part).group(1)==identifier]
  assert len(matches)==1
  raw=raw.replace(matches[0],frozen,1)
 return raw
live_before,_=page_proof(root,page,before)
identifier='P7W3';key='P7W3-Daniel15-overhead-proposal01';framekey='P7W3-overhead-frame'
panel=ET.SubElement(doc.find('windows'),'window',id=identifier,version='1',renderMode='composition')
geometry=ET.SubElement(panel,'geometry',type='rectangle',anchor='top_left')
ET.SubElement(geometry,'position',x='82',y='871');ET.SubElement(geometry,'size',width='758',height='505')
ET.SubElement(geometry,'clip',x0='82',y0='871',x1='840',y1='1376')
description='NÁVRH nového třetího okna: kolmý pohled shora na Daniela15 na lehátku. Hlava s hranatými brýlemi leží vlevo na polštáři, obě kolena jsou pokrčená a bosá chodidla zůstávají na matraci vpravo. Suché oděrky má na vlastním pravém boku, paži a noze, směrem ke spodnímu okraji/uličce; levá strana je čistá. Má neprůhledné bílé slipy, obě ruce volně podél těla. Lehátko stojí u plátěné stěny, za hlavou vlevo kufr s jedním složeným ručníkem. Sám v záběru, bez dialogu. Nová kresba přímo z kánonu15 a jeho vlastního nativního detailu hlavy; předchozí záběry nejsou generační vstup. Návrh je vypnutý a čeká na autorský výběr.'
ET.SubElement(panel,'description').text=description
scene=ET.SubElement(panel,'scene')
for i,inp in enumerate(q['actual_inputs'],1):
 ET.SubElement(scene,'object',id='daniel' if i==1 else f'actual-reference-{i}',source='/my-red-star/'+inp['path'],type='character' if i==1 else 'reference')
gen=ET.SubElement(panel,'generation',output='/my-red-star/'+source)
comp=ET.SubElement(gen,'composition');ET.SubElement(comp,'selected',style='foglar',source='/my-red-star/'+source)
frozenpanel=ET.Element('window',id=identifier,version='1');frozenpanel.append(deepcopy(geometry))
ET.SubElement(frozenpanel,'description').text=(root/q['actual_prompt']).read_text()
fscene=ET.SubElement(frozenpanel,'scene')
for i,inp in enumerate(q['actual_inputs'],1):ET.SubElement(fscene,'object',id=f'actual-input-{i}',source='/my-red-star/'+inp['path'],type='reference')
ET.SubElement(frozenpanel,'generation',output='/my-red-star/'+source)
record(root,doc,identifier,dest,xml.window_manifest(frozenpanel)[identifier])
render=doc.find('render');paper=next(n for n in render if n.get('key')=='page7-paper-tone');index=list(render).index(paper)
art=ET.Element('layer',key=key,id=key,window=identifier,image=source,x='82',
 y=str(871+(505-1024*758/1536)/2),scale=str(758/1536),anchor='top_left',kind='panel',
 disabled='true',layersDisabled='true',compositionRole='foglar',label='Návrh — Daniel15 kolmo shora')
ET.SubElement(art,'clip',x0='82',y0='871',x1='840',y1='1376');ET.SubElement(art,'nativeSize',width='1536',height='1024')
frame=ET.Element('layer',key=framekey,id=framekey,window=identifier,image='04_objects/frames/storyboard/rectangle-04.png',
 x='66',y='855',scale='.5',anchor='top_left',disabled='true',label='Rám třetího okna — horní pohled')
ET.SubElement(frame,'nativeSize',width='3232',height='1490');ET.SubElement(frame,'nineSlice',width='1580',height='1074',left='32',top='32',right='32',bottom='32')
render.insert(index,art);render.insert(index+1,frame)
update_page(doc,root,only=[source]);proposed=freeze_old_windows(xml.serialize(doc).encode())
doc=xml.parse(proposed)
assert all(raw in proposed for raw in oldsnaps)
assert {n.get('id'):subtree_bytes(n) for n in doc.findall('windows/window') if n.get('id')!='P7W3'}==oldwindows
assert all(raw in proposed for raw in oldwindowraw)
assert all(signature(next(n for n in doc.findall('render/layer') if n.get('key')==k))==v for k,v in oldnodes.items())
live_after,_=page_proof(root,page,proposed)
assert ImageChops.difference(live_before.convert('RGBA'),live_after.convert('RGBA')).getbbox() is None
validate_page_change(root,page,proposed,before=before);save_page(root,page,proposed,before=before)
(e/'page7-overhead-proposal-OFF.xml').write_bytes(proposed)
stage=deepcopy(doc)
for n in stage.findall('render/layer'):
 if n.get('key') in (key,framekey):n.set('disabled','false')
staged=freeze_old_windows(xml.serialize(stage).encode());validate_page_change(root,page,staged,before=proposed)
frames=audit_frames(root,page,documents={page:staged},required_windows=('P7W3',));assert not frames,frames
quality=audit_page(root,page,documents={page:staged});assert quality['print_quality_pass']
write('frames.json',frames);write('quality.json',quality)
proof,_=page_proof(root,page,staged);out=root/'exports/P7W3-overhead-Daniel/P7W3-overhead-proposal01.png'
proof.crop((66,855,856,1392)).save(out);(e/'page7-staged-proposal01.xml').write_bytes(staged)
placement={'window':'P7W3','key':key,'image':source,'x':82,'y':float(art.get('y')),'scale':758/1536,
 'aperture':[82,871,840,1376],'frame':[66,855,856,1392],'disabled':True,'layersDisabled':True,
 'frame_disabled':True,'native_sampling_ppi':300/(758/1536),'framed_preview':out.relative_to(root).as_posix(),
 'geometry_resolution':'Changed planned758x713 to758x505 after actual native3:2 return, preserving full head/feet/cot and min300 sampling without part stretch or native edit.',
 'live_RGBA_unchanged':True,'old_rendernodes_exact':True,'old_windows_exact':True,'old_frozen_RAW_exact':True,
 'new_actual_MODEL_snapshots':1,'actual_MODEL_snapshot_inputs':5,'new_LOCAL_snapshots':0}
write('placement01.json',placement)

def replace(raw,k,v):
 token='    '+k+':\n';start=raw.index(token);m=re.search(r'(?m)^(?:    [^ \n][^\n]*:|  [^ \n][^\n]*:|[^ \n][^\n]*:)',raw[start+len(token):])
 end=start+len(token)+m.start() if m else len(raw)
 return raw[:start]+textwrap.indent(yaml.safe_dump({k:v},allow_unicode=True,sort_keys=False,width=110),'    ')+raw[end:]
call='P7W3-Daniel15-overhead-20261205-01';outkey=dest.stem
catalognotes=[]
for subject in ('daniel','tent','lehatko','workday-refs'):
 path=root/f'04_objects/{subject}/{subject}.yaml';raw=path.read_text();baseline=raw;data=yaml.safe_load(raw);expected=deepcopy(data)
 (e/f'write-before-{subject}.yaml').write_text(raw);entries=expected['styles']['foglar'];changes={}
 if subject=='daniel':
  assert outkey not in entries
  entry={'image':source,'name':'P7W3 návrh01 — Daniel15 kolmo shora na lehátku','sha256':c['native_sha256'],
   'native_size':size,'mode':mode,'status':'generated-overhead-continuity-P7W3-proposal-OFF',
   'canonical':False,'candidate':True,'adult':True,'age_years':18,'content':'whole-one-person-overhead-cot-scene',
   'referenced_in':[{'page':'02_pages/page7.xml','window':'P7W3','object':key,'role':'disabled-whole-MODEL-proposal-both-modes','active':False}],
   'provenance':{'type':'builtin-fresh-WHOLE-D15-and-SAME-native-HEAD-plus-NONCHARACTER-environment-cot-pen',
    'shared_actual_MODEL_call_id':call,'actual_builtin_calls':1,'actual_direct_input_uses':5,'actual_inputs':q['actual_inputs'],
    'actual_prompt':q['actual_prompt'],'actual_prompt_sent_sha256':q['prompt_sha256'],'actual_request':erel+'/request01.json',
    'creation_record':erel+'/creation01.json','native_original':str(original),'native_byteexact_copy':True,
    'previous_person_scene_candidate_input':False,'native_retouch_resize_alpha_repair':False},
   'review':{'status':'awaiting-author-review','author_approved_exact_new_pixels':False,'active_in_pages':False,
    'global_canon_promoted':False,'production_print_approved':False,'record':erel+'/visual-review01.json'},
   'proposed_placement':placement}
  entries[outkey]=entry;raw=raw.replace('  foglar:\n','  foglar:\n'+textwrap.indent(yaml.safe_dump({outkey:entry},allow_unicode=True,sort_keys=False,width=110),'    '),1)
 uses=0
 for inp in q['actual_inputs']:
  if inp['path'].split('/')[1]!=subject:continue
  matches=[(k,v) for k,v in entries.items() if v.get('image')==inp['path']];assert len(matches)==1,(subject,inp['path'])
  k,v=matches[0];use={'output':source,'role':inp['role'],'input_sha256':inp['sha256'],'request':erel+'/request01.json',
   'shared_actual_call_id':call,'actual_direct_files_from_this_source':1,'not_an_additional_model_call':True}
  if inp.get('native_crop'):use['native_crop']=inp['native_crop']
  v.setdefault('generation_uses',[]).append(use);changes[k]=v;uses+=1
 for k,v in changes.items():raw=replace(raw,k,v)
 assert yaml.safe_load(raw)==expected
 assert {k:v for k,v in data.items() if k!='styles'}=={k:v for k,v in expected.items() if k!='styles'}
 assert path.read_text()==baseline;path.write_text(raw)
 catalognotes.append({'subject':subject,'new_output_entries':int(subject=='daniel'),'actual_source_uses_appended':uses,'old_actual_provenance_and_global_roots_exact':True})
write('catalog-updates.json',catalognotes)

path=root/'04_objects/daniel/lineage.xml';raw=path.read_text();baseline=raw;oldgraph=ET.fromstring(raw)
(e/'write-before-daniel-lineage.xml').write_text(raw)
suffix='P7W3-Daniel15-overhead01-20261205';eid='ev-'+suffix;iid='img-'+suffix;pid='prompt-'+suffix
ev=ET.Element('record',id=eid,source=erel+'/creation01.json',sha256=sha(e/'creation01.json'),locator='whole-file')
ET.SubElement(ev,'excerpt').text='ONE actual fresh built-in whole overhead scene, FIVE direct original images: WHOLE D15, EXACT SAME native D15 head, EMPTY NONCHARACTER wall/cot/trunk/towel background, EMPTY cot reference, actual NONCHARACTER pen. No prior people scene/candidate input. Native exact, newW3 OFF pending author selection.'
img=ET.Element('image',id=iid,source=source,sha256=c['native_sha256'],width='1536',height='1024',style='foglar',scope='chapter',entry=outkey,evidence=eid)
ET.SubElement(img,'label').text='P7W3 návrh01 — Daniel15 kolmo shora na lehátku'
prompt=ET.Element('prompt',id=pid,origin='recorded',source=q['actual_prompt'],sha256=q['prompt_sha256'],evidence=eid)
ET.SubElement(prompt,'label').text='P7W3 actual overhead prompt01';ET.SubElement(prompt,'text').text=(root/q['actual_prompt']).read_text()
nodes=[img,prompt];edges=[]
for index,inp in enumerate(q['actual_inputs'],1):
 matches=[n for n in oldgraph.findall('nodes/image') if n.get('source')==inp['path'] and n.get('sha256')==inp['sha256']]
 if matches:parent=matches[-1].get('id')
 else:
  parent=f'img-{suffix}-direct-input{index}';n=ET.Element('image',id=parent,source=inp['path'],sha256=inp['sha256'],
   width=str(inp['native_size'][0]),height=str(inp['native_size'][1]),style='foglar',scope='support',evidence=eid)
  ET.SubElement(n,'label').text=inp['role'];nodes.append(n)
 edge=ET.Element('edge',id=f'edge-{suffix}-input{index}',**{'from':parent,'to':iid},
  role='identity' if index==1 else 'face' if index==2 else 'style' if index==5 else 'context',certainty='documented',evidence=eid)
 ET.SubElement(edge,'note').text=inp['role'];edges.append(edge)
edges.append(ET.Element('edge',id='edge-'+suffix+'-prompt',**{'from':pid,'to':iid},role='prompt',certainty='documented',evidence=eid))
for tag,items in [('evidence',[ev]),('nodes',nodes),('edges',edges)]:raw=raw.replace('</'+tag+'>','\n'.join(ET.tostring(n,encoding='unicode') for n in items)+'\n  </'+tag+'>',1)
graph=ET.fromstring(raw)
for tag in ('references','drawingPolicy','scope','construction'):assert ET.tostring(graph.find(tag))==ET.tostring(oldgraph.find(tag))
for tag in ('nodes','edges','evidence'):
 a={n.get('id'):ET.tostring(n) for n in oldgraph.find(tag)};b={n.get('id'):ET.tostring(n) for n in graph.find(tag)};assert all(b[k]==v for k,v in a.items())
assert path.read_text()==baseline;path.write_text(raw)
write('lineage-update.json',{'new_actual_MODEL_nodes':1,'new_recorded_prompt_nodes':1,'new_support_nodes':len(nodes)-2,
 'actual_direct_input_edges':5,'prompt_edges':1,'previous_people_scene_input_edges':0,
 'all_old_nodes_edges_prompts_refs_policy_construction_exact':True,
 'full_graph_validation':'Known unrelated preexisting dangling P7W4 LOCAL30 reference; full-graph validity not claimed. New five parent path/hash/edge types and prompt checked explicitly.'})

assert page.read_bytes()==proposed and sha(dest)==c['native_sha256']
assert any(not item['active'] and item['image']==source for group in catalog(root,doc,'P7W3') for item in group['items'])
beforepages=json.loads((e/'before-pages-sha256.json').read_text())
concurrent=[p for p,d in beforepages.items() if p!='02_pages/page7.xml' and (not (root/p).exists() or sha(root/p)!=d)]
write('verification-final.json',{'status':'complete-new-P7W3-overhead-Daniel01-proposal-OFF','native_output':source,
 'native_sha256':c['native_sha256'],'native_size':size,'native_bytes_equal_tool_original':True,
 'actual_new_MODEL_calls':1,'actual_new_direct_image_inputs':5,'usage_counted_once_not_per_catalog':True,
 'previous_person_scene_candidate_input':False,'new_W3_art_and_frame_OFF_both_modes':True,
 'current_live_P7W1_W2_and_fullpage_RGBA_exact':True,'all_old_window_XML_rendernodes_frozen_RAW_exact':True,
 'old_snapshot_count':len(oldsnaps),'new_actual_MODEL_snapshots':1,'actual_MODEL_snapshot_inputs':5,'new_LOCAL_snapshots':0,
 'new_aperture':[82,871,840,1376],'native_sampling_ppi':placement['native_sampling_ppi'],
 'guard_frame_min300_pass':True,'old_actual_creation_provenance_and_global_roots_exact':True,
 'source_hashes_unchanged':all(sha(root/i['path'])==i['sha256'] for i in q['actual_inputs']),
 'other_pages_written_by_task':0,'concurrent_other_page_changes_preserved':concurrent,
 'new_exact_native_author_approved':False,'global_canon_promoted':False,'production_print_approved':False,
 'framed_proposal':out.relative_to(root).as_posix()})
agents=root/'AGENTS.md';raw=agents.read_text();prefix='## Pracovní data Codexu\n\n';assert raw.startswith(prefix)
note='CURRENT P7W3 TRUE OVERHEAD DANIEL15 COT WHOLE01 PROPOSAL 2026-12-05: Author "P7W3 potrebujeme v navaznosti na predchozi udelat zaber seshora na Daniela" requests nextcamera aftersideW1/head-endW2. ONEactualfreshbuiltin/FIVEtrue directfiles ONLY WHOLEcurrentD15 + EXACT SAME ownnativeHEAD + EMPTY NONCHARwall/cot/trunk/towelBG02 + EMPTYcotreference +actualNONCHARpen. ZEROpreviouspeople-scene/candidateinputs. New native1536x1024RGB/'+c['native_sha256']+' byteexact '+source+': clearstraightdown cot/mattress/pillow/trunklid/floor, DheadLEFT-feetRIGHT/supine/twobentknees/twobarefeet onmattress/opaqueWHITEbriefs/SQUAREglasses/dryRIGHTscuffs IMAGEBOTTOM/cleanLEFTtowardwallTOP; handsrelaxedbesidetorso, Danielsolevisibleperson. Kneesreturned somewhatapart/foreshortened, approximatejointQA/hiddenlengthsuncalibrated/newlikenessawaitsreview. NewW3geometry758x505 at82,871/frame790x537 at66,855 chosenafteractual3:2native toretainfullhead-feet-cot withoutstretch/resample. Newartandframe OFF BOTHmodes, selectednative proposalonly; currentACTIVE W1/W2/fullpageRGBA/ALLoldwindowXML-rendernodes/frozenRAW and globalD15roots EXACT. ONEactual5inputMODELsnapshot/ZEROnewLOCALsnapshots. Dcatalogoneoutput/fiveparents trueuse each acrossD-tent-cot-workday; usageONCE1/5, notpercatalog. SharedDlineage rawappend actualMODEL01/prompt/FIVEtrueinputedges/promptedge/necessaryNONCHARsupportnodes only, oldnodes-edges-prompts-refs-policy-constructionexact. Fullgraph retains knownunrelateddanglingP7W4 LOCAL30reference, notclaimedgloballyvalid. Guard/frame/min300 PASS(~607.92nativegridPPI), noactivation/globalpromotion/nativeedit/garment-removal/productionprintapproval. Evidence00_draft/archive/P7W3-Daniel15-overhead-2026-12-05/ incl request01/creation01/placement01/visual-review01/lineage-update/verification-final; promptprompts/P7W3-Daniel15-true-overhead-cot-continuity-whole01.md; framedproposalexports/P7W3-overhead-Daniel/P7W3-overhead-proposal01.png. Supersedes onlyblankthirdwindow/proposednextcamera, notapprovedpreviouswindows.'
agents.write_text(prefix+note+'\n\n'+raw[len(prefix):])
print(json.dumps({'native':source,'sha256':c['native_sha256'],'new_window':'P7W3','art_frame_OFF':True,'live_RGBA_exact':True,'proposal':out.relative_to(root).as_posix(),'new_calls':1,'new_inputs':5},ensure_ascii=False))
