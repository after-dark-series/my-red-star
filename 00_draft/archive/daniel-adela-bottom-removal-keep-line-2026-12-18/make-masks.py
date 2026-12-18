"""Trace clothing strokes on the selected native image; protect center crease."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageChops

TASK = Path(__file__).resolve().parent
ROOT = TASK.parents[2]
SOURCE = ROOT/'00_draft/storyplot/daniel-adela-side-study-2026-12-18/daniel-adela-side-hug-10-high-cut.png'
im=Image.open(SOURCE)
gray=im.convert('L')
target=Image.new('L',im.size)
protect=Image.new('L',im.size)
center_guard=Image.new('L',im.size)
records=[]

def trace(name,axis,points,deviation=2,extent=6):
    sections=[];seg=0
    for primary in range(round(points[0][0]),round(points[-1][0])+1):
        while seg+1<len(points)-1 and primary>points[seg+1][0]:seg+=1
        a,b=points[seg:seg+2]
        expected=a[1]+(b[1]-a[1])*(primary-a[0])/(b[0]-a[0]);c=round(expected)
        def val(q):return gray.getpixel((primary,q) if axis=='x' else(q,primary))
        seed=min(range(c-deviation,c+deviation+1),key=lambda q:val(q)+5*abs(q-expected))
        lo=hi=seed if val(seed)<250 else c
        if val(seed)<250:
            while lo>c-extent and val(lo-1)<245:lo-=1
            while hi<c+extent and val(hi+1)<245:hi+=1
            if lo>c-extent and val(lo-1)<253:lo-=1
            if hi<c+extent and val(hi+1)<253:hi+=1
        sections.append((primary,lo,hi))
    def paint(parts):
        polygon=[(p,a) if axis=='x' else(a,p) for p,a,b in parts]
        polygon += [(p,b) if axis=='x' else(b,p) for p,a,b in reversed(parts)]
        ImageDraw.Draw(target).polygon(polygon,fill=255)
    paint(sections)
    fringes=[]
    for side in ('low','high'):
        residual=[]
        for p,lo,hi in sections:
            def val(q):return gray.getpixel((p,q) if axis=='x' else(q,p))
            candidates=range(lo-7,lo) if side=='low' else range(hi+1,hi+8)
            support=[q for q in candidates if val(q)<255]
            q=lo-2 if side=='low' else hi+2
            residual.append((p,min(support),max(support)) if support else(p,q,q))
        paint(residual);fringes.append(dict(side=side,sections=residual))
    records.append(dict(name=name,axis=axis,manual_native_centerline=points,core_and_AA_sections=sections,separate_measured_gray_AA_fringe_strokes=fringes))

trace('upper waistband','x',[(543,610),(550,604.5),(560,598),(570,592.5),(580,589.5),(590,586.5),(600,585),(610,584),(620,584),(630,584),(640,585),(650,587),(660,589),(670,592),(680,595),(690,598),(700,600),(710,602),(720,601),(730,599),(740,592.5),(750,585),(756,585.5)])
trace('left garment opening upper','x',[(544,617),(550,614.5),(560,609),(570,604.5),(580,601),(590,599),(600,597),(610,597),(620,596.5),(630,597),(640,598),(650,600.5),(660,603),(670,607),(680,611.5),(690,617.5),(700,626),(710,637.5)])
trace('left garment opening lower','y',[(638,710.5),(640,711.5),(645,714.5),(650,717.5),(655,719.5),(660,721.5),(665,723),(670,724.5),(675,725.5),(680,726),(685,726.5)],extent=5)
trace('right garment opening','y',[(600,767.5),(605,760),(610,756),(615,752.5),(620,750),(625,747.5),(630,745.5),(635,744),(640,742.5),(645,741),(650,739.5),(655,738.5),(660,737.5),(665,736.5),(670,735.5),(675,735),(680,734),(685,733)],extent=5)
trace('waist fine seam','x',[(546,613),(550,609.5),(560,602.5),(570,598.5),(580,595),(590,592),(600,590),(610,590),(620,590),(630,590.5),(640,591.5),(650,593.5),(660,595.5),(670,598.5),(680,602.5),(690,605),(700,607),(710,609),(720,609),(730,606.5),(740,602),(750,595.5),(756,591)],deviation=1,extent=3)
trace('inner left fine seam','x',[(640,592),(650,594),(660,597),(670,600),(680,604),(690,609),(700,616),(710,625),(720,639),(725,650),(730,670)],deviation=1,extent=3)
trace('inner left seam tail','y',[(655,722),(665,728),(675,731),(685,731)],deviation=1,extent=3)
trace('upper diagonal cloth stitching','y',[(620,706),(625,711),(630,715),(635,719),(640,722),(645,725),(650,727)],deviation=1,extent=3)
trace('inner right fine seam','y',[(594,758),(600,753),(610,744),(620,739),(630,735),(640,732),(650,730),(660,729),(670,729),(685,730)],deviation=1,extent=3)
trace('short cloth fold upper','y',[(631,726),(636,727),(642,728),(648,729)],deviation=1,extent=3)
trace('short cloth fold right','y',[(634,732),(640,733),(647,733),(654,732)],deviation=1,extent=3)

# Protect the actual center line. No new line or anatomy is drawn.
gd=ImageDraw.Draw(center_guard)
centers=[(644,728),(650,729),(660,730),(670,730.5),(680,730),(685,730)]
for y in range(644,686):
    for a,b in zip(centers,centers[1:]):
        if a[0]<=y<=b[0]:
            x=round(a[1]+(b[1]-a[1])*(y-a[0])/(b[0]-a[0]));break
    half=2 if y<682 else 3 if y<684 else 4
    gd.line([(x-half,y),(x+half,y)],fill=255)
gd.rectangle((700,686,745,765),fill=255)
protect=ImageChops.lighter(protect,center_guard)
pd=ImageDraw.Draw(protect)
pd.rectangle((0,686,1253,1253),fill=255)
pd.rectangle((0,0,542,1253),fill=255)
pd.polygon([(0,0),(585,0),(585,568),(580,572),(570,579),(560,587),(550,594),(543,603),(0,603)],fill=255)
pd.polygon([(543,619),(550,620),(560,622),(570,628),(585,636),(585,685),(543,685)],fill=255)
outer=[(737,573),(751,585),(765,597),(782,618),(801,644),(811,669),(813,689)]
body=Image.new('L',im.size)
ImageDraw.Draw(body).polygon([(x-7,y) for x,y in outer]+[(1253,689),(1253,573)],fill=255)
protect=ImageChops.lighter(protect,body)
target.save(TASK/'target-mask-v2.png');protect.save(TASK/'protect-mask-v2.png')
center_guard.save(TASK/'center-line-guard-v2.png');body.save(TASK/'anatomical-silhouette-guard-v2.png')
effective=ImageChops.multiply(target,ImageChops.invert(protect))
overlay=im.copy();overlay.paste((225,35,45),(0,0),effective.point(lambda v:150 if v else 0))
overlay.paste((30,100,225),(0,0),center_guard.point(lambda v:130 if v else 0))
overlay.crop((530,570,820,765)).resize((1160,780),Image.Resampling.NEAREST).save(ROOT/'exports/reviews/daniel-adela-bottom-removal-keep-line-2026-12-18/mask-overlay-v2.png')
(TASK/'native-paths-v2.json').write_text(json.dumps(dict(source=str(SOURCE),source_resampled=False,native_size=im.size,method='continuous native strokes with source-measured variable core/AA widths and separate gray fringe strokes; original center line/anatomy protected',clothing_strokes=records,protected_centerline=centers,all_below_y686_protected=True),indent=2)+'\n')
print(dict(effective_bbox=effective.getbbox(),pixels=sum(bool(x) for x in effective.get_flattened_data())))
