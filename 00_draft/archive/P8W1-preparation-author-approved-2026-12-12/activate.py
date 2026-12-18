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
from orchestrator.window_render import managed
R=Path.cwd();T='P8W1-preparation-author-approved-2026-12-12';A=R/'00_draft/archive'/T;E=R/'exports'/T;E.mkdir(parents=True,exist_ok=True)
C=R/'cache/codex/P8W1-new-tent-preparation-and-waist-check-2026-12-12';N=C/'P8W1-clear-right-arm-up-side-contact-native03.png'
S='03_composition/foglar/008_009/P8W1-clear-right-arm-up-side-contact-native03.png';P=R/'02_pages/page8.xml';W='P8W1'
TC=C;TS='04_objects/bublina/foglar/P8W1-two-original-reply-mouth-tails-600.png';TN=TC/'P8W1-two-original-reply-mouth-tails-600.png'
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
    before=P.read_bytes();doc=xml.parse(before);staged=xml.read(C/'page8-P8W1-new-tent-TEMP.xml')
    frame=lambda d:d.find("render/layer[@key='P8W1-frame']")
    assert signature(frame(doc))==signature(frame(staged))
    assert signature(doc.find("windows/window[@id='P8W1']/geometry"))==signature(staged.find("windows/window[@id='P8W1']/geometry"))
    assert sha(N.read_bytes())=='ec90855bf674790fa9ee91157ed645e9827ed44379032570fb68e71c10194915'
    pages={str(p.relative_to(R)):sha(p.read_bytes()) for p in (R/'02_pages').glob('*.xml')};sources={}
    for path in (R/'02_pages').glob('page[0-9]*.xml'):
        for layer in xml.read(path).findall('render/layer'):
            name=layer.get('image')
            if name and assets.resolve(R,name).is_file():sources[name]=sha(assets.resolve(R,name).read_bytes())
    js(A/'baseline.json',dict(pages=pages,available_render_sources=sources,frozen_count=sum(len(list(re.finditer(SNAP,p.read_bytes(),re.S))) for p in (R/'02_pages').glob('page[0-9]*.xml'))))
    atomic(A/'page8-before.xml.gz',gzip.compress(before,mtime=0))
    publish(R,S,N.read_bytes());publish(R,TS,TN.read_bytes());atomic((R/TS).with_suffix('.svg'),TN.with_suffix('.svg').read_bytes())
    for source,native,evidence in [(S,N,'Actual immutable builtin native, previous creation03 counted once; activation0MODEL'),(TS,TN,'Actual procedural600-grid native tails and same SVG construction, zero MODEL')]:
        im=Image.open(native)
        _store_record(R,R/source,dict(path=source,output_px=list(im.size),returned_px=list(im.size),samples_per_output_pixel=[1,1],operation='fit',evidence=evidence))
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
        n=copy.deepcopy(old);is_art=old.get('image','').startswith('03_composition/')
        key='P8W1-approved-preparation-side-contact-whole03' if is_art else 'P8W1-approved-'+old.get('key').removeprefix('P8W1-').replace('TEMP-','')
        n.set('key',key);n.set('id',key);n.set('disabled','false');n.attrib.pop('layersDisabled',None)
        if is_art:
            n.set('image',S);n.set('layersDisabled','false');n.set('compositionRole','foglar');n.set('label','Schváleno — příprava ošetření a kontrola pravého boku, dvě původní samostatné repliky')
        elif 'TEMP/' in n.get('image',''):n.set('image',TS)
        render.insert(list(render).index(frame(doc)),n);changed.add(key);added.append(n)
    w=doc.find("windows/window[@id='P8W1']");g=w.find('generation');old_selected=xml.serialize(g.find('composition'));g.set('output','/my-red-star/'+S)
    comp=g.find('composition');comp.set('status','approved');sel=comp.find("selected[@style='foglar']")
    if sel is None:sel=ET.SubElement(comp,'selected',style='foglar')
    sel.set('source','/my-red-star/'+S);w.set('renderMode','layers')
    for ref in list(comp.findall('reference')):comp.remove(ref)
    cast='04_objects/workday-refs/foglar/Cast-four-Daniel-shirtless-tent-ink-proposal-native02.png';tent='04_objects/tent/foglar/tent-P9W1-empty-environment-canon-native01.png';nurse='04_objects/nurse/foglar/nurse-current-shared-ink-new-canon-proposal-native15.png'
    refs=[cast,tent,nurse,'04_objects/tent/ink/tent_ink.png','04_objects/spike/foglar/spike-shared-photo-tent-ink-author-approved-head-native01.png','04_objects/nurse/foglar/nurse-shared-ink-author-approved-head-native15.png']
    for name in refs:ET.SubElement(comp,'reference',source='/my-red-star/'+name)
    scene=w.find('scene')
    previous_scene=xml.serialize(scene)
    for child in list(scene):scene.remove(child)
    for who,source in [('tent',tent),('daniel',cast),('nurse',nurse),('petra',cast),('spike',cast)]:
        attrs=dict(id=who,source='/my-red-star/'+source)
        if who!='tent':attrs['type']='character'
        ET.SubElement(scene,'object',**attrs)
    desc=w.find('description');desc.text='2026-12-12 — AUTOREM SCHVÁLENÉ P8W1: Přesný poslední native03, navazuje na nový stan a opravené proporce P7W5. Jeden široký okamžik tří činností: Spike zvenku dvěma vlastníma rukama klidně přivírá původní levý vstupní závěs, Petra u TÉHOŽ předního levého stolku dvěma HOLÝMA rukama otevírá JEDNU původní dezinfekční lahvičku a víčko (druhá jiná lahvička zůstává na stole), vlastní zdravotnice15 v mírném předklonu u anatomicky PRAVÉHO boku pacienta (obrazově vlevo) mluví DOPRAVA DOLŮ a jednou vlastní rukavicí přiloží prsty přímo na vnější BOČNÍ šev u horního lemu jeho ZAPNUTÝCH tmavých kraťasů. Nic se nerozepíná, neodkrývá nebo nestahuje; žádný proužek látky na zápěstí. Druhá vlastní rukavice je u jejího pasu. Daniel zůstává vsedě na TÉMŽ nízkém sedátku; poraněná PRAVÁ paže obrazově vlevo je pokrčená nahoru přes horní hrudník, pravá dlaň pod levým klíčkem, takže boční pas je volný; zdravá LEVÁ dlaň obrazově vpravo podpírá jeho váhu na sedátku. Přesně dvě vlastní paže/ruce, žádná visící stará pravá ruka nebo manžeta. Vlastní hranaté brýle/volnější vlny/měkký obyčejný holý trup/stejné suché pravé odřeniny na rameni/paži/boku/stehnu/koleni/holeni/obě boty, pohled k pracující Petře. Petra krátká tmavá áčková sukně/vlastní nízký culík/vyhrnutá košile/šátek/přirozený trup, sestra vlastní15 přirozený mírně konvexní nos/pěšinka/kompaktní nízký drdol/vyvážená hlava/uniforma/kříž/opasek, Spike káro a klidné úchopy dvou různých skladů. Venkovní lavička a jedna svlečená prázdná košile zůstávají venku. Stejný nový stan/jeden levý přípravný stolek a lavor/kufřík/látka/zbývající lahvička/zadní truhly s ručníky/vázané tyče/jedna horní pravá petrolejka/jeden nízký sedák/žádné lehátko. Úsporná nepravidelná perokresba tent_ink; ŽÁDNÉ bubliny/text/rám ve zdrojové kresbě. Původní DVĚ repliky s původním tělem/fontem/XY/měřítkem jsou samostatné editovatelné vrstvy, samostatné procedurální ocásky míří k vlastním ústům sestry mimo hlavu a nos. Jedna původní stránková vrstva papíru; stejný native v Layers i Composition. Schváleno pro toto okno, nikoli nový globální kánon nebo výrobní tisk.\n\nPŘEDCHOZÍ STAV A HISTORIE:\n'+(desc.text or '')
    update_page(doc,R,only=[S,TS]);out=stable(doc,before,changed)
    assert Counter(m[0] for m in re.finditer(SNAP,before,re.S))==Counter(m[0] for m in re.finditer(SNAP,out,re.S))
    oldraw=raw_layers(before);newraw=raw_layers(out);assert all(newraw[k]==v for k,v in oldraw.items() if ET.fromstring(v).get('window')!=W or k=='P8W1-frame')
    proof=render_preview(R,P,out);im=pixels(proof);review=pixels(C/'page8-P8W1-new-tent-preview.png');assert same(im,review),'Approved fullpage not exact'
    assert same(im.crop((68,75,1680,820)),pixels(C/'P8W1-new-tent-original-balloons-preview.png'))
    old=pixels(render_preview(R,P,before));delta=ImageChops.difference(im.convert('RGB'),old.convert('RGB'));ImageDraw.Draw(delta).rectangle((84,91,1663,803),fill=(0,0,0));assert delta.getbbox() is None
    validate_page_change(R,P,out,before=before)
    selected=xml.parse(out);select(R,selected,W,S);selected.find("windows/window[@id='P8W1']").set('renderMode','composition');other=xml.serialize(selected).encode();validate_page_change(R,P,other,before=out);assert same(im,pixels(render_preview(R,P,other)))
    errors=audit_frames(R,P,documents={P:out},required_windows=(W,));assert not errors,errors;js(A/'print-quality.json',audit_page(R,P,documents={P:out}))
    js(A/'approval.json',dict(author_instruction='Ok a Podme dal',source=S,source_sha256=sha(N.read_bytes()),scope='Exact lastshown whole native/placement/lettering, currentP8W1 only; pending Film-C7–8 layout not activated.',preview=str((C/'P8W1-new-tent-original-balloons-preview.png').relative_to(R)),preview_sha256=sha((C/'P8W1-new-tent-original-balloons-preview.png').read_bytes()),creation_record='00_draft/archive/P8W1-new-tent-preparation-and-waist-check-2026-12-12/creation03.json',layer=added[0].get('key'),retired_active_layers=retired,previous_composition_metadata=old_selected,actual_new_model_calls=0,new_direct_inputs=0,new_snapshots=0,global_character_canons_changed=False,production_print_approved=False))
    save_page(R,P,out,before=before);atomic(R/'06_print/page8.png',proof);im.crop((68,75,1680,820)).save(E/'P8W1-approved-active.png')
    assert all(sha(assets.resolve(R,name).read_bytes())==h for name,h in sources.items());assert all(sha((R/name).read_bytes())==h for name,h in pages.items() if name!='02_pages/page8.xml')
    js(A/'activation.json',dict(status='author-approved-active',page_sha256=sha(out),source=S,primary_mode='layers',source_native_byteexact=True,approved_fullpage_RGBA_exact=True,Layers_equals_actual_Composition=True,outside_P8W1_aperture_pixels_exact=True,all_old_frozen_RAW_exact=True,new_snapshots=0,frame_and_both_saveguards='PASS',art_effective_ppi=300/float(added[0].get('scale')),global_character_canons_changed=False,production_print_approved=False))
print('ACTIVATED exact approved P8W1; Layers=Composition=print, old history retained, 0MODEL.',flush=True)

