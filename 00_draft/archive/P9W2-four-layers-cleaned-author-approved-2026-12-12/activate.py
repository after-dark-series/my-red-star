from pathlib import Path
from collections import Counter,defaultdict,deque
import copy,gzip,hashlib,io,json,re
import xml.etree.ElementTree as ET
from PIL import Image,ImageChops,ImageDraw
from render import xml,assets
from render.edit import save_page,validate_page_change,signature
from render.quality import update_page
from render.resolution import _store_record,audit_page
from render.coverage import audit_frames
from orchestrator.planning import locked
from orchestrator.asset_storage import publish,atomic
from orchestrator.composition import render_preview
from orchestrator.composition_variants import select
R=Path.cwd();T='P9W2-four-layers-cleaned-author-approved-2026-12-12';A=R/'00_draft/archive'/T;E=R/'exports'/T;A.mkdir(parents=True,exist_ok=True);E.mkdir(parents=True,exist_ok=True)
C=R/'cache/codex/P9W2-Daniel-thigh-hems-Python-2026-12-12';P=R/'02_pages/page9.xml';W='P9W2';CONTEXT='03_composition/foglar/008_009/P9W2-four-independent-cleaned-layers-LOCAL01.png'
SNAP=rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>';LAYER=rb'<layer\b[^>]*?/>|<layer\b[^>]*>.*?</layer>';WINDOW=rb'<window\b[^>]*>.*?</window>'
sha=lambda b:hashlib.sha256(b).hexdigest()
def js(p,d):atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def pixels(b):return Image.open(io.BytesIO(b) if isinstance(b,bytes) else b).convert('RGBA')
def same(a,b):return a.size==b.size and a.tobytes()==b.tobytes()
def raw_layers(data):
 part=data[data.rfind(b'<render'):data.rfind(b'</render>')];return {ET.fromstring(m[0]).get('key'):m[0] for m in re.finditer(LAYER,part,re.S)}
def stable(doc,before,changed):
 out=xml.serialize(doc).encode();queue=defaultdict(deque)
 for m in re.finditer(SNAP,before,re.S):queue[signature(ET.fromstring(m[0]))].append(m[0])
 out=re.sub(SNAP,lambda m:queue[signature(ET.fromstring(m[0]))].popleft(),out,flags=re.S);assert all(not q for q in queue.values())
 original=raw_layers(before);start=out.rfind(b'<render');end=out.rfind(b'</render>')
 def restore(m):
  key=ET.fromstring(m[0]).get('key');return m[0] if key in changed or key not in original else original[key]
 out=out[:start]+re.sub(LAYER,restore,out[start:end],flags=re.S)+out[end:];wins={ET.fromstring(m[0]).get('id'):m[0] for m in re.finditer(WINDOW,before,re.S)}
 return re.sub(WINDOW,lambda m:m[0] if ET.fromstring(m[0]).get('id')==W else wins[ET.fromstring(m[0]).get('id')],out,flags=re.S)
targets={
 '04_objects/tent/foglar/TEMP/P9W2-background-separated-native01.png':'04_objects/tent/foglar/P9W2-closed-tent-basin-separated-native01.png',
 '04_objects/petra/foglar/TEMP/P9W2-petra-separated-native01.png':'04_objects/petra/foglar/P9W2-departing-two-garments-separated-native01.png',
 '04_objects/daniel/foglar/TEMP/P9W2-Daniel-thigh-hems-cleaned-PythonLOCAL05b.png':'04_objects/daniel/foglar/P9W2-separated-waist-thigh-hems-cleaned-PythonLOCAL05b.png',
 '04_objects/nurse/foglar/TEMP/P9W2-nurse-separated-native01.png':'04_objects/nurse/foglar/P9W2-standing-sponge-separated-native01.png',
 '04_objects/bublina/foglar/TEMP/P9W2-standing-nurse-sponge-mouth-tail-600.png':'04_objects/bublina/foglar/P9W2-standing-nurse-sponge-mouth-tail-600.png'}
assert not (A/'activation.json').exists(),'Already activated.'
with locked(R):
 before=P.read_bytes();doc=xml.parse(before);staged=xml.read(C/'page9-P9W2-Daniel-thigh-hems-cleaned-TEMP.xml');frame=lambda d:d.find("render/layer[@key='P9W2-frame']")
 assert signature(frame(doc))==signature(frame(staged));assert signature(doc.find("windows/window[@id='P9W2']/geometry"))==signature(staged.find("windows/window[@id='P9W2']/geometry"))
 pages={str(p.relative_to(R)):sha(p.read_bytes()) for p in (R/'02_pages').glob('*.xml')};sources={}
 for p in (R/'02_pages').glob('page[0-9]*.xml'):
  for l in xml.read(p).findall('render/layer'):
   n=l.get('image')
   if n and assets.resolve(R,n).is_file():sources[n]=sha(assets.resolve(R,n).read_bytes())
 js(A/'baseline.json',dict(pages=pages,available_render_sources=sources,frozen_count=sum(len(list(re.finditer(SNAP,p.read_bytes(),re.S))) for p in (R/'02_pages').glob('page[0-9]*.xml'))));atomic(A/'page9-before.xml.gz',gzip.compress(before,mtime=0))
 mapping={n['virtual_renderer_source']:n for n in json.loads((C/'TEMP-source-mapping.json').read_text())['files']};published=[]
 for old,new in targets.items():
  item=mapping[old];source=R/item['actual_cache_source'];data=source.read_bytes();assert sha(data)==item['sha256'];publish(R,new,data);im=Image.open(source)
  _store_record(R,R/new,dict(path=new,output_px=list(im.size),returned_px=list(im.size),samples_per_output_pixel=[1,1],operation='fit',evidence='Actual immutable native / same-grid LOCAL cleaning or procedural tail. Existing recorded creation/LOCAL helper counted previously; activation0MODEL/no resampling.'))
  published.append(dict(source=item['actual_cache_source'],published=new,sha256=sha(data),size=list(im.size),mode=im.mode))
  if new.endswith('mouth-tail-600.png'):
   svg=source.with_suffix('.svg');svg_target=R/Path(new).with_suffix('.svg')
   if svg_target.exists():assert svg_target.read_bytes()==svg.read_bytes()
   else:atomic(svg_target,svg.read_bytes())
 render=doc.find('render');changed=set();retired=[]
 for n in render:
  if n.get('window')==W and not n.get('image','').startswith('04_objects/frames/'):
   old=ET.tostring(n)
   if n.get('disabled')!='true':retired.append(n.get('key'))
   n.set('disabled','true');n.set('layersDisabled','true')
   if old!=ET.tostring(n):changed.add(n.get('key'))
 added=[];art=[]
 for old in staged.findall('render/layer'):
  if old.get('window')!=W or old.get('disabled')=='true' or old.get('image','').startswith('04_objects/frames/'):continue
  n=copy.deepcopy(old);is_art=old.get('group')!='lettering';member=next((m for m in ('background','petra','daniel','nurse') if old.get('key')=='P9W2-TEMP-separated-'+m+'01'),None)
  if is_art:assert member
  key='P9W2-approved-separated-'+member+'01' if is_art else 'P9W2-approved-'+('speech-tail' if 'mouth-tail' in old.get('key','') else 'speech-text' if n.find('text') is not None else 'speech-body')
  n.set('key',key);n.set('id',key);n.set('disabled','false');n.attrib.pop('layersDisabled',None)
  if old.get('image') in targets:n.set('image',targets[old.get('image')])
  assert '/TEMP/' not in n.get('image','')
  if is_art:n.set('layersDisabled','false');n.set('label','Schváleno — '+{'background':'pozadí stanu a lavor','petra':'Petra odchází s oběma kusy oděvu','daniel':'Daniel — dočištěné lemy, ruce před tělem','nurse':'zdravotnice15 stojí s houbou'}[member]);art.append(n)
  render.insert(list(render).index(frame(doc)),n);changed.add(key);added.append(n)
 assert len(art)==4 and len(added)==7
 # Real LOCAL compositing view for the actual Composition selector. Only these
 # four native art views are painted; never bake paper, frame or lettering.
 bare=copy.deepcopy(doc);br=bare.find('render')
 for n in list(br):
  if n.get('key') not in {q.get('key') for q in art}:br.remove(n)
 bared=xml.serialize(bare).encode();context=pixels(render_preview(R,P,bared)).crop((908,91,1666,804)).convert('RGB');buff=io.BytesIO();context.save(buff,format='PNG');publish(R,CONTEXT,buff.getvalue())
 _store_record(R,R/CONTEXT,dict(path=CONTEXT,output_px=[758,713],samples_per_output_pixel=[1,1],operation='observed',evidence='LOCAL exact300-grid renderer assembly from FOUR approved native/LOCAL sources. No frame/paper/lettering, no MODEL/API/native600 claim. Native source Layers remain primary. '+str((A/'LOCAL-composition-recipe.json').relative_to(R))))
 flat=ET.Element('layer',key='P9W2-approved-four-layers-LOCAL-context01',id='P9W2-approved-four-layers-LOCAL-context01',window=W,image=CONTEXT,x='908',y='91',scale='1',anchor='top_left',kind='panel',disabled='true',layersDisabled='true',compositionRole='foglar',label='LOCAL — přesný pohled čtyř vrstev, nativní vrstvy primární')
 ET.SubElement(flat,'nativeSize',width='758',height='713');ET.SubElement(flat,'clip',x0='908',y0='91',x1='1666',y1='804');render.insert(list(render).index(art[0]),flat);changed.add(flat.get('key'))
 js(A/'LOCAL-composition-recipe.json',dict(operation='LOCAL renderer assembly of FOUR actual native/LOCAL views on original page-grid aperture, excluding frame/paper/lettering',output=CONTEXT,sha256=sha(buff.getvalue()),size=[758,713],source_views=[xml.serialize(n) for n in art],source_files=published[:4],actual_model_calls=0,native_sources_untouched=True,not_a_new_model_native_or_print600_asset=True))
 w=doc.find("windows/window[@id='P9W2']");g=w.find('generation');previous_generation=xml.serialize(g);g.set('output','/my-red-star/'+CONTEXT);comp=g.find('composition');comp.set('status','approved');sel=comp.find("selected[@style='foglar']")
 if sel is None:sel=ET.SubElement(comp,'selected',style='foglar')
 sel.set('source','/my-red-star/'+CONTEXT);w.set('renderMode','layers')
 for ref in list(comp.findall('reference')):comp.remove(ref)
 for n in art:ET.SubElement(comp,'reference',source='/my-red-star/'+n.get('image'))
 scene=w.find('scene');previous_scene=xml.serialize(scene)
 for child in list(scene):scene.remove(child)
 for member,n in zip(('tent','petra','daniel','nurse'),art):ET.SubElement(scene,'object',id=member,source='/my-red-star/'+n.get('image'),**({} if member=='tent' else {'type':'character'}))
 old_plan=g.find('decomposition')
 if old_plan is not None:g.remove(old_plan)
 plan=ET.SubElement(g,'decomposition',canvas='composition',background='#00FF00',status='approved')
 for member,n in zip(('tent','petra','daniel','nurse'),art):
  l=ET.SubElement(plan,'layer',id=member,output='/my-red-star/'+n.get('image'));ET.SubElement(l,'member',ref=member);ET.SubElement(l,'instruction').text='Existující schválená samostatná vrstva; skutečný generační původ a případné LOCAL čištění v '+str((A/'approval.json').relative_to(R))+'. Žádná nová generace při zapnutí.'
 desc=w.find('description');desc.text='2026-12-12 — AUTOREM ZAPNUTÉ P9W2: Čtyři samostatné schválené vrstvy tent_ink: pozadí, Petra, Daniel a zdravotnice15. Vlastní postavy jsou přesně18letí dospělí. Petra vlevo odchází ke skutečnému zavřenému vchodu se dvěma prázdnými zničenými kusy oděvu, každý ve vlastní holé ruce; vlastní krátká tmavá áčková sukně zůstává na těle. Daniel uprostřed natočený doprava k sestře, obě prázdné ruce před břichem s lehkým kontaktem zápěstí, původní pravé suché odřeniny. Zapnutá přesná poslední samostatná LOCAL05b vrstva s autorovým Python čištěním horní/spodní pasové linky a lemů kolem stehen; původní obrys těla, stín mezi nohama, šrafy a alpha zachované. Sestra15 vpravo stojí, jedna rukavice drží jednu mycí houbu, druhá prázdná u vlastního boku; mluví na Petru. Jediný lavor stojí na podlaze před Danielem, jeho bosé nohy za ním na suché zemi. Stejné truhly s ručníky, jedna lampa, jedno přípravné místo kufřík+dvě lahvičky+látka, jedna prázdná stolička, žádné lehátko. Spike je venku mimo záběr. Původní přesná replika Ty zničené věci tamhle do pytle. je samostatný upravitelný text a původní tělo bubliny; skutečný procedural600 ocásek vede k ústům sestry mimo hlavu. Stejné schválené transformace a ořezy čtyř vrstev, původní rám a jeden společný papírový filtr. LOCAL sestavený pohled slouží pouze přepínači Composition, hlavní režim Layers zachovává čtyři samostatné PNG. Žádné nové MODEL volání nebo globální kánon/tiskové schválení.\n\nPŘEDCHOZÍ STAV A HISTORIE:\n'+(desc.text or '')
 update_page(doc,R,only=[*targets.values(),CONTEXT]);out=stable(doc,before,changed)
 assert Counter(m[0] for m in re.finditer(SNAP,before,re.S))==Counter(m[0] for m in re.finditer(SNAP,out,re.S))
 oldraw=raw_layers(before);newraw=raw_layers(out);assert all(newraw[k]==v for k,v in oldraw.items() if ET.fromstring(v).get('window')!=W or k=='P9W2-frame')
 proof=render_preview(R,P,out);im=pixels(proof);review=pixels(R/'exports/P9W2-Daniel-thigh-hems-Python-2026-12-12/P9W2-four-layers-Daniel-thigh-hems-cleaned-preview.png');assert same(im.crop((892,75,1682,820)),review)
 original=pixels(render_preview(R,P,before));delta=ImageChops.difference(im.convert('RGB'),original.convert('RGB'));ImageDraw.Draw(delta).rectangle((908,91,1665,803),fill=(0,0,0));assert delta.getbbox() is None
 validate_page_change(R,P,out,before=before);selected=xml.parse(out);select(R,selected,W,CONTEXT);selected.find("windows/window[@id='P9W2']").set('renderMode','composition');other=xml.serialize(selected).encode();validate_page_change(R,P,other,before=out);assert same(im,pixels(render_preview(R,P,other)))
 errors=audit_frames(R,P,documents={P:out},required_windows=(W,));assert not errors,errors;js(A/'print-quality.json',audit_page(R,P,documents={P:out}))
 js(A/'approval.json',dict(author_instruction='zkus to ted zapnout',scope='Exact lastshown FOUR independent source layers with final Daniel LOCAL05b/placements/clips, original separate lettering/frame/one paper. CurrentP9W2 only; preserve concurrent approvedP9W3 and pendingP9W4/global masters.',published=published,context=CONTEXT,primary_mode='layers',layers=[dict(key=n.get('key'),image=n.get('image'),x=n.get('x'),y=n.get('y'),scale=n.get('scale')) for n in art],retired_active_layers=retired,previous_generation_metadata=previous_generation,previous_scene_metadata=previous_scene,preview='exports/P9W2-Daniel-thigh-hems-Python-2026-12-12/P9W2-four-layers-Daniel-thigh-hems-cleaned-preview.png',actual_new_model_calls=0,new_direct_inputs=0,new_snapshots=0,global_character_canons_changed=False,production_print_approved=False))
 save_page(R,P,out,before=before);atomic(R/'06_print/page9.png',proof);im.crop((892,75,1682,820)).save(E/'P9W2-approved-active.png')
 assert all(sha(assets.resolve(R,n).read_bytes())==h for n,h in sources.items());assert all(sha((R/n).read_bytes())==h for n,h in pages.items() if n!='02_pages/page9.xml')
 js(A/'activation.json',dict(status='author-approved-active',page_sha256=sha(out),primary_mode='layers',separate_native_art_layers=4,original_source_files_and_alpha_byteexact=True,approved_window_RGBA_exact=True,Layers_equals_actual_Composition=True,LOCAL_context_true_renderer_grid=[758,713],LOCAL_context_effective_ppi=300,context_has_no_frame_paper_lettering=True,outside_P9W2_aperture_pixels_exact=True,other_windows_including_active_P9W3_exact=True,all_old_frozen_RAW_exact=True,new_snapshots=0,frame_and_both_saveguards='PASS',art_effective_ppi={n.get('key'):300/float(n.get('scale')) for n in art},global_character_canons_changed=False,production_print_approved=False))
print('ACTIVATED exact reviewed FOUR-layer P9W2; Layers=actual Composition=print, sources/other scenes preserved,0MODEL.',flush=True)
