"""Revise procedural tail geometry; preserve the complete original oval pixels."""
from pathlib import Path
from hashlib import sha256
import json,math
from PIL import Image,ImageDraw,ImageChops

root=Path.cwd();archive=root/'00_draft/archive/P7W6-apology-tail-mouth-2026-12-06'
source='04_objects/bublina/foglar/P5W4-approved04-daniel-bubble-05.png'
output='04_objects/bublina/foglar/P7W6-Daniel-apology-mouth-tail600-LOCAL02.png'
old=Image.open(root/source).convert('RGBA');image=Image.new('RGBA',(856,480),(255,255,255,0))
# The old oval ends at row172. Preserve all original pixels through row175,
# including its already connected attachment and the beginning of both rails.
curves=[[(405,175),(458,247),(642,405),(778,474)],
        [(416,175),(467,246),(647,402),(778,474)]]
def cubic(points):
 return [tuple(sum(math.comb(3,k)*(1-t)**(3-k)*t**k*points[k][j] for k in range(4)) for j in range(2)) for t in (i/600 for i in range(601))]
left,right=map(cubic,curves);draw=ImageDraw.Draw(image)
draw.polygon(left+list(reversed(right)),fill=(255,255,255,255))
for curve in [left,right]:draw.line(curve,fill=(0,0,0,255),width=3,joint='curve')
image.paste(old.crop((0,0,856,176)),(0,0))
assert image.crop((0,0,856,176)).tobytes()==old.crop((0,0,856,176)).tobytes()
assert not (root/output).exists();image.save(root/output,dpi=(600,600))
record=dict(date='2026-12-06',author_request='Na P7W6 oprav ocásek té omluvy, ať míří Danielovi k puse a ne do brýlí.',
 operation='LOCAL procedural native600PPI balloon tail revision',source=source,source_sha256=sha256((root/source).read_bytes()).hexdigest(),output=output,output_sha256=sha256((root/output).read_bytes()).hexdigest(),native_size=list(image.size),original_native_size=list(old.size),
 original_oval_and_attachment_rows_0_through_175_RGBA_exact=True,original_balloon_position_scale_and_text_unchanged=True,source_PNG_immutable=True,canvas_extended_without_resampling=True,
 origin_page=[916,1661],scale=.5,tip_native=[778,474],tip_page=[1305,1898],speaker_mouth_anchor_page=[1313,1899],tip_distance_to_mouth_px=math.hypot(8,1),cubic_curves_native=curves,segments_per_cubic=600,outline_native_px=3,
 transparent_exterior=True,pure_white_interior=True,paper_filter_baked=False,actual_MODEL_calls=0,actual_MODEL_input_uses=0,new_LOCAL_contexts=0,new_snapshots=0,global_canon_changed=False,production_print_approved=False)
(archive/'balloon-creation.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print(dict(output=output,native_size=image.size,tip_page=record['tip_page'],oval_exact=True))
