from pathlib import Path
import collections,copy,gzip,hashlib,io,json,re
import xml.etree.ElementTree as ET
from PIL import Image,ImageChops,ImageDraw
from render import xml
from render.assets import resolve
from render.edit import save_page,validate_page_change,signature
from render.quality import update_page
from render.resolution import audit_page,_store_record
from render.coverage import audit_frames
from orchestrator.planning import locked
from orchestrator.asset_storage import publish,atomic
from orchestrator.composition import render_preview
from orchestrator.composition_variants import select
R=Path.cwd();T='P9W2-approved-standing-upper-edge-cleaning-2026-12-10';A=R/'00_draft/archive'/T;E=R/'exports'/T;C=R/'cache/codex'/T;P=R/'02_pages/page9.xml';W='P9W2'
PREV=R/'cache/codex/P9W2-standing-slight-lean-intact-briefs-TEMP-2026-12-10'
N=PREV/'P9W2-standing-slight-lean-intact-briefs-native01.png'
S='03_composition/foglar/006_007/P9W2-standing-slight-lean-intact-briefs-native01.png'
B='04_objects/bublina/foglar/P9W2-nurse-speech-geometric01.png'
BP=R/'cache/codex/P9W2-turn-back-Petra-hands-natural-nurse-TEMP-2026-12-10/P9W2-speech-geometric-shape.png'
ALIASES={'03_composition/foglar/TEMP/P9W2-standing-slight-lean-intact-briefs-native01.png':S,'04_objects/bublina/TEMP/P9W2-original-tent-speech-shape.png':B}
SNAP=rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>'
LAYER=rb'<layer\b[^>]*?/>|<layer\b[^>]*>.*?</layer>'
WINDOW=rb'<window\b[^>]*>.*?</window>'
sha=lambda b:hashlib.sha256(b).hexdigest()
def js(p,d):atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())

def pixels(p):return Image.open(io.BytesIO(p) if isinstance(p,bytes) else p).convert('RGBA')

def exact(a,b):return a.size==b.size and a.tobytes()==b.tobytes()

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
        key=ET.fromstring(m.group()).get('key')
        return m.group() if key in changed or key not in originals else originals[key]
    out=out[:start]+re.sub(LAYER,layer,out[start:end],flags=re.S)+out[end:]
    windows={ET.fromstring(m.group()).get('id'):m.group() for m in re.finditer(WINDOW,before,re.S)}
    return re.sub(WINDOW,lambda m:m.group() if ET.fromstring(m.group()).get('id')==W else windows[ET.fromstring(m.group()).get('id')],out,flags=re.S)

def activate():
 before=P.read_bytes();doc=xml.parse(before);staged=xml.read(PREV/'page9-P9W2-continuation-TEMP.xml')
 assert signature(doc.find("render/layer[@key='P9W2-frame']"))==signature(staged.find("render/layer[@key='P9W2-frame']"))
 assert signature(doc.find("windows/window[@id='P9W2']/geometry"))==signature(staged.find("windows/window[@id='P9W2']/geometry"))
 assert sha(N.read_bytes())=='4d3b3ed881f51da7227f755063d5f8cb1946bc1e79a662aca11cbe7fbf584ff8'
 pages={str(p.relative_to(R)):sha(p.read_bytes()) for p in (R/'02_pages').glob('*.xml')}
 catalogs={str(p.relative_to(R)):sha(p.read_bytes()) for p in [R/'04_objects'/n/(n+'.yaml') for n in ('daniel','petra','nurse','spike','adela','tent','bublina')]}
 masters={}
 for n in ('daniel','petra','nurse','spike','adela','tent'):
  import yaml
  d=yaml.safe_load((R/'04_objects'/n/(n+'.yaml')).read_text());masters[n]={k:v for k,v in d.items() if k not in ('styles',)}
 sources={}
 for page in (R/'02_pages').glob('page[0-9]*.xml'):
  for n in xml.read(page).findall('render/layer'):
   s=n.get('image')
   if s and s not in sources and resolve(R,s).is_file():sources[s]=sha(resolve(R,s).read_bytes())
 js(A/'baseline.json',dict(pages=pages,catalogs=catalogs,masters=masters,available_render_sources=sources,frozen_count=sum(len(list(re.finditer(SNAP,p.read_bytes(),re.S))) for p in (R/'02_pages').glob('page[0-9]*.xml')),usage_sha256=sha((R/'orchestrator/usage.json').read_bytes())))
 atomic(A/'page9-before.xml.gz',gzip.compress(before,mtime=0))
 publish(R,S,N.read_bytes());publish(R,B,BP.read_bytes());atomic(R/B.replace('.png','.svg'),BP.with_suffix('.svg').read_bytes())
 for s,sz,evidence in ((S,[1254,1254],'immutable actual builtin native01; 00_draft/archive/P9W2-standing-slight-lean-intact-briefs-TEMP-2026-12-10/creation01.json; activation byteexact only'),(B,[552,640],'REUSED actual procedural600-grid vector shape; 00_draft/archive/P9W2-turn-back-Petra-hands-natural-nurse-TEMP-2026-12-10/render-preview.py; zero MODEL')):
  _store_record(R,R/s,dict(path=s,output_px=sz,returned_px=sz,samples_per_output_pixel=[1,1],operation='fit',evidence=evidence))
 render=doc.find('render');changed=set();retired=[]
 for n in render:
  if n.get('window')==W and n.get('key')!='P9W2-frame':
   old=ET.tostring(n)
   if n.get('disabled')!='true':retired.append(n.get('key'))
   n.set('disabled','true');n.set('layersDisabled','true')
   if old!=ET.tostring(n):changed.add(n.get('key'))
 new=[copy.deepcopy(n) for n in staged.findall('render/layer') if n.get('key','').startswith('P9W2-TEMP-')];assert len(new)==4
 index=list(render).index(doc.find("render/layer[@key='P9W2-frame']"));art_key=None
 for i,n in enumerate(new):
  key=n.get('key').replace('P9W2-TEMP-','P9W2-standing-')
  if n.get('image') in ALIASES:n.set('image',ALIASES[n.get('image')])
  if n.get('image')==S:key='P9W2-standing-reviewed-native01';n.set('layersDisabled','false');n.set('compositionRole','foglar');art_key=key;n.set('notes','Autor schválil přesný poslední náhled: Ok, zapni tuhle verzi v P9W2. Same native/source pixels/whole transform/clip; no global canon or print approval.')
  n.set('key',key);n.set('id',key);n.set('label',n.get('label','').replace('TEMP — ','Schváleno — '));render.insert(index+i,n);changed.add(key)
 assert art_key
 w=doc.find("windows/window[@id='P9W2']");w.set('renderMode','layers');g=w.find('generation');old_selected=ET.tostring(g.find('composition'),encoding='unicode')
 g.set('output','/my-red-star/'+S);comp=g.find('composition');comp.set('status','approved');sel=comp.find("selected[@style='foglar']")
 if sel is None:sel=ET.SubElement(comp,'selected',style='foglar')
 sel.set('source','/my-red-star/'+S)
 desc=w.find('description');desc.text='2026-12-10 — AUTOREM SCHVÁLENÁ VERZE P9W2: Daniel stojí uprostřed 3/4 zády ke čtenáři, hlavou a tělem natočený k sedící zdravotnici vpravo, lehce předkloněný a s jedním kolenem mírně pokrčeným. Má oblečené neporušené neprůhledné bílé slipy, měkkou štíhlou postavu, vlastní brýle/vlasy a pravé suché oděrky. Levou rukou podává prázdný roztrhaný starý pár přímo pravé ruce Petry vlevo u skutečného východu; pravá paže volně podél těla. Petra v bílé košili/šátku/tmavé sukni drží levou rukou zvlášť poškozené tmavé kraťasy, neutrálně se ohlíží při odchodu. Původní vlastní zdravotnice15 sedí vpravo, přirozený jemně klenutý nos, pootevřená ústa při řeči, obě prázdné rukavice v klíně. Původní přesná replika Ty zničené věci tamhle do pytle. editovatelným LiberationSans pod žlutým filtrem. Aktuální schválený vlastní interiér; žádný Spike. Same whole native/transform/clip/frame/page-paper as approved preview.\n\nPŘEDCHOZÍ STAV A HISTORIE:\n'+(desc.text or '')
 refs={'tent':'04_objects/tent/foglar/tent-P9W1-empty-environment-canon-native01.png','daniel':'04_objects/workday-refs/foglar/Cast-four-Daniel-shirtless-tent-ink-proposal-native02.png','petra':'04_objects/workday-refs/foglar/Cast-four-Daniel-shirtless-tent-ink-proposal-native02.png','nurse':'04_objects/nurse/foglar/nurse-current-shared-ink-new-canon-proposal-native15.png'}
 for n in w.find('scene'):
  if n.get('id') in refs:n.set('source','/my-red-star/'+refs[n.get('id')])
  if n.get('id')=='zidle':n.set('disabled','true')
 for n in g.findall('bubbles/bubble'):n.set('placement','Vpravo nahoře, editovatelný text a tvar pod žlutým podkladem a původním stránkovým papírem.');n.set('tail','K otevřeným ústům sedící zdravotnice vpravo.')
 update_page(doc,R,only=[S,B]);out=stable(doc,before,changed)
 assert collections.Counter(m.group() for m in re.finditer(SNAP,before,re.S))==collections.Counter(m.group() for m in re.finditer(SNAP,out,re.S))
 oldraw=raw_layers(before);newraw=raw_layers(out);assert all(newraw[k]==v for k,v in oldraw.items() if ET.fromstring(v).get('window')!=W or k=='P9W2-frame')
 proof=render_preview(R,P,out);im=pixels(proof);assert exact(im,pixels(PREV/'page9-P9W2-continuation-preview.png'))
 assert exact(im.crop((892,75,1682,820)),pixels(PREV/'P9W2-continuation-preview.png'))
 previous=pixels(render_preview(R,P,before));delta=ImageChops.difference(im.convert('RGB'),previous.convert('RGB'));check=delta.copy();ImageDraw.Draw(check).rectangle((908,91,1665,803),fill=(0,0,0));assert check.getbbox() is None
 validate_page_change(R,P,out,before=before)
 cd=xml.parse(out);select(R,cd,W,S);cd.find("windows/window[@id='P9W2']").set('renderMode','composition');co=xml.serialize(cd).encode();validate_page_change(R,P,co,before=out);assert exact(im,pixels(render_preview(R,P,co)))
 assert not audit_frames(R,P,documents={P:out},required_windows=(W,))
 q=audit_page(R,P,documents={P:out});assert q['print_quality_pass'];js(A/'activation-print-quality.json',q)
 js(A/'approval.json',dict(author_instruction='Ok, zapni tuhle verzi v P9W2. Pak pythonem pres skill odmaz horni okraj slipu',scope='Exact lastshown standing/briefs P9W2 activates FIRST; then locally erase only worn briefs upper waistband, maintain authorized active status, no new approval gate',preview=str((PREV/'P9W2-continuation-preview.png').relative_to(R)),preview_sha256=sha((PREV/'P9W2-continuation-preview.png').read_bytes()),source=S,source_sha256=sha(N.read_bytes()),balloon=B,balloon_sha256=sha(resolve(R,B).read_bytes()),native_creation_record='00_draft/archive/P9W2-standing-slight-lean-intact-briefs-TEMP-2026-12-10/creation01.json',actual_new_model_calls=0,new_snapshots=0,layer=art_key,retired_active_layers=retired,previous_composition_metadata=old_selected,global_canon_promoted=False,production_print_approved=False))
 save_page(R,P,out,before=before);atomic(R/'06_print/page9.png',proof);im.crop((892,75,1682,820)).save(E/'P9W2-approved-before-cleaning.png')
 js(A/'activation.json',dict(status='exact-reviewed-native-activated-before-cleaning',page_sha256=sha(out),source=S,primary_mode='layers',source_native_byteexact=True,approved_fullpage_RGBA_exact=True,Layers_equals_actual_Composition=True,outside_P9W2_aperture_pixels_exact=True,all_old_frozenRAW_exact=True,new_snapshots=0,frame_and_both_saveguards='PASS',art_effective_ppi=300/(758/1254),global_character_canons_changed=False,new_model_calls=0))
 print('Activated exact approved P9W2; Layers=Composition=print. Ready for local Python cleanup.',flush=True)
if not (A/'activation.json').exists():
 with locked(R):activate()
else:print('Reviewed native was already activated.',flush=True)
