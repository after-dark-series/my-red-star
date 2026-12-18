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
R=Path.cwd();T='P9W4-held-curtain-author-approved-2026-12-13';A=R/'00_draft/archive'/T;E=R/'exports'/T;C=R/'cache/codex/P9W4-relaxed-outside-sack-at-feet-2026-12-12';P=R/'02_pages/page9.xml';W='P9W4'
S='03_composition/foglar/008_009/P9W4-Petra-own-canon-three-quarter-held-curtain-native05.png';N=C/Path(S).name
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
    out=re.sub(SNAP,lambda m:queue[signature(ET.fromstring(m[0]))].popleft(),out,flags=re.S);assert all(not q for q in queue.values())
    original=raw_layers(before);start=out.rfind(b'<render');end=out.rfind(b'</render>')
    def layer(m):
        key=ET.fromstring(m[0]).get('key');return m[0] if key in changed or key not in original else original[key]
    out=out[:start]+re.sub(LAYER,layer,out[start:end],flags=re.S)+out[end:]
    wins={ET.fromstring(m[0]).get('id'):m[0] for m in re.finditer(WINDOW,before,re.S)}
    return re.sub(WINDOW,lambda m:m[0] if ET.fromstring(m[0]).get('id')==W else wins[ET.fromstring(m[0]).get('id')],out,flags=re.S)

assert not (A/'activation.json').exists(),'Already activated.'
with locked(R):
    before=P.read_bytes();doc=xml.parse(before);staged=xml.read(C/'page9-P9W4-own-Petra-canon-TEMP05.xml')
    assert sha(N.read_bytes())=='35e5d2887ea0a2da42f8837013d57a69a6c38a2231ffa89b59327ba76a1e565d'
    assert signature(doc.find("windows/window[@id='P9W4']/geometry"))==signature(staged.find("windows/window[@id='P9W4']/geometry"))
    frame=lambda d:d.find("render/layer[@key='P9W4-frame']")
    assert signature(frame(doc))==signature(frame(staged))
    pages={str(p.relative_to(R)):sha(p.read_bytes()) for p in (R/'02_pages').glob('*.xml')};sources={}
    for path in (R/'02_pages').glob('page[0-9]*.xml'):
        for layer in xml.read(path).findall('render/layer'):
            name=layer.get('image')
            if name and assets.resolve(R,name).is_file():sources[name]=sha(assets.resolve(R,name).read_bytes())
    js(A/'baseline.json',dict(pages=pages,available_render_sources=sources,catalogs={str(p.relative_to(R)):sha(p.read_bytes()) for p in (R/'04_objects').glob('*/*.yaml')}))
    atomic(A/'page9-before.xml.gz',gzip.compress(before,mtime=0))
    mappings=json.loads((C/'TEMP-source-mapping-correction05.json').read_text())['files'];mapping={};published=[]
    for item in mappings:
        source=R/item['actual_cache_source'];assert sha(source.read_bytes())==item['sha256']
        dest=S if source==N else '04_objects/bublina/foglar/'+source.name
        publish(R,dest,source.read_bytes());mapping[item['virtual_renderer_source']]=dest;published.append(dict(source=item['actual_cache_source'],canonical=dest,sha256=item['sha256']))
        im=Image.open(source);_store_record(R,R/dest,dict(path=dest,output_px=list(im.size),returned_px=list(im.size),samples_per_output_pixel=[1,1],operation='fit',evidence='Actual immutable builtin native05' if dest==S else 'Direct procedural600-grid native lettering, original cache bytes reused; activation0MODEL'))
        if source.with_suffix('.svg').exists():
            target=(R/dest).with_suffix('.svg');target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():assert target.read_bytes()==source.with_suffix('.svg').read_bytes()
            else:atomic(target,source.with_suffix('.svg').read_bytes())
    render=doc.find('render');changed=set();retired=[]
    for q in render:
        if q.get('window')==W and not q.get('image','').startswith('04_objects/frames/'):
            raw=ET.tostring(q)
            if q.get('disabled')!='true':retired.append(q.get('key'))
            q.set('disabled','true');q.set('layersDisabled','true')
            if raw!=ET.tostring(q):changed.add(q.get('key'))
    added=[]
    for prior in staged.findall('render/layer'):
        if prior.get('window')!=W or prior.get('disabled')=='true' or prior.get('image','').startswith('04_objects/frames/'):continue
        q=copy.deepcopy(prior);is_art=prior.get('image','').startswith('03_composition/')
        key='P9W4-approved-own-Petra-held-curtain-whole05' if is_art else 'P9W4-approved-'+prior.get('key').removeprefix('P9W4-').replace('TEMP-','')
        q.set('key',key);q.set('id',key);q.set('disabled','false');q.attrib.pop('layersDisabled',None)
        if q.get('image'):q.set('image',mapping[q.get('image')])
        if is_art:q.set('layersDisabled','false');q.set('compositionRole','foglar');q.set('label','Schváleno — vlastní Petra drží závěs u vstupu, Spike sedí vpravo, pytel u nohou')
        render.insert(list(render).index(frame(doc)),q);changed.add(key);added.append(q)
    w=doc.find("windows/window[@id='P9W4']");g=w.find('generation');old_selected=xml.serialize(g.find('composition'));g.set('output','/my-red-star/'+S)
    comp=g.find('composition');comp.set('status','approved');sel=comp.find("selected[@style='foglar']")
    if sel is None:sel=ET.SubElement(comp,'selected',style='foglar')
    sel.set('source','/my-red-star/'+S);w.set('renderMode','layers')
    for q in list(comp.findall('reference')):comp.remove(q)
    cast='04_objects/workday-refs/foglar/Cast-four-Daniel-shirtless-tent-ink-proposal-native02.png';tent='03_composition/foglar/004_005/P7W1-exterior-entry-tent-ink-definition-native01.png'
    for name in [cast,'04_objects/tent/ink/tent_ink.png','04_objects/petra/foglar/petra-shared-photo-tent-ink-author-approved-head-native01.png','04_objects/spike/foglar/spike-shared-photo-tent-ink-author-approved-head-native01.png']:ET.SubElement(comp,'reference',source='/my-red-star/'+name)
    scene=w.find('scene')
    for q in list(scene):scene.remove(q)
    for who,source in [('tent',tent),('petra',cast),('spike',cast)]:
        attrs=dict(id=who,source='/my-red-star/'+source)
        if who!='tent':attrs['type']='character'
        ET.SubElement(scene,'object',**attrs)
    desc=w.find('description');desc.text='2026-12-13 — AUTOREM SCHVÁLENÉ P9W4: Vlastní Petra stojí v původním vstupu vlevo pod křížem, drží skutečný připojený závěs u hrudníku; jeho záhyb částečně překrývá její bok, krátkou tmavou sukni a nohu. Civilní vlastní tříčtvrteční obličej, světlé vlny/nízký culík a proporce podle současného vlastního kánonu. Tvář a pohled ke Spikeovi vpravo. Klidně stojí, neodchází s hlavou přes rameno. Ve skromném průhledu původní truhly a ručníky, nikdo uvnitř otvoru. Spike sedí vpravo na původní venkovní dvouprkenné lavičce, jedna prázdná holá ruka nízko gestikuluje a druhá na vlastním stehně. Jeden měkký pytel volně na hlíně a trávě u jeho nohou, tři prázdné zničené oděvy uvnitř. Oba vlastní dospělí přesně18letí, Daniel a zdravotnice uvnitř mimo záběr, Adéla absent. Přesný autorem vybraný native05 a poslední původní editovatelný dialog/umístění/tvary/ocásky, původní rám a jeden společný papír. Schválení pro toto okno, nikoli nový globální kánon nebo výrobní tisk.\n\nPŘEDCHOZÍ STAV A HISTORIE:\n'+(desc.text or '')
    oldb=g.find('bubbles');at=list(g).index(oldb);g.remove(oldb);g.insert(at,copy.deepcopy(staged.find("windows/window[@id='P9W4']/generation/bubbles")))
    current='2026-12-13 — AKTUÁLNÍ P9W4: Petra v prahu ošetřovny drží plachtu přes část vlastní postavy a dívá se na Spikea na pravé venkovní lavičce, pytel volně u jeho nohou. Spike: „Hele, šla by ses pak odpo koupat?“ Petra: „Až to tedy dokončíme, platí?“ Přesný autorem vybraný native05, současné vlastní kánony/tent_ink, původní rám a jeden společný papír.\n\n'
    doc.find('story').text=current+(doc.findtext('story') or '')
    update_page(doc,R,only=list(mapping.values()));out=stable(doc,before,changed)
    assert Counter(m[0] for m in re.finditer(SNAP,before,re.S))==Counter(m[0] for m in re.finditer(SNAP,out,re.S))
    oldraw=raw_layers(before);newraw=raw_layers(out);assert all(newraw[k]==v for k,v in oldraw.items() if ET.fromstring(v).get('window')!=W or k=='P9W4-frame')
    proof=render_preview(R,P,out);im=pixels(proof);assert same(im.crop((892,855,1682,1600)),pixels(C/'P9W4-own-Petra-canon-original-dialogue-preview05.png'))
    live=pixels(render_preview(R,P,before));delta=ImageChops.difference(im.convert('RGB'),live.convert('RGB'));ImageDraw.Draw(delta).rectangle((908,871,1665,1583),fill=(0,0,0));assert delta.getbbox() is None
    validate_page_change(R,P,out,before=before)
    selected=xml.parse(out);select(R,selected,W,S);selected.find("windows/window[@id='P9W4']").set('renderMode','composition');other=xml.serialize(selected).encode();validate_page_change(R,P,other,before=out);assert same(im,pixels(render_preview(R,P,other)))
    errors=audit_frames(R,P,documents={P:out},required_windows=(W,));assert not errors,errors;js(A/'print-quality.json',audit_page(R,P,documents={P:out}))
    artlayer=next(q for q in added if q.get('image')==S)
    js(A/'approval.json',dict(author_instruction='Jo, tuhle verzi pouzij a pojdme na dalsi okno.',scope='Approve exact last-shown P9W4 native05/whole fit/original editable dialogue, then prepare next actualP9W5 new inside perspective. No next drawing approval inferred.',source=S,source_sha256=sha(N.read_bytes()),preview=str((C/'P9W4-own-Petra-canon-original-dialogue-preview05.png').relative_to(R)),preview_sha256=sha((C/'P9W4-own-Petra-canon-original-dialogue-preview05.png').read_bytes()),creation_index='prompts/P9W4-relaxed-outside-sack-at-feet-2026-12-12/index.json',creation_attempt=5,layer=artlayer.get('key'),retired_active_layers=retired,previous_composition_metadata=old_selected,published=published,actual_new_model_calls=0,new_direct_inputs=0,new_snapshots=0,global_character_canons_changed=False,production_print_approved=False))
    save_page(R,P,out,before=before);atomic(R/'06_print/page9.png',proof);im.crop((892,855,1682,1600)).save(E/'P9W4-approved-active.png')
    plot=R/'00_draft/plot.md';plotbefore=plot.read_bytes();atomic(A/'plot-before.md.gz',gzip.compress(plotbefore,mtime=0));atomic(plot,current.encode()+plotbefore)
    assert all(sha(assets.resolve(R,name).read_bytes())==h for name,h in sources.items());assert all(sha((R/name).read_bytes())==h for name,h in pages.items() if name!='02_pages/page9.xml')
    js(A/'activation.json',dict(status='author-approved-active',page_sha256=sha(out),source=S,primary_mode='layers',source_native_byteexact=True,approved_window_RGBA_exact=True,Layers_equals_actual_Composition=True,outside_P9W4_aperture_pixels_exact=True,all_old_frozen_RAW_exact=True,new_snapshots=0,frame_and_both_saveguards='PASS',art_effective_ppi=300/float(artlayer.get('scale')),global_character_canons_changed=False,production_print_approved=False))
print('ACTIVATED exact approved P9W4; Layers=Composition=print, old sources and snapshots retained; activation0MODEL.',flush=True)
