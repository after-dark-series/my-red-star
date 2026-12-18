from pathlib import Path
import json,hashlib,io
from PIL import Image,ImageDraw,ImageFilter,ImageChops
from render import xml,creation,assets
from orchestrator.artwork import output_path
r=Path.cwd();task='p16w1-brief-trim-local-2026-12-18';c=r/'cache/codex'/task;a=r/'00_draft/archive'/task;a.mkdir(parents=True,exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest();raw=(r/'02_pages/page16.xml').read_bytes();doc=xml.parse(raw);key='P16W1-daniel-underwear-gaze-current';n=doc.find(f"render/layer[@key='{key}']");assert n.get('image')=='04_objects/daniel/foglar/p16w1-daniel-40.png';v=creation.read(n)
specs={
'native':{'source':n.get('image'),'style':'foglar','qa_box':[500,620,810,920],'erase_polygon':[[557,827],[565,809],[584,789],[605,769],[630,749],[658,729],[689,706],[716,683],[743,659],[739,694],[728,730],[713,765],[694,804],[690,830],[702,859],[722,881],[684,876],[645,865],[610,853],[578,839]],'protect_thigh':[[751,620],[745,650],[738,679],[728,711],[716,746],[702,781],[688,815],[685,838],[694,860],[714,874]],'protect_outer':[]},
'storyboard':{'source':v['storyboard']['image'],'style':'storyboard','qa_box':[490,650,800,1020],'erase_polygon':[[534,922],[541,899],[553,876],[574,852],[602,829],[632,808],[662,786],[691,763],[718,739],[737,720],[733,754],[720,792],[702,835],[682,881],[672,916],[677,950],[694,977],[713,993],[672,985],[631,974],[591,958],[556,943]],'protect_thigh':[[765,650],[753,682],[740,718],[729,751],[716,787],[700,827],[684,867],[670,905],[666,933],[672,957],[686,978],[709,990]],'protect_outer':[[535,924],[554,939],[579,949],[606,959],[635,971],[669,981],[703,989]]}}
specs['native']['protect_thigh']=[[746,650],[742,665],[739,680],[735,695],[732,710],[729,725],[724,740],[720,755],[716,770],[692,785],[684,800],[680,815],[680,830],[686,845],[699,860],[741,875]]
specs['storyboard']['protect_thigh']=[[746,700],[744,720],[739,735],[733,750],[728,765],[722,780],[717,795],[711,810],[706,825],[701,840],[694,855],[690,870],[686,885],[684,900],[685,915],[690,930],[698,945],[711,960],[740,970],[765,975]]
specs['storyboard']['protect_outer']=[]
base={'page16_sha256':sha(raw),'key':key,'old_recipe':v,'old_native':n.get('image'),'registration':{k:n.get(k) for k in ['x','y','scale','rotation']},'operation':'local Python remove all remaining visible garment trim and interior cloth marks within existing coverage','actual_model_calls':0};(a/'baseline.json').write_text(json.dumps(base,ensure_ascii=False,indent=2)+'\n');outputs={}
for name,s in specs.items():
 b=assets.resolve(r,s['source']).read_bytes();im=Image.open(io.BytesIO(b));im.load();after=im.copy();w,h=im.size;mask=Image.new('L',im.size,0);draw=ImageDraw.Draw(mask);draw.polygon([tuple(pt) for pt in s['erase_polygon']],fill=255)
 draw.line([tuple(pt) for pt in s['protect_thigh']],fill=0,width=9,joint='curve')
 if s['protect_outer']:draw.line([tuple(pt) for pt in s['protect_outer']],fill=0,width=9,joint='curve')
 guard=im.getchannel('A').point(lambda v:255 if v>=250 else 0).filter(ImageFilter.MinFilter(13)).load() if im.mode=='RGBA' else None
 if im.mode=='RGB':
  bg=Image.new('L',im.size);bg.putdata([255 if min(v[:3])>210 else 0 for v in im.getdata()]);ImageDraw.floodfill(bg,(0,0),128);outside=bg.point(lambda v:255 if v==128 else 0).filter(ImageFilter.MaxFilter(13));guard=outside.point(lambda v:255 if v==0 else 0).load()
 white=im.convert('RGB').filter(ImageFilter.MedianFilter(17));P=after.load();O=im.load();M=mask.load();W=white.load();count=0;box=mask.getbbox()
 for y in range(box[1],box[3]):
  for x in range(box[0],box[2]):
   val=O[x,y];alpha=val[3] if im.mode=='RGBA' else 255
   if M[x,y] and alpha>=250 and (guard is None or guard[x,y]) and min(val[:3])<245:
    rgb=tuple(max(250,v) for v in W[x,y]);nv=(*rgb,alpha) if im.mode=='RGBA' else rgb
    if nv!=val:P[x,y]=nv;count+=1
 diff=ImageChops.difference(im.convert('RGB'),after.convert('RGB'));bbox=diff.getbbox();assert bbox and count>0;outside=diff.copy();outside.paste((0,0,0),(0,0,w,h),mask);assert outside.getbbox() is None
 if im.mode=='RGBA':assert im.getchannel('A').tobytes()==after.getchannel('A').tobytes()
 reserved=[f"04_objects/daniel/{s['style']}/p16w1-daniel"+('' if i==1 else f'-{i:02d}')+'.png' for i in range(1,50)];output=output_path(r,s['style'],'daniel',16,1,reserved=reserved).relative_to(r).as_posix();dest=c/f'{name}-edited.png';after.save(dest);data=dest.read_bytes()
 rec={'type':'LOCAL','tool':'Python/Pillow','operation':'remove remaining visible waistband/leg trim and inner cloth hatch marks in bounded existing covered region','author_request':'Ty slipy nejsou odmazane1; prior explicit Python request','source':s['source'],'source_sha256':sha(b),'output':output,'sha256':sha(data),'native_size':[w,h],'mode':im.mode,'source_alpha_exact':True,'native_grid_exact':True,'changed_RGB_pixels':count,'changed_RGB_bbox':bbox,'RGB_outside_explicit_garment_mask_exact':True,'full_opaque_coverage_preserved':True,'anatomy_drawn':False,'thigh_and_outer_body_contours_protected':True,'headpaste_resample_crop':False,'method':'Remove dark garment trim/folds inside explicit polygon only; subtract9px protection around existing thigh/outerbody contour. Fill original17px median white texture with250whitefloor. Native6px alpha-interior guard and storyboard connected-background6px guard protect exact outer silhouette; all original alpha preserved. No new anatomy, line drawing, resize or MODEL.','erase_polygon':s['erase_polygon'],'protect_thigh':s['protect_thigh'],'protect_outer':s['protect_outer'],'mask_sha256':sha(mask.tobytes()),'native_before_RGBA_sha256':sha(im.convert('RGBA').tobytes()),'native_after_RGBA_sha256':sha(after.convert('RGBA').tobytes()),'actual_model_calls':0,'actual_LOCAL_art_operations':1,'new_pixels_author_approved':False,'edited_cache_path':str(dest.relative_to(r))};(a/f'creation-{name}.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n');outputs[name]=rec;after.crop(tuple(s['qa_box'])).save(c/f'{name}-after.png')
(c/'outputs.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:{f:v[f] for f in ['output','changed_RGB_pixels','changed_RGB_bbox']} for k,v in outputs.items()}))
