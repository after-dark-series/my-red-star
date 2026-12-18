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
R=Path.cwd();T='P8W2-leg-proportions-author-approved-2026-12-12';A=R/'00_draft/archive'/T;E=R/'exports'/T
A.mkdir(parents=True,exist_ok=True);E.mkdir(parents=True,exist_ok=True)
C=R/'cache/codex/P8W2-leg-proportions-whole-correction-2026-12-12';N=C/'P8W2-whole-leg-proportions-corrected-native02.png'
S='03_composition/foglar/008_009/P8W2-whole-leg-proportions-corrected-native02.png';P=R/'02_pages/page8.xml';W='P8W2'
SNAP=rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>';LAYER=rb'<layer\b[^>]*?/>|<layer\b[^>]*>.*?</layer>';WINDOW=rb'<window\b[^>]*>.*?</window>'
sha=lambda b:hashlib.sha256(b).hexdigest()
def js(p,d):atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def pixels(b):return Image.open(io.BytesIO(b) if isinstance(b,bytes) else b).convert('RGBA')
def same(a,b):return a.size==b.size and a.tobytes()==b.tobytes()
def raw_layers(data):
 part=data[data.rfind(b'<render'):data.rfind(b'</render>')]
 return {ET.fromstring(m[0]).get('key'):m[0] for m in re.finditer(LAYER,part,re.S)}
def stable(doc,before,changed):
 out=xml.serialize(doc).encode();queue=defaultdict(deque)
 for m in re.finditer(SNAP,before,re.S):queue[signature(ET.fromstring(m[0]))].append(m[0])
 def restore(m):return queue[signature(ET.fromstring(m[0]))].popleft()
 out=re.sub(SNAP,restore,out,flags=re.S);assert all(not q for q in queue.values())
 original=raw_layers(before);start=out.rfind(b'<render');end=out.rfind(b'</render>')
 def layer(m):
  key=ET.fromstring(m[0]).get('key');return m[0] if key in changed or key not in original else original[key]
 out=out[:start]+re.sub(LAYER,layer,out[start:end],flags=re.S)+out[end:]
 wins={ET.fromstring(m[0]).get('id'):m[0] for m in re.finditer(WINDOW,before,re.S)}
 return re.sub(WINDOW,lambda m:m[0] if ET.fromstring(m[0]).get('id')==W else wins[ET.fromstring(m[0]).get('id')],out,flags=re.S)

assert not (A/'activation.json').exists(),'Already activated.'
with locked(R):
 before=P.read_bytes();doc=xml.parse(before);staged=xml.read(C/'page8-P8W2-proportion-correction-TEMP.xml')
 frame=lambda d:d.find("render/layer[@key='P8W2-frame']")
 assert signature(frame(doc))==signature(frame(staged))
 assert signature(doc.find("windows/window[@id='P8W2']/geometry"))==signature(staged.find("windows/window[@id='P8W2']/geometry"))
 assert sha(N.read_bytes())=='6aebe4460c5d560170dcbbe7d6c46ad2beceffc8e476185ae3426d7ac594bcdc'
 assert not doc.findall("windows/window[@id='P8W2']/generation/bubbles/bubble")
 pages={str(p.relative_to(R)):sha(p.read_bytes()) for p in (R/'02_pages').glob('*.xml')};sources={}
 for path in (R/'02_pages').glob('page[0-9]*.xml'):
  for layer in xml.read(path).findall('render/layer'):
   name=layer.get('image')
   if name and assets.resolve(R,name).is_file():sources[name]=sha(assets.resolve(R,name).read_bytes())
 js(A/'baseline.json',dict(pages=pages,available_render_sources=sources,frozen_count=sum(len(list(re.finditer(SNAP,p.read_bytes(),re.S))) for p in (R/'02_pages').glob('page[0-9]*.xml'))))
 atomic(A/'page8-before.xml.gz',gzip.compress(before,mtime=0))
 publish(R,S,N.read_bytes());im=Image.open(N)
 _store_record(R,R/S,dict(path=S,output_px=list(im.size),returned_px=list(im.size),samples_per_output_pixel=[1,1],operation='fit',evidence='Actual immutable builtin native02 whole leg-proportions correction, creation already counted once; activation0MODEL/no lettering'))
 render=doc.find('render');changed=set();retired=[]
 for n in render:
  if n.get('window')==W and not n.get('image','').startswith('04_objects/frames/'):
   old=ET.tostring(n)
   if n.get('disabled')!='true':retired.append(n.get('key'))
   n.set('disabled','true');n.set('layersDisabled','true')
   if old!=ET.tostring(n):changed.add(n.get('key'))
 added=[]
 for old in staged.findall('render/layer'):
  if old.get('window')!=W or old.get('disabled')=='true' or old.get('image','').startswith('04_objects/frames/'):continue
  assert old.get('image','').startswith('03_composition/') and old.find('text') is None
  n=copy.deepcopy(old);key='P8W2-approved-whole-leg-proportions02';n.set('key',key);n.set('id',key);n.set('disabled','false');n.set('layersDisabled','false');n.set('compositionRole','foglar');n.set('image',S);n.set('label','Schváleno — příprava vody, opravené proporce Daniela a Petřina kleku; beze slov')
  render.insert(list(render).index(frame(doc)),n);changed.add(key);added.append(n)
 assert len(added)==1
 w=doc.find("windows/window[@id='P8W2']");g=w.find('generation');old_selected=xml.serialize(g.find('composition'));g.set('output','/my-red-star/'+S)
 comp=g.find('composition');comp.set('status','approved');sel=comp.find("selected[@style='foglar']")
 if sel is None:sel=ET.SubElement(comp,'selected',style='foglar')
 sel.set('source','/my-red-star/'+S);w.set('renderMode','layers')
 for ref in list(comp.findall('reference')):comp.remove(ref)
 cast='04_objects/workday-refs/foglar/Cast-four-Daniel-shirtless-tent-ink-proposal-native02.png';tent='04_objects/tent/foglar/tent-P9W1-empty-environment-canon-native01.png';nurse='04_objects/nurse/foglar/nurse-current-shared-ink-new-canon-proposal-native15.png'
 refs=[cast,tent,nurse,'04_objects/tent/ink/tent_ink.png','04_objects/daniel/foglar/daniel-shared-photo-tent-ink-author-approved-head-native01.png','04_objects/petra/foglar/petra-shared-photo-tent-ink-author-approved-head-native01.png','04_objects/nurse/foglar/nurse-shared-ink-author-approved-head-native15.png']
 for name in refs:ET.SubElement(comp,'reference',source='/my-red-star/'+name)
 scene=w.find('scene')
 for child in list(scene):scene.remove(child)
 for who,source in [('tent',tent),('daniel',cast),('nurse',nurse),('petra',cast)]:
  attrs=dict(id=who,source='/my-red-star/'+source)
  if who!='tent':attrs['type']='character'
  ET.SubElement(scene,'object',**attrs)
 desc=w.find('description');desc.text='2026-12-12 — AUTOREM SCHVÁLENÉ P8W2: Přesný poslední opravený whole native02, beze slov, kontinuita aktuálního nového stanu a P8W1. Tři vlastní přesně18letí dospělí. Daniel vpravo dál sedí na stejném jednoduchém dřevěném sedátku; dospělé delší holeně a vyvážený poměr trupu/nohou, obě zavázané plátěné boty na suché podlaze ZA jediným velkým lavorem. Anatomická PRAVÁ paže obrazově vlevo je pokrčená nahoru přes hrudník, vlastní pravá dlaň pod levým klíčkem; LEVÁ dlaň obrazově vpravo podpírá jeho váhu na sedátku. Dvě celé vlastní paže/ruce, měkký obyčejný holý trup, hranaté brýle/tmavé vlasy, zapnuté neprůhledné tmavé potrhané kraťasy/opasek, stejné suché pravé odřeniny na rameni/paži/předloktí/boku/zevním stehně/koleni/holeni, opačná strana zdravá. Pozornost dolů vlevo k vodě/zavřená ústa. Petra klečí vlevo v popředí, opravená spojitá proporce vlastní hlavy/krku/hrudníku/břicha/pánve/složených stehen a lýtek, obě kolena opřená o podlahu/vlastní boty dozadu. Vlastní světlé vlny/nízký culík/tvář, vyhrnutá světlá košile/šátek/opasek/KRÁTKÁ TMAVÁ áčková sukně/zakrytá pánev/holá kolena a lýtka. Dvě vlastní HOLÉ ruce drží JEDEN světlý zaoblený džbán za ucho a pod tělem/dnem; JEDEN souvislý proud míří dovnitř JEDNOHO velkého lavoru NA PODLAZE, malé kruhy/několik jemných parných čar. Voda nikomu neteče na boty/kůži/podlahu. Vlastní zdravotnice15 stojí za Petrou hlouběji, vyvážená hlava/krk/ramena/tělo, vlastní pěšinka/kompaktní nízký drdol/normální nos, světlá uniforma/kříž/opasek. Dvě vlastní RUKAVICE drží jednu MALOU mělkou dezinfekční mističku a namáčejí bílý gázový tampon, oči dolů; nikoho se nedotýká. Původní levý vstup NYNÍ ZCELA ZAVŘENÝ, Spike čeká VENKU na zavedené lavičce a není vidět. Stejný jediný levý přípravný stolek/kufřík/kříž/DVĚ lahvičky/látka, bez druhého džbánu/lavoru na stole. Stejné zadní truhly/ručníky/vázané tyče/plátno/JEDNA horní pravá petrolejka/JEDEN sedák/žádné lehátko nebo vnitřní lavice. Úsporná nepravidelná perokresba tent_ink; ŽÁDNÉ bubliny/text/rám ve zdrojové kresbě, žádné aktivní letteringové vrstvy. Jedna původní stránková vrstva papíru; stejný native v Layers i Composition. Autor při nasazení upozorňuje na hustší pravidelnější Danielovy kudrny oproti větším nepravidelným vlnám vlastního kánonu; schválení tohoto okna NEMĚNÍ globální vlasový kánon. Schváleno pro toto okno, nikoli nový globální kánon nebo výrobní tisk.\n\nPŘEDCHOZÍ STAV A HISTORIE:\n'+(desc.text or '')
 update_page(doc,R,only=[S]);out=stable(doc,before,changed)
 assert Counter(m[0] for m in re.finditer(SNAP,before,re.S))==Counter(m[0] for m in re.finditer(SNAP,out,re.S))
 oldraw=raw_layers(before);newraw=raw_layers(out);assert all(newraw[k]==v for k,v in oldraw.items() if ET.fromstring(v).get('window')!=W or k=='P8W2-frame')
 assert not [n for n in xml.parse(out).findall('render/layer') if n.get('window')==W and n.get('disabled')!='true' and (n.find('text') is not None or n.get('group')=='lettering')]
 proof=render_preview(R,P,out);im=pixels(proof);review=pixels(C/'page8-P8W2-proportion-correction-preview.png');full_review_exact=same(im,review)
 assert same(im.crop((66,855,856,1600)),pixels(C/'P8W2-corrected-proportions-framed-preview.png'))
 old=pixels(render_preview(R,P,before));delta=ImageChops.difference(im.convert('RGB'),old.convert('RGB'));ImageDraw.Draw(delta).rectangle((82,871,839,1583),fill=(0,0,0));assert delta.getbbox() is None
 validate_page_change(R,P,out,before=before)
 selected=xml.parse(out);select(R,selected,W,S);selected.find("windows/window[@id='P8W2']").set('renderMode','composition');other=xml.serialize(selected).encode();validate_page_change(R,P,other,before=out);assert same(im,pixels(render_preview(R,P,other)))
 errors=audit_frames(R,P,documents={P:out},required_windows=(W,));assert not errors,errors;js(A/'print-quality.json',audit_page(R,P,documents={P:out}))
 js(A/'approval.json',dict(author_instruction='Daniel ma takhle kudrnate vlasy v kanonu? Jinak nasad',source=S,source_sha256=sha(N.read_bytes()),scope='Exact lastshown whole native02/placement, current originally wordless P8W2 only; no hair regeneration or global hair-canon change, no next-panel generation.',preview=str((C/'P8W2-corrected-proportions-framed-preview.png').relative_to(R)),preview_sha256=sha((C/'P8W2-corrected-proportions-framed-preview.png').read_bytes()),creation_record='00_draft/archive/P8W2-leg-proportions-whole-correction-2026-12-12/creation02.json',layer=added[0].get('key'),retired_active_layers=retired,previous_composition_metadata=old_selected,actual_new_model_calls=0,new_direct_inputs=0,new_snapshots=0,spoken_turns=0,global_character_canons_changed=False,production_print_approved=False))
 save_page(R,P,out,before=before);atomic(R/'06_print/page8.png',proof);im.crop((66,855,856,1600)).save(E/'P8W2-approved-active.png')
 assert all(sha(assets.resolve(R,name).read_bytes())==h for name,h in sources.items());assert all(sha((R/name).read_bytes())==h for name,h in pages.items() if name!='02_pages/page8.xml')
 js(A/'activation.json',dict(status='author-approved-active',page_sha256=sha(out),source=S,primary_mode='layers',source_native_byteexact=True,approved_window_RGBA_exact=True,approved_fullpage_RGBA_exact=full_review_exact,Layers_equals_actual_Composition=True,outside_P8W2_aperture_pixels_exact=True,all_old_frozen_RAW_exact=True,new_snapshots=0,spoken_turns=0,frame_and_both_saveguards='PASS',art_effective_ppi=300/float(added[0].get('scale')),global_character_canons_changed=False,production_print_approved=False))
print('ACTIVATED exact approved P8W2; Layers=Composition=print, wordless, old history retained, 0MODEL.',flush=True)
