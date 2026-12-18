"""Trace residual native AA/ringing ink as separate continuous thin strokes."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageChops, ImageFilter

TASK = Path(__file__).resolve().parent
ROOT = TASK.parents[2]
source = ROOT / '00_draft/storyplot/daniel-adela-side-study-2026-12-18/daniel-adela-side-hug-08-tent-ink.png'
im = Image.open(source)
gray = im.convert('L')
target = Image.open(TASK / 'target-mask-v2.png').copy()
protect = Image.open(TASK / 'protect-mask-v2.png').copy()
protect = ImageChops.lighter(protect, Image.open(TASK / 'protect-mask-v1.png'))
spec = json.loads((TASK / 'mask-paths-v2.json').read_text())
fringes = []

for trace in spec['traces']:
    if trace['destination'] != 'target':
        continue
    axis = trace['axis']
    for side in ('low', 'high'):
        sections = []
        for primary, low, high in trace['exact_native_sections']:
            candidates = range(low - 7, low) if side == 'low' else range(high + 1, high + 8)
            def value(q):
                return gray.getpixel((primary,q) if axis == 'x' else (q,primary))
            support = [q for q in candidates if value(q) < 255]
            # Fill the full measured gray stroke, not separated dark pixels.
            # Any white holes enclosed by that one stroke are included as well.
            if support:
                sections.append((primary,min(support),max(support)))
            else:
                q = low - 2 if side == 'low' else high + 2
                sections.append((primary,q,q))
        polygon = [(p,a) if axis=='x' else(a,p) for p,a,b in sections]
        polygon += [(p,b) if axis=='x' else(b,p) for p,a,b in reversed(sections)]
        ImageDraw.Draw(target).polygon(polygon,fill=255)
        fringes.append(dict(parent_stroke=trace['name'],side=side,native_AA_fringe_sections=sections))

pd = ImageDraw.Draw(protect)
pd.polygon([(0,0),(585,0),(585,570),(580,575),(570,582),(560,588),(550,594),(543,603),(0,603)],fill=255)
pd.polygon([(543,620),(550,621),(560,624),(570,630),(585,640),(585,749),(543,749)],fill=255)

# Protect the native anatomical hatching at both lower joins, including AA.
# This is a protection mask, never an erasing selection.
core = Image.open(TASK / 'target-mask-v2.png')
hatch = Image.new('L',im.size)
for y in range(704,750):
    for x in range(635,800):
        front = x <= 715
        rear = x >= (771 if y<710 else 752 - .65*(y-710)) + 8
        if (front or rear) and gray.getpixel((x,y)) < 225 and not core.getpixel((x,y)):
            hatch.putpixel((x,y),255)
hatch = hatch.filter(ImageFilter.MaxFilter(7))
protect = ImageChops.lighter(protect,hatch)
# Independent full outer silhouette guard, including the native AA fringe.
body = Image.new('L',im.size)
silhouette = [(739,574),(749,580),(759,590),(769,600),(779,610),(788,620),(796,630),(803,640),(809,650),(813,660),(816,670),(817,680),(817,690),(814,700),(809,710),(802,720),(790,730),(773,740),(758,749)]
ImageDraw.Draw(body).polygon([(x-7,y) for x,y in silhouette]+[(1253,749),(1253,574)],fill=255)
protect = ImageChops.lighter(protect,body)
body.save(TASK/'anatomical-silhouette-guard-v4.png')
target.save(TASK/'target-mask-v4.png')
protect.save(TASK/'protect-mask-v4.png')
effective=ImageChops.multiply(target,ImageChops.invert(protect))
overlay=im.copy()
overlay.paste((225,35,45),(0,0),effective.point(lambda x:150 if x else 0))
overlay.crop((520,565,835,790)).resize((945,675),Image.Resampling.NEAREST).save(ROOT/'exports/reviews/daniel-adela-bottom-removal-2026-12-18/mask-overlay-v4.png')
(TASK/'AA-fringe-paths-v4.json').write_text(json.dumps(dict(source=str(source),method='each residual parallel AA/ringing fringe traced as its own continuous white stroke in native grid; adjacent anatomical hatching and full silhouette AA protected',native_fringe_traces=fringes),indent=2)+'\n')
print(dict(effective_bbox=effective.getbbox(),effective_pixels=sum(bool(x) for x in effective.get_flattened_data())))
