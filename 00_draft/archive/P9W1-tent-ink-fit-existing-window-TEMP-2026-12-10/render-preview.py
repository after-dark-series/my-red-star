from pathlib import Path
import copy, hashlib, io, json
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageChops
from render import xml
from render.edit import staged_root, validate_page_change
from render.text import validate, measure
from orchestrator.composition import render_preview

root = Path(__file__).resolve().parents[3]
task = 'P9W1-tent-ink-fit-existing-window-TEMP-2026-12-10'
cache = root/'cache/codex'/task
archive = root/'00_draft/archive'/task
path = root/'02_pages/page9.xml'
before = path.read_bytes()
doc = xml.parse(before)
render = doc.find('render')
window = doc.find("windows/window[@id='P9W1']")
assert window is not None
assert window.find('geometry/clip').attrib == dict(x0='82',y0='91',x1='840',y1='804')
native = root/'cache/codex/P9W1-tent-ink-three-cast-soft-abdomen-TEMP-2026-12-10/P9W1-tent-ink-three-cast-native01.png'
native_alias = '03_composition/foglar/TEMP/P9W1-tent-ink-three-cast-native01.png'
balloon_alias = '04_objects/bublina/TEMP/P9W1-original-tent-content-speech-shape.png'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

# A genuine code-native balloon shape, separate from the untouched drawing.
segments = [((590,101),(720,101),(832,130),(832,181)),
            ((832,181),(832,235),(735,267),(590,267)),
            ((590,267),(520,267),(463,256),(425,238)),
            ((425,238),(388,290),(337,370),(377,442)),
            ((377,442),(329,392),(347,302),(392,222)),
            ((392,222),(362,208),(348,194),(348,181)),
            ((348,181),(348,130),(460,101),(590,101))]
points=[]
for p0,p1,p2,p3 in segments:
    for i in range(65):
        u=i/64;v=1-u
        points.append(tuple(2*(v**3*p0[k]+3*v*v*u*p1[k]+3*v*u*u*p2[k]+u**3*p3[k]-(348,101)[k]) for k in (0,1)))
shape=Image.new('RGBA',(972,700))
draw=ImageDraw.Draw(shape)
draw.polygon(points,fill='white')
draw.line(points+[points[0]],fill='black',width=4,joint='curve')
shape_path=cache/'P9W1-speech-geometric-shape.png'
shape.save(shape_path,dpi=(600,600))
svg_path='M 590 101 '+' '.join('C '+' '.join(str(v) for xy in segment[1:] for v in xy) for segment in segments)+' Z'
(cache/'P9W1-speech-geometric-shape.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="972" height="700" viewBox="348 101 486 350"><path d="'+svg_path+'" fill="white" stroke="black" stroke-width="2" stroke-linejoin="round"/></svg>\n')

# Preserve every previous layer as OFF in the disposable document only.
old_nodes=[n for n in render if n.get('window')=='P9W1' and n.get('key')!='P9W1-frame']
for n in old_nodes:
    n.set('disabled','true')
    if 'layersDisabled' in n.attrib:n.set('layersDisabled','true')
insert_at=list(render).index(next(n for n in render if n.get('key')=='P9W1-frame'))
new=[]
def layer(key, **attrs):
    node=ET.Element('layer',key=key,id=key,window='P9W1',anchor='top_left',disabled='false',**{k:str(v) for k,v in attrs.items()})
    new.append(node)
    return node
def clip(n,box=(82,91,840,804)):
    ET.SubElement(n,'clip',dict(zip(('x0','y0','x1','y1'),map(str,box))))

header=layer('P9W1-TEMP-roof-lettering-paper',x=82,y=91,label='TEMP — volný papír pro řeč nad širokým výjevem')
ET.SubElement(header,'rule',width='758',thickness='104',fill='#fbeedc')
clip(header)

# Whole-source uniform scaling, clipping surplus side canvas/source border only.
scale=758/1225
x=82-105*scale
y=804-1006*scale
art=layer('P9W1-TEMP-original-tent-three-cast',image=native_alias,x=x,y=y,scale=scale,kind='panel',label='TEMP — původní stan, měkké břicho, trojice podle P9W1')
ET.SubElement(art,'nativeSize',width='1536',height='1024')
clip(art,(82,y+20*scale,840,804))

speech=layer('P9W1-TEMP-nurse-speech-shape',image=balloon_alias,x=348,y=101,scale=.5,group='lettering',label='TEMP — zdravotnice, tvar bubliny k ústům')
ET.SubElement(speech,'nativeSize',width='972',height='700')
clip(speech)

cloud_source='04_objects/bublina/foglar/P4W1-myslenka-daniel-04.png'
cloud=layer('P9W1-TEMP-daniel-thought-body',image=cloud_source,x=90,y=94,scale=.58,group='lettering',label='TEMP — původní Danielův obláček, celá uniformní registrace')
ET.SubElement(cloud,'nativeSize',width='368',height='318')
clip(cloud,(82,91,840,94+230*.58))
for i,(cx,cy,radius) in enumerate(((193,234,5.4),(202,245,3.4),(209,255,1.8))):
    # Each circle is a registered view of the same original full cloud source.
    ratio=radius/12
    circle=layer(f'P9W1-TEMP-thought-circle-{i+1}',image=cloud_source,x=cx-287*ratio,y=cy-250*ratio,scale=ratio,group='lettering',label='TEMP — původní kruh myšlenky')
    ET.SubElement(circle,'nativeSize',width='368',height='318')
    clip(circle,(cx-radius-2,cy-radius-2,cx+radius+2,cy+radius+2))

for owner,content,font_size,spacing,cx,top in (
    ('Daniel','Tohle\nvyeskalovalo\nnějak rychle.',52,8,198,120),
    ('nurse','Jsme všichni dospělí,\ntak to společně\nzvládneme, ju?',56,10,590,140)):
    spec=validate(content,font_size=font_size,line_spacing=spacing,align='center')
    width,height=measure(spec)
    node=layer('P9W1-TEMP-'+owner+'-text',x=cx-width*.25,y=top,scale=.5,group='lettering',label='TEMP — původní editovatelná replika '+owner)
    ET.SubElement(node,'text',font='LiberationSans-Regular.ttf',fontSize=str(font_size),fill='#000000',align='center',lineSpacing=str(spacing)).text=content
    clip(node)

# The illustration already contains its native yellow paper. Apply that same
# substrate to the balloon silhouettes, after all lettering and before the
# unchanged final page-paper multiply. Preserve every original PNG and glyph.
paper_tone_filters=[]
for source in list(new):
    if source.get('group')!='lettering' or not source.get('image'):
        continue
    filt=copy.deepcopy(source)
    key=source.get('key')+'-native-paper-filter'
    filt.set('key',key)
    filt.set('id',key)
    filt.set('label','TEMP — žlutý podklad kresby nad bublinou a textem')
    filt.set('silhouetteFill','#fbeedc')
    filt.set('blendMode','multiply')
    paper_tone_filters.append(filt)
new.extend(paper_tone_filters)
for i,node in enumerate(new):render.insert(insert_at+i,node)
quality=doc.find('printQuality')
for alias,png,size,evidence in (
    (native_alias,native,(1536,1024),'actual-builtin-native-immutable; temporary-whole-uniform-placement'),
    (balloon_alias,shape_path,(972,700),'procedural-vector-balloon; 600-grid; no-generated-art')):
    ET.SubElement(quality,'asset',image=alias,sha256=sha(png),operation='fit',evidence=evidence,width=str(size[0]),height=str(size[1]),returnedWidth=str(size[0]),returnedHeight=str(size[1]),samplesX='1',samplesY='1')

window.set('renderMode','layers')
proposed=xml.serialize(doc).encode()
staged_xml=cache/'page9-P9W1-tent-ink-fit-TEMP.xml'
staged_xml.write_bytes(proposed)
files={root/native_alias:native.read_bytes(),root/balloon_alias:shape_path.read_bytes()}
mapping={'temp_only':True,'aliases_installed_in_workspace':False,'files':[
    {'virtual_renderer_source':native_alias,'actual_cache_source':str(native.relative_to(root)),'sha256':sha(native)},
    {'virtual_renderer_source':balloon_alias,'actual_cache_source':str(shape_path.relative_to(root)),'sha256':sha(shape_path)}]}
(cache/'TEMP-source-mapping.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2)+'\n')
baseline=render_preview(root,path,before)
(cache/'page9-before.png').write_bytes(baseline)
with staged_root(root,path,proposed,files) as (stage,stage_path):
    proof=render_preview(stage,stage_path,proposed)
    (cache/'page9-P9W1-tent-ink-fit-preview.png').write_bytes(proof)
validate_page_change(root,path,proposed,before=before,files=files)
im=Image.open(io.BytesIO(proof)).convert('RGBA')
old=Image.open(io.BytesIO(baseline)).convert('RGBA')
im.crop((66,75,856,820)).save(cache/'P9W1-tent-ink-fit-preview.png')
delta=ImageChops.difference(im.convert('RGB'),old.convert('RGB'))
bounds=delta.getbbox()
outside=delta.copy()
ImageDraw.Draw(outside).rectangle((80,89,841,805),fill=(0,0,0))
assert outside.getbbox() is None, outside.getbbox()
assert path.read_bytes()==before
assert Image.open(native).size==(1536,1024)
record={'task':task,'generation_calls':0,'staged_xml':str(staged_xml.relative_to(root)),'native_source':str(native.relative_to(root)),'native_sha256':sha(native),'whole_uniform_transform':dict(x=x,y=y,scale=scale,source_viewport=[105,20,1330,1006]),'unchanged_window_geometry':True,'unchanged_frame':True,'unchanged_other_windows_and_page_pixels':True,'actual_fullpage_rgb_delta_bbox':bounds,'minimum300_saveguard':'PASS','effective_native_ppi':300/scale,'source_frame_excluded':True,'new_global_paper_filter':False,'exact_dialogue_words_preserved':True,'editable_lettering':True,'live_activation':False,'catalog_canon_lineage_writes':False,'new_model_or_local_scene_rasters':0,'new_temporary_procedural_balloon_shapes':1}
(archive/'placement.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
record.update(lettering_native_paper_tone='#fbeedc',lettering_native_paper_alpha_filters=len(paper_tone_filters),lettering_below_native_and_final_paper_tones=True)
(archive/'placement.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(record,ensure_ascii=False,indent=2))
