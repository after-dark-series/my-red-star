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

def stable(doc,before,extra):
 out=xml.serialize(doc).encode();groups={}
 for m in re.finditer(SNAP,before,re.S):
  n=ET.fromstring(m.group());groups.setdefault((n.get('source'),n.get('sha256')),[]).append(m.group())
 def restore(m):
  n=ET.fromstring(m.group());k=n.get('source'),n.get('sha256');return groups[k].pop(0) if groups.get(k) else m.group()
 out=re.sub(SNAP,restore,out,flags=re.S);oldrender=before[before.rfind(b'<render'):before.rfind(b'</render>')];originals={ET.fromstring(m.group()).get('key'):m.group() for m in re.finditer(LAYER,oldrender,re.S)}
 start=out.rfind(b'<render');end=out.rfind(b'</render>');part=re.sub(LAYER,lambda m:m.group() if ET.fromstring(m.group()).get('key') in extra else originals[ET.fromstring(m.group()).get('key')],out[start:end],flags=re.S);out=out[:start]+part+out[end:];windows={ET.fromstring(m.group()).get('id'):m.group() for m in re.finditer(WINDOW,before,re.S)}
 return re.sub(WINDOW,lambda m:m.group() if ET.fromstring(m.group()).get('id')==WID else windows[ET.fromstring(m.group()).get('id')],out,flags=re.S)

q=json.loads((A/'request03.json').read_text());ART='P9W2-fresh-canon-faces-whole03';BAD='P9W2-fresh-close-guitar-whole01';plans=json.loads((A/'lettering-placement01.json').read_text())['plans'];ACTIVE={ART}|{p[k] for p in plans for k in ('balloon_key','ttf_key')}
def build(before):
 doc=xml.parse(before);w=doc.find("windows/window[@id='P9W2']");comp=w.find('generation/composition');desc=w.find('description');desc.text=desc.text.replace('его','jeho')+'\nPo autorově výhradě k podobnosti: první nový návrh nevyhovuje vlastnímu kánonu tváří. Pro aktuální nový návrh je hlavním podkladem kompaktní tabule PŮVODNÍCH vlastních tváří Daniel15/SpikeHEAD04/Petra03/Adéla11 a vlastní celá těla/oděvy. Spike má svůj tříčtvrteční přední pohled04 blízký původnímu kánonu. Daniel drží levou rukou frázi a krátce pohlédne keSpikovi; pravá zůstává na klíně. První ani druhý nový pokus není obrazovým vstupem další tvorby. Podobnost nového provedení zatím čeká na autorovo posouzení.'
 for n in list(comp.findall('reference')):comp.remove(n)
 for ref in q['inputs']:ET.SubElement(comp,'reference',source='/my-red-star/'+ref['path'])
 ren=doc.find('render');assert ren.find(f"layer[@key='{ART}']") is None;ren.find(f"layer[@key='{BAD}']").set('label','Nevyhovující první návrh — podoba neodpovídá kánonům')
 geo=w.find('geometry');x,y=[float(geo.find('position').get(k)) for k in ('x','y')];ww,hh=[float(geo.find('size').get(k)) for k in ('width','height')];size=Image.open(resolve(R,q['white'])).size;s=max(ww/size[0],hh/size[1]);n=ET.Element('layer',key=ART,id=ART,window=WID,image=q['white'],x=str(x+(ww-size[0]*s)/2),y=str(y+(hh-size[1]*s)/2),scale=str(s),anchor='top_left',kind='panel',disabled='true',layersDisabled='true',label='Nový návrh — původní vlastní tváře, Spike z pohledu04');ET.SubElement(n,'nativeSize',width=str(size[0]),height=str(size[1]));n.append(copy.deepcopy(geo.find('clip')));frame=next(n for n in ren if n.get('window')==WID and n.get('image','').startswith('04_objects/frames/'));ren.insert(list(ren).index(frame),n)
 for kind in ('raw','white'):
  name=q[kind];snap=ET.SubElement(comp,'snapshot',source='/my-red-star/'+name,sha256=sha(resolve(R,name).read_bytes()))
  if kind=='white':snap.set('derivedFrom','/my-red-star/'+q['raw'])
  snap.append(copy.deepcopy(geo));ET.SubElement(snap,'description').text=(R/q['prompt']).read_text().rstrip() if kind=='raw' else 'LOCAL once-only96/240 of final independent fresh MODEL05, same grid/alpha/dark support. '+str((A/'white-creation06.json').relative_to(R));ss=ET.SubElement(snap,'scene')
  for i,ref in enumerate(q['inputs'] if kind=='raw' else [dict(path=q['raw'])]):ET.SubElement(ss,'object',id='actual-input-'+str(i+1),type='reference',source='/my-red-star/'+ref['path'])
  ET.SubElement(snap,'generation',output='/my-red-star/'+name)
 update_page(doc,R);return stable(doc,before,{ART,BAD})
def draft(data):
 doc=xml.parse(data)
 for n in doc.findall('render/layer'):
  if n.get('window')==WID and not n.get('image','').startswith('04_objects/frames/'):
   value='false' if n.get('key') in ACTIVE else 'true';n.set('disabled',value);n.set('layersDisabled',value)
   if n.get('key') in ACTIVE and n.get('group')=='lettering':n.attrib.pop('layersDisabled')
 return xml.serialize(doc).encode()
def save():
 fresh=P.read_bytes();out=build(fresh);virtual=draft(out);validate_page_change(R,P,virtual,before=fresh);assert delta(page_proof(R,P,fresh)[0],page_proof(R,P,out)[0]) is None;save_page(R,P,out,before=fresh);(A/'before-publication02-page9.xml').write_bytes(fresh);return out
if not (A/'publication02.json').exists():
 out=transact(save);js(A/'publication02.json',dict(operation='Final independent MODEL05/white06 candidate OFF BOTH; first candidate labeled changes requested after author feedback; old live RGBA exact',page_sha256=sha(out),activated=False,new_actual_snapshots=2,new_render_nodes=1))
else:out=P.read_bytes()
virtual=draft(out);proof=page_proof(R,P,virtual)[0];proof.crop((66,855,856,1600)).save(E/'P9W2-fresh-canon-faces-proposal03.png');quality=audit_page(R,P,documents={P:virtual});assert quality['print_quality_pass'];assert not audit_frames(R,P,documents={P:virtual},required_windows=(WID,));js(A/'draft-quality.json',quality);js(A/'proposal-selection-plan.json',dict(window=WID,enable_layers=sorted(ACTIVE),source=q['white'],disable_other_window_art_and_old_lettering=True,preserve_original_frame_and_single_paper=True,dialogues=q['dialogues'],shared_lettering_remove_layersDisabled_on_activation=[p[k] for p in plans for k in ('balloon_key','ttf_key')],activated=False,preview=str((E/'P9W2-fresh-canon-faces-proposal03.png').relative_to(R))))
print('FINAL_CANON_FACE_PROPOSAL_PREPARED_OFF_BOTH',flush=True)
