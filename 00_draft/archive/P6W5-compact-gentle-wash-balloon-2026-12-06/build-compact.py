"""One procedural balloon and an honest native-stack context; no MODEL."""
from pathlib import Path
import copy, hashlib, io, json, re, sys
import xml.etree.ElementTree as ET
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from render import xml
from render.quality import asset_node
from render.resolution import _store_record
from orchestrator.composition import render_preview
from orchestrator.composition_transforms import _serialize
from orchestrator.planning import locked

A = Path(__file__).resolve().parent
relative = lambda p: p.relative_to(ROOT).as_posix()
sha = lambda b: hashlib.sha256(b).hexdigest()
def record(name, value):
    p = A/name
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')
    return relative(p)
def emit(n, level=2):
    n = copy.deepcopy(n); n.tail = None
    ET.indent(n, space='  ', level=level)
    return ET.tostring(n, encoding='utf-8')

SHAPE = '04_objects/bublina/foglar/P6W5-gentle-wash-compact-balloon08.png'
CONTEXT = '03_composition/foglar/006_007/P6W5-compact-gentle-wash-balloon-LOCAL12.png'
OLD = '03_composition/foglar/006_007/P6W5-gentle-wash-lie-down-dialogue-LOCAL11.png'
BK = 'P6W5-nurse-left-flank-bubble34'
TK = 'P6W5-whole-trio09-nurse-text-proposal04'

if __name__ == '__main__':
  with locked(ROOT):
    path = ROOT/'02_pages/page6.xml'
    before = path.read_bytes(); (A/'before-page6.xml').write_bytes(before)
    doc = xml.parse(before)
    layer = {n.get('key'):n for n in doc.findall('render/layer')}
    balloon, text = layer[BK], layer[TK]
    oldshape = balloon.get('image')
    original_text = ET.tostring(text.find('text'))
    assert text.find('text').get('fontSize') == '50' and float(text.get('scale')) == .5
    assert text.find('text').text == 'Lehce to\numyjeme a pak\nsi lehnete\nna lůžko.'
    curves = [((206,120),(214,127),(214,142),(214,153)),
              ((200,130),(208,138),(216,146),(214,153))]
    def cubic(points):
        return [tuple(round(2*sum(points[k][i]*[ (1-t)**3, 3*(1-t)**2*t, 3*(1-t)*t*t, t**3 ][k] for k in range(4))) for i in range(2)) for t in (j/120 for j in range(121))]
    mask = Image.new('L',(432,310)); draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((4,4,420,276), radius=36, fill=255)
    draw.polygon(cubic(curves[0])+list(reversed(cubic(curves[1]))), fill=255)
    inner = mask.filter(ImageFilter.MinFilter(9))
    png = Image.merge('RGBA',(inner,inner,inner,mask))
    assert not (ROOT/CONTEXT).exists()
    if (ROOT/SHAPE).exists():
        assert Image.open(ROOT/SHAPE).convert('RGBA').tobytes() == png.tobytes()
    else:
        png.save(ROOT/SHAPE)
    recipe = dict(operation='LOCAL procedural compact rounded balloon; unchanged words and font',
        output=SHAPE, sha256=sha((ROOT/SHAPE).read_bytes()), native_size=[432,310],
        geometry_reference_image=oldshape,geometry_reference_sha256=sha((ROOT/oldshape).read_bytes()),
        source_pixel_copy=False, native_per_page=2,rounded_body_native=[4,4,420,276],
        prior_rounded_body_native=[4,4,420,384], body_page_size=[208,136],
        body_area_reduction=1-272/380,radius_native=36,outline_inner_minfilter=9,
        tail_curves_page_local=curves,whole_position=[90,1662],whole_scale=.5,tail_tip_page=[304,1815],
        editable_text=text.find('text').text,font='LiberationSans-Regular.ttf',font_size=50,font_scale=.5,
        line_spacing=6,text_xy=[110.5,1683.75],text_native_ink_size=[342,193],
        MODEL_calls=0,production_print_approved=False)
    recipe_rel = record('balloon-creation08.json',recipe)
    balloon.set('image',SHAPE)
    balloon.set('label','Zdravotnice — menší bublina pro kratší repliku')
    balloon.set('notes',f'LOCAL procedural compact balloon08, body208x136 instead208x190 pagepx; same font50/.5, four unchanged lines and same tail tip304,1815. {recipe_rel}')
    balloon.find('nativeSize').set('width','432'); balloon.find('nativeSize').set('height','310')
    text.set('y','1683.75')
    text.set('notes',f'Exact same wording, wraps, LiberationSans50/.5 and lineSpacing6. Recentered vertically inside smaller body only. {recipe_rel}')
    assert ET.tostring(text.find('text')) == original_text
    w = doc.find("windows/window[@id='P6W5']")
    w.find('generation/bubbles/bubble').set('placement','nahoře vlevo, menší bublina se čtyřmi řádky při stejné velikosti písma')
    olddesc = w.find('description').text
    newdesc = olddesc.replace('Nahoře vlevo je užší geometrická bublina,','Nahoře vlevo je menší geometrická bublina pro kratší repliku při stejné velikosti písma,')
    w.find('description').text = newdesc
    # Current scene reference only; every historical snapshot retains its old source.
    w.find(f"scene/object[@id='{BK}']").set('source','/my-red-star/'+SHAPE)
    native = [n for n in doc.findall('render/layer') if n.get('window')=='P6W5' and n.get('disabled')!='true' and n.get('key')!='P6W5-frame']
    assert len(native)==8 and sum(bool(n.get('image')) for n in native)==7
    art = copy.deepcopy(doc); art.find('render')[:] = copy.deepcopy(native)
    encoded = render_preview(ROOT,path,_serialize(art,before),crop=(82,1651,840,2364),max_size=0,image_format='PNG')
    (ROOT/CONTEXT).write_bytes(encoded)
    assert Image.open(io.BytesIO(encoded)).size == (758,713)
    density=json.loads((ROOT/'00_draft/archive/P6W5-gentle-wash-lie-down-dialogue-2026-12-06/assembly11.json').read_text())['context_samples_per_output_pixel']
    assembly = dict(operation='LOCAL native XML assembly after procedural balloon compaction only',
        page='02_pages/page6.xml',window='P6W5',record=relative(A/'assembly12.json'),output=CONTEXT,
        sha256=sha(encoded),native_size=[758,713],raster_views=7,unique_native_rasters=7,TTF_operations=1,
        actual_model_calls=0,actual_direct_image_uses=0,native_character_edits=0,white_base_operations=0,
        frame_paper_excluded=True,context_samples_per_output_pixel=density,
        source_hashes={n.get('image'):sha((ROOT/n.get('image')).read_bytes()) for n in native if n.get('image')},
        views=[ET.tostring(n,encoding='unicode') for n in native],previous_context=OLD,
        exact_current_words='Lehce to umyjeme a pak si lehnete na lůžko.',font_size_scale_unchanged=True,
        source_art_appearance_approval_retained=True,nurse_independent_layer=True,production_print_approved=False)
    assembly_rel=record('assembly12.json',assembly)
    card=ET.Element('layer',key='P6W5-compact-gentle-wash-LOCAL12',id='P6W5-compact-gentle-wash-LOCAL12',
        window='P6W5',image=CONTEXT,x='82',y='1651',scale='1',anchor='top_left',kind='panel',
        disabled='true',layersDisabled='true',label='Kontext — menší bublina, stejné písmo')
    ET.SubElement(card,'nativeSize',width='758',height='713')
    card.append(copy.deepcopy(w.find('geometry/clip')))
    render=doc.find('render'); render.insert(list(render).index(layer['P6W5-frame']),card)
    w.find('generation').set('output','/my-red-star/'+CONTEXT)
    comp=w.find('generation/composition')
    comp.find("selected[@style='foglar']").set('source','/my-red-star/'+CONTEXT)
    snap=ET.SubElement(comp,'snapshot',source='/my-red-star/'+CONTEXT,sha256=sha(encoded))
    snap.append(copy.deepcopy(w.find('geometry')))
    ET.SubElement(snap,'description').text=f'LOCAL XML assembly: 7 native raster views and 1 unchanged-size editable TTF operation; frame/paper excluded, no MODEL. {assembly_rel}'
    scene=ET.SubElement(snap,'scene')
    for n in native:
        if n.get('image'): ET.SubElement(scene,'object',id=n.get('key'),type='reference',source='/my-red-star/'+n.get('image'))
    ET.SubElement(snap,'generation',output='/my-red-star/'+CONTEXT)
    records=[(SHAPE,recipe['sha256'],dict(path=SHAPE,output_px=[432,310],returned_px=[432,310],samples_per_output_pixel=[1,1],operation='observed',evidence=recipe_rel)),
             (CONTEXT,sha(encoded),dict(path=CONTEXT,output_px=[758,713],samples_per_output_pixel=density,operation='observed',evidence=assembly_rel))]
    # Raw surgical publication avoids reformatting unrelated windows/render layers.
    serialized=_serialize(doc,before)
    wp=rb'<window\b(?=[^>]*\bid="P6W5")[^>]*>.*?</window>'
    wm=re.search(wp,before,re.S)
    operations=[(wm.start(),wm.end(),re.search(wp,serialized,re.S)[0])]
    rm=re.search(rb'<render\b[^>]*>.*?</render>',before,re.S)
    lm={ET.fromstring(m[0]).get('key'):(m.start()+rm.start(),m.end()+rm.start()) for m in re.finditer(rb'<layer\b[^>]*?(?:/>|>.*?</layer>)',rm[0],re.S)}
    for key in (BK,TK): operations.append((*lm[key],emit(layer[key])))
    operations.append((lm['P6W5-frame'][0],lm['P6W5-frame'][0],emit(card)+b'\n    \n    '))
    q=before.index(b'</printQuality>')
    operations.append((q,q,b'\n    '+b'\n    '.join(ET.tostring(asset_node(h,r)) for _,h,r in records)+b'\n  '))
    proposed=before
    for start,end,value in sorted(operations,reverse=True): proposed=proposed[:start]+value+proposed[end:]
    xml.page_windows(xml.parse(proposed))
    (A/'proposed-page6.xml').write_bytes(proposed)
    for image_path,_,rec in records: _store_record(ROOT,ROOT/image_path,rec)
    preview=ROOT/'exports/P6W5-compact-gentle-wash-balloon-2026-12-06'; preview.mkdir(parents=True,exist_ok=True)
    (preview/'P6W5-compact-balloon-proposed.png').write_bytes(render_preview(ROOT,path,proposed,crop=(66,1635,856,2380),max_size=0,image_format='PNG'))
    print(json.dumps({'shape':SHAPE,'context':CONTEXT,'body_page_size':[208,136],'area_reduction_percent':round(100*(1-272/380),2),'font_size_native':50,'font_scale':.5,'proposed':relative(A/'proposed-page6.xml')},ensure_ascii=False))
