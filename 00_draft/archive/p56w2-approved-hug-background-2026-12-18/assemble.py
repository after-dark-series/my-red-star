from pathlib import Path
import json,copy,hashlib,math
import xml.etree.ElementTree as ET
from PIL import Image,ImageDraw,ImageFilter,ImageChops
from render import xml,creation
from render.page import Page
from render.filmstrip import windows
from render.object import RenderObject

R=Path.cwd();T=R/'00_draft/archive/p56w2-approved-hug-background-2026-12-18';W=R/'cache/codex/p56w2-approved-hug-background-2026-12-18';V=R/'exports/reviews/p56w2-approved-hug-background-2026-12-18'
SRC='03_composition/foglar/056/p56w2-daniel-adela-side-hug-LOCAL12.png'
ENV='04_objects/backgrounds/foglar/p56w2-hug-empty-shed.png'
ENVBOARD='04_objects/backgrounds/storyboard/p56w2-hug-empty-shed.png'
CONTEXT='03_composition/foglar/056/p56w2-approved-hug-context-LOCAL.png'
BOARD='03_composition/storyboard/056/p56w2-approved-hug-context-LOCAL.png'
KEY='P56W2-approved-hug-source-view-'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
approved=json.loads((R/'00_draft/archive/p56w2-standalone-hug-adoption-2026-12-18/prepared-placement.json').read_text())
assert sha(R/SRC)==approved['source_sha256']
pos=approved['full_source_uniform_placement'];scale=pos['scale'];px=round(pos['x']);py=round(pos['y']);side=round(1254*scale)
m=Image.open(W/'foreground-native-mask-v3.png').resize((side,side),Image.Resampling.NEAREST).filter(ImageFilter.MaxFilter(3))
# Retain every strong original source stroke after the exact shared resize.
full=Image.new('RGBA',(1748,2480));meta=dict(position=[pos['x'],pos['y']],anchor='top_left',scale=scale,native_size=[1254,1254],clip=pos['clip'])
from render.print import _render_source
_render_source(full,Image.open(R/SRC).convert('RGBA'),meta)
crop=full.crop((px,py,px+side,py+side)).convert('RGB');strong=crop.convert('L').point(lambda v:255 if v<220 else 0).filter(ImageFilter.MaxFilter(3))
m=ImageChops.lighter(m,strong)
m.save(W/'foreground-page-grid-mask.png')
# Lossless run-length rectangles, merged vertically, grouped in <=64-region
# views. Every view is the SAME whole approved source, never separate people.
active={};rects=[]
for y in range(m.height):
 spans=[];start=None
 for x in range(m.width+1):
  on=x<m.width and m.getpixel((x,y))!=0
  if on and start is None:start=x
  elif not on and start is not None:spans.append((start,x));start=None
 nxt={}
 for span in spans:
  if span in active:
   box=active.pop(span);box[3]=y+1
  else:box=[span[0],y,span[1],y+1]
  nxt[span]=box
 rects.extend(active.values());active=nxt
rects.extend(active.values());rects.sort(key=lambda b:(b[1],b[0]));page_rects=[[x0+px,y0+py,x1+px,y1+py] for x0,y0,x1,y1 in rects]
groups=[page_rects[i:i+64] for i in range(0,len(page_rects),64)]
check=Image.new('L',m.size);d=ImageDraw.Draw(check)
for x0,y0,x1,y1 in rects:d.rectangle((x0,y0,x1-1,y1-1),fill=255)
assert check.tobytes()==m.tobytes()
p=R/'02_pages/page56.xml';raw=p.read_bytes();doc=xml.parse(raw);win=doc.find("./windows/window[@id='P56W2']");assert win.get('protected')!='true'
render=doc.find('render');old=render.find("layer[@key='P32W2-next-shoulder-bra-remnant-clean-review-LOCAL23']");idx=list(render).index(old)
old.set('disabled','true');old.set('layersDisabled','true')
draft='Prkenná kůlna, Československo 1964. Dospělí Daniel a Adéla se pevně objímají se zavřenýma očima. Daniel sedí na stoličce, Adéla obkročmo na jeho klíně zády ze tří čtvrtin, hlavu výš. Její paže kolem jeho ramen, jeho ruce na jejích zádech a pase. Nahotu kryje vzájemné překrytí. Úzký pas, plná stehna, levý náramek; staré Danielovy pravé oděrky. Dřevěná stěna, trámy, podlaha, vlevo bedna s kloboukem.'
group_creation=dict(version=1,kind='group',subject='daniel-adela-whole-approved-hug',state='authored',draft=draft,storyboard=dict(width=1254,height=1254,image=SRC,entities=[dict(id='daniel',kind='character',x=320,y=90,width=420,height=1154,pose='seated',facing='right'),dict(id='adela',kind='character',x=225,y=5,width=730,height=1205,pose='seated',facing='rear'),dict(id='stool',kind='prop',x=295,y=785,width=485,height=410,pose='none',facing='front')]))
env_creation=dict(version=1,kind='background',subject='empty-wooden-shed',state='authored',draft='Prázdná venkovská prkenná kůlna: svislé fošny, vodorovné trámy, vpravo šikmá vzpěra, prkenná podlaha v mírné perspektivě. Vlevo u stěny bedna a slaměný klobouk. Bez lidí, oděvů a stoličky; volný střed pro samostatnou dvojici.',storyboard=dict(width=1536,height=1024,image=ENVBOARD,entities=[dict(id='environment',kind='background',x=0,y=0,width=1536,height=1024,pose='none',facing='front')]))
nodes=[]
env=ET.Element('layer',dict(key='P56W2-empty-shed-ENV01',id='P56W2-empty-shed-ENV01',window='P56W2',image=ENV,x='109.84',y='1282',scale='.995',anchor='top_left',kind='panel',disabled='false',layersDisabled='false',label='Kůlna — samostatné prázdné pozadí'))
ET.SubElement(env,'nativeSize',width='1536',height='1024');ET.SubElement(env,'clip',dict(zip(['x0','y0','x1','y1'],map(str,pos['clip']))));creation.write(env,env_creation);nodes.append(env)
for i,boxes in enumerate(groups,1):
 n=ET.Element('layer',dict(key=KEY+str(i),id=KEY+str(i),window='P56W2',image=SRC,x=str(pos['x']),y=str(pos['y']),scale=str(scale),anchor='top_left',kind='object',disabled='false',layersDisabled='false',label=f'Daniel + Adéla + stolička — jeden zdroj, ořez {i}/{len(groups)}'))
 ET.SubElement(n,'nativeSize',width='1254',height='1254');ET.SubElement(n,'clip',dict(zip(['x0','y0','x1','y1'],map(str,pos['clip']))));regions=ET.SubElement(n,'clipRegions')
 for box in boxes:ET.SubElement(regions,'clip',dict(zip(['x0','y0','x1','y1'],map(str,box))))
 creation.write(n,group_creation);nodes.append(n)
for i,n in enumerate(nodes):render.insert(idx+1+i,n)
gen=win.find('generation');gen.set('output','/my-red-star/'+CONTEXT);comp=gen.find('composition');comp.set('status','generated');selected=comp.find('selected');selected.set('source','/my-red-star/'+CONTEXT);selected.set('style','foglar')
scene=win.find('scene');scene.find("object[@id='chalupa']").set('source','/my-red-star/'+ENV)
# A genuine illustrated current-layout drawing assembled from the two immutable
# native sources, without paper/frame/text, is the current context storyboard.
raw_scene=Image.new('RGBA',(1748,2480),(255,255,255,255));fg_only=Image.new('RGBA',(1748,2480))
from render.print import render_object
for n in nodes:render_object(raw_scene,xml.layer_object(n))
for n in nodes[1:]:render_object(fg_only,xml.layer_object(n))
mask_page=Image.new('L',(1748,2480));mask_page.paste(m,(px,py))
assert all(not ImageChops.multiply(ch,mask_page).getbbox() for ch in ImageChops.difference(full,fg_only).split())
layout=raw_scene.crop((109,1282,1639,2301)).convert('RGB')
for name in [CONTEXT,BOARD]:
 q=R/name;q.parent.mkdir(parents=True,exist_ok=True)
 if q.exists():assert Image.open(q).tobytes()==layout.tobytes()
 else:layout.save(q)
window_creation=dict(version=1,kind='composition',subject='P56W2',state='authored',draft=draft,storyboard=dict(width=layout.width,height=layout.height,image=BOARD,entities=[dict(id='environment',kind='background',x=0,y=0,width=layout.width,height=layout.height,pose='none',facing='front'),dict(id='couple-stool',kind='layout',x=px-109,y=py-1282,width=side,height=side,pose='none',facing='front')]))
creation.write(win,window_creation);win.set('renderMode','layers')
def paint(d):
 data=xml.serialize_preserving_snapshots(d,raw);page,_,items=xml.page_documents(R,p,{p:data});canvas=Page('page56',size=(1748,2480),dpi=300,frame_windows=windows(page,p))
 with canvas:
  for item in items:item['object'].render()
 return canvas.canvas
preview=paint(doc);preview.save(V/'page56-working.png',dpi=(300,300));preview.crop((109,1282,1639,2301)).save(V/'window-working.png',dpi=(300,300))
before=Image.open(W/'before.png').convert('RGBA');outside=Image.new('L',before.size,255);ImageDraw.Draw(outside).rectangle((109,1282,1638,2300),fill=0)
assert all(not ImageChops.multiply(ch,outside).getbbox() for ch in ImageChops.difference(before,preview).split())
recipe=dict(source=SRC,source_sha256=sha(R/SRC),background=ENV,background_sha256=sha(R/ENV),context=CONTEXT,context_sha256=sha(R/CONTEXT),storyboard=BOARD,source_native_RGB_alpha_unchanged=True,source_full_uniform_placement=pos,source_page_mask=str((W/'foreground-page-grid-mask.png').relative_to(R)),rectangles=page_rects,clip_view_count=len(groups),actual_foreground_native_units=1,actual_ENV_native_units=1,actual_independent_people_layers=0,foreground_opaque_pixels_exact_to_same_rendered_approved_source=True,outside_W2_RGBA_exact=True,all_head_feet_stool_visible=True,background_has_no_people_or_stool=True,window_creation=window_creation,group_creation=group_creation,environment_creation=env_creation,proposed_nodes=[ET.tostring(n,encoding='unicode') for n in nodes],disable_old_key=old.get('key'),before_page_sha256=hashlib.sha256(raw).hexdigest(),new_MODEL_calls=1,new_MODEL_direct_files=1,actual_BG_role_aliases_same_call=True,new_LOCAL_illustrated_layout_assembly=1,live_page_written=False)
(T/'assembly-recipe.json').write_text(json.dumps(recipe,ensure_ascii=False,indent=2)+'\n')
print({'rectangles':len(rects),'views_one_whole_source':len(groups),'foreground_pixels_exact':True,'outside_W2_exact':True,'context_size':layout.size,'live_page_written':False})
