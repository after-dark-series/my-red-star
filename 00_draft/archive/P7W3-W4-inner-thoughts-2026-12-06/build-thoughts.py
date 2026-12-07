from pathlib import Path
import copy,hashlib,json,math,re,sys,xml.etree.ElementTree as E,yaml
from PIL import Image,ImageDraw,ImageFilter,ImageChops
from render import xml,text
from render.edit import save_page,validate_page_change
from render.quality import asset_node
from render.resolution import _store_digest
from orchestrator.planning import locked
from orchestrator.proof_cache import page_proof
from orchestrator.composition_transforms import _serialize,atomic_bytes
from orchestrator.composition_variants import select

R=Path.cwd();A=R/'00_draft/archive/P7W3-W4-inner-thoughts-2026-12-06';O=R/'exports/P7W3-W4-inner-thoughts-2026-12-06';P=R/'02_pages/page7.xml';TOKEN='P7W3-W4-inner-thoughts-20261206'
SPECS=[{'window':'P7W3','text':'Hlavně se dívej do stropu.','lines':'Hlavně se dívej\ndo stropu.','body':[170,897,520,1013],'dots':[[401,1031,10],[389,1057,7],[377,1078,4]]},
       {'window':'P7W4','text':'Sakra.','lines':'Sakra.','body':[998,907,1228,1009],'dots':[[992,1011,9],[971,1028,6],[954,1042,3]]}]
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def serialize(d,before):
    proposed=_serialize(d,before)
    for raw in re.findall(rb'<window\b[^>]*>.*?</window>',before,re.S):
        n=E.fromstring(raw)
        if n.get('id') not in ('P7W3','P7W4'):
            proposed=re.sub(rb'<window\b[^>]*\bid="'+n.get('id').encode()+rb'"[^>]*>.*?</window>',lambda m:raw,proposed,count=1,flags=re.S)
    rr=re.search(rb'<render\b[^>]*>.*?</render>',before,re.S)[0]
    for raw in re.findall(rb'<layer\b[^>]*?/>|<layer\b[^>]*>.*?</layer>',rr,re.S):
        k=E.fromstring(raw).get('key');proposed=re.sub(rb'<layer\b(?=[^>]*\bkey="'+re.escape(k.encode())+rb'")[^>]*(?:/>|>.*?</layer>)',lambda m:raw,proposed,count=1,flags=re.S)
    return proposed

records=[]
for spec in SPECS:
    b=spec['body'];cx=(b[0]+b[2])/2;cy=(b[1]+b[3])/2;rx=(b[2]-b[0])/2;ry=(b[3]-b[1])/2;radius=min(24,ry*.43)
    ox=math.floor(min(b[0],*(x-r for x,y,r in spec['dots'])))-3;oy=b[1]-3
    farx=max(b[2],*(x+r for x,y,r in spec['dots']))+3;fary=max(b[3],*(y+r for x,y,r in spec['dots']))+3
    mask=Image.new('L',(math.ceil((farx-ox)*2),math.ceil((fary-oy)*2)));draw=ImageDraw.Draw(mask)
    native=lambda box:tuple(2*(v-(ox if i%2==0 else oy)) for i,v in enumerate(box))
    draw.ellipse(native([cx-rx+radius*.8,cy-ry+radius*.5,cx+rx-radius*.8,cy+ry-radius*.5]),fill=255)
    lobes=[]
    for k in range(14):
        angle=2*math.pi*k/14;x=cx+(rx-radius)*math.cos(angle);y=cy+(ry-radius)*math.sin(angle);box=[x-radius,y-radius,x+radius,y+radius];draw.ellipse(native(box),fill=255);lobes.append(box)
    for x,y,radiusdot in spec['dots']:draw.ellipse(native([x-radiusdot,y-radiusdot,x+radiusdot,y+radiusdot]),fill=255)
    interior=mask.filter(ImageFilter.MinFilter(7));image=Image.new('RGBA',mask.size,(255,255,255,0));image.paste((0,0,0,255),(0,0),mask);image.paste((255,255,255,255),(0,0),interior)
    rel=f"04_objects/bublina/foglar/{spec['window']}-Daniel-thought600-01.png";out=R/rel
    if out.exists():assert ImageChops.difference(Image.open(out).convert('RGBA'),image).getbbox(alpha_only=False) is None
    else:image.save(out,dpi=(600,600))
    ts=text.validate(spec['lines'],font='LiberationSans-Regular.ttf',font_size=52,align='center',line_spacing=10);glyphs=text.rasterize(ts);tx=cx-glyphs.width/4;ty=cy-glyphs.height/4
    check=Image.new('L',image.size);check.paste(glyphs.getchannel('A'),(round((tx-ox)*2),round((ty-oy)*2)))
    assert ImageChops.multiply(check,ImageChops.invert(interior)).getbbox() is None,'Glyphs outside white cloud'
    records.append({**spec,'output':rel,'sha256':sha(out.read_bytes()),'native_size':list(image.size),'native_dpi':600,'page_origin':[ox,oy],'scale':.5,'font':'LiberationSans-Regular.ttf','font_size_native':52,'line_spacing_native':10,'text_page_xy':[tx,ty],'text_native_size':list(glyphs.size),'glyphs_fit':True,'construction':'central ellipse union fourteen circular puffs; outline=7x7 square erosion, three separate descending thought circles; native2x without interpolation','puff_ellipses_page':lobes,'native_outline_px':3,'font_sha256':sha((R/'render/fonts/LiberationSans-Regular.ttf').read_bytes()),'actual_model_calls':0,'paper_filter_baked':False})
dump(A/'lettering-creation.json',{'operation':'Two procedural native600PPI thought clouds with separate editable TTF','balloons':records,'actual_model_calls':0,'actual_model_inputs':0,'new_snapshots':0,'new_LOCAL_flattenings':0})
