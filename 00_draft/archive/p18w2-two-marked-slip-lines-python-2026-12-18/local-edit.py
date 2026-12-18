from pathlib import Path
import sys,io,json,hashlib,copy,math,statistics
import xml.etree.ElementTree as ET
from PIL import Image,ImageDraw,ImageChops
from render import xml,assets,creation,Page
from render.resolution import _store_record,read_registry
from render.quality import asset_node
from render.edit import validate_page_change
from orchestrator.planning import locked,atomic
from orchestrator.asset_storage import publish
from orchestrator.composition import render_preview
R=Path('/Users/landrisek/workspace/my-red-star');T='p18w2-two-marked-slip-lines-python-2026-12-18';E=R/'00_draft/archive'/T;C=R/'cache/codex'/T;O=R/'exports/reviews'/T
for p in (E,C,O):p.mkdir(parents=True,exist_ok=True)
SOURCE='04_objects/daniel/foglar/p18w2-daniel-150.png';SOURCEBOARD='04_objects/daniel/storyboard/p18w2-daniel-150.png';FG='04_objects/daniel/foglar/p18w2-daniel-160.png';BOARD='04_objects/daniel/storyboard/p18w2-daniel-160.png';WHOLE='03_composition/foglar/018/p18w2-daniel-spike-shirt-160.png';SB='03_composition/storyboard/018/p18w2-daniel-spike-shirt-160.png';OLD='P18W2-daniel-relaxed-hand-150';KEY='P18W2-daniel-lines-python-160'
DRAFT='Daniel18 sedí v dlouhé rozepnuté Spikeově kostkované košili a hladkých bílých neprůhledných slipech bez dvojité linky pasu a bez vnitřního oblouku lemu vlevo. Levá vlastní ruka volně visí před klínem, měkké zápěstí a mírně pokrčené přiložené prsty zakrývají přední střed; netlačí na látku. Pravá dlaň nízko vzhůru doleva. Vlastní tvář20, brýle a volné vlny, obě bosé nohy na podlaze, staré oděrky jen vpravo. Bílé plochy a jednoduché černé šrafy.'
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def gate():assert xml.read(R/'02_pages/page18.xml').find("windows/window[@id='P18W2']").get('protected')!='true'
def smooth(points):
 out=[];p=[points[0]]+points+[points[-1]]
 for i in range(1,len(p)-2):
  p0,p1,p2,p3=p[i-1:i+3]
  for j in range(40):
   t=j/40;out.append(tuple(.5*((2*p1[k])+(-p0[k]+p2[k])*t+(2*p0[k]-5*p1[k]+4*p2[k]-p3[k])*t*t+(-p0[k]+3*p1[k]-3*p2[k]+p3[k])*t*t*t) for k in (0,1)))
 return out+[points[-1]]
PATHS=[dict(mark=1,name='upper-waistband',width=12,points=[(557,697),(575,698),(590,701),(610,706),(630,711),(650,714),(672,714.5),(692,714),(703,711)]),dict(mark=1,name='lower-waistband',width=12,points=[(547,715),(558,712),(571,711),(590,715),(610,721),(631,725),(651,727.5),(671,727)]),dict(mark=2,name='left-leg-opening',width=13,points=[(537,732),(552,739),(566,748),(579,762),(589,780),(596,799),(599,812)]),dict(mark=2,name='short-associated-fabric-fold',width=8,points=[(543,726),(553,729),(566,733),(578,738)])]
SHIRT=[(559,688),(554,700),(549,711),(542,724),(536,736),(530,750),(526,768),(524,792),(519,815),(514,837)]
ARM=[(737,690),(723,699),(707,709),(689,719),(671,727),(654,738),(641,749),(632,766),(618,786),(610,798),(606,804),(603,810),(601,814),(594,824),(587,844)]

def prepare():
 gate();p=assets.resolve(R,SOURCE);blob=p.read_bytes();assert sha(blob)==json.loads((R/'exports/reviews/p18w2-slip-lines-marked-2026-12-18/annotation.json').read_text())['source_native_sha256'];assert assets.resolve(R,SOURCEBOARD).read_bytes()==blob
 im=Image.open(io.BytesIO(blob));assert im.mode=='RGBA' and im.size==(1254,1254);out=im.copy();mask=Image.new('L',im.size);d=ImageDraw.Draw(mask)
 for path in PATHS:
  pts=smooth(path['points']);d.line(pts,fill=255,width=path['width'],joint='curve')
  rad=path['width']/2
  for x,y in (pts[0],pts[-1]):d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=255)
 protect=Image.new('L',im.size);pd=ImageDraw.Draw(protect);pd.line(smooth(SHIRT),fill=255,width=7,joint='curve');pd.line(smooth(ARM),fill=255,width=5,joint='curve');pd.polygon([(1254,0),(737,0),*smooth(ARM),(580,955),(1254,1254)],fill=255);pd.polygon([(608,674),(615,673),(624,705),(620,707)],fill=255)
 mask=ImageChops.subtract(mask,protect);pix=out.load();mp=mask.load();a=im.getchannel('A');ap=a.load();changed=[]
 for y in range(680,835):
  for x in range(520,718):
   if mp[x,y] and ap[x,y]>=250:
    samples=[]
    for rad in (9,13,18,24):
     for dx,dy in ((rad,0),(-rad,0),(0,rad),(0,-rad),(rad,rad),(-rad,rad),(rad,-rad),(-rad,-rad)):
      xx,yy=x+dx,y+dy
      if 0<=xx<im.width and 0<=yy<im.height and not mp[xx,yy] and not protect.getpixel((xx,yy)):
       rgb=im.getpixel((xx,yy))[:3]
       if min(rgb)>=248 and max(rgb)-min(rgb)<=5:samples.append(rgb)
    rgb=tuple(round(statistics.median(v[k] for v in samples)) for k in range(3)) if samples else (255,255,255)
    if pix[x,y][:3]!=rgb:pix[x,y]=(*rgb,ap[x,y]);changed.append((x,y))
 assert out.getchannel('A').tobytes()==a.tobytes();diff=ImageChops.difference(im.convert('RGB'),out.convert('RGB'));outside=diff.copy();outside.paste((0,0,0),(0,0),mask);assert outside.getbbox() is None
 body=diff.copy();body.paste((0,0,0),(0,0),ImageChops.invert(protect));assert body.getbbox() is None
 out.save(C/'daniel-working.png');mask.save(C/'edit-mask.png');out.crop((510,675,735,845)).resize((900,680),Image.Resampling.NEAREST).save(O/'native-detail-working.png')
 dump(E/'recipe.json',dict(task=T,operation='LOCAL Python same-native-grid garment ink-line removal only',author_exact_query='Myslim pythonem',source=SOURCE,source_board=SOURCEBOARD,source_sha256=sha(blob),source_native_size=list(im.size),paths=PATHS,shirt_contour_protection_px=7,arm_contour_protection_px=5,abdomen_hatch_protection_polygon=[(608,674),(615,673),(624,705),(620,707)],native_RGB_changed_pixels=len(changed),native_RGB_diff_bbox=diff.getbbox(),ALL_alpha_exact=True,all_protected_contours_hatching_exact=True,entire_hand_and_forearm_interior_protected=True,all_pixels_outside_analytic_line_mask_exact=True,clothing_opaque_white_fill_retained=True,no_new_anatomy=True,fill='per-pixel local median of clean near-white neighbors, original alpha exact',internal_QA='broader antialias coverage and preserved exact abdomen hatch/arm junction after first white-fill QA',MODEL_calls=0,native_resampling_crop_headpaste=0,previous_blocked_model_not_retried_or_recounted=True,disposable_preview_cache_reclaimed_bytes=202353703,disposable_preview_cache_files=408))
 print('prepared LOCAL derivative; RGB pixels changed',len(changed),'bbox',diff.getbbox(),'ALLalpha/contours/otherpixels exact')

if __name__=='__main__':globals()[sys.argv[1]]()
