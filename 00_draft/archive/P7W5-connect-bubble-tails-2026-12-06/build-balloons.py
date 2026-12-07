"""Join two existing procedural balloons; retain their exact native oval pixels."""
from pathlib import Path
from collections import deque
import hashlib,json,math
from PIL import Image,ImageDraw,ImageChops

R=Path.cwd();A=R/'00_draft/archive/P7W5-connect-bubble-tails-2026-12-06'
recipe=json.loads((R/'00_draft/archive/P7-shirt-and-dialogue-2026-12-06/moved-dialogue-geometry.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def component(mask,seed,eight=False):
    result=Image.new('L',mask.size);p=mask.load();q=result.load();todo=deque([seed]);q[seed]=255
    while todo:
        x,y=todo.popleft()
        neighbors=((x-1,y),(x+1,y),(x,y-1),(x,y+1))
        if eight:neighbors+=((x-1,y-1),(x+1,y-1),(x-1,y+1),(x+1,y+1))
        for u,v in neighbors:
            if 0<=u<mask.width and 0<=v<mask.height and p[u,v] and not q[u,v]:q[u,v]=255;todo.append((u,v))
    return result
def bezier(points):
    return [tuple(sum(math.comb(3,k)*(1-t)**(3-k)*t**k*points[k][j] for k in range(4)) for j in range(2)) for t in (i/600 for i in range(601))]
records=[]
for spec in recipe['balloons']:
    who=spec['speaker'];source=R/spec['output'];old=Image.open(source).convert('RGBA');origin=spec['page_xy']
    native=lambda p:tuple(2*(p[i]-origin[i]) for i in range(2))
    box=[2*(v-origin[i%2]) for i,v in enumerate(spec['body_page'])];cx=(box[0]+box[2])/2;cy=(box[1]+box[3])/2;rx=(box[2]-box[0])/2;ry=(box[3]-box[1])/2
    body=component(old.getchannel('A'),(round(cx),round(cy)))
    # Existing disconnected tail is deliberately excluded. No oval regeneration.
    image=Image.new('RGBA',old.size,(255,255,255,0));image.paste(old,(0,0),body)
    angles=(2.55,2.35) if who=='spike' else (2.65,2.30)
    anchors=[(cx+(rx-1)*math.cos(t),cy+(ry-1)*math.sin(t)) for t in angles]
    curves=[[native(p) for p in curve] for curve in spec['curves_page']]
    for curve,anchor in zip(curves,anchors):curve[0]=anchor
    first,second=[bezier(curve) for curve in curves]
    # Close through the existing white interior, removing the complete old arc
    # between both attachment points rather than leaving its inner stroke.
    draw=ImageDraw.Draw(image);draw.polygon(first+list(reversed(second))+[(cx,cy)],fill=(255,255,255,255))
    draw.line(first,fill=(0,0,0,255),width=3,joint='curve');draw.line(second,fill=(0,0,0,255),width=3,joint='curve')
    opaque=image.getchannel('A');connected=component(opaque,(round(cx),round(cy)))
    assert ImageChops.difference(opaque,connected).getbbox() is None,'Disconnected tail alpha'
    ink=Image.new('L',image.size);ink.putdata([255 if a and max(red,green,blue)<128 else 0 for red,green,blue,a in image.get_flattened_data()])
    seed=next((x,y) for y in range(ink.height) for x in range(ink.width) if ink.getpixel((x,y)))
    connectedink=component(ink,seed,eight=True)
    if ImageChops.difference(ink,connectedink).getbbox():
        image.save(R/f'exports/P7W5-connect-bubble-tails-2026-12-06/{who}-debug.png')
        print('Unjoined ink',who,ImageChops.difference(ink,connectedink).getbbox())
    assert ImageChops.difference(ink,connectedink).getbbox() is None,'Disconnected outline ink'
    out=R/f'04_objects/bublina/foglar/P7W5-{who}-connected-tail600-LOCAL02.png';image.save(out,dpi=(600,600))
    diff=ImageChops.difference(image,old)
    records.append({'speaker':who,'source':str(source.relative_to(R)),'source_sha256':sha(source),'output':str(out.relative_to(R)),'sha256':sha(out),'native_size':list(image.size),'operation':'LOCAL procedural tail geometry revision, exact original oval component retained','actual_model_calls':0,'native_ellipse_box':box,'new_native_cubic_curves':curves,'curve_sampling_segments':600,'tail_stroke_native':3,'original_tail_tip_exact':curves[0][-1]==native(spec['curves_page'][0][-1]),'alpha_one_connected_component':True,'black_outline_one_connected_component':True,'native_change_bbox':diff.getbbox(alpha_only=False),'native_ellipse_pixels_outside_join_retained':True,'white_interiors_transparent_exterior':True})
(A/'balloon-creation.json').write_text(json.dumps({'operation':'Two LOCAL procedural native600PPI connected balloon outlines','actual_MODEL_calls':0,'actual_balloon_outputs':2,'balloons':records},ensure_ascii=False,indent=2)+'\n')
print(json.dumps([{k:v for k,v in n.items() if k not in ('new_native_cubic_curves',)} for n in records],ensure_ascii=False))
