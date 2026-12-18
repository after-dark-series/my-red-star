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
R=Path.cwd();T='P8W5-engineer-dialogue-author-approved-2026-12-12';A=R/'00_draft/archive'/T;E=R/'exports'/T;A.mkdir(parents=True,exist_ok=True);E.mkdir(parents=True,exist_ok=True)
C=R/'cache/codex/P8W5-new-tent-engineer-dialogue-2026-12-12';N=C/'P8W5-engineer-dialogue-new-tent-native01.png'
S='03_composition/foglar/008_009/P8W5-engineer-dialogue-new-tent-native01.png';P=R/'02_pages/page8.xml';W='P8W5'
TC=C;TS='04_objects/bublina/foglar/P8W5-three-original-engineer-mouth-tails-600.png';TN=TC/'P8W5-three-original-engineer-mouth-tails-600.png'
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
    before=P.read_bytes();doc=xml.parse(before);staged=xml.read(C/'page8-P8W5-new-tent-TEMP.xml')
    frame=lambda d:d.find("render/layer[@key='P8W5-frame']")
    assert signature(frame(doc))==signature(frame(staged))
    assert signature(doc.find("windows/window[@id='P8W5']/geometry"))==signature(staged.find("windows/window[@id='P8W5']/geometry"))
    assert sha(N.read_bytes())=='a1e934ccdfea29ea5dabe1d0e6808ac13b9fa45a225c13ec229cfbd340ae4263'
    pages={str(p.relative_to(R)):sha(p.read_bytes()) for p in (R/'02_pages').glob('*.xml')};sources={}
    for path in (R/'02_pages').glob('page[0-9]*.xml'):
        for layer in xml.read(path).findall('render/layer'):
            name=layer.get('image')
            if name and assets.resolve(R,name).is_file():sources[name]=sha(assets.resolve(R,name).read_bytes())
    js(A/'baseline.json',dict(pages=pages,available_render_sources=sources,frozen_count=sum(len(list(re.finditer(SNAP,p.read_bytes(),re.S))) for p in (R/'02_pages').glob('page[0-9]*.xml'))))
    atomic(A/'page8-before.xml.gz',gzip.compress(before,mtime=0))
    publish(R,S,N.read_bytes());publish(R,TS,TN.read_bytes());atomic((R/TS).with_suffix('.svg'),TN.with_suffix('.svg').read_bytes())
    for source,native,evidence in [(S,N,'Actual immutable builtin native, previous creation01 counted once; activation0MODEL'),(TS,TN,'Actual procedural600-grid native tails and same SVG construction, zero MODEL')]:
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
        key='P8W5-approved-engineer-dialogue-whole01' if is_art else 'P8W5-approved-'+old.get('key').removeprefix('P8W5-').replace('TEMP-','')
        n.set('key',key);n.set('id',key);n.set('disabled','false');n.attrib.pop('layersDisabled',None)
        if is_art:
            n.set('image',S);n.set('layersDisabled','false');n.set('compositionRole','foglar');n.set('label','Schváleno — původní tři repliky o titulu, nový stan a kánon postav')
        elif 'TEMP/' in n.get('image',''):n.set('image',TS)
        render.insert(list(render).index(frame(doc)),n);changed.add(key);added.append(n)
    w=doc.find("windows/window[@id='P8W5']");g=w.find('generation');old_selected=xml.serialize(g.find('composition'));g.set('output','/my-red-star/'+S)
    comp=g.find('composition');comp.set('status','approved');sel=comp.find("selected[@style='foglar']")
    if sel is None:sel=ET.SubElement(comp,'selected',style='foglar')
    sel.set('source','/my-red-star/'+S);w.set('renderMode','layers')
    for ref in list(comp.findall('reference')):comp.remove(ref)
    cast='04_objects/workday-refs/foglar/Cast-four-Daniel-shirtless-tent-ink-proposal-native02.png';tent='04_objects/tent/foglar/tent-P9W1-empty-environment-canon-native01.png';nurse='04_objects/nurse/foglar/nurse-current-shared-ink-new-canon-proposal-native15.png'
    refs=[cast,tent,nurse,'04_objects/nurse/foglar/nurse-shared-ink-author-approved-head-native15.png','04_objects/tent/ink/tent_ink.png','04_objects/daniel/foglar/daniel-shared-photo-tent-ink-author-approved-head-native01.png','04_objects/petra/foglar/petra-shared-photo-tent-ink-author-approved-head-native01.png']
    for name in refs:ET.SubElement(comp,'reference',source='/my-red-star/'+name)
    scene=w.find('scene')
    previous_scene=xml.serialize(scene)
    for child in list(scene):scene.remove(child)
    for who,source in [('tent',tent),('daniel',cast),('petra',cast),('nurse',nurse)]:
        attrs=dict(id=who,source='/my-red-star/'+source)
        if who!='tent':attrs['type']='character'
        ET.SubElement(scene,'object',**attrs)
    desc=w.find('description');desc.text='2026-12-12 — AUTOREM SCHVÁLENÉ P8W5: Přesný poslední native01, bližší dialogový záběr v novém stanu/tent_ink, tři původní samostatné editovatelné repliky o titulu. Tři vlastní přesně18letí dospělí. Daniel stojí vpravo, hlava a oči doleva k Petře, vážně nejistá vlastní tvář/hranaté brýle/větší nepravidelné volné tmavé vlny/měkké obyčejné tělo/stejné suché pravé odřeniny. Obě vlastní prázdné ruce nízko při vlastních bocích/zevních stehnech, nic nesvléká a nikam za pas nesahá. Bílé neprůhledné slipy plně oblečené v pase, plný přední díl kryje pánev a rozkrok; jen suché poškození pravého vnějšího bočního dílu. Tmavé kraťasy už celé svlečené a jen v Petřiných rukou, nejsou současně na Danielovi. Petra stojí vlevo za sestrou, vlastní krátká tmavá áčková sukně/košile/šátek/opasek/světlé vlny a nízký culík/vlastní tvář; obě vlastní HOLÉ ruce drží JEDNY CELÉ PRÁZDNÉ ROZTRHANÉ Danielovy tmavé kraťasy za nabraný pas, dvě prázdné nohavice visí dolů. Její oči doprava k Danielovi, nemluví/nevysmívá se. Zdravotnice15 sedí na témž jediném dřevěném sedátku uprostřed/vlevo, hlavu zvedla doprava k Danielovi a věcně mluví; vlastní normální nos/pěšinka/kompaktní nízký drdol/tvář/vyvážená hlava/uniforma/kříž/opasek. Obě vlastní prázdné RUKAVICE zpět na vlastním klíně, nedotýká se pacienta/prádla/odřenin ani držených kraťasů. Stejný nový stan/zavřený levý vstup/Spike VENKU mimo záběr/vázané tyče/plátno/zadní truhly s ručníky/jedna částečná horní pravá petrolejka/jeden částečný sedák, žádné lehátko nebo další nábytek. Podlaha/lavor/odložené boty/levý přípravný stolek mimo tento bližší výřez. Nativní kresba bez slov/bublin/rámu. Tři původní repliky/bodyPNG/fonty/řádkování/měřítka zůstávají oddělené; dvojice1 posun-15X/+40Y, dvojice2 původníXY, dvojice3 +430X/+60Y do spodního pravého rohu, aby nezakrývaly tváře ani šest vlastních rukou. Staré ocásky vyloučeny reverzibilními XML výřezy těla, jedna skutečná procedurální600-grid vrstva PNG+SVG obnovuje malé původní spojovací oblouky elips a vede tři nové ocásky vně k vlastním ústům. Jedna původní stránková vrstva papíru; stejné pixely v Layers/Composition/tisku. Schváleno pro toto okno, nikoli nový globální kánon nebo výrobní tisk.\n\nPŘEDCHOZÍ STAV A HISTORIE:\n'+(desc.text or '')
    update_page(doc,R,only=[S,TS]);out=stable(doc,before,changed)
    assert Counter(m[0] for m in re.finditer(SNAP,before,re.S))==Counter(m[0] for m in re.finditer(SNAP,out,re.S))
    oldraw=raw_layers(before);newraw=raw_layers(out);assert all(newraw[k]==v for k,v in oldraw.items() if ET.fromstring(v).get('window')!=W or k=='P8W5-frame')
    proof=render_preview(R,P,out);im=pixels(proof);review=pixels(C/'page8-P8W5-new-tent-preview.png');assert same(im,review),'Approved fullpage not exact'
    assert same(im.crop((892,1635,1682,2380)),pixels(C/'P8W5-three-original-balloons-new-tent-preview.png'))
    old=pixels(render_preview(R,P,before));delta=ImageChops.difference(im.convert('RGB'),old.convert('RGB'));ImageDraw.Draw(delta).rectangle((908,1651,1665,2363),fill=(0,0,0));assert delta.getbbox() is None
    validate_page_change(R,P,out,before=before)
    selected=xml.parse(out);select(R,selected,W,S);selected.find("windows/window[@id='P8W5']").set('renderMode','composition');other=xml.serialize(selected).encode();validate_page_change(R,P,other,before=out);assert same(im,pixels(render_preview(R,P,other)))
    errors=audit_frames(R,P,documents={P:out},required_windows=(W,));assert not errors,errors;js(A/'print-quality.json',audit_page(R,P,documents={P:out}))
    js(A/'approval.json',dict(author_instruction='Nasaď a dalším',source=S,source_sha256=sha(N.read_bytes()),scope='Exact lastshown whole native/placement/lettering, currentP8W5 only; pending Film-C7–8 layout not activated.',preview=str((C/'P8W5-three-original-balloons-new-tent-preview.png').relative_to(R)),preview_sha256=sha((C/'P8W5-three-original-balloons-new-tent-preview.png').read_bytes()),creation_record='00_draft/archive/P8W5-new-tent-engineer-dialogue-2026-12-12/creation01.json',layer=added[0].get('key'),retired_active_layers=retired,previous_composition_metadata=old_selected,actual_new_model_calls=0,new_direct_inputs=0,new_snapshots=0,global_character_canons_changed=False,production_print_approved=False))
    save_page(R,P,out,before=before);atomic(R/'06_print/page8.png',proof);im.crop((892,1635,1682,2380)).save(E/'P8W5-approved-active.png')
    assert all(sha(assets.resolve(R,name).read_bytes())==h for name,h in sources.items());assert all(sha((R/name).read_bytes())==h for name,h in pages.items() if name!='02_pages/page8.xml')
    js(A/'activation.json',dict(status='author-approved-active',page_sha256=sha(out),source=S,primary_mode='layers',source_native_byteexact=True,approved_fullpage_RGBA_exact=True,Layers_equals_actual_Composition=True,outside_P8W5_aperture_pixels_exact=True,all_old_frozen_RAW_exact=True,new_snapshots=0,frame_and_both_saveguards='PASS',art_effective_ppi=300/float(added[0].get('scale')),global_character_canons_changed=False,production_print_approved=False))
print('ACTIVATED exact approved P8W5; Layers=Composition=print, old history retained, 0MODEL.',flush=True)

