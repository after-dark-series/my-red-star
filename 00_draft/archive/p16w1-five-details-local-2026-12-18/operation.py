from pathlib import Path
import json,hashlib,io
from PIL import Image,ImageDraw,ImageFilter,ImageChops
from render import xml,creation,assets
from orchestrator.artwork import output_path
r=Path.cwd();task='p16w1-five-details-local-2026-12-18';c=r/'cache/codex'/task;a=r/'00_draft/archive'/task;a.mkdir(parents=True,exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest();raw=(r/'02_pages/page16.xml').read_bytes();doc=xml.parse(raw);key='P16W1-daniel-underwear-gaze-current';n=doc.find(f"render/layer[@key='{key}']");assert n.get('image')=='04_objects/daniel/foglar/p16w1-daniel-50.png';v=creation.read(n)
marks=json.loads((r/'exports/reviews/p16w1-brief-detail-markup-2026-12-18/markup.json').read_text())['marks_native_coordinates']
specs={'native':{'source':n.get('image'),'style':'foglar','qa_box':[520,620,810,920],'marks':[m['box'] for m in marks],'arc':[[704,779],[695,787],[686,800],[681,813],[681,828],[685,841],[693,854],[709,866],[726,874]]},'storyboard':{'source':v['storyboard']['image'],'style':'storyboard','qa_box':[490,650,800,1020],'marks':[[732,692,755,717],[722,728,746,755],[702,796,727,824],[686,830,714,869],[538,921,640,970]],'arc':[]}}
base={'page16_sha256':sha(raw),'key':key,'old_recipe':v,'old_native':n.get('image'),'registration':{k:n.get(k) for k in ['x','y','scale','rotation']},'operation':'local Python remove five marked burr groups and the independent internal C-shaped garment arc while preserving silhouette','actual_model_calls':0};(a/'baseline.json').write_text(json.dumps(base,ensure_ascii=False,indent=2)+'\n');outputs={}
for name,s in specs.items():
 b=assets.resolve(r,s['source']).read_bytes();im=Image.open(io.BytesIO(b));im.load();after=im.copy();w,h=im.size;mask=Image.new('L',im.size,0);draw=ImageDraw.Draw(mask)
 for box in s['marks']:draw.ellipse(tuple(box),fill=255)
 median=im.convert('RGB').filter(ImageFilter.MedianFilter(7));white=im.convert('RGB').filter(ImageFilter.MedianFilter(17));P=after.load();O=im.load();M=mask.load();MED=median.load();W=white.load();count=0
 # Retain the main contour core measured from the unmodified source. Clear
 # only protruding ink to its left (first4marks) or above it (mark5).
 import statistics
 def interp(points,t):
  if t<=points[0][0]:return points[0][1]
  for (t0,v0),(t1,v1) in zip(points,points[1:]):
   if t<=t1:return v0+(v1-v0)*(t-t0)/(t1-t0)
  return points[-1][1]
 guide=([[650,746],[665,742],[680,739],[695,735],[710,732],[725,729],[740,724],[755,720],[770,716],[785,709]] if name=='native' else [[690,750],[710,746],[730,741],[750,733],[770,726],[790,719],[810,712],[830,704],[850,696],[875,690]])
 def rowcore(y):
  center=round(interp(guide,y));xs=[x for x in range(max(0,center-12),min(w,center+13)) if min(O[x,y][:3])<180 and (im.mode!='RGBA' or O[x,y][3]>=250)]
  if not xs:return None
  right=max(xs);left=right
  while left>0 and min(O[left-1,y][:3])<180:left-=1
  return right,right-left+1
 for box in s['marks'][:4]:
  for y in range(box[1],box[3]+1):
   core=rowcore(y)
   if core is None:continue
   widths=[v[1] for yy in range(max(0,y-9),min(h,y+10)) if (v:=rowcore(yy)) is not None and 2<=v[1]<=8]
   if not widths:continue
   left=core[0]-round(statistics.median(widths))+1
   for x in range(box[0],box[2]+1):
    val=O[x,y];alpha=val[3] if im.mode=='RGBA' else 255
    if M[x,y] and x<left and alpha>=250 and min(val[:3])<245:
     rgb=tuple(max(250,v) for v in W[x,y]);P[x,y]=(*rgb,alpha) if im.mode=='RGBA' else rgb
 bottomguide=([[557,828],[568,833],[580,839],[593,844],[607,850],[618,853]] if name=='native' else [[538,933],[554,942],[580,951],[606,959],[631,967],[640,970]])
 def colcore(x):
  center=round(interp(bottomguide,x));ys=[y for y in range(max(0,center-12),min(h,center+13)) if min(O[x,y][:3])<180 and (im.mode!='RGBA' or O[x,y][3]>=250)]
  if not ys:return None
  bottom=max(ys);top=bottom
  while top>0 and min(O[x,top-1][:3])<180:top-=1
  return bottom,bottom-top+1
 box=s['marks'][4]
 for x in range(box[0],box[2]+1):
  core=colcore(x)
  if core is None:continue
  widths=[v[1] for xx in range(max(0,x-9),min(w,x+10)) if (v:=colcore(xx)) is not None and 2<=v[1]<=9]
  if not widths:continue
  top=core[0]-round(statistics.median(widths))+1
  for y in range(box[1],box[3]+1):
   val=O[x,y];alpha=val[3] if im.mode=='RGBA' else 255
   if M[x,y] and y<top and alpha>=250 and min(val[:3])<245:
    rgb=tuple(max(250,v) for v in W[x,y]);P[x,y]=(*rgb,alpha) if im.mode=='RGBA' else rgb
 arc_mask=Image.new('L',im.size,0)
 if s['arc']:
  ad=ImageDraw.Draw(arc_mask);ad.polygon([(674,778),(703,767),(707,780),(701,793),(693,811),(690,826),(695,842),(710,857),(735,872),(716,876),(690,868),(673,851),(668,830),(668,804)],fill=255);ad.line([(716,760),(714,770),(709,781),(705,796)],fill=0,width=9,joint='curve')
  guard=im.getchannel('A').point(lambda v:255 if v>=250 else 0).filter(ImageFilter.MinFilter(9)).load();A=arc_mask.load();ab=arc_mask.getbbox()
  for y in range(ab[1],ab[3]):
   for x in range(ab[0],ab[2]):
    val=P[x,y]
    if A[x,y] and guard[x,y] and min(val[:3])<245:
     rgb=tuple(max(250,v) for v in W[x,y]);P[x,y]=(*rgb,val[3]);M[x,y]=255
  mask=ImageChops.lighter(mask,arc_mask)
 difference=ImageChops.difference(im.convert('RGB'),after.convert('RGB'));bbox=difference.getbbox();assert bbox;outside=difference.copy();outside.paste((0,0,0),(0,0,w,h),mask);assert outside.getbbox() is None
 if im.mode=='RGBA':assert im.getchannel('A').tobytes()==after.getchannel('A').tobytes()
 count=sum(O[x,y]!=P[x,y] for y in range(bbox[1],bbox[3]) for x in range(bbox[0],bbox[2]));reserved=[f"04_objects/daniel/{s['style']}/p16w1-daniel"+('' if i==1 else f'-{i:02d}')+'.png' for i in range(1,60)];output=output_path(r,s['style'],'daniel',16,1,reserved=reserved).relative_to(r).as_posix();dest=c/f'{name}-edited.png';after.save(dest);data=dest.read_bytes()
 rec={'type':'LOCAL','tool':'Python/Pillow','operation':'remove marked isolated trim burrs'+(' and independent internal C-shaped trim arc' if s['arc'] else '; continuous storyboard thigh contour unchanged'),'author_request':'Teď všech pět zakroužkovaných zbytků jemně odmaž Pythonem, zachovej obrys těla a ukaž mi celé upravené okno. Pak se podivej jeste na oblouk nad stehnem ktery je taky zbytek slipu','source':s['source'],'source_sha256':sha(b),'output':output,'sha256':sha(data),'native_size':[w,h],'mode':im.mode,'source_alpha_exact':True,'native_grid_exact':True,'changed_RGB_pixels':count,'changed_RGB_bbox':bbox,'RGB_outside_explicit_garment_mask_exact':True,'existing_opaque_coverage_preserved':True,'anatomy_drawn':False,'thigh_and_outer_body_contours_protected':True,'headpaste_resample_crop':False,'method':'Inside five ellipses retain original main contour core measured from nearest dark right/bottom boundary and local median stroke width; erase only protrusions to left/above it with native17px median white fill. User confirmed arc A: erase independent C-shaped internal trim inside explicit polygon with4px alpha-interior guard and9px long-thigh-contour protection. Storyboard has no detached matching arc. Keep ALLalpha, native grids and pixels outside masks.','marked_boxes':s['marks'],'internal_arc_path':s['arc'],'internal_arc_polygon':([(674,778),(703,767),(707,780),(701,793),(693,811),(690,826),(695,842),(710,857),(735,872),(716,876),(690,868),(673,851),(668,830),(668,804)] if s['arc'] else []),'author_confirmed_arc':'A - small internal hip arc','mask_sha256':sha(mask.tobytes()),'native_before_RGBA_sha256':sha(im.convert('RGBA').tobytes()),'native_after_RGBA_sha256':sha(after.convert('RGBA').tobytes()),'actual_model_calls':0,'actual_LOCAL_art_operations':1,'new_pixels_author_approved':False,'edited_cache_path':str(dest.relative_to(r))};(a/f'creation-{name}.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n');outputs[name]=rec;after.crop(tuple(s['qa_box'])).save(c/f'{name}-after.png')
(c/'outputs.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:{f:v[f] for f in ['output','changed_RGB_pixels','changed_RGB_bbox']} for k,v in outputs.items()}))
