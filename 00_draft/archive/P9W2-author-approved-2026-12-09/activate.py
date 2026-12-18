"""Activate the author's exact approved P9W2 candidate; no generation."""
from pathlib import Path
import collections,copy,hashlib,io,json,re,time,urllib.request
import xml.etree.ElementTree as ET
import yaml
from PIL import Image,ImageChops
from render import xml
from render.assets import resolve
from render.edit import save_page,validate_page_change,signature
from render.resolution import audit_page
from render.coverage import audit_frames
from render.quality import update_page
from orchestrator.planning import locked,ResourceConflict
from orchestrator.proof_cache import page_proof
from orchestrator.composition import atomic_bytes,render_preview
from orchestrator.composition_variants import select
from orchestrator.object_lineage import load_lineage
from orchestrator.asset_storage import synchronize

R=Path.cwd();TASK='P9W2-author-approved-2026-12-09'
A=R/'00_draft/archive'/TASK;E=R/'exports'/TASK;P=R/'02_pages/page9.xml'
KEY='P9W2-fresh-canon-faces-whole03';WID='P9W2'
SOURCE='03_composition/foglar/009_010/P9W2-fresh-own-faces-front-Spike-white-LOCAL06.png'
LETTERING=('P9W2-fresh-close-guitar-petra-balloon01', 'P9W2-fresh-close-guitar-petra-dialogue01', 'P9W2-fresh-close-guitar-adela-balloon01', 'P9W2-fresh-close-guitar-adela-dialogue01')
BALNAMES=('04_objects/bublina/foglar/P9W2-fresh-close-guitar-petra-balloon-LOCAL01.png','04_objects/bublina/foglar/P9W2-fresh-close-guitar-adela-balloon-LOCAL01.png')
APPROVED_SOURCES={SOURCE,*BALNAMES}
ACTIVE={KEY,*LETTERING}
PREVIEW=R/'exports/P9W2-fresh-campfire-2026-12-08/P9W2-fresh-canon-faces-proposal03.png'
SNAP=rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>'
LAYER=rb'<layer\b[^>]*?/>|<layer\b[^>]*>.*?</layer>'
WINDOW=rb'<window\b[^>]*>.*?</window>'
def sha(b):return hashlib.sha256(b).hexdigest()
def js(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def delta(a,b):return ImageChops.difference(a.convert('RGBA'),b.convert('RGBA')).getbbox(alpha_only=False)
def transact(fn):
 for attempt in range(120):
  try:
   with locked(R):return fn()
  except ResourceConflict as ex:
   if ex.code!='planning_busy' or attempt==119:raise
   time.sleep(1)
def raw_layers(data):
 part=data[data.rfind(b'<render'):data.rfind(b'</render>')]
 return {ET.fromstring(m.group()).get('key'):m.group() for m in re.finditer(LAYER,part,re.S)}
def stable(doc,before,changed):
 out=xml.serialize(doc).encode();groups={}
 for m in re.finditer(SNAP,before,re.S):
  n=ET.fromstring(m.group());groups.setdefault((n.get('source'),n.get('sha256')),[]).append(m.group())
 def restore(m):
  n=ET.fromstring(m.group());return groups[(n.get('source'),n.get('sha256'))].pop(0)
 out=re.sub(SNAP,restore,out,flags=re.S)
 originals=raw_layers(before);start=out.rfind(b'<render');end=out.rfind(b'</render>')
 def layer(m):
  k=ET.fromstring(m.group()).get('key');return m.group() if k in changed else originals[k]
 out=out[:start]+re.sub(LAYER,layer,out[start:end],flags=re.S)+out[end:]
 windows={ET.fromstring(m.group()).get('id'):m.group() for m in re.finditer(WINDOW,before,re.S)}
 out=re.sub(WINDOW,lambda m:m.group() if ET.fromstring(m.group()).get('id')==WID else windows[ET.fromstring(m.group()).get('id')],out,flags=re.S)
 return out
def build(before):
 doc=xml.parse(before);w=doc.find(f"windows/window[@id='{WID}']");changed=set()
 for n in doc.findall('render/layer'):
  if n.get('window')!=WID or n.get('image','').startswith('04_objects/frames/'):continue
  original=ET.tostring(n);value='false' if n.get('key') in ACTIVE else 'true'
  n.set('disabled',value);n.set('layersDisabled',value)
  if n.get('key') in LETTERING:n.attrib.pop('layersDisabled')
  if n.get('key')==KEY:n.set('label','Schválená nová kresba — vlastní tváře, Spike04')
  if original!=ET.tostring(n):changed.add(n.get('key'))
 w.set('renderMode','composition');w.find('generation').set('output','/my-red-star/'+SOURCE)
 comp=w.find('generation/composition');comp.set('status','approved')
 selected=comp.find("selected[@style='foglar']")
 if selected is None:selected=ET.SubElement(comp,'selected',style='foglar')
 selected.set('source','/my-red-star/'+SOURCE)
 update_page(doc,R,only=list(APPROVED_SOURCES));return stable(doc,before,changed)

def activate():
 before=P.read_bytes();doc=xml.parse(before);source=doc.find(f"render/layer[@key='{KEY}']")
 assert source is not None and source.get('image')==SOURCE
 out=build(before);active=page_proof(R,P,out)[0];old=page_proof(R,P,before)[0]
 assert delta(active.crop((66,855,856,1600)),Image.open(PREVIEW)) is None
 bbox=delta(active,old)
 if bbox:assert bbox[0]>=66 and bbox[1]>=855 and bbox[2]<=856 and bbox[3]<=1600
 validate_page_change(R,P,out,before=before)
 cdoc=xml.parse(out);select(R,cdoc,WID,SOURCE);cdoc.find(f"windows/window[@id='{WID}']").set('renderMode','composition')
 composition=xml.serialize(cdoc).encode();validate_page_change(R,P,composition,before=out)
 assert delta(active,page_proof(R,P,composition)[0]) is None
 assert not audit_frames(R,P,documents={P:out},required_windows=(WID,))
 quality=audit_page(R,P,documents={P:out});assert quality['print_quality_pass'];js(A/'print-quality.json',quality)
 before_snap=collections.Counter(m.group() for m in re.finditer(SNAP,before,re.S));after_snap=collections.Counter(m.group() for m in re.finditer(SNAP,out,re.S));assert before_snap==after_snap
 oldlayers,newlayers=raw_layers(before),raw_layers(out)
 assert oldlayers.keys()==newlayers.keys()
 for key,raw in oldlayers.items():
  n=ET.fromstring(raw)
  if n.get('window')!=WID or n.get('image','').startswith('04_objects/frames/'):assert newlayers[key]==raw
  else:
   updated=ET.fromstring(newlayers[key]);n.attrib={k:v for k,v in n.attrib.items() if k not in ('disabled','layersDisabled','label')};updated.attrib={k:v for k,v in updated.attrib.items() if k not in ('disabled','layersDisabled','label')};assert signature(n)==signature(updated)
 art=[n for n in xml.parse(out).findall('render/layer') if n.get('window')==WID and n.get('disabled')!='true' and not n.get('image','').startswith('04_objects/frames/')]
 assert {n.get('key') for n in art}==ACTIVE
 pages={str(p.relative_to(R)):sha(p.read_bytes()) for p in (R/'02_pages').glob('page*.xml')}
 hashes={n.get('image'):sha(resolve(R,n.get('image')).read_bytes()) for n in doc.findall('render/layer') if n.get('image') and resolve(R,n.get('image')).is_file()}
 approval=dict(author_request='Ok',approval_context='Acceptance of exact lastshown corrected P9W2 proposal03 (native05-white06) after likeness feedback; activation within ongoing regeneration/replacement task',approved_scope='Exact lastshown corrected five-visible-person close guitar scene05-white06 plus both procedural balloons and both original editable dialogues, same placements/frame/paper for current P9W2 use',approved_preview=str(PREVIEW.relative_to(R)),approved_preview_sha256=sha(PREVIEW.read_bytes()),source=SOURCE,source_sha256=hashes[SOURCE],layer=KEY,placement=source.attrib,lettering=[dict(key=k,attributes=doc.find(f"render/layer[@key='{k}']").attrib,text=ET.tostring(doc.find(f"render/layer[@key='{k}']/text"),encoding='unicode') if doc.find(f"render/layer[@key='{k}']/text") is not None else None) for k in LETTERING],new_MODEL_calls=0,new_image_inputs=0,new_source_PNG=0,global_character_canons_changed=False,new_girl_global_master_approval_inferred=False,production_print_approved=False)
 js(A/'approval.json',approval);(A/'before-page9.xml').write_bytes(before);js(A/'baseline.json',dict(page_sha256=pages,source_sha256=hashes))
 save_page(R,P,out,before=before);atomic_bytes(R/'06_print/page9.png',render_preview(R,P,out))
 active.crop((66,855,856,1600)).save(E/'P9W2-approved-active.png')
 js(A/'activation.json',dict(status='saved',page_sha256=sha(out),full_delta=bbox,old_frozen_snapshots=len(list(re.finditer(SNAP,before,re.S))),new_snapshots=0,Layers_equals_Composition=True,approved_RGBA_exact=True,all_other_render_RAW_exact=True))
 return out

if not (A/'activation.json').exists():transact(activate)
print('ACTIVATED_APPROVED_P9W2',flush=True)

def metadata():
 evidence=str((A/'approval.json').relative_to(R));evidence_sha=sha((A/'approval.json').read_bytes());counts={}
 for subject in ('camp-girl','daniel','spike','petra','adela','bublina'):
  path=R/'04_objects'/subject/(subject+'.yaml');before=yaml.safe_load(path.read_text());doc=copy.deepcopy(before);count=0
  for style in doc.get('styles',{}).values():
   for entry in style.values():
    if not isinstance(entry,dict) or entry.get('image') not in APPROVED_SOURCES:continue
    entry.setdefault('historical_reviews',[])
    if entry.get('review') not in entry['historical_reviews']:entry['historical_reviews'].append(copy.deepcopy(entry.get('review')))
    entry['status']='approved';entry.setdefault('review',{}).update(exact_new_pixels_author_reviewed=True,activated=True)
    for use in entry.get('referenced_in',[]):
     if use.get('page')=='02_pages/page9.xml' and use.get('window')==WID:use.update(active=True,role='active-whole-scene')
    entry['author_approval']=dict(status='approved-for-current-page-use',evidence=evidence,evidence_sha256=evidence_sha,page='02_pages/page9.xml',window=WID,preview_sha256=sha(PREVIEW.read_bytes()),global_canon_promoted=False);count+=1
  assert count==(2 if subject=='bublina' else 1)
  for key in before.keys()-{'styles'}:assert before[key]==doc[key]
  for name,style in before['styles'].items():
   for key,entry in style.items():
    if entry.get('image') not in APPROVED_SOURCES:assert entry==doc['styles'][name][key]
    else:assert entry['provenance']==doc['styles'][name][key]['provenance']
  path.write_text(yaml.safe_dump(doc,allow_unicode=True,sort_keys=False,width=100));counts[subject]=count
 graphpath=R/'04_objects/camp-girl/lineage.xml';tree=ET.parse(graphpath);graph=tree.getroot()
 if graph.find("evidence/record[@id='P9W2-author-approved-active']") is None:
  record=ET.SubElement(graph.find('evidence'),'record',id='P9W2-author-approved-active',source=evidence,sha256=evidence_sha,locator='whole-file');ET.SubElement(record,'excerpt').text='Author accepts exact lastshown corrected P9W2 native05-white06 scene, both balloons and original editable dialogues with Ok. Activation is within the ongoing regeneration/replacement task. Current page use only; no new generation or global main-character canon change.'
  ET.indent(tree,space='  ');tree.write(graphpath,encoding='utf-8',xml_declaration=True)
 graph=load_lineage(R,graphpath);synchronize(R)
 js(A/'approval-publication.json',dict(catalog_entries_approved=counts,new_lineage_evidence=1,new_lineage_nodes=0,new_lineage_edges=0,lineage_validation='PASS',warnings=graph.get('warnings',[]),actual_creation_records_and_global_master_fields_immutable=True))
if not (A/'approval-publication.json').exists():transact(metadata)
print('APPROVAL_METADATA_SAVED',flush=True)

out=P.read_bytes();doc=xml.parse(out);active=page_proof(R,P,out)[0]
assert delta(active.crop((66,855,856,1600)),Image.open(PREVIEW)) is None
assert delta(active,Image.open(R/'06_print/page9.png')) is None
from orchestrator.window_render import managed
native=copy.deepcopy(doc)
native.find(f"windows/window[@id='{WID}']").set('renderMode','layers')
for n in managed(native,WID):n.set('disabled',n.get('layersDisabled','true'))
native_bytes=xml.serialize(native).encode()
validate_page_change(R,P,native_bytes,before=out)
assert delta(active,page_proof(R,P,native_bytes)[0]) is None
baseline=json.loads((A/'baseline.json').read_text())
assert all(sha(resolve(R,p).read_bytes())==digest for p,digest in baseline['source_sha256'].items())
assert all(sha((R/p).read_bytes())==digest for p,digest in baseline['page_sha256'].items() if p!='02_pages/page9.xml')
if not (A/'http-proof.json').exists():
 print('LOCAL_CHECKS_PASS_PENDING_HTTP',flush=True)
 raise SystemExit(0)
http=json.loads((A/'http-proof.json').read_text())
assert http['page_sha256']==sha(out)
http=http['HTTP']
js(A/'verification-final.json',dict(status='COMPLETE-author-approved-P9W2-active',exact_lastshown_framed_RGBA=True,Layers_equals_actual_Composition_RGBA=True,print_PNG_equals_active_RGBA=True,HTTP_page_full_RGBA_exact=True,minimum300_print_quality='PASS',frame='PASS',native_and_Composition_saveguards='PASS',old_frozen_RAW_exact=True,new_snapshots=0,new_MODEL_calls=0,new_image_inputs=0,new_source_PNG=0,all_source_PNG_SHA_alpha_whole_transforms_exact=True,all_other_window_render_RAW_and_page_RGBA_exact=True,other_pages_written=False,global_main_character_canons_changed=False,production_print_approved=False,whole_drawing600reserve_certified=False,HTTP=http,canonical_page_sha256=sha(out),active_preview=str((E/'P9W2-approved-active.png').relative_to(R))))
print('VERIFIED_HTTP_AND_EXACT_APPROVED_RGBA',flush=True)
