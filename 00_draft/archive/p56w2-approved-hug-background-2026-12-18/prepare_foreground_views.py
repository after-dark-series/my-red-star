"""Technical clipping masks only. Approved source RGB/alpha bytes never change."""
from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw,ImageFilter,ImageChops

ROOT=Path.cwd()
WORK=ROOT/'cache/codex/p56w2-approved-hug-background-2026-12-18'
REVIEW=ROOT/'exports/reviews/p56w2-approved-hug-background-2026-12-18'
TASK=ROOT/'00_draft/archive/p56w2-approved-hug-background-2026-12-18'
SOURCE=ROOT/'03_composition/foglar/056/p56w2-daniel-adela-side-hug-LOCAL12.png'
source=Image.open(SOURCE).convert('RGB');gray=source.convert('L')
ink=gray.point(lambda v:255 if v<245 else 0)
barrier=ink.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
filled=barrier.copy()
seeds=[(0,0),(450,950),(547,915),(540,1110),(665,975),(667,1090),(756,900)]
for seed in seeds:
    if filled.getpixel(seed)==0:ImageDraw.floodfill(filled,seed,128,thresh=0)
mask=filled.point(lambda v:0 if v==128 else 255)
# Keep original ink, AA and contact hatching. This mask changes only XML views,
# and therefore does not turn white face/skin planes transparent.
main=mask.copy();assert main.getpixel((600,400))==255
ImageDraw.floodfill(main,(600,400),128,thresh=0)
mask=main.point(lambda v:255 if v==128 else 0).filter(ImageFilter.MaxFilter(3))
ground=gray.point(lambda v:255 if v<220 else 0)
ground_limit=Image.new('L',source.size);ImageDraw.Draw(ground_limit).rectangle((180,1165,1000,1248),fill=255)
ground=ImageChops.multiply(ground,ground_limit).filter(ImageFilter.MaxFilter(5))
mask=ImageChops.lighter(mask,ground)
mask.save(WORK/'foreground-native-mask-v3.png')
checker=Image.new('RGB',source.size,(158,205,202));d=ImageDraw.Draw(checker)
for y in range(0,source.height,32):
 for x in range(0,source.width,32):
  if (x//32+y//32)%2:d.rectangle((x,y,x+31,y+31),fill=(209,227,223))
checker.paste(source,(0,0),mask)
checker.save(REVIEW/'foreground-mask-review-v3.png')
(TASK/'foreground-mask-preparation-v3.json').write_text(json.dumps(dict(source=str(SOURCE.relative_to(ROOT)),source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),native_size=list(source.size),source_RGB_alpha_edited=False,mask_role='technical XML clipping support only; not replacement art or independent character decomposition',outer_white_flood_seeds=seeds,closed_barrier_radius=2,foreground_pixels=sum(bool(v) for v in mask.get_flattened_data())),indent=2)+'\n')
print({'mask_bbox':mask.getbbox(),'source_unchanged':True})
