"""Prepare fresh P9W2 whole art and two editable dialogue pairs OFF BOTH."""
from pathlib import Path
import collections,copy,hashlib,io,json,math,re,time,xml.etree.ElementTree as ET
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

R=Path.cwd();TASK='P9W2-fresh-campfire-2026-12-08';A=R/'00_draft/archive'/TASK;E=R/'exports'/TASK;C=R/'cache/codex'/TASK;P=R/'02_pages/page9.xml';WID='P9W2'
q=json.loads((A/'request01.json').read_text());ART='P9W2-fresh-close-guitar-whole01'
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
def cubic(a,b,c,d):return [tuple((1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*c[k]+t**3*d[k] for k in (0,1)) for t in (i/100 for i in range(101))]

plans=[dict(speaker='petra',center=[629,922],radii=[70,31],origin=[538,886],tip=[545,1080],outer=[[565,970],[548,1000]],inner=[[541,1000],[555,965]]),dict(speaker='adela',center=[775,922],radii=[59,31],origin=[676,886],tip=[684,1080],outer=[[710,970],[684,1000]],inner=[[678,1000],[699,965]])]
current=xml.parse(P.read_bytes())
for plan in plans:
 speaker=plan['speaker'];cx,cy=plan['center'];rx,ry=plan['radii'];ox,oy=plan['origin'];im=Image.new('RGBA',(336,404))
 def ell(a):return (cx+rx*math.cos(math.radians(a)),cy+ry*math.sin(math.radians(a)))
 segments=[(ell(135),*plan['outer'],plan['tip']),(plan['tip'],*plan['inner'],ell(155))]
 points=[((x-ox)*2,(y-oy)*2) for seg in segments for x,y in cubic(*seg)]+[((ell(a)[0]-ox)*2,(ell(a)[1]-oy)*2) for a in range(156,496)]
 draw=ImageDraw.Draw(im);draw.polygon(points,fill='white');draw.line(points+[points[0]],fill='black',width=2,joint='curve');b=io.BytesIO();im.save(b,format='PNG');name=f'04_objects/bublina/foglar/P9W2-fresh-close-guitar-{speaker}-balloon-LOCAL01.png';transact(lambda:publish(R,name,b.getvalue()))
 record=dict(operation='LOCAL newly authored continuous ellipse/tail toward own speaker head via empty space, native600PPI purewhite-alpha; no actor image edit or prior PNG pixels',output=name,sha256=sha(b.getvalue()),native_size=list(im.size),page_origin=plan['origin'],scale=.5,ellipse_center=plan['center'],ellipse_radii=plan['radii'],tip=plan['tip'],outline_native_px=2,tail_cubics=segments,actual_model_calls=0,precise_lip_tip_registration_claimed=False)
 filename=f'balloon-{speaker}-creation01.json';js(A/filename,record);_store_digest(R,record['sha256'],dict(path=name,output_px=list(im.size),samples_per_output_pixel=[1,1],operation='observed',evidence=str((A/filename).relative_to(R))))
 original=current.find(f"render/layer[@key='P9W2-bubble-{speaker}-text']");spec=original.find('text');glyph=text.rasterize(text.validate(spec.text,font=spec.get('font'),font_size=int(spec.get('fontSize')),fill=spec.get('fill'),align=spec.get('align'),line_spacing=int(spec.get('lineSpacing'))));tx=cx-glyph.width/4;ty=cy-glyph.height/4;mask=Image.new('L',im.size);mask.paste(glyph.getchannel('A'),(round((tx-ox)*2),round((ty-oy)*2)));assert ImageChops.subtract(mask,im.getchannel('A').point(lambda v:255 if v>=250 else 0)).getbbox() is None
 plan.update(image=name,native_size=list(im.size),balloon_key=f'P9W2-fresh-close-guitar-{speaker}-balloon01',ttf_key=f'P9W2-fresh-close-guitar-{speaker}-dialogue01',ttf_xy=[tx,ty],words=spec.text,font_attributes=spec.attrib,glyphfit='PASS')
js(A/'lettering-placement01.json',dict(plans=plans,original_TTF_words_font_scale_exact=True,actual_model_calls=0))
ACTIVE={ART}|{p[k] for p in plans for k in ('balloon_key','ttf_key')}
description='''Bližší šikmý pohled od Spikeovy strany podél jediné kytary navazuje na schválenou P9W1 a táborák P8W4. Jedna NOVÁ společná perokresba z původních vlastních kánonů, žádná stará skládaná kompozice jako obrazový vstup. V užším rámu je pět viditelných osmnáctiletých dospělých; dva krajní mužští posluchači z celého kruhu jsou přirozeně mimo výřez kamery.
Spike zůstává na levém kmeni vlevo od Daniela, jeho vlastní kratší kudrnatá hlava04 a holý trup jsou blízko levého rámu částečně oříznuté. Vlastní barevně světlé kraťasy, plátěnky a atletické tělo03. Korpus jediné kytary leží stále na jeho stehnech. Jeho holá pravá ruka nechává doznít strunu u otvoru; holá levá podpírá krk blízko paty a nemačká akord. Daniel15 vlastní zdravou anatomicky LEVOU rukou v dlouhém kostkovaném rukávu a manžetě zahraje jistou krátkou frázi dále na pražcích. Pravá poraněná paže a celá pravá ruka zůstávají nízko na vlastním klíně. Přesně tři správně vlastněné ruce u nástroje; čtvrtá Danielova mimo něj. Daniel sleduje prsty přes vlastní tlusté hranaté brýle, má volnou tmavou ofinu, štíhlou dospělou postavu15, zapnutou vypůjčenou Spikovu velkou černobílou kostkovanou dvoukapsovou košili s dlouhými rukávy, tmavé kraťasy, bosé nohy a drobné suché pravostranné oděrky.
Petra03 a Adéla11 zůstávají za linií hmatníku na pravém kmeni ve stejném pořadí: Petra vlevo, Adéla vpravo. Petra s vlastním světlým nízkým culíkem, bílou dvoukapsovou košilí, šátkem, páskem, celou tmavou áčkovou sukní a bílými plátěnkami překvapeně reaguje „No teda!“. Adéla s vlastním tmavým nízkým culíkem, plnějšími nohami11, košilí/šátkem/páskem, nočními táborovými tmavými kraťasy, plátěnkami a tenkým černým náramkem na levém kotníku řekne „Ještě!“ a drobným vlastním gestem povzbudí. Obě mají mírně otevřená mluvící ústa. Žádný ručník ani kraťasy místo Petřiny sukně. Mezi Danielem a Petrou ve větší hloubce sedí stejná zadní posluchačka podle vlastního kánonu01: krátké tmavé mikádo, tmavé tričko a volná sukně, vlastní přitažená kolena. Není Petra, Adéla ani zdravotnice.
Stejná hluboká černá noc, temný les a jen hrany stanů. Tentýž malý oheň je v tomto bližším pohledu téměř za pravým/spodním rámem; pouze okraj několika širších bílých plamenů/polen/kamenů. Propojené černé stíny, klidné bílé plochy, proměnlivá perokresba a střídmá směrová šrafura. Kresba bez bublin; přesné původní repliky/fonty se sází odděleně a zůstávají editovatelné. Původní rám a jeden společný papírový filtr patří stránce.
Pro novou generaci přikládej jen původní vlastní Daniel15, Spike03+téhož vlastní hlavu04, Petra03, Adéla11, nový vlastní kánon zadní dívky a novou abstraktní geometrii se skutečným nefigurálním vzorkem pera. Žádné obrazové vstupy celé P8W4, P9W1 nebo staré ořezané P9W2; žádné výřezy postav či přelepené hlavy.'''

def stable(doc,before,extra):
 out=xml.serialize(doc).encode();groups={}
 for m in re.finditer(SNAP,before,re.S):
  n=ET.fromstring(m.group());groups.setdefault((n.get('source'),n.get('sha256')),[]).append(m.group())
 def restore(m):
  n=ET.fromstring(m.group());k=n.get('source'),n.get('sha256');return groups[k].pop(0) if groups.get(k) else m.group()
 out=re.sub(SNAP,restore,out,flags=re.S);oldrender=before[before.rfind(b'<render'):before.rfind(b'</render>')];originals={ET.fromstring(m.group()).get('key'):m.group() for m in re.finditer(LAYER,oldrender,re.S)}
 start=out.rfind(b'<render');end=out.rfind(b'</render>');part=re.sub(LAYER,lambda m:m.group() if ET.fromstring(m.group()).get('key') in extra else originals[ET.fromstring(m.group()).get('key')],out[start:end],flags=re.S);out=out[:start]+part+out[end:];windows={ET.fromstring(m.group()).get('id'):m.group() for m in re.finditer(WINDOW,before,re.S)}
 return re.sub(WINDOW,lambda m:m.group() if ET.fromstring(m.group()).get('id')==WID else windows[ET.fromstring(m.group()).get('id')],out,flags=re.S)
def build(before):
 doc=xml.parse(before);w=doc.find(f"windows/window[@id='{WID}']");w.find('description').text=description;scene=w.find('scene');sources={'daniel':'04_objects/daniel/foglar/Daniel14-slightly-fuller-thighs-avatar-proposal15.png','spike':'04_objects/spike/foglar/spike-avatar-check-stubble-03.png','petra':'04_objects/petra/foglar/petra-avatar-pioneer-short-skirt-03.png','adela':'04_objects/adela/foglar/adela-avatar-fuller-leg-contours-hatching-11.png','camp-girl':'04_objects/camp-girl/foglar/camp-girl-canon-white-LOCAL02.png'}
 for objid,name in sources.items():
  n=scene.find(f"object[@id='{objid}']")
  if n is None:n=ET.SubElement(scene,'object',id=objid,type='character')
  n.set('source','/my-red-star/'+name)
 comp=w.find('generation/composition')
 for n in list(comp.findall('reference')):comp.remove(n)
 for ref in q['inputs']:ET.SubElement(comp,'reference',source='/my-red-star/'+ref['path'])
 ren=doc.find('render');assert ren.find(f"layer[@key='{ART}']") is None;geo=w.find('geometry');x,y=[float(geo.find('position').get(k)) for k in ('x','y')];ww,hh=[float(geo.find('size').get(k)) for k in ('width','height')];size=Image.open(resolve(R,q['white'])).size;s=max(ww/size[0],hh/size[1])
 n=ET.Element('layer',key=ART,id=ART,window=WID,image=q['white'],x=str(x+(ww-size[0]*s)/2),y=str(y+(hh-size[1]*s)/2),scale=str(s),anchor='top_left',kind='panel',disabled='true',layersDisabled='true',label='Nová celá kresba — bližší společná hra z původních kánonů');ET.SubElement(n,'nativeSize',width=str(size[0]),height=str(size[1]));n.append(copy.deepcopy(geo.find('clip')));frame=next(n for n in ren if n.get('window')==WID and n.get('image','').startswith('04_objects/frames/'));ren.insert(list(ren).index(frame),n)
 for plan in plans:
  ox,oy=plan['origin'];n=ET.SubElement(ren,'layer',key=plan['balloon_key'],id=plan['balloon_key'],window=WID,image=plan['image'],x=str(ox),y=str(oy),scale='.5',anchor='top_left',kind='object',group='lettering',disabled='true',layersDisabled='true',label='Návrh — souvislá bublina pro novou celou kresbu');ET.SubElement(n,'nativeSize',width=str(plan['native_size'][0]),height=str(plan['native_size'][1]));n.append(copy.deepcopy(geo.find('clip')))
  n=copy.deepcopy(doc.find(f"render/layer[@key='P9W2-bubble-{plan['speaker']}-text']"));n.set('key',plan['ttf_key']);n.set('id',plan['ttf_key']);n.set('x',str(plan['ttf_xy'][0]));n.set('y',str(plan['ttf_xy'][1]));n.set('disabled','true');n.set('layersDisabled','true');n.set('label','Návrh — původní editovatelná replika, stejné písmo');ren.append(n)
 paper=next(n for n in ren if n.get('image','').endswith('/paper-warm.png'));ren.remove(paper);ren.append(paper)
 for kind in ('raw','white'):
  name=q[kind];snap=ET.SubElement(comp,'snapshot',source='/my-red-star/'+name,sha256=sha(resolve(R,name).read_bytes()))
  if kind=='white':snap.set('derivedFrom','/my-red-star/'+q['raw'])
  snap.append(copy.deepcopy(geo));ET.SubElement(snap,'description').text=(R/q['prompt']).read_text().rstrip() if kind=='raw' else 'LOCAL once-only96/240 of ONE whole native fresh MODEL scene, not a cutout assembly; same native grid/alpha/dark support. '+str((A/'white-creation02.json').relative_to(R));ss=ET.SubElement(snap,'scene')
  for i,ref in enumerate(q['inputs'] if kind=='raw' else [dict(path=q['raw'])]):ET.SubElement(ss,'object',id='actual-input-'+str(i+1),type='reference',source='/my-red-star/'+ref['path'])
  ET.SubElement(snap,'generation',output='/my-red-star/'+name)
 update_page(doc,R);return stable(doc,before,ACTIVE)
def draft(data):
 doc=xml.parse(data)
 for n in doc.findall('render/layer'):
  if n.get('window')==WID and not n.get('image','').startswith('04_objects/frames/'):
   value='false' if n.get('key') in ACTIVE else 'true';n.set('disabled',value);n.set('layersDisabled',value)
 return xml.serialize(doc).encode()
before=P.read_bytes();proposed=build(before);virtual=draft(proposed);validate_page_change(R,P,proposed,before=before);validate_page_change(R,P,virtual,before=before);proof=page_proof(R,P,virtual)[0];proof.crop((66,855,856,1600)).save(E/'P9W2-fresh-close-guitar-proposal01.png')
js(A/'proposal-selection-plan.json',dict(window=WID,enable_layers=sorted(ACTIVE),source=q['white'],disable_other_window_art_and_old_lettering=True,preserve_original_frame_and_single_paper=True,dialogues=q['dialogues'],shared_lettering_remove_layersDisabled_on_activation=[p[k] for p in plans for k in ('balloon_key','ttf_key')],activated=False))
print('STAGED_AND_PREVIEW_READY',flush=True)
def save():
 fresh=P.read_bytes();out=build(fresh);assert delta(page_proof(R,P,fresh)[0],page_proof(R,P,out)[0]) is None;save_page(R,P,out,before=fresh);(A/'before-publication-page9.xml').write_bytes(fresh);js(A/'publication.json',dict(operation='ONE whole fresh scene plus TWO procedural balloons and TWO clones of original editable TTFs OFF BOTH; future sources updated to original own canons; old live fullRGBA retained',page_sha256=sha(out),activated=False,new_actual_snapshots=2,new_render_nodes=5));return out
out=transact(save);quality=audit_page(R,P,documents={P:draft(out)});assert quality['print_quality_pass'];assert not audit_frames(R,P,documents={P:draft(out)},required_windows=(WID,));js(A/'draft-quality.json',quality);print('PUBLISHED_OFF_BOTH_QUALITY_PASS',flush=True)
