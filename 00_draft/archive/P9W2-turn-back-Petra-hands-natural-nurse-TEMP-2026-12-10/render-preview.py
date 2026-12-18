"""Disposable P9W2 rendering with exact original words; zero canonical writes."""
from pathlib import Path
import copy,hashlib,io,json
import xml.etree.ElementTree as ET
from PIL import Image,ImageDraw,ImageChops
from render import xml
from render.edit import staged_root,validate_page_change
from render.coverage import audit_frames
from render.text import validate,measure
from orchestrator.composition import render_preview

R=Path.cwd();T='P9W2-turn-back-Petra-hands-natural-nurse-TEMP-2026-12-10';C=R/'cache/codex'/T;A=R/'00_draft/archive'/T;P=R/'02_pages/page9.xml'
before=P.read_bytes();doc=xml.parse(before);render=doc.find('render');W='P9W2'
N=C/'P9W2-face-nurse-two-arms-raised-calf-native03.png';shape_path=C/'P9W2-speech-geometric-shape.png'
native_alias='03_composition/foglar/TEMP/P9W2-face-nurse-two-arms-raised-calf-native03.png';shape_alias='04_objects/bublina/TEMP/P9W2-original-tent-speech-shape.png'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
segments=[((1528,94),(1603,94),(1664,118),(1664,148)),
          ((1664,148),(1664,176),(1604,199),(1535,202)),
          ((1535,202),(1510,255),(1502,350),(1527,410)),
          ((1527,410),(1494,353),(1498,257),(1517,202)),
          ((1517,202),(1448,201),(1392,177),(1392,148)),
          ((1392,148),(1392,118),(1453,94),(1528,94))]
points=[]
for p0,p1,p2,p3 in segments:
    for i in range(65):
        u=i/64;v=1-u
        points.append(tuple(2*(v**3*p0[k]+3*v*v*u*p1[k]+3*v*u*u*p2[k]+u**3*p3[k]-(1390,92)[k]) for k in (0,1)))
shape=Image.new('RGBA',(552,640));draw=ImageDraw.Draw(shape);draw.polygon(points,fill='white');draw.line(points+[points[0]],fill='black',width=4,joint='curve');shape.save(shape_path,dpi=(600,600))
path='M 1528 94 '+' '.join('C '+' '.join(str(v) for xy in segment[1:] for v in xy) for segment in segments)+' Z'
(C/'P9W2-speech-geometric-shape.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="552" height="640" viewBox="1390 92 276 320"><path d="'+path+'" fill="white" stroke="black" stroke-width="2" stroke-linejoin="round"/></svg>\n')
for n in render:
    if n.get('window')==W and n.get('key')!='P9W2-frame':n.set('disabled','true');n.set('layersDisabled','true')
new=[]
def layer(key,**attrs):
    n=ET.Element('layer',key=key,id=key,window=W,anchor='top_left',disabled='false',**{k:str(v) for k,v in attrs.items()});new.append(n);return n
def clip(n):ET.SubElement(n,'clip',x0='908',y0='91',x1='1666',y1='804')
native=Image.open(N);assert native.size==(1254,1254)
scale=758/native.width
art=layer('P9W2-TEMP-P9W1-upper-body-continuation',image=native_alias,x=908,y=83,scale=scale,kind='panel',label='TEMP — Daniel natočený k sestře, dvě paže, předává Petře, mluvící sestra15, Daniel zády k čtenáři, zvednuté lýtko')
ET.SubElement(art,'nativeSize',width='1254',height='1254');clip(art)
speech=layer('P9W2-TEMP-speech-shape',image=shape_alias,x=1390,y=92,scale=.5,group='lettering',label='TEMP — původní replika zdravotnice, nový ocásek')
ET.SubElement(speech,'nativeSize',width='552',height='640');clip(speech)
content='Ty zničené věci\ntamhle do pytle.'
spec=validate(content,font_size=64,line_spacing=8,align='center');width,height=measure(spec)
text=layer('P9W2-TEMP-speech-text',x=1528-width*.25,y=119,scale=.5,group='lettering',label='TEMP — původní slova, editovatelný LiberationSans32')
ET.SubElement(text,'text',font='LiberationSans-Regular.ttf',fontSize='64',fill='#000000',align='center',lineSpacing='8').text=content;clip(text)
tone=copy.deepcopy(speech);tone.set('key','P9W2-TEMP-speech-native-paper-filter');tone.set('id',tone.get('key'));tone.set('silhouetteFill','#fbeedc');tone.set('blendMode','multiply');tone.set('label','TEMP — žlutý podklad nad bublinou a textem jako v P9W1');new.append(tone)
index=list(render).index(next(n for n in render if n.get('key')=='P9W2-frame'))
for i,n in enumerate(new):render.insert(index+i,n)
doc.find("windows/window[@id='P9W2']").set('renderMode','layers')
q=doc.find('printQuality')
for alias,png,size,evidence in ((native_alias,N,[1254,1254],'actual-builtin-native03-byteexact; right-facing rear3/4 two arms raised calf direct torn briefs handoff to Petra; speaking original nurse15'),(shape_alias,shape_path,[552,640],'procedural600-grid-vector-balloon; no model')):
    ET.SubElement(q,'asset',image=alias,sha256=sha(png),operation='fit',evidence=evidence,width=str(size[0]),height=str(size[1]),returnedWidth=str(size[0]),returnedHeight=str(size[1]),samplesX='1',samplesY='1')
proposed=xml.serialize(doc).encode();(C/'page9-P9W2-continuation-TEMP.xml').write_bytes(proposed)
files={R/native_alias:N.read_bytes(),R/shape_alias:shape_path.read_bytes()}
mapping=dict(temp_only=True,canonical_aliases_installed=False,files=[dict(virtual_renderer_source=n,actual_cache_source=str(p.relative_to(R)),sha256=sha(p)) for n,p in ((native_alias,N),(shape_alias,shape_path))])
(C/'TEMP-source-mapping.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2)+'\n')
baseline=render_preview(R,P,before)
with staged_root(R,P,proposed,files) as (stage,stage_path):
    proof=render_preview(stage,stage_path,proposed)
    errors=audit_frames(stage,stage_path,documents={stage_path:proposed},required_windows=(W,));assert not errors,errors
validate_page_change(R,P,proposed,before=before,files=files)
im=Image.open(io.BytesIO(proof)).convert('RGBA');old=Image.open(io.BytesIO(baseline)).convert('RGBA')
delta=ImageChops.difference(im.convert('RGB'),old.convert('RGB'));bounds=delta.getbbox();check=delta.copy();ImageDraw.Draw(check).rectangle((908,91,1665,803),fill=(0,0,0));assert check.getbbox() is None,check.getbbox()
assert im.crop((66,75,856,820)).tobytes()==old.crop((66,75,856,820)).tobytes()
(C/'page9-P9W2-continuation-preview.png').write_bytes(proof)
im.crop((892,75,1682,820)).save(C/'P9W2-continuation-preview.png')
im.crop((66,75,1682,820)).save(C/'P9W1-active-P9W2-preview-pair.png')
assert P.read_bytes()==before
record=dict(task=T,native_source=str(N.relative_to(R)),native_sha256=sha(N),native_size=list(native.size),whole_uniform_transform=dict(x=908,y=83,scale=scale,clip=[908,91,1666,804]),effective_native_ppi=300/scale,source_crop='Whole uniform native fit; top 13px and bottom61px outside aperture; all faces, two arms, direct torn-briefs transfer, intact worn briefs and raised left calf retained; right support leg leaves frame',exact_original_words=content.replace('\n',' '),original_font_size64_scale0_5=True,new_balloon_shape=dict(path=str(shape_path.relative_to(R)),native_size=[552,640],path_geometry=path),yellow_filter_same_as_P9W1='#fbeedc, alpha-bound multiply after text and before original final page-paper layer',P9W1_framed_RGBA_exact=True,all_outside_P9W2_aperture_pixels_exact=True,delta_bbox=bounds,frame_and_min300_saveguard='PASS',activation=False,canonical_page_or_lineage_writes=False,canonical_catalog_write_scope="Only prior caricature16 proposal review status changed as requested; all global masters retained",native_pixel_alpha_operations=0,new_model_calls_in_layout=0)
(A/'placement.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(record,ensure_ascii=False,indent=2))
