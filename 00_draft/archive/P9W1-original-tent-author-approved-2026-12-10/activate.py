"""Activate the exact reviewed native and editable yellow-filtered lettering."""
from pathlib import Path
import collections, copy, gzip, hashlib, io, json, re
import xml.etree.ElementTree as ET
from PIL import Image, ImageChops
from render import xml
from render.assets import resolve
from render.edit import save_page, validate_page_change, signature
from render.quality import update_page
from render.resolution import audit_page, _store_record
from render.coverage import audit_frames
from orchestrator.planning import locked
from orchestrator.asset_storage import publish, atomic
from orchestrator.composition import render_preview
from orchestrator.composition_variants import select
from orchestrator.window_render import managed

R=Path.cwd();TASK='P9W1-original-tent-author-approved-2026-12-10'
A=R/'00_draft/archive'/TASK;E=R/'exports'/TASK;P=R/'02_pages/page9.xml';W='P9W1'
C=R/'cache/codex/P9W1-tent-ink-fit-existing-window-TEMP-2026-12-10'
N=R/'cache/codex/P9W1-tent-ink-three-cast-soft-abdomen-TEMP-2026-12-10/P9W1-tent-ink-three-cast-native01.png'
S='03_composition/foglar/006_007/P9W1-original-tent-three-cast-soft-abdomen-native01.png'
B='04_objects/bublina/foglar/P9W1-original-tent-nurse-speech-geometric01.png'
ALIASES={'03_composition/foglar/TEMP/P9W1-tent-ink-three-cast-native01.png':S,'04_objects/bublina/TEMP/P9W1-original-tent-content-speech-shape.png':B}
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
    before=P.read_bytes();doc=xml.parse(before);staged=xml.read(C/'page9-P9W1-tent-ink-fit-TEMP.xml')
    frame=lambda d:d.find("render/layer[@key='P9W1-frame']")
    assert signature(frame(doc))==signature(frame(staged))
    assert signature(doc.find("windows/window[@id='P9W1']/geometry"))==signature(staged.find("windows/window[@id='P9W1']/geometry"))
    assert sha(N.read_bytes())=='eadd644e2a355b17dcccb2be383692d1e355f667fc3658613dde3e8a01bf28ae'
    new=[copy.deepcopy(n) for n in staged.findall('render/layer') if n.get('key','').startswith('P9W1-TEMP-')]
    assert len(new)==14
    all_pages={str(p.relative_to(R)):sha(p.read_bytes()) for p in (R/'02_pages').glob('*.xml')}
    sources={}
    for page in (R/'02_pages').glob('page[0-9]*.xml'):
        for n in xml.read(page).findall('render/layer'):
            s=n.get('image')
            if s and s not in sources and resolve(R,s).is_file():sources[s]=sha(resolve(R,s).read_bytes())
    js(A/'baseline.json',dict(pages=all_pages,available_render_sources=sources,frozen_count=sum(len(list(re.finditer(SNAP,p.read_bytes(),re.S))) for p in (R/'02_pages').glob('page[0-9]*.xml'))))
    atomic(A/'page9-before.xml.gz',gzip.compress(before,mtime=0))
    publish(R,S,N.read_bytes());publish(R,B,(C/'P9W1-speech-geometric-shape.png').read_bytes())
    atomic(R/B.replace('.png','.svg'),(C/'P9W1-speech-geometric-shape.svg').read_bytes())
    for s,sz,evidence in ((S,[1536,1024],'immutable-actual-builtin-native; 00_draft/archive/P9W1-tent-ink-three-cast-soft-abdomen-TEMP-2026-12-10/creation01.json; activation is byteexact publication only'),(B,[972,700],'actual-procedural600-grid-vector-balloon; 00_draft/archive/P9W1-tent-ink-fit-existing-window-TEMP-2026-12-10/render-preview.py; zero MODEL')):
        _store_record(R,R/s,dict(path=s,output_px=sz,returned_px=sz,samples_per_output_pixel=[1,1],operation='fit',evidence=evidence))
    render=doc.find('render');changed=set();retired=[]
    for n in render:
        if n.get('window')==W and n.get('key')!='P9W1-frame':
            old=ET.tostring(n)
            if n.get('disabled')!='true':retired.append(n.get('key'))
            n.set('disabled','true');n.set('layersDisabled','true')
            if old!=ET.tostring(n):changed.add(n.get('key'))
    index=list(render).index(frame(doc));art_key=None
    for i,n in enumerate(new):
        key=n.get('key').replace('P9W1-TEMP-','P9W1-original-ink-')
        n.set('key',key);n.set('id',key);n.set('label',n.get('label','').replace('TEMP — ','Schváleno — '))
        if n.get('image') in ALIASES:n.set('image',ALIASES[n.get('image')])
        if n.get('image')==S:
            n.set('layersDisabled','false');n.set('compositionRole','foglar');art_key=key
            n.set('notes','Autor schvaluje přesný poslední náhled s bublinami pod žlutým filtrem: „Muzes to zapnout?“ Stejný immutable native, celé uniformní usazení a clip; schválení P9W1, bez změny globálních kánonů.')
        if n.find('rule') is not None:n.set('kind','panel')
        render.insert(index+i,n);changed.add(key)
    assert art_key
    w=doc.find("windows/window[@id='P9W1']");w.set('renderMode','layers')
    g=w.find('generation');old_selected=ET.tostring(g.find('composition'),encoding='unicode')
    g.set('output','/my-red-star/'+S);comp=g.find('composition');comp.set('status','approved')
    selected=comp.find("selected[@style='foglar']")
    if selected is None:selected=ET.SubElement(comp,'selected',style='foglar')
    selected.set('source','/my-red-star/'+S)
    desc=w.find('description');desc.text='2026-12-10 — AUTOREM SCHVÁLENÁ VERZE P9W1 V PŮVODNÍM STANU: Přesný poslední náhled zapnut na pokyn „Muzes to zapnout?“. Daniel stojí vlevo, má hladké měkčí břicho bez břišáků, brýle a pravé oděrky; oběma rukama drží pas stále oblečených neprůhledných bílých slipů s pravým bočním roztržením a visícím cípem. Zdravotnice15 sedí uprostřed, při uklidňující replice má pootevřená ústa a obě prázdné rukavice v klíně. Petra vpravo hledí k Danielovi neutrálně, jednou rukou si upravuje vlasy u ucha, druhou drží prázdné potrhané tmavé kraťasy; vlastní bílá košile, šátek a tmavá sukně. Spike zde není. Kamera a hlavní konstrukce původního tent_ink; nativní scéna a veškeré její pixely beze změny, pouze celé uniformní usazení/ořez do stejného rámu a volný horní papír pro řeč. Obě původní repliky editovatelným písmem; bubliny i text pod stejným žlutým podkladem kresby a původním společným filtrem stránky. Schválení této kresby pro P9W1, nikoli nového globálního kánonu nebo výrobního tisku.\n\nPŘEDCHOZÍ STAV A HISTORIE:\n'+(desc.text or '')
    scene=w.find('scene')
    refs={'tent':'04_objects/tent/ink/tent_ink.png','daniel':'04_objects/workday-refs/foglar/Cast-four-Daniel-shirtless-tent-ink-proposal-native02.png','petra':'04_objects/workday-refs/foglar/Cast-four-Daniel-shirtless-tent-ink-proposal-native02.png','nurse':'04_objects/nurse/foglar/nurse-current-shared-ink-new-canon-proposal-native15.png'}
    for obj in scene:
        if obj.get('id') in refs:obj.set('source','/my-red-star/'+refs[obj.get('id')])
        if obj.get('id')=='zidle':obj.set('disabled','true')
    for b in g.findall('bubbles/bubble'):
        b.set('placement','V horním volném prostoru nad vlastními postavami; skutečná editovatelná sazba pod žlutým podkladem a společným filtrem papíru.')
        b.set('tail','Tři samostatné kruhy k Danielově hlavě vlevo.' if b.get('speaker')=='daniel' else 'Zakřivený ocásek k otevřeným rtům sedící zdravotnice uprostřed.')
    update_page(doc,R,only=[S,B])
    out=stable(doc,before,changed)
    assert collections.Counter(m.group() for m in re.finditer(SNAP,before,re.S))==collections.Counter(m.group() for m in re.finditer(SNAP,out,re.S))
    old_raw=raw_layers(before);new_raw=raw_layers(out)
    assert all(new_raw[k]==v for k,v in old_raw.items() if ET.fromstring(v).get('window')!=W or k=='P9W1-frame')
    proof=render_preview(R,P,out);im=pixels(proof);review=pixels(C/'page9-P9W1-tent-ink-fit-preview.png')
    assert exact(im,review),'Activation differs from exact approved fullpage'
    assert exact(im.crop((66,75,856,820)),pixels(C/'P9W1-tent-ink-fit-preview.png'))
    previous=pixels(render_preview(R,P,before));delta=ImageChops.difference(im.convert('RGB'),previous.convert('RGB')).getbbox()
    assert delta==(82,91,840,804),delta
    validate_page_change(R,P,out,before=before)
    composition=xml.parse(out);select(R,composition,W,S);composition.find("windows/window[@id='P9W1']").set('renderMode','composition')
    composed=xml.serialize(composition).encode();validate_page_change(R,P,composed,before=out)
    assert exact(im,pixels(render_preview(R,P,composed)))
    errors=audit_frames(R,P,documents={P:out},required_windows=(W,));assert not errors,errors
    q=audit_page(R,P,documents={P:out});assert q['print_quality_pass'],q
    js(A/'print-quality.json',q)
    approval=dict(author_instruction='Muzes to zapnout?',scope='Exact lastshown P9W1 same-frame preview including yellow-filtered speech/thought, reviewed whole uniform native transform and clipping; current-window use only',preview=str((C/'P9W1-tent-ink-fit-preview.png').relative_to(R)),preview_sha256=sha((C/'P9W1-tent-ink-fit-preview.png').read_bytes()),fullpage_preview_sha256=sha((C/'page9-P9W1-tent-ink-fit-preview.png').read_bytes()),source=S,source_sha256=sha(N.read_bytes()),balloon=B,balloon_sha256=sha(resolve(R,B).read_bytes()),native_creation_record='00_draft/archive/P9W1-tent-ink-three-cast-soft-abdomen-TEMP-2026-12-10/creation01.json',actual_new_model_calls=0,actual_new_direct_image_uses=0,new_native_pixels=False,new_source_publications=2,new_creation_snapshots=0,global_canon_promoted=False,production_print_approved=False,layer=art_key,retired_active_layers=retired,previous_composition_metadata=old_selected)
    js(A/'approval.json',approval)
    save_page(R,P,out,before=before)
    atomic(R/'06_print/page9.png',render_preview(R,P,out))
    im.crop((66,75,856,820)).save(E/'P9W1-active.png')
    js(A/'activation.json',dict(status='author-approved-active',page_sha256=sha(out),source=S,primary_mode='layers',source_native_byteexact=True,approved_fullpage_RGBA_exact=True,Layers_equals_actual_Composition=True,outside_P9W1_aperture_pixels_exact=True,all_old_frozen_RAW_exact=True,new_snapshots=0,frame_and_both_saveguards='PASS',art_effective_ppi=300/0.6187755102040816,global_character_canons_changed=False,production_print_approved=False))
    print('ACTIVATED exact approved P9W1; Layers=Composition=print; no generation.',flush=True)

if not (A/'activation.json').exists():
    with locked(R):activate()
else:print('Already activated; proceeding to final checks.',flush=True)
