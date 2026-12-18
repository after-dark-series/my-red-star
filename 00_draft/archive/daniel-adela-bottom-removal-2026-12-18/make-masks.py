"""Native-grid traced white strokes; source artwork is never altered here."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageChops

ROOT = Path(__file__).resolve().parents[3]
TASK = Path(__file__).resolve().parent
SOURCE = ROOT / '00_draft/storyplot/daniel-adela-side-study-2026-12-18/daniel-adela-side-hug-08-tent-ink.png'
im = Image.open(SOURCE)
gray = im.convert('L')
target = Image.new('L', im.size)
protect = Image.new('L', im.size)
records = []


def trace(name, axis, points, dst, deviation=2, extent=7, gray_limit=252, gap_width=1):
    """Trace complete connected cross-sections, including AA and intervening white.

    Manual native centerline specifies semantic ownership. Source cross-sections
    determine the actual varying stroke width, not an enlarged erasing corridor.
    A filled polygon joins the sections into one continuous native white stroke.
    """
    sections = []
    segment = 0
    for primary in range(round(points[0][0]), round(points[-1][0]) + 1):
        while segment + 1 < len(points) - 1 and primary > points[segment + 1][0]:
            segment += 1
        a, b = points[segment], points[segment + 1]
        expected = a[1] + (b[1] - a[1]) * (primary - a[0]) / (b[0] - a[0])
        center = round(expected)
        def value(q):
            xy = (primary, q) if axis == 'x' else (q, primary)
            return gray.getpixel(xy)
        candidates = range(center - deviation, center + deviation + 1)
        seed = min(candidates, key=lambda q: value(q) + 5 * abs(q - expected))
        if value(seed) >= min(gray_limit, 250):
            low, high = center - gap_width // 2, center + gap_width // 2
        else:
            low = high = seed
            while low > center - extent and value(low - 1) < 245:
                low -= 1
            while high < center + extent and value(high + 1) < 245:
                high += 1
            if low > center - extent and value(low - 1) < 253:
                low -= 1
            if high < center + extent and value(high + 1) < 253:
                high += 1
        sections.append((primary, low, high))
    polygon = [(p, lo) if axis == 'x' else (lo, p) for p, lo, hi in sections]
    polygon += [(p, hi) if axis == 'x' else (hi, p) for p, lo, hi in reversed(sections)]
    ImageDraw.Draw(dst).polygon(polygon, fill=255)
    records.append(dict(name=name, axis=axis, manual_centerline=points,
                        exact_native_sections=sections, seed_deviation=deviation,
                        maximum_search_extent=extent, continuous_filled_stroke=True,
                        destination='protection' if dst is protect else 'target'))


trace('upper waistband contour', 'x', [(543,607),(550,601),(560,595.5),(570,592),(580,589),(590,587.5),(600,587),(610,586.5),(620,587),(630,587.5),(640,589),(650,590),(660,591.5),(670,593),(680,595),(690,596),(700,597),(710,597),(720,597),(730,595),(740,590.5),(748,582.5)], target, extent=5)
trace('leg opening upper contour', 'x', [(544,616),(550,615.5),(560,610.5),(570,607.5),(580,606),(590,604.5),(600,605),(610,606),(620,607.5),(630,610),(640,612),(650,616.5),(660,621.5),(670,628),(680,635.5),(690,644),(699,655)], target, extent=6)
trace('leg opening descending contour', 'y', [(649,694),(660,702.5),(670,709),(680,713.5),(690,716.5),(700,718.5),(710,719.5),(720,720),(730,718.5),(740,715),(748,710)], target, extent=7)
trace('rear panel side contour', 'y', [(589,751),(600,759.5),(610,769),(620,770),(630,771),(640,771),(650,770),(660,769),(670,767),(680,764),(690,761),(700,757),(710,752),(720,746.5),(730,740.5),(740,733),(748,725)], target, extent=7)
trace('fine seam shared beginning', 'x', [(545,612),(550,608.5),(560,604),(570,600.5),(580,598),(590,596.5),(600,596),(610,596.5),(620,597.5),(630,599.5)], target, deviation=1, extent=3, gray_limit=255)
trace('fine seam inside leg upper', 'x', [(629,599.2),(640,602.3),(650,605.5),(660,610.5),(670,616.5),(680,623),(690,631),(700,642),(707,651)], target, deviation=1, extent=3, gray_limit=255)
trace('fine seam inside leg descending', 'y', [(646,704),(650,707),(660,714.5),(670,719.5),(680,723.5),(690,726),(700,727),(705,727.5)], target, deviation=1, extent=3, gray_limit=255)
trace('fine horizontal waistband seam', 'x', [(630,599.5),(640,600),(650,601.5),(660,602),(670,603),(680,603),(690,604),(700,604.5),(710,605.5),(720,605.5),(730,605),(740,601.5),(750,593),(754,587.5)], target, deviation=1, extent=3, gray_limit=255)
trace('fine rear panel descending seam', 'y', [(590,748),(600,755),(610,760),(620,762),(630,762.5),(640,762),(650,761),(660,759.5),(670,757),(680,754.5),(690,750),(700,745.5),(710,738.5),(720,732.5),(730,725.5),(740,718.5),(748,711.5)], target, deviation=2, extent=4, gray_limit=255)

# Protect whole neighboring Daniel/briefs, natural thigh contact and lower ink
# support. These are protection regions only, never white erasing areas.
pd = ImageDraw.Draw(protect)
pd.rectangle((0,0,542,1253), fill=255)
pd.rectangle((0,750,1253,1253), fill=255)
trace('outer anatomical hip contour', 'y', [(574,739),(580,749),(590,759),(600,769),(610,779),(620,788),(630,796),(640,803),(650,809),(660,813),(670,816),(680,817),(690,817),(700,814),(710,809),(720,802),(730,790),(740,773),(749,758)], protect, deviation=3, extent=7, gray_limit=255)
pd.line([(536,619),(548,622),(559,625),(572,631),(581,637)], fill=255, width=5)

target.save(TASK / 'target-mask-v2.png')
protect.save(TASK / 'protect-mask-v2.png')
effective = ImageChops.multiply(target, ImageChops.invert(protect))
overlay = im.convert('RGB')
overlay.paste((225,35,45), (0,0), effective.point(lambda x: 150 if x else 0))
overlay.paste((30,120,225), (0,0), ImageChops.multiply(target,protect).point(lambda x: 190 if x else 0))
box = (520,565,835,790)
overlay.crop(box).resize((945,675), Image.Resampling.NEAREST).save(ROOT / 'exports/reviews/daniel-adela-bottom-removal-2026-12-18/mask-overlay-v2.png')
(TASK / 'mask-paths-v2.json').write_text(json.dumps(dict(source=str(SOURCE),native_size=im.size,method='continuous native strokes with source-measured cross-section/AA widths; core threshold245 plus one adjacent AA pixel below253; no source resampling',traces=records),indent=2)+'\n')
print(dict(target_pixels=sum(1 for v in target.getdata() if v),effective_pixels=sum(1 for v in effective.getdata() if v),effective_bbox=effective.getbbox()))
