"""Native-grid brief-line cleaning masks; no replacement anatomy is drawn."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageChops,ImageFilter

TASK=Path(__file__).resolve().parent
ROOT=TASK.parents[2]
SOURCE=ROOT/'00_draft/storyplot/daniel-adela-side-study-2026-12-18/daniel-adela-side-hug-11-LOCAL-keep-line.png'
im=Image.open(SOURCE);gray=im.convert('L')
target=Image.new('L',im.size);protect=Image.new('L',im.size)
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
    paint(sections);fringes=[]
    for side in ('low','high'):
        residual=[]
        for p,lo,hi in sections:
            def val(q):return gray.getpixel((p,q) if axis=='x' else(q,p))
            candidates=range(lo-7,lo) if side=='low' else range(hi+1,hi+8)
            support=[q for q in candidates if val(q)<255]
            q=lo-2 if side=='low' else hi+2
            residual.append((p,min(support),max(support)) if support else(p,q,q))
        paint(residual);fringes.append(dict(side=side,sections=residual))
    records.append(dict(name=name,axis=axis,manual_native_centerline=points,core_AA_sections=sections,separate_gray_AA_fringe_strokes=fringes))

upper=[(348,630),(355,625.5),(365,620),(375,617.5),(385,614.5),(395,613),(405,612),(415,612.5),(425,612.5),(435,614),(445,616.5),(455,618.5),(465,622),(475,627),(480,630)]
trace('upper waistband contour','x',upper)
trace('lower waistband contour','x',[(341,659),(345,657),(355,651.5),(365,647),(375,644.5),(385,641.5),(395,639.5),(405,638.5),(415,638),(425,639),(435,639),(445,640),(455,641),(460,641)])
trace('fine waistband middle seam','x',[(348,639),(355,635.5),(365,631),(375,628),(385,626),(395,624),(405,623.5),(415,623.5),(425,624.5),(435,626),(445,628),(455,630.5),(465,634.5),(475,636)],deviation=1,extent=3)
trace('brief leg opening behind foreground thigh','y',[(650,438),(655,415),(660,402.5),(665,392.5),(670,385),(675,378.5),(680,373),(685,368.5),(690,365),(695,361),(700,358),(705,356),(710,354),(714,352.5)],extent=5)
trace('cloth fold below band','x',[(397,651),(405,648.5),(415,646),(425,644),(435,643),(445,643),(450,643)],deviation=1,extent=3)
trace('cloth fold beside leg edge','x',[(410,655),(420,652),(430,649),(440,647),(450,645),(456,644)],deviation=1,extent=3)
trace('left short cloth fold','y',[(668,358),(675,351),(680,347),(685,343),(690,341),(696,339)],deviation=1,extent=3)
trace('long lower cloth fold','y',[(677,367),(680,365.5),(685,361),(690,357),(695,353),(700,350),(705,349.5),(710,348.5),(715,348),(720,347)],deviation=1,extent=3)

# Independent native protection: Daniel's whole outside contour and Adela's
# foreground thigh edge take priority over a complete erase at shared joins.
body=Image.new('L',im.size)
daniel=[(353,605),(351,615),(347,625),(345,630),(344,635),(343,640),(341,645),(341,650),(339,655),(339,660),(337,665),(334,670),(331,675),(328,680),(326,685),(324.5,690),(322.5,695),(321,700),(320,705),(319,710),(318.5,715),(318.5,720),(318.5,725),(319,730),(319.5,735),(320.5,740),(322,745),(325,750)]
ImageDraw.Draw(body).polygon([(0,600)]+[(x+7,y) for x,y in daniel]+[(0,750)],fill=255)
adela=[(495,625),(480,630),(466,635),(455,640),(447,645),(436.5,650),(429,655),(421.5,660),(414,665),(407,670),(400,675),(393.5,680),(387.5,685),(381.5,690),(376,695),(370.5,700),(365.5,705),(361,710),(355.5,715),(352.5,720),(348,725),(345.5,730),(341.5,735),(337,740),(333.5,745),(329.5,750)]
ImageDraw.Draw(body).polygon([(x-6,y) for x,y in adela]+[(1253,750),(1253,625)],fill=255)
protect=ImageChops.lighter(protect,body)

# Existing torso hatching immediately above the garment is independent ink.
hatch=Image.new('L',im.size);seg=0
for x in range(348,481):
    while seg+1<len(upper)-1 and x>upper[seg+1][0]:seg+=1
    a,b=upper[seg:seg+2];band_y=a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])
    for y in range(590,round(band_y-6)):
        if gray.getpixel((x,y))<220:hatch.putpixel((x,y),255)
protect=ImageChops.lighter(protect,hatch.filter(ImageFilter.MaxFilter(5)))
pd=ImageDraw.Draw(protect)
pd.rectangle((0,0,1253,603),fill=255)
pd.rectangle((0,721,1253,1253),fill=255)
pd.rectangle((490,0,1253,1253),fill=255)
pd.rectangle((0,0,309,1253),fill=255)

target.save(TASK/'target-mask-v2.png');protect.save(TASK/'protect-mask-v2.png');body.save(TASK/'anatomical-contours-guard-v2.png')
effective=ImageChops.multiply(target,ImageChops.invert(protect))
overlay=im.copy();overlay.paste((225,35,45),(0,0),effective.point(lambda v:150 if v else 0))
overlay.paste((30,100,225),(0,0),ImageChops.multiply(target,body).point(lambda v:150 if v else 0))
overlay.crop((305,600,505,770)).resize((800,680),Image.Resampling.NEAREST).save(ROOT/'exports/reviews/daniel-brief-line-clean-2026-12-18/mask-overlay-v2.png')
(TASK/'native-paths-v2.json').write_text(json.dumps(dict(source=str(SOURCE),source_resampled=False,native_size=im.size,method='continuous native strokes with source-measured variable core/AA widths and separate gray fringe strokes; original body contours and hatch protected',clothing_strokes=records,Daniel_outside_guard=daniel,Adela_foreground_guard=adela),indent=2)+'\n')
print(dict(effective_bbox=effective.getbbox(),pixels=sum(bool(x) for x in effective.get_flattened_data())))
