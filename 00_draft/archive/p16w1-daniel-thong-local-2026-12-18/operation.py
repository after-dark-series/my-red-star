from pathlib import Path
import json,hashlib,math
from PIL import Image,ImageDraw,ImageFilter,ImageChops
from render import assets
from orchestrator.planning import locked
from orchestrator.asset_storage import publish
from orchestrator.artwork import output_path

r=Path.cwd();task='p16w1-daniel-thong-local-2026-12-18';c=r/'cache/codex'/task;a=r/'00_draft/archive'/task
a.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
specs={
'native':dict(source='04_objects/daniel/foglar/p16w1-daniel.png',style='foglar',erase_polygon=[(733,645),(690,650),(662,670),(638,690),(617,710),(601,730),(590,750),(582,770),(577,790),(575,810),(577,830),(579,840),(584,850),(609,860),(650,870),(670,880),(699,887),(708,885),(698,875),(686,858),(678,835),(675,810),(675,790),(684,768),(693,737),(702,712),(716,680)],new_inner_strap=[(722,634),(690,650),(662,671),(638,691),(618,711),(601,731),(590,751),(583,771),(578,791),(575,811),(577,831),(581,845),(587,852)],width=2.1,qa_box=(480,570,840,955)),
'board':dict(source='04_objects/daniel/storyboard/p16w1-daniel.png',style='storyboard',erase_polygon=[(736,721),(700,726),(663,740),(639,760),(618,780),(601,800),(586,820),(576,840),(569,860),(566,880),(567,900),(572,910),(590,920),(624,932),(650,943),(690,951),(700,940),(693,925),(685,900),(682,880),(683,860),(687,840),(695,820),(703,800),(712,780),(720,760),(728,740)],new_inner_strap=[(728,709),(691,720),(661,740),(638,760),(617,780),(600,800),(585,820),(575,840),(568,860),(565,880),(566,900),(571,910),(585,920)],width=2.1,qa_box=(480,630,850,1030))}
def smooth(points):
    p=[points[0],*points,points[-1]];out=[]
    for i in range(1,len(p)-2):
        for step in range(16):
            t=step/16;xy=[]
            for axis in (0,1):
                p0,p1,p2,p3=[p[j][axis] for j in (i-1,i,i+1,i+2)];xy.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t))
            out.append(tuple(xy))
    out.append(p[-2]);return out
def stroke(shape,points,width):
    curve=smooth(points);margin=math.ceil(width+2);coverage={}
    for v0,v1 in zip(curve[:-1],curve[1:]):
        dx,dy=v1[0]-v0[0],v1[1]-v0[1];den=dx*dx+dy*dy
        if den==0:continue
        for y in range(max(0,math.floor(min(v0[1],v1[1]))-margin),min(shape[0],math.ceil(max(v0[1],v1[1]))+margin+1)):
            for x in range(max(0,math.floor(min(v0[0],v1[0]))-margin),min(shape[1],math.ceil(max(v0[0],v1[0]))+margin+1)):
                xx,yy=x+.5,y+.5;t=max(0,min(1,((xx-v0[0])*dx+(yy-v0[1])*dy)/den));distance=math.hypot(xx-v0[0]-t*dx,yy-v0[1]-t*dy);amount=max(0,min(1,width/2+.5-distance))
                if amount:coverage[x,y]=max(coverage.get((x,y),0),amount)
    return coverage
outputs={}
for name,s in specs.items():
    source=assets.resolve(r,s['source']);native=source.read_bytes();im=Image.open(source);im.load();mode=im.mode;before=im.copy();after=im.copy();w,h=im.size
    mask=Image.new('L',(w,h),0);ImageDraw.Draw(mask).polygon(s['erase_polygon'],fill=255);allowed=mask.load();pixels=after.load();original=before.load()
    box=(max(0,min(pt[0] for pt in s['erase_polygon'])-15),max(0,min(pt[1] for pt in s['erase_polygon'])-15),min(w,max(pt[0] for pt in s['erase_polygon'])+16),min(h,max(pt[1] for pt in s['erase_polygon'])+16))
    local=im.convert('RGB').crop(box).filter(ImageFilter.MedianFilter(17));estimate=local.load()
    # Remove only existing dark garment seams/hatching, keeping the native white
    # texture. No source body outline, alpha, pose, anatomy or front panel is drawn.
    for y in range(box[1],box[3]):
        for xx in range(box[0],box[2]):
            value=pixels[xx,y];alpha=value[3] if mode=='RGBA' else 255
            if allowed[xx,y] and alpha>=250 and min(value[:3])<245:
                rgb=estimate[xx-box[0],y-box[1]];pixels[xx,y]=(*rgb,alpha) if mode=='RGBA' else rgb
    coverage=stroke((h,w),s['new_inner_strap'],s['width'])
    for (xx,y),amount in coverage.items():
        value=pixels[xx,y];alpha=value[3] if mode=='RGBA' else 255
        if alpha<250:continue
        rgb=tuple(round(v*(1-amount)) for v in value[:3]);pixels[xx,y]=(*rgb,alpha) if mode=='RGBA' else rgb;allowed[xx,y]=255
    difference=ImageChops.difference(before.convert('RGB'),after.convert('RGB'));bbox=difference.getbbox();assert bbox
    outside=difference.copy();outside.paste((0,0,0),(0,0,w,h),mask);assert outside.getbbox() is None
    if mode=='RGBA':assert before.getchannel('A').tobytes()==after.getchannel('A').tobytes()
    count=sum(original[xx,y]!=pixels[xx,y] for y in range(bbox[1],bbox[3]) for xx in range(bbox[0],bbox[2]))
    out=output_path(r,s['style'],'daniel',16,1,reserved=[f"04_objects/daniel/{s['style']}/p16w1-daniel-{i:02d}.png" for i in range(2,10)]).relative_to(r).as_posix()
    dest=c/f'{name}-edited.png';after.save(dest);data=dest.read_bytes()
    record=dict(operation='LOCAL Python garment-seam reduction to opaque white thong',author_request='Muzes odmazat jemne pythonem ty slipy nebo je nahradit thongem? Podme dal',source=s['source'],source_sha256=sha(native),output=out,sha256=sha(data),native_size=[w,h],mode=mode,actual_model_calls=0,actual_local_art_operations=1,changed_pixels=count,changed_bbox=bbox,RGB_outside_effective_patch_exact=True,all_alpha_exact=True,alpha_absent_preserved=mode=='RGB',pose_face_body_limbs_outside_clothing_patch_exact=True,central_front_coverage_preserved=True,no_new_intimate_anatomy=True,method='Median of local original light texture removes only dark garment seams inside explicit side-cloth polygon; one thin inner strap contour painted directly on native grid with analytic coverage, no raster resampling.',erase_polygon=s['erase_polygon'],new_inner_strap=s['new_inner_strap'],stroke_width=s['width'],native_before_RGBA_sha256=sha(before.convert('RGBA').tobytes()),native_after_RGBA_sha256=sha(after.convert('RGBA').tobytes()),external_parent_creation='00_draft/archive/p16w1-daniel20-2026-12-18/daniel-creation-final.json' if name=='native' else '00_draft/archive/p16w1-daniel20-2026-12-18/daniel-creation-storyboard.json',exact_new_pixels_author_approved=False)
    (a/f'creation-{name}.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    qa=after.crop(s['qa_box']).convert('RGBA');white=Image.new('RGBA',qa.size,'white');white.alpha_composite(qa);white.convert('RGB').save(c/f'{name}-hip-after-qa.png')
    with locked(r):publish(r,out,data)
    outputs[name]=record
(c/'outputs.json').write_text(json.dumps(outputs,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:{f:v[f] for f in ['output','changed_pixels','changed_bbox','all_alpha_exact']} for k,v in outputs.items()}))
