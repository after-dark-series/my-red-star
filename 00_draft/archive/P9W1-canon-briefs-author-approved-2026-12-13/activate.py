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
R=Path.cwd();T='P9W1-canon-briefs-author-approved-2026-12-13';A=R/'00_draft/archive'/T;E=R/'exports'/T;C=R/'cache/codex/P9W1-Daniel-pulling-briefs-up-thighs-2026-12-13';P=R/'02_pages/page9.xml';W='P9W1';N=C/'P9W1-Daniel-pulling-up-canon-briefs-native02.png';S='03_composition/foglar/008_009/'+N.name;OLD='03_composition/foglar/008_009/P9W1-original-wide-closed-tent-native01.png';OLDKEY='P9W1-approved-original-wide-closed-tent-whole01';KEY='P9W1-approved-pulling-up-canon-briefs-whole02'
SNAP=rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>';LAYER=rb'<layer\b[^>]*?/>|<layer\b[^>]*>.*?</layer>';WINDOW=rb'<window\b[^>]*>.*?</window>';sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda p:sha(p.read_bytes())
def js(name,data):atomic(A/name,(json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
def pixels(data):return Image.open(io.BytesIO(data) if isinstance(data,bytes) else data).convert('RGBA')
def same(a,b):return a.size==b.size and a.tobytes()==b.tobytes()
def raw_layers(data):
 part=data[data.rfind(b'<render'):data.rfind(b'</render>')];return {ET.fromstring(m[0]).get('key'):m[0] for m in re.finditer(LAYER,part,re.S)}
def stable(doc,before,changed):
 out=xml.serialize(doc).encode();queue=defaultdict(deque)
 for m in re.finditer(SNAP,before,re.S):queue[signature(ET.fromstring(m[0]))].append(m[0])
 out=re.sub(SNAP,lambda m:queue[signature(ET.fromstring(m[0]))].popleft(),out,flags=re.S);assert all(not q for q in queue.values())
 original=raw_layers(before);start=out.rfind(b'<render');end=out.rfind(b'</render>')
 def layer(m):
  key=ET.fromstring(m[0]).get('key');return m[0] if key in changed or key not in original else original[key]
 out=out[:start]+re.sub(LAYER,layer,out[start:end],flags=re.S)+out[end:];wins={ET.fromstring(m[0]).get('id'):m[0] for m in re.finditer(WINDOW,before,re.S)}
 return re.sub(WINDOW,lambda m:m[0] if ET.fromstring(m[0]).get('id')==W else wins[ET.fromstring(m[0]).get('id')],out,flags=re.S)
assert not (A/'activation.json').exists(),'Already activated.'
assert h(N)=='3f79cab964c70ff2c95b057117184d39b8a63abc1a6870400ccfaf975041a14d'
with locked(R):
 before=P.read_bytes();doc=xml.parse(before);old=doc.find("render/layer[@key='%s']"%OLDKEY);assert old.get('image')==OLD;staged=xml.read(C/'page9-P9W1-canon-briefs02-TEMP.xml');draft=staged.find("render/layer[@key='%s']"%OLDKEY)
 assert all(old.get(k)==draft.get(k) for k in ('x','y','scale','anchor'));assert signature(old.find('clip'))==signature(draft.find('clip'));assert signature(doc.find("windows/window[@id='P9W1']/geometry"))==signature(staged.find("windows/window[@id='P9W1']/geometry"))
 pages={str(p.relative_to(R)):h(p) for p in (R/'02_pages').glob('*.xml')};sources={}
 for path in (R/'02_pages').glob('page[0-9]*.xml'):
  for n in xml.read(path).findall('render/layer'):
   name=n.get('image')
   if name and assets.resolve(R,name).is_file():sources[name]=h(assets.resolve(R,name))
 js('baseline.json',dict(pages=pages,available_render_sources=sources,catalogs={str(p.relative_to(R)):h(p) for p in (R/'04_objects').glob('*/*.yaml')},lineages={str(p.relative_to(R)):h(p) for p in (R/'04_objects').glob('*/lineage.xml')},usage_sha256=h(R/'orchestrator/usage.json')));atomic(A/'page9-before.xml.gz',gzip.compress(before,mtime=0))
 publish(R,S,N.read_bytes());im=Image.open(N);_store_record(R,R/S,dict(path=S,output_px=list(im.size),returned_px=list(im.size),samples_per_output_pixel=[1,1],operation='fit',evidence='Actual immutable builtin native02; two original calls/ten direct files counted previously once; activation0MODEL/no new lettering'))
 new=copy.deepcopy(old);new.set('key',KEY);new.set('id',KEY);new.set('image',S);new.set('disabled','false');new.set('layersDisabled','false');new.set('compositionRole','foglar');new.set('label','Schváleno — Daniel natahuje slipy v předklonu, opravený kanonický střih');old.set('disabled','true');old.set('layersDisabled','true');doc.find('render').insert(list(doc.find('render')).index(old)+1,new)
 w=doc.find("windows/window[@id='P9W1']");g=w.find('generation');previous_comp=xml.serialize(g.find('composition'));g.set('output','/my-red-star/'+S);comp=g.find('composition');comp.set('status','approved');sel=comp.find("selected[@style='foglar']");assert sel is not None;sel.set('source','/my-red-star/'+S);w.set('renderMode','layers')
 current='2026-12-13 — AUTOREM SCHVÁLENÉ P9W1: Přesný poslední native02 s opraveným klasickým střihem bílých slipů. Daniel vlevo v lehkém předklonu a s mírně povolenými koleny oběma vlastníma rukama při bocích natahuje pas slipů přes horní stehna vzhůru; úzký pasový lem, jasné výkroje nohaviček, tvarovaný sešitý neprůhledný přední díl a původní roztržení pravého vnějšího boku. Klín krytý, vlastní brýle/volné vlny/obyčejné měkké tělo/pravá suchá poranění. Současná vlastní sedící mluvící nurse15 s oběma prázdnými rukavicemi na klíně a vlastní Petra vpravo u ucha/s prázdnými roztrhanými kraťasy, stejný zavřený stan a původní celá široká kamera. Stejná uniformní registrace/clip, všech sedm původních editovatelných letteringových vrstev/zdrojů/textů/fontů/XY/scales, bílý horní podklad, rám a JEDEN společný papír. Schválený přesný náhled pouze pro aktuální okno; původní nativní generace ani globální kánony se nepřepisují.\n\nPŘEDCHOZÍ STAV A HISTORIE:\n'
 w.find('description').text=current+(w.findtext('description') or '');doc.find('story').text=current+(doc.findtext('story') or '');update_page(doc,R,only=[S]);out=stable(doc,before,{OLDKEY,KEY})
 oldraw=raw_layers(before);newraw=raw_layers(out);assert all(newraw[k]==v for k,v in oldraw.items() if k!=OLDKEY);assert Counter(m[0] for m in re.finditer(SNAP,before,re.S))==Counter(m[0] for m in re.finditer(SNAP,out,re.S))
 proof=render_preview(R,P,out);im=pixels(proof);assert same(im.crop((66,75,856,820)),pixels(C/'P9W1-canon-briefs-original-balloons-preview02.png'))
 prior=pixels(render_preview(R,P,before));delta=ImageChops.difference(im.convert('RGB'),prior.convert('RGB'));ImageDraw.Draw(delta).rectangle((82,91,839,803),fill=(0,0,0));assert delta.getbbox() is None
 validate_page_change(R,P,out,before=before);selected=xml.parse(out);select(R,selected,W,S);selected.find("windows/window[@id='P9W1']").set('renderMode','composition');other=xml.serialize(selected).encode();validate_page_change(R,P,other,before=out);assert same(im,pixels(render_preview(R,P,other)));assert not audit_frames(R,P,documents={P:out},required_windows=(W,))
 js('print-quality.json',audit_page(R,P,documents={P:out}));js('approval.json',dict(author_instruction='Ok, zapni tuhle verzi v P9W1.',scope='Exact lastshown native02/classic briefs cut/whole fit/original lettering; no global identity/canon/print promotion.',source=S,source_sha256=h(N),preview=str((C/'P9W1-canon-briefs-original-balloons-preview02.png').relative_to(R)),preview_sha256=h(C/'P9W1-canon-briefs-original-balloons-preview02.png'),creation_record='00_draft/archive/P9W1-Daniel-pulling-briefs-up-thighs-2026-12-13/creation02.json',layer=KEY,retired_active_layers=[OLDKEY],previous_composition_metadata=previous_comp,actual_new_model_calls=0,new_direct_inputs=0,new_snapshots=0,global_character_canons_changed=False,production_print_approved=False))
 save_page(R,P,out,before=before);atomic(R/'06_print/page9.png',proof);im.crop((66,75,856,820)).save(E/'P9W1-approved-active.png')
 plot=R/'00_draft/plot.md';pb=plot.read_bytes();atomic(A/'plot-before.md.gz',gzip.compress(pb,mtime=0));atomic(plot,current.encode()+pb)
 assert all(h(assets.resolve(R,name))==s for name,s in sources.items());assert all(h(R/name)==s for name,s in pages.items() if name!='02_pages/page9.xml')
 js('activation.json',dict(status='author-approved-active',page_sha256=sha(out),source=S,primary_mode='layers',source_native_byteexact=True,approved_window_RGBA_exact=True,all_seven_original_lettering_RAW_exact=True,all_other_render_RAW_exact=True,Layers_equals_actual_Composition=True,outside_P9W1_aperture_RGBA_exact=True,all_old_frozen_RAW_exact=True,new_snapshots=0,new_lettering_sources=0,frame_and_both_saveguards='PASS',art_effective_ppi=300/float(new.get('scale')),actual_new_model_calls=0,new_image_input_uses=0,global_character_canons_changed=False,production_print_approved=False))
print('Activated exact approved P9W1 native02; Layers=Composition=print, original lettering and other windows exact; zero new MODEL.',flush=True)
