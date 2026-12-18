"""Route new procedural tail through empty space beside Spike's head."""
exec((__import__('pathlib').Path.cwd()/'00_draft/archive/P9W1-fresh-campfire-2026-12-08/prepare.py').read_text().split('# Native600PPI')[0])
ox,oy=176,90;im=Image.new('RGBA',(800,296))
def pos(x,y):return ((x-ox)*2,(y-oy)*2)
def ell(angle):return (330+150*math.cos(math.radians(angle)),117+23*math.sin(math.radians(angle)))
def cubic(a,b,c,d):return [tuple((1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*c[k]+t**3*d[k] for k in (0,1)) for t in (i/100 for i in range(101))]
segments=[(ell(5),(530,115),(560,150),(560,190)),((560,190),(559,215),(530,225),(508,232)),((508,232),(538,229),(566,214),(566,190)),((566,190),(566,145),(535,120),ell(25))]
points=[pos(*point) for seg in segments for point in cubic(*seg)]+[pos(*ell(a)) for a in range(26,366)]
draw=ImageDraw.Draw(im);draw.polygon(points,fill='white');draw.line(points+[points[0]],fill='black',width=2,joint='curve');b=io.BytesIO();im.save(b,format='PNG');name='04_objects/bublina/foglar/P9W1-fresh-shared-guitar-balloon-LOCAL02.png';transact(lambda:publish(R,name,b.getvalue()))
js(A/'balloon-creation02.json',dict(operation='LOCAL newly authored continuous ellipse/tail02 routed around own Spike hair/face through dark gap; no native scene edits or prior PNG pixels',output=name,sha256=sha(b.getvalue()),native_size=list(im.size),page_origin=[ox,oy],scale=.5,ellipse=[180,94,480,140],tip=[508,232],outline_native_px=2,tail_cubics=segments,actual_model_calls=0,preliminary01='unused procedural shape only, hair-overlap diagnostic; not activated or author-rejected'))
_store_digest(R,sha(b.getvalue()),dict(path=name,output_px=list(im.size),samples_per_output_pixel=[1,1],operation='observed',evidence=str((A/'balloon-creation02.json').relative_to(R))))
def update():
 before=P.read_bytes();doc=xml.parse(before);n=doc.find(f"render/layer[@key='{BAL}']");assert n.get('disabled')==n.get('layersDisabled')=='true';n.set('image',name);n.find('nativeSize').set('width',str(im.width));update_page(doc,R)
 out=xml.serialize(doc).encode();oldrender=before[before.rfind(b'<render'):before.rfind(b'</render>')];originals={ET.fromstring(m.group()).get('key'):m.group() for m in re.finditer(LAYER,oldrender,re.S)}
 start=out.rfind(b'<render');end=out.rfind(b'</render>');part=re.sub(LAYER,lambda m:m.group() if ET.fromstring(m.group()).get('key')==BAL else originals[ET.fromstring(m.group()).get('key')],out[start:end],flags=re.S);out=out[:start]+part+out[end:]
 windows={ET.fromstring(m.group()).get('id'):m.group() for m in re.finditer(WINDOW,before,re.S)};out=re.sub(WINDOW,lambda m:windows[ET.fromstring(m.group()).get('id')],out,flags=re.S)
 assert delta(page_proof(R,P,before)[0],page_proof(R,P,out)[0]) is None;save_page(R,P,out,before=before);return out
out=transact(update);doc=xml.parse(out)
for n in doc.findall('render/layer'):
 if n.get('window')==WID and not n.get('image','').startswith('04_objects/frames/'):
  value='false' if n.get('key') in (ART,BAL,TTF) else 'true';n.set('disabled',value);n.set('layersDisabled',value)
virtual=xml.serialize(doc).encode();validate_page_change(R,P,virtual,before=out);proof=page_proof(R,P,virtual)[0];proof.crop((66,75,1682,820)).save(E/'P9W1-fresh-shared-guitar-proposal02.png');js(A/'draft-quality.json',audit_page(R,P,documents={P:virtual}));print('TAIL02_PREVIEW_READY')
