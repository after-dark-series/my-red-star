from pathlib import Path
import json,hashlib,io
from PIL import Image,ImageDraw,ImageFilter,ImageChops,ImageOps
from render import xml,creation,assets
from orchestrator.artwork import output_path
r=Path.cwd();task='p16w1-brief-edges-local-2026-12-18';c=r/'cache/codex'/task;a=r/'00_draft/archive'/task;a.mkdir(parents=True,exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
raw=(r/'02_pages/page16.xml').read_bytes();doc=xml.parse(raw);key='P16W1-daniel-underwear-gaze-current';n=doc.find(f"render/layer[@key='{key}']");assert n.get('image')=='04_objects/daniel/foglar/p16w1-daniel-30.png';v=creation.read(n)
specs={
'native':{'source':n.get('image'),'style':'foglar','qa_box':[500,620,810,920],'paths':[
 [[580,811],[590,798],[610,778],[634,759],[661,740],[690,719],[714,698],[727,685]],
 [[586,826],[599,806],[621,786],[648,767],[676,748],[704,728],[722,710]],
 [[684,752],[674,763],[663,784],[658,806],[659,826],[666,842],[678,853],[688,858]],
 [[699,750],[688,763],[677,785],[673,807],[675,829],[685,847],[698,858]]]},
'storyboard':{'source':v['storyboard']['image'],'style':'storyboard','qa_box':[490,650,800,1020],'paths':[
 [[545,907],[555,886],[576,860],[602,837],[630,817],[658,797],[687,774],[710,753],[720,743]],
 [[559,920],[567,900],[588,876],[614,854],[642,833],[668,814],[693,794],[713,774]],
 [[670,859],[655,869],[640,884],[632,903],[630,923],[635,940],[645,953],[658,962],[670,968]],
 [[688,858],[672,869],[658,885],[650,903],[649,924],[655,944],[669,959],[682,967]]]}}
base={'page16_sha256':sha(raw),'key':key,'old_recipe':v,'old_native':n.get('image'),'registration':{k:n.get(k) for k in ['x','y','scale','rotation']},'operation':'local Python redundant secondary brief-edge removal only','actual_model_calls':0}
(a/'baseline.json').write_text(json.dumps(base,ensure_ascii=False,indent=2)+'\n')
outputs={}
for name,s in specs.items():
 src=assets.resolve(r,s['source']);b=src.read_bytes();im=Image.open(io.BytesIO(b));im.load();after=im.copy();w,h=im.size
 mask=Image.new('L',im.size,0);draw=ImageDraw.Draw(mask)
 s['paths']=[s['paths'][1],s['paths'][2][:-2]]
 for points in s['paths']:draw.line([tuple(pt) for pt in points],fill=255,width=9,joint='curve')
 # Remove secondary trim only inside explicit seam strips; preserve primary
 # contours, opaque interiors and native alpha. No new line or anatomy.
 white=im.convert('RGB').filter(ImageFilter.MedianFilter(17));P=after.load();O=im.load();M=mask.load();W=white.load();guard=im.getchannel('A').point(lambda v:255 if v>=250 else 0).filter(ImageFilter.MinFilter(15)).load() if im.mode=='RGBA' else None;changed_mask=Image.new('L',im.size,0);CM=changed_mask.load();count=0
 box=mask.getbbox();assert box
 for y in range(box[1],box[3]):
  for x in range(box[0],box[2]):
   val=O[x,y];alpha=val[3] if im.mode=='RGBA' else 255
   if M[x,y] and alpha>=250 and (guard is None or guard[x,y]) and min(val[:3])<245 :
    rgb=tuple(max(250,v) for v in W[x,y])
    nv=(*rgb,alpha) if im.mode=='RGBA' else rgb
    if nv!=val:P[x,y]=nv;CM[x,y]=255;count+=1
 diff=ImageChops.difference(im.convert('RGB'),after.convert('RGB'));bbox=diff.getbbox();assert bbox and count>0
 outside=diff.copy();outside.paste((0,0,0),(0,0,w,h),mask);assert outside.getbbox() is None
 if im.mode=='RGBA':assert im.getchannel('A').tobytes()==after.getchannel('A').tobytes()
 assert after.size==im.size
 reserved=[f"04_objects/daniel/{s['style']}/p16w1-daniel"+('' if i==1 else f'-{i:02d}')+'.png' for i in range(1,40)]
 output=output_path(r,s['style'],'daniel',16,1,reserved=reserved).relative_to(r).as_posix();dest=c/f'{name}-edited.png';after.save(dest);data=dest.read_bytes()
 rec={'type':'LOCAL','tool':'Python/Pillow','operation':'remove only redundant secondary brief edging inside two narrow seam strips','author_request':'Omdaz okraje slipu jemne pythonem pres skill','source':s['source'],'source_sha256':sha(b),'output':output,'sha256':sha(data),'native_size':[w,h],'mode':im.mode,'source_alpha_exact':True,'native_grid_exact':True,'changed_RGB_pixels':count,'changed_RGB_bbox':bbox,'RGB_outside_explicit_seam_strips_exact':True,'full_opaque_cloth_coverage_preserved':True,'anatomy_drawn':False,'garment_alpha_or_body_outline_erased':False,'headpaste_resample_crop':False,'method':'Remove redundant secondary waistband and outer leg trim only: darkRGB<245 inside two explicit9px strips ending before the outer body contour; original17px median white texture with250whitefloor. A7px native-alpha interior guard protects silhouette pixels. Primary contours, interior cloth and all alpha remain. No raster resampling or new anatomy/lines.','paths':s['paths'],'mask_stroke_width':9,'mask_sha256':sha(mask.tobytes()),'effective_change_mask_sha256':sha(changed_mask.tobytes()),'native_before_RGBA_sha256':sha(im.convert('RGBA').tobytes()),'native_after_RGBA_sha256':sha(after.convert('RGBA').tobytes()),'actual_model_calls':0,'actual_LOCAL_art_operations':1,'new_pixels_author_approved':False,'edited_cache_path':str(dest.relative_to(r))}
 (a/f'creation-{name}.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n');outputs[name]=rec
 crop=after.crop(tuple(s['qa_box'])).convert('RGBA');qa=Image.new('RGBA',crop.size,'white');qa.alpha_composite(crop);qa.convert('RGB').save(c/f'{name}-after-crop.png')
(c/'outputs.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:{f:v[f] for f in ['output','changed_RGB_pixels','changed_RGB_bbox','source_alpha_exact']} for k,v in outputs.items()}))
