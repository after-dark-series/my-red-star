from pathlib import Path
from copy import deepcopy
import hashlib,json,re,sys,textwrap,xml.etree.ElementTree as ET
import yaml
from PIL import Image,ImageChops
root=Path('/Users/landrisek/workspace/my-red-star');sys.path.insert(0,str(root))
from render import xml
from render.edit import signature,save_page,validate_page_change
from render.coverage import audit_frames
from render.resolution import audit_page
from orchestrator.proof_cache import page_proof
from orchestrator.composition import render_preview,atomic_bytes
from orchestrator.composition_variants import authored_source
e=Path(__file__).parent;erel=e.relative_to(root).as_posix()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(n,v):(e/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
source='03_composition/foglar/016_017/P16W5-reading-first-layout-Adela-fuller-thighs-whole-native06.png'
digest='56c6a1d19bab40afbd1742a4a94a88d137f8c116bbf8073a38aee24e8cd0030c'
key='P16W5-reading-first-layout-fuller-thighs-proposal06';assert sha(root/source)==digest
prior=root/'00_draft/archive/P16W5-reading-first-layout-fuller-Adela-thighs-2026-12-05'
creation=json.loads((prior/'creation06.json').read_text())
page=root/'02_pages/page16.xml';before=page.read_bytes();doc=xml.parse(before)
assert not (e/'before-page16.xml').exists(),'Approval already started; inspect before rerunning.'
(e/'before-page16.xml').write_bytes(before)
pages={p.relative_to(root).as_posix():sha(p) for p in (root/'02_pages').rglob('*.xml')}
write('before-pages-sha256.json',pages)
oldnodes={n.get('key'):deepcopy(n) for n in doc.findall('render/layer')}
oldsnap=re.findall(rb'<snapshot\b.*?</snapshot>',before,re.S)
oldwindows={n.get('id'):ET.tostring(n) for n in doc.findall('windows/window') if n.get('id')!='P16W5'}
original_frame=signature(next(n for n in doc.findall('render/layer') if n.get('key')=='P16W5-rest-frame'))
oldproof,dpi=page_proof(root,page,before)
panel=doc.find("windows/window[@id='P16W5']")
old_geometry=ET.tostring(panel.find('geometry'))
target=next(n for n in doc.findall('render/layer') if n.get('key')==key)
approved_target=deepcopy(target)
for n in doc.findall('render/layer'):
 if n.get('window')=='P16W5' and n.get('key')!='P16W5-rest-frame':
  active=n is target
  n.set('disabled','false' if active else 'true');n.set('layersDisabled','false' if active else 'true')
panel.set('renderMode','composition')
panel.find('generation').set('output','/my-red-star/'+source)
panel.find("generation/composition/selected[@style='foglar']").set('source','/my-red-star/'+source)
description='Po společném sběru odpočívají Adéla a Daniel vedle sebe v chmelové řadě, s hlavami podepřenými složeným oblečením. Adéla v popředí leží na zádech s pokrčenými koleny a oběma bosými chodidly na zemi; má plnější stehna, černý dvouramínkový vršek, bílé neprůhledné kalhotky, slamák, nízký culík, stéblo u úst a náramek na levém kotníku. Jednou rukou jemně hladí Daniela ve vlasech, druhou má volně vedle těla. Daniel za ní čte knihu, kterou drží oběma rukama nad hrudí; má vlastní tvář15, hranaté brýle, holý horní trup, tmavé kraťasy a plátěnky, suché oděrky pouze na pravé straně. Jedno koleno má pokrčené, druhou nohu delší. Oba přesně18letí dospělí. Klidný boční šikmý záběr, beze slov. Autorem schválená přesná společná kresba06; předchozí práce i následné dokončení směny zůstávají v ději.'
old_description=panel.findtext('description');panel.find('description').text=description
scene=panel.find('scene');scene.clear()
for index,inp in enumerate(creation['actual_inputs'],1):
 ET.SubElement(scene,'object',id=('daniel' if index==1 else 'adela' if index==3 else 'daniel-own-head-detail' if index==2 else 'pen-style'),source='/my-red-star/'+inp['path'],type='character' if index in (1,3) else 'reference')
story=doc.find('story');assert story.text.count(old_description)==1
story.text=story.text.replace(old_description,description)
intro='Po přenášení plného koše a blízkém společném sběru si Adéla na chvíli odpočine v chmelové řadě, s odloženou košilí a sukní pod hlavou.'
assert story.text.count(intro)==1
story.text=story.text.replace(intro,'Po přenášení plného koše a blízkém společném sběru si Adéla s Danielem na chvíli odpočinou vedle sebe v chmelové řadě, s odloženým oblečením pod hlavami; Daniel si čte a Adéla ho hladí ve vlasech.')
proposed=xml.serialize(doc).encode()
assert all(raw in proposed for raw in oldsnap)
assert len(re.findall(rb'<snapshot\b',proposed))==len(oldsnap)
assert {n.get('id'):ET.tostring(n) for n in doc.findall('windows/window') if n.get('id')!='P16W5'}==oldwindows
assert ET.tostring(panel.find('geometry'))==old_geometry
for n in doc.findall('render/layer'):
 old=oldnodes[n.get('key')]
 if n.get('window')=='P16W5' and n.get('key')!='P16W5-rest-frame':
  a=deepcopy(n);b=deepcopy(old)
  for attr in ('disabled','layersDisabled'):a.attrib.pop(attr,None);b.attrib.pop(attr,None)
  assert signature(a)==signature(b)
 else:assert signature(n)==signature(old)
assert signature(next(n for n in doc.findall('render/layer') if n.get('key')=='P16W5-rest-frame'))==original_frame
newproof,_=page_proof(root,page,proposed)
approved_crop=Image.open(root/'exports/P16W5-Adela-Daniel-reading/P16W5-first-layout-fuller-thighs-proposal06.png').convert('RGBA')
assert ImageChops.difference(newproof.crop((892,1635,1682,2172)).convert('RGBA'),approved_crop).getbbox() is None
diff=ImageChops.difference(oldproof.convert('RGB'),newproof.convert('RGB'))
outside=diff.copy();outside.paste((0,0,0),(892,1635,1682,2172));assert outside.getbbox() is None
layers=deepcopy(doc);layers.find("windows/window[@id='P16W5']").set('renderMode','layers')
for n in layers.findall('render/layer'):
 if n.get('window')=='P16W5' and n.get('key')!='P16W5-rest-frame':n.set('disabled',n.get('layersDisabled','true'))
layersraw=xml.serialize(layers).encode();layerproof,_=page_proof(root,page,layersraw)
assert ImageChops.difference(newproof.convert('RGBA'),layerproof.convert('RGBA')).getbbox() is None
validate_page_change(root,page,proposed,before=before)
frames=audit_frames(root,page,documents={page:proposed},required_windows=('P16W5',));assert not frames,frames
quality=audit_page(root,page,documents={page:proposed});assert quality['print_quality_pass']
write('quality.json',quality);write('frames.json',frames)
write('approval.json',{'date':'2026-12-05','instruction':'To je ono, použij tuhle verzi do okna 16/5.',
 'native':source,'native_sha256':digest,'approved_preview':'exports/P16W5-Adela-Daniel-reading/P16W5-first-layout-fuller-thighs-proposal06.png',
 'preview_sha256':sha(root/'exports/P16W5-Adela-Daniel-reading/P16W5-first-layout-fuller-thighs-proposal06.png'),
 'scope':'Exact whole06 and shown placement/frame in P16W5, author approves current displayed scene, no global canon or production print approval.',
 'new_MODEL_calls':0,'new_input_images':0,'new_artwork_LOCAL_operations':0,'new_snapshots':0})
png=render_preview(root,page,proposed,max_size=0)
save_page(root,page,proposed,before=before)
atomic_bytes(root/'06_print/page16.png',png)
with Image.open(root/'06_print/page16.png') as published:
 assert ImageChops.difference(published.convert('RGBA'),newproof.convert('RGBA')).getbbox() is None
newproof.crop((892,1635,1682,2172)).save(root/'exports/P16W5-Adela-Daniel-reading/P16W5-reading06-ACTIVE.png')
(e/'active-page16.xml').write_bytes(proposed)

def replace(raw,key,value):
 token='    '+key+':\n';start=raw.index(token)
 m=re.search(r'(?m)^(?:    [^ \n][^\n]*:|  [^ \n][^\n]*:|[^ \n][^\n]*:)',raw[start+len(token):])
 end=start+len(token)+m.start() if m else len(raw)
 return raw[:start]+textwrap.indent(yaml.safe_dump({key:value},allow_unicode=True,sort_keys=False,width=110),'    ')+raw[end:]
catalog_notes=[]
old_images={'04_objects/adela/foglar/Adela-chmel-canon12-angle-C-neutral-wrist-resting-hand-native09.png',
 '03_composition/foglar/016_017/P16W5-approved-C09-rest-art-LOCAL01.png',
 '04_objects/backgrounds/foglar/P16W5-empty-hop-ground-rest-native01.png'}
for subject in ('adela','daniel','backgrounds'):
 p=root/f'04_objects/{subject}/{subject}.yaml';raw=p.read_text();baseline=raw;data=yaml.safe_load(raw);expected=deepcopy(data)
 (e/f'before-{subject}.yaml').write_text(raw);changes={}
 for k,v in expected['styles']['foglar'].items():
  if v.get('image')==source:
   provenance=deepcopy(v['provenance']);v['status']='approved';v['candidate']=False
   v.setdefault('review_history',[]).append(deepcopy(v['review']))
   v['review'].update(status='author-approved-exact-native-and-P16W5-placement',author_approved_exact_new_pixels=True,
    active_in_pages=True,approval_record=erel+'/approval.json',global_canon_promoted=False,production_print_approved=False)
   for ref in v.get('referenced_in',[]):
    if ref.get('page')=='02_pages/page16.xml' and ref.get('window')=='P16W5':
     ref.update(role='active-author-approved-exact-whole06-both-modes',active=True,approval_record=erel+'/approval.json')
   v['active_placement']={'window':'P16W5','key':key,'x':float(target.get('x')),'y':float(target.get('y')),
    'scale':float(target.get('scale')),'clip':[908,1651,1666,2156],'disabled':False,'layersDisabled':False,'approval_record':erel+'/approval.json'}
   assert v['provenance']==provenance;changes[k]=v
  elif v.get('image') in old_images:
   refs=[ref for ref in v.get('referenced_in',[]) if ref.get('page')=='02_pages/page16.xml' and ref.get('window')=='P16W5']
   if not refs:continue
   v.setdefault('use_history',[]).append({'previous_P16W5_status':v.get('status'),'superseded_by':source,'record':erel+'/approval.json'})
   for ref in refs:ref.update(role='retained-OFF-history-after-approved-reading06',active=False)
   if v.get('review') is not None:v['review']['active_in_pages']=False
   v['status']=('author-approved-exact-C09-source-retained-OFF-P16W5' if 'native09' in v['image'] else 'retained-inactive-P16W5-prior-rest-context')
   changes[k]=v
 for k,v in changes.items():raw=replace(raw,k,v)
 assert yaml.safe_load(raw)==expected
 assert {k:v for k,v in data.items() if k!='styles'}=={k:v for k,v in expected.items() if k!='styles'}
 assert p.read_text()==baseline;p.write_text(raw)
 catalog_notes.append({'subject':subject,'updated_entries':list(changes),'global_roots_and_actual_creation_provenance_exact':True})
write('catalog-updates.json',catalog_notes)

p=root/'04_objects/daniel/lineage.xml';raw=p.read_text();baseline=raw;oldgraph=ET.fromstring(raw)
(e/'before-daniel-lineage.xml').write_text(raw)
ev=ET.Element('record',id='ev-P16W5-reading06-author-approved-20261205',source=erel+'/approval.json',sha256=sha(e/'approval.json'),locator='whole-file')
ET.SubElement(ev,'excerpt').text='Author explicitly approves exact native whole06 56c6a1d19bab40afbd1742a4a94a88d137f8c116bbf8073a38aee24e8cd0030c and displayed P16W5 placement. Existing06 card ON both modes, former soloC09/background/context OFF retained. No new MODEL/image inputs/artwork/snapshot/global canon/production print approval; original actual creation immutable.'
raw=raw.replace('</evidence>',ET.tostring(ev,encoding='unicode')+'\n  </evidence>',1)
graph=ET.fromstring(raw)
for tag in ('nodes','edges','references','drawingPolicy','scope','construction'):assert ET.tostring(graph.find(tag))==ET.tostring(oldgraph.find(tag))
assert [ET.tostring(n) for n in graph.find('evidence')][:len(oldgraph.find('evidence'))]==[ET.tostring(n) for n in oldgraph.find('evidence')]
assert p.read_text()==baseline;p.write_text(raw)

readme=root/'02_pages/README.md';text=readme.read_text();first=text.split('\n',1)[0];assert first.startswith('AKTUÁLNÍ P16:')
(e/'before-pages-README.md').write_text(text)
updated='AKTUÁLNÍ P16: pět oken. V závěrečném pravém W5 je autorem schválená společná kresba06: Adéla s plnějšími stehny odpočívá vedle čtoucího Daniela a hladí ho ve vlasech. Původní umístění i rám zůstávají, W4 je celé v užším levém rámu. Předchozí samostatná Adéla C09 je vypnutá historie. [Ověření](../'+erel+'/verification-final.json).'
assert readme.read_text()==text;readme.write_text(updated+text[len(first):])
plot=root/'00_draft/plot.md';text=plot.read_text();(e/'before-plot.md').write_text(text)
old='Po přenesení plného koše a společném sběru si Adéla na chvíli lehne na záda v chmelové řadě. Hlavu a ramena opře o složenou košili a sukni; jednu ruku má na břiše, druhou volně vedle těla s uvolněným zápěstím. Slamák kryje tvář, zpod krempy vyčnívá stéblo. Tichý zadní šikmý záběr uzavírá polední stránku před dokončováním směny.'
assert text.count(old)==1
new='Po přenesení plného koše a společném sběru odpočívají Adéla a Daniel vedle sebe v chmelové řadě, s hlavami podepřenými složeným oblečením. Adéla leží na zádech s pokrčenými koleny a oběma bosými chodidly na zemi; ve slaměném klobouku, černém vršku a bílých neprůhledných kalhotkách jednou rukou hladí Daniela ve vlasech. Daniel bez košile, v tmavých kraťasech a plátěnkách, drží oběma rukama otevřenou knihu a čte si. Klidný boční šikmý záběr uzavírá polední stránku před dokončováním směny. Autorem schválená přesná společná kresba06 v okně16/5.'
assert plot.read_text()==text;plot.write_text(text.replace(old,new))

assert page.read_bytes()==proposed and sha(root/source)==digest
assert authored_source(doc,'P16W5')==source
concurrent=[name for name,d in pages.items() if name!='02_pages/page16.xml' and (not (root/name).exists() or sha(root/name)!=d)]
write('verification-final.json',{'status':'complete-author-approved-reading06-ACTIVE-P16W5',
 'native':source,'native_sha256':digest,'same_existing06_placement_geometry_alpha_and_frame':True,
 'active_frame_RGBA_exact_reviewed_proof':True,'published_print_render_matches_approved_RGBA':True,
 'P16W5_Layers_Composition_RGBA_equal':True,'all_pixels_outside_W5_frame_exact':True,
 'other_windows_XML_RGBA_exact':True,'all_old_frozen_RAW_exact':True,'snapshot_count_unchanged':len(oldsnap),
 'existing06_card_ON_both_modes':True,'old_soloC09_background_LOCAL_context_OFF_retained':True,
 'native_pixels_transforms_clips_unchanged':True,'story_description_scene_selected_output_current':True,
 'guard_frame_min300_pass':True,'lineage_only_approval_evidence_added':True,
 'new_MODEL_calls':0,'new_input_images':0,'new_artwork_LOCAL_operations':0,'new_snapshots':0,
 'new_global_canon':False,'production_print_approved':False,'other_pages_written_by_task':0,
 'concurrent_other_page_changes_preserved':concurrent,'page16_sha256':sha(page),
 'active_preview':'exports/P16W5-Adela-Daniel-reading/P16W5-reading06-ACTIVE.png'})
agents=root/'AGENTS.md';raw=agents.read_text();prefix='## Pracovní data Codexu\n\n';assert raw.startswith(prefix)
note='CURRENT P16W5 READING06 EXACT AUTHORAPPROVED ACTIVE 2026-12-05: Author "To je ono, použij tuhle verzi do okna 16/5." approves exact lastshown native06/56c6a1d19bab40afbd1742a4a94a88d137f8c116bbf8073a38aee24e8cd0030c and unchanged758x505 viewport at908,1651/frame790x537 at892,1635. Existing06card ON BOTHmodes samewhole758/1536 uniformscale/x908/y1650.8333333333333/clip, selected+generationoutput now actualMODEL06, modeComposition. Old soloC09/emptyground/LOCALcontext OFF historyretained, originalnative/actualcreation/snapshots unchanged. Approvedparallelrest/Afullerthighs/ONEAnavel/onehandDhairs-otherbyhip/D15face/book/darkshorts-shoes/rightscuffs; headsonfoldedclothes, notclaimedbellycontact. FramedRGBA EXACT reviewed06proof; publishedprint/current/Layers/Composition equal, ALLoutsideW5frame/other4windows XML-RGBA/nativeplacements exact, alloldfrozenRAW/no newsnapshots. LiveW5story-description-scene and README/plot follow exactapprovedscene, no unrelatedP7plot edits. ScopedA/D06exactuse approval outsideimmutableactualcreation; priorC09approval retained inactive, BG/LOCALcurrentrefs OFF. SharedDlineage addsONEapprovalevidenceONLY/no oldnodes-edges-prompts-refs-policy-constructionedits. ZEROnewMODEL/inputuses/artworkLOCALoperations/usage/registry/snapshots/globalcanon/productionprintapproval. Guard/frame/min300 PASS, nativegrid~607.92PPI. Evidence00_draft/archive/P16W5-reading06-author-approved-2026-12-05/approval.json and verification-final.json; activeproofexports/P16W5-Adela-Daniel-reading/P16W5-reading06-ACTIVE.png. Supersedes only06proposalOFF/unapproved and C09currentselection, not retained actualgeneration/history.'
agents.write_text(prefix+note+'\n\n'+raw[len(prefix):])
print(json.dumps({'active':True,'window':'P16W5','native':source,'reviewed_RGBA_exact':True,'published':True,'both_modes_equal':True,'otherpage_concurrent':concurrent},ensure_ascii=False))
