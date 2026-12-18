"""Prepare one fresh P9W1 proposal without changing live artwork."""
from pathlib import Path
import collections,copy,hashlib,io,json,math,re,time
import xml.etree.ElementTree as ET
from PIL import Image,ImageChops,ImageDraw
from render import xml,text
from render.assets import resolve
from render.edit import save_page,validate_page_change
from render.resolution import _store_digest,audit_page
from render.quality import update_page
from render.coverage import audit_frames
from orchestrator.planning import locked,ResourceConflict
from orchestrator.asset_storage import publish
from orchestrator.proof_cache import page_proof

R=Path.cwd();TASK='P9W1-fresh-campfire-2026-12-08';A=R/'00_draft/archive'/TASK;E=R/'exports'/TASK;C=R/'cache/codex'/TASK
P=R/'02_pages/page9.xml';WID='P9W1';q=json.loads((A/'request01.json').read_text())
ART='P9W1-fresh-shared-guitar-whole01';BAL='P9W1-fresh-shared-guitar-balloon01';TTF='P9W1-fresh-shared-guitar-dialogue01'
BALNAME='04_objects/bublina/foglar/P9W1-fresh-shared-guitar-balloon-LOCAL01.png'
SNAP=rb'<snapshot\b[^>]*?/>|<snapshot\b[^>]*>.*?</snapshot>';LAYER=rb'<layer\b[^>]*?/>|<layer\b[^>]*>.*?</layer>';WINDOW=rb'<window\b[^>]*>.*?</window>'
def sha(b):return hashlib.sha256(b).hexdigest()
def js(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def delta(a,b):return ImageChops.difference(a.convert('RGBA'),b.convert('RGBA')).getbbox(alpha_only=False)
def transact(fn):
 for attempt in range(120):
  try:
   with locked(R):return fn()
  except ResourceConflict as ex:
   if ex.code!='planning_busy' or attempt==119:raise
   time.sleep(1)

# Native600PPI procedural shape, not an edit of old artwork or a MODEL input.
ox,oy=176,90;im=Image.new('RGBA',(760,296))
def pos(x,y):return ((x-ox)*2,(y-oy)*2)
def ell(angle):return (330+150*math.cos(math.radians(angle)),117+23*math.sin(math.radians(angle)))
def cubic(a,b,c,d):
 return [tuple((1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*c[k]+t**3*d[k] for k in (0,1)) for t in (i/100 for i in range(101))]
points=cubic(ell(5),(509,139),(537,184),(507,232))+cubic((507,232),(521,189),(490,146),ell(25))+[ell(a) for a in range(26,366)]
points=[pos(*point) for point in points];draw=ImageDraw.Draw(im);draw.polygon(points,fill='white');draw.line(points+[points[0]],fill='black',width=2,joint='curve')
b=io.BytesIO();im.save(b,format='PNG');transact(lambda:publish(R,BALNAME,b.getvalue()))
js(A/'balloon-creation01.json',dict(operation='LOCAL newly authored continuous ellipse/tail, native600PPI purewhite-alpha, no prior PNG pixels or model call',output=BALNAME,sha256=sha(b.getvalue()),native_size=list(im.size),page_origin=[ox,oy],scale=.5,ellipse=[180,94,480,140],tip=[507,232],outline_native_px=2,tail_cubics=[[*ell(5),509,139,537,184,507,232],[507,232,521,189,490,146,*ell(25)]],actual_model_calls=0))
_store_digest(R,sha(b.getvalue()),dict(path=BALNAME,output_px=list(im.size),samples_per_output_pixel=[1,1],operation='observed',evidence=str((A/'balloon-creation01.json').relative_to(R))))

old=xml.parse(P.read_bytes());original_ttf=old.find("render/layer[@key='P9W1-bubble-spike-text']");spec=original_ttf.find('text');assert spec.text=='Zkus to se mnou.'
glyph=text.rasterize(text.validate(spec.text,font=spec.get('font'),font_size=int(spec.get('fontSize')),fill=spec.get('fill'),align=spec.get('align'),line_spacing=int(spec.get('lineSpacing'))))
tx=330-glyph.width/4;ty=117-glyph.height/4
gm=Image.new('L',im.size);gm.paste(glyph.getchannel('A'),(round((tx-ox)*2),round((ty-oy)*2)))
safe=im.getchannel('A').point(lambda v:255 if v>=250 else 0)
assert ImageChops.subtract(gm,safe).getbbox() is None
js(A/'lettering-placement01.json',dict(original_key=original_ttf.get('key'),new_key=TTF,words=spec.text,font_attributes=spec.attrib,source_TTF_RGBA_unchanged=True,scale=.5,page_xy=[tx,ty],glyphfit='PASS',shape=BALNAME,actual_model_calls=0))

description='''Navazující společná hra u stejného nočního táboráku jako P8W4. Jedna NOVÁ celá společná kresba sedmi osmnáctiletých dospělých z původních vlastních kánonů, nikoli ze staré maskované kompozice. Na levém kmeni Spike vlevo, Daniel15 hned vpravo; na pravém kmeni Petra03 vlevo a Adéla11 vpravo. Samostatná dívka vzadu se svým krátkým tmavým mikádem, tmavým tričkem a volnou sukní; dva anonymní mužští posluchači rámují bližší kraje.
Spike s vlastní současnou kratší kudrnatou hlavou04 a atletickým tělem03 je bez košile, ve světlých kraťasech a plátěnkách. Mluví k Danielovi: „Zkus to se mnou.“ Jedna kytara leží na jeho vlastních stehnech; vlastní holá pravá ruka hraje u otvoru, vlastní holá levá podpírá krk blízko korpusu a nemačká akord. Danielova zdravá anatomicky LEVÁ ruka v dlouhém kostkovaném rukávu a manžetě hraje dále na pražcích; poraněná pravá paže a pravá ruka odpočívají na jeho vlastním klíně. Přesně tři správně vlastněné ruce u jediného nástroje. Daniel má vlastní hranaté brýle, volnou tmavou ofinu a štíhlou dospělou postavu15, zapnutou vypůjčenou Spikovu velkou černobílou kostkovanou dvoukapsovou košili, tmavé kraťasy, bosé nohy a drobné suché pravostranné oděrky.
Petra má vlastní světlý nízký culík, bílou dvoukapsovou košili, šátek, pásek a celou tmavou áčkovou sukni, bílé plátěnky; žádný ručník ani kraťasy místo sukně. Adéla má vlastní tmavý nízký culík a plnější nohy11, bílou dvoukapsovou košili, šátek, pásek, noční táborové tmavé kraťasy, plátěnky a tenký černý náramek na levém kotníku. Tiše poslouchají, ještě si nešeptají ani netleskají. Zadní dívka není Petra, Adéla ani zdravotnice.
Stejná hluboká černá noc, dva temné stany, les a nízké přírodní kmeny; jeden malý oheň dole uprostřed, několik širších bílých plamenů, propojené černé stíny a omezená osvětlená zem. Jedna souvislá perokresba, klidné bílé plochy a střídmá šrafura. Kresba bez bublin, text se sází odděleně přesným původním editovatelným písmem; rám a jediný papírový filtr patří stránce.
Nové generaci přikládej jen původní vlastní Daniel15, Spike03+téhož vlastní hlavu04, Petra03, Adéla11, nový vlastní kánon zadní dívky a novou abstraktní geometrii se skutečným nefigurálním vzorkem pera. Žádné obrazové vstupy staré celé P9W1 ani P8W4, žádné lokální ořezy postav nebo přelepené hlavy.'''

def stable(doc,before,extra):
 out=xml.serialize(doc).encode();groups={}
 for m in re.finditer(SNAP,before,re.S):
  n=ET.fromstring(m.group());groups.setdefault((n.get('source'),n.get('sha256')),[]).append(m.group())
 def restore(m):
  n=ET.fromstring(m.group());k=n.get('source'),n.get('sha256');return groups[k].pop(0) if groups.get(k) else m.group()
 out=re.sub(SNAP,restore,out,flags=re.S)
 original_render=before[before.rfind(b'<render'):before.rfind(b'</render>')];originals={ET.fromstring(m.group()).get('key'):m.group() for m in re.finditer(LAYER,original_render,re.S)}
 start=out.rfind(b'<render');end=out.rfind(b'</render>');part=re.sub(LAYER,lambda m:m.group() if ET.fromstring(m.group()).get('key') in extra else originals[ET.fromstring(m.group()).get('key')],out[start:end],flags=re.S);out=out[:start]+part+out[end:]
 windows={ET.fromstring(m.group()).get('id'):m.group() for m in re.finditer(WINDOW,before,re.S)}
 return re.sub(WINDOW,lambda m:m.group() if ET.fromstring(m.group()).get('id')==WID else windows[ET.fromstring(m.group()).get('id')],out,flags=re.S)
def build(before):
 doc=xml.parse(before);w=doc.find(f"windows/window[@id='{WID}']");w.find('description').text=description;scene=w.find('scene');sources={'daniel':'04_objects/daniel/foglar/Daniel14-slightly-fuller-thighs-avatar-proposal15.png','spike':'04_objects/spike/foglar/spike-avatar-check-stubble-03.png','petra':'04_objects/petra/foglar/petra-avatar-pioneer-short-skirt-03.png','adela':'04_objects/adela/foglar/adela-avatar-fuller-leg-contours-hatching-11.png','camp-girl':'04_objects/camp-girl/foglar/camp-girl-canon-white-LOCAL02.png'}
 for objid,name in sources.items():
  n=scene.find(f"object[@id='{objid}']")
  if n is None:n=ET.SubElement(scene,'object',id=objid,type='character')
  n.set('source','/my-red-star/'+name)
 for objid in ('camp-listener-left','camp-listener-right'):
  if scene.find(f"object[@id='{objid}']") is None:ET.SubElement(scene,'object',id=objid,type='character')
 comp=w.find('generation/composition')
 for n in list(comp.findall('reference')):comp.remove(n)
 for ref in q['inputs']:ET.SubElement(comp,'reference',source='/my-red-star/'+ref['path'])
 ren=doc.find('render');geo=w.find('geometry');x,y=[float(geo.find('position').get(k)) for k in ('x','y')];ww,hh=[float(geo.find('size').get(k)) for k in ('width','height')];size=Image.open(resolve(R,q['white'])).size;s=max(ww/size[0],hh/size[1])
 assert ren.find(f"layer[@key='{ART}']") is None
 n=ET.Element('layer',key=ART,id=ART,window=WID,image=q['white'],x=str(x+(ww-size[0]*s)/2),y=str(y+(hh-size[1]*s)/2),scale=str(s),anchor='top_left',kind='panel',disabled='true',layersDisabled='true',label='Nová celá kresba — společná hra z původních kánonů');ET.SubElement(n,'nativeSize',width=str(size[0]),height=str(size[1]));n.append(copy.deepcopy(geo.find('clip')));frame=next(n for n in ren if n.get('window')==WID and n.get('image','').startswith('04_objects/frames/'));ren.insert(list(ren).index(frame),n)
 n=ET.SubElement(ren,'layer',key=BAL,id=BAL,window=WID,image=BALNAME,x=str(ox),y=str(oy),scale='.5',anchor='top_left',kind='object',group='lettering',disabled='true',layersDisabled='true',label='Návrh — kompaktní bublina pro novou celou kresbu');ET.SubElement(n,'nativeSize',width=str(im.width),height=str(im.height));n.append(copy.deepcopy(geo.find('clip')))
 n=copy.deepcopy(doc.find("render/layer[@key='P9W1-bubble-spike-text']"));n.set('key',TTF);n.set('id',TTF);n.set('x',str(tx));n.set('y',str(ty));n.set('disabled','true');n.set('layersDisabled','true');n.set('label','Návrh — původní editovatelná replika, stejné písmo');ren.append(n)
 # The one shared paper is last, so new lettering receives it once.
 paper=next(n for n in ren if n.get('image','').endswith('/paper-warm.png'));ren.remove(paper);ren.append(paper)
 for kind in ('raw','white'):
  name=q[kind];snap=ET.SubElement(comp,'snapshot',source='/my-red-star/'+name,sha256=sha(resolve(R,name).read_bytes()))
  if kind=='white':snap.set('derivedFrom','/my-red-star/'+q['raw'])
  snap.append(copy.deepcopy(geo));ET.SubElement(snap,'description').text=(R/q['prompt']).read_text().rstrip() if kind=='raw' else 'LOCAL once-only96/240 of ONE whole native fresh MODEL scene, not a cutout assembly; same native grid/alpha/dark support. '+str((A/'white-creation02.json').relative_to(R));ss=ET.SubElement(snap,'scene')
  for i,ref in enumerate(q['inputs'] if kind=='raw' else [dict(path=q['raw'])]):ET.SubElement(ss,'object',id='actual-input-'+str(i+1),type='reference',source='/my-red-star/'+ref['path'])
  ET.SubElement(snap,'generation',output='/my-red-star/'+name)
 update_page(doc,R);return stable(doc,before,{ART,BAL,TTF})
def draft(data):
 doc=xml.parse(data)
 for n in doc.findall('render/layer'):
  if n.get('window')==WID and not n.get('image','').startswith('04_objects/frames/'):
   value='false' if n.get('key') in (ART,BAL,TTF) else 'true';n.set('disabled',value);n.set('layersDisabled',value)
 return xml.serialize(doc).encode()
before=P.read_bytes();proposed=build(before);virtual=draft(proposed);validate_page_change(R,P,proposed,before=before);validate_page_change(R,P,virtual,before=before)
proof=page_proof(R,P,virtual)[0];proof.crop((66,75,1682,820)).save(E/'P9W1-fresh-shared-guitar-proposal01.png')
(C/'staged-page9.xml').write_bytes(proposed)
js(A/'proposal-selection-plan.json',dict(window=WID,enable_layers=[ART,BAL,TTF],source=q['white'],disable_other_window_art_and_old_lettering=True,preserve_original_frame_and_single_paper=True,dialogue='Zkus to se mnou.',activated=False))
print('STAGED_AND_PREVIEW_READY',flush=True)

def save():
 fresh=P.read_bytes();out=build(fresh);assert delta(page_proof(R,P,fresh)[0],page_proof(R,P,out)[0]) is None
 save_page(R,P,out,before=fresh);(A/'before-publication-page9.xml').write_bytes(fresh)
 js(A/'publication.json',dict(operation='ONE whole fresh scene plus procedural balloon and clone of original editable TTF OFF BOTH; live future sources updated to original own canons; old live fullRGBA retained',page_sha256=sha(out),activated=False,new_actual_snapshots=2,new_render_nodes=3))
 return out
out=transact(save);quality=audit_page(R,P,documents={P:draft(out)});assert quality['print_quality_pass'];assert not audit_frames(R,P,documents={P:draft(out)},required_windows=(WID,));js(A/'draft-quality.json',quality)
print('PUBLISHED_OFF_BOTH_QUALITY_PASS',flush=True)
