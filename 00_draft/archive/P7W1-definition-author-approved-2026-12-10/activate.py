"""Install the exact author-approved native; preserve other windows and history."""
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
R=Path.cwd();T='P7W1-definition-author-approved-2026-12-10';A=R/'00_draft/archive'/T;E=R/'exports'/T;A.mkdir(parents=True,exist_ok=True);E.mkdir(parents=True,exist_ok=True)
C=R/'cache/codex/P7W1-tent-ink-definition-2026-12-10';N=C/'P7W1-definition-ink-native01.png';S='03_composition/foglar/004_005/P7W1-exterior-entry-tent-ink-definition-native01.png';P=R/'02_pages/page7.xml';W='P7W1'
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
    before=P.read_bytes();doc=xml.parse(before);staged=xml.read(C/'page7-current-exterior-entry-TEMP.xml');frame=lambda d:d.find("render/layer[@key='P7W1-frame']")
    assert signature(frame(doc))==signature(frame(staged));assert signature(doc.find("windows/window[@id='P7W1']/geometry"))==signature(staged.find("windows/window[@id='P7W1']/geometry"))
    idx=json.loads((R/'prompts/P7W1-tent-ink-definition-2026-12-10/index.json').read_text());cr=idx['calls'][0];assert sha(N.read_bytes())==cr['native_sha256']
    all_pages={str(p.relative_to(R)):sha(p.read_bytes()) for p in (R/'02_pages').glob('*.xml')};sources={}
    for path in (R/'02_pages').glob('page[0-9]*.xml'):
        for layer in xml.read(path).findall('render/layer'):
            name=layer.get('image')
            if name and assets.resolve(R,name).is_file():sources[name]=sha(assets.resolve(R,name).read_bytes())
    js(A/'baseline.json',dict(pages=all_pages,available_render_sources=sources,frozen_count=sum(len(list(re.finditer(SNAP,p.read_bytes(),re.S))) for p in (R/'02_pages').glob('page[0-9]*.xml'))))
    atomic(A/'page7-before.xml.gz',gzip.compress(before,mtime=0));publish(R,S,N.read_bytes())
    _store_record(R,R/S,dict(path=S,output_px=[1294,1216],returned_px=[1294,1216],samples_per_output_pixel=[1,1],operation='fit',evidence='Actual built-in native01 byteexact; prompts/P7W1-tent-ink-definition-2026-12-10/index.json; activation0MODEL/no resampling'))
    render=doc.find('render');changed=set();retired=[]
    for layer in render:
        if layer.get('window')==W and not layer.get('image','').startswith('04_objects/frames/'):
            original=ET.tostring(layer)
            if layer.get('disabled')!='true':retired.append(layer.get('key'))
            layer.set('disabled','true');layer.set('layersDisabled','true')
            if original!=ET.tostring(layer):changed.add(layer.get('key'))
    art=copy.deepcopy(staged.find("render/layer[@key='P7W1-TEMP-exterior-arrival']"));assert art is not None
    key='P7W1-approved-exterior-entry-definition01';art.set('key',key);art.set('id',key);art.set('image',S);art.set('layersDisabled','false');art.set('compositionRole','foglar');art.set('label','Schváleno — příchod zvenku podle definice tent_ink');art.set('notes','Autor „Ok, pouzij“ schvaluje přesný poslední native. Jedna celá kresba, stejné uniformní usazení a clip; společný papír stránky. Žádné nové generování, pixelové úpravy ani nové snapshoty.')
    render.insert(list(render).index(frame(doc)),art);changed.add(key)
    w=doc.find("windows/window[@id='P7W1']");g=w.find('generation');old_selected=ET.tostring(g.find('composition'),encoding='unicode');g.set('output','/my-red-star/'+S);comp=g.find('composition');comp.set('status','approved');selected=comp.find("selected[@style='foglar']")
    if selected is None:selected=ET.SubElement(comp,'selected',style='foglar')
    selected.set('source','/my-red-star/'+S);w.set('renderMode','layers')
    for ref in list(comp.findall('reference')):comp.remove(ref)
    refs=['04_objects/tent/ink/tent_ink.png','04_objects/tent/foglar/tent-P9W1-empty-environment-canon-native01.png','04_objects/workday-refs/foglar/Cast-four-Daniel-shirtless-tent-ink-proposal-native02.png','04_objects/daniel/foglar/daniel-shared-photo-tent-ink-author-approved-head-native01.png','04_objects/petra/foglar/petra-shared-photo-tent-ink-author-approved-head-native01.png','04_objects/spike/foglar/spike-shared-photo-tent-ink-author-approved-head-native01.png']
    for source in refs:
        assert assets.resolve(R,source).is_file(),source
        ET.SubElement(comp,'reference',source='/my-red-star/'+source)
    desc=w.find('description');desc.text='2026-12-10 — AUTOREM SCHVÁLENÉ P7W1: Venkovní příchod do ošetřovny. Petra vlevo a Spike v kostkované košili vpravo nejdřív pomáhají zraněnému Danielovi mezi nimi ke vchodu. Pohled zezadu/zboku, vlastní celé postavy a šest bot, přirozené opory rukou. Daniel má světlou potrhanou košili, tmavé kraťasy a suché oděrky na anatomicky pravé noze směrem ke Spikeovi. Jediný otevřený stan se zdravotnickým křížem, kufry/ručníky/lampa/stolek uvnitř; vpravo venku je prázdná dřevěná lavička, kde Spike čeká až po pomoci ke vchodu. Beze slov. Přesná autorem vybraná celá native1294x1216 kresba podle třívěté definice tent_ink: jemná nepravidelná přerušovaná kontura, hrubší nestejné skupiny šraf, vybrané černé stíny a velké bílé plochy. Opaque neutrální černobílý source pod jedním původním stránkovým papírem. Schváleno pro toto okno, nikoli nového globálního kánonu nebo výrobního tisku.\n\nPŘEDCHOZÍ STAV A HISTORIE:\n'+(desc.text or '')
    scene=w.find('scene');master='/my-red-star/04_objects/workday-refs/foglar/Cast-four-Daniel-shirtless-tent-ink-proposal-native02.png'
    for obj in scene:
        if obj.get('id')=='tent':obj.set('source','/my-red-star/04_objects/tent/foglar/tent-P9W1-empty-environment-canon-native01.png')
        elif obj.get('id')=='daniel':obj.set('source',master)
        else:obj.set('disabled','true')
    for who in ('petra','spike'):
        if scene.find(f"object[@id='{who}']") is None:ET.SubElement(scene,'object',id=who,type='character',source=master)
    update_page(doc,R,only=[S]);out=stable(doc,before,changed)
    assert Counter(m[0] for m in re.finditer(SNAP,before,re.S))==Counter(m[0] for m in re.finditer(SNAP,out,re.S))
    old_raw=raw_layers(before);new_raw=raw_layers(out);assert all(new_raw[k]==v for k,v in old_raw.items() if ET.fromstring(v).get('window')!=W or k=='P7W1-frame')
    proof=render_preview(R,P,out);im=pixels(proof);review=pixels(C/'page7-current-exterior-entry-preview.png');assert same(im,review),'Active fullpage differs from exact approved placement'
    assert same(im.crop((66,75,856,820)),pixels(C/'P7W1-current-exterior-entry-preview.png'))
    old=pixels(render_preview(R,P,before));check=ImageChops.difference(im.convert('RGB'),old.convert('RGB'));ImageDraw.Draw(check).rectangle((82,91,839,803),fill=(0,0,0));assert check.getbbox() is None
    validate_page_change(R,P,out,before=before);composition=xml.parse(out);select(R,composition,W,S);composition.find("windows/window[@id='P7W1']").set('renderMode','composition');composed=xml.serialize(composition).encode();validate_page_change(R,P,composed,before=out);assert same(im,pixels(render_preview(R,P,composed)))
    errors=audit_frames(R,P,documents={P:out},required_windows=(W,));assert not errors,errors;q=audit_page(R,P,documents={P:out});js(A/'print-quality.json',q)
    js(A/'approval.json',dict(author_instruction='Ok, pouzij',source=S,source_sha256=sha(N.read_bytes()),scope='Exact lastshown definition-faithful native for current P7W1, same current frame/aperture/whole fit/one paper. Pending whole Film-C7–8 layout is not activated.',preview=str((C/'P7W1-current-exterior-entry-preview.png').relative_to(R)),preview_sha256=sha((C/'P7W1-current-exterior-entry-preview.png').read_bytes()),creation_record='00_draft/archive/P7W1-tent-ink-definition-2026-12-10/creation01.json',actual_new_model_calls=0,new_direct_inputs=0,new_creation_snapshots=0,global_character_canons_changed=False,production_print_approved=False,layer=key,retired_active_layers=retired,previous_composition_metadata=old_selected))
    save_page(R,P,out,before=before);atomic(R/'06_print/page7.png',proof);im.crop((66,75,856,820)).save(E/'P7W1-approved-active.png')
    assert all(sha(assets.resolve(R,name).read_bytes())==h for name,h in sources.items());assert all(sha((R/name).read_bytes())==h for name,h in all_pages.items() if name!='02_pages/page7.xml')
    js(A/'activation.json',dict(status='author-approved-active',page_sha256=sha(out),source=S,primary_mode='layers',source_native_byteexact=True,approved_fullpage_RGBA_exact=True,Layers_equals_actual_Composition=True,outside_P7W1_aperture_pixels_exact=True,all_old_frozen_RAW_exact=True,new_snapshots=0,frame_and_both_saveguards='PASS',art_effective_ppi=511.64095371669003,global_character_canons_changed=False,production_print_approved=False))
    print('ACTIVATED P7W1 exact approved drawing, unchanged frame/other windows; Layers=Composition=print. 0MODEL.',flush=True)
