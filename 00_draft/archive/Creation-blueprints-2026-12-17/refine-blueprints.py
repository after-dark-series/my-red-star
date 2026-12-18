from pathlib import Path
import copy,json,re,xml.etree.ElementTree as ET
from render import xml,creation
from render.edit import render_signature,save_page
from orchestrator import planning
from orchestrator.creation_migration import entity,recipe,compact,slug,TASK
from orchestrator.creation_inputs import policy
root=Path.cwd();known=policy(root)['avatars'];archive=root/'00_draft/archive'/TASK;records=[]
character_subjects=set(known)|{'vedouci','hospodsky','majitelka','mistni-zena','místní-žena','woman','owner','worker-left','worker-right','brigadnik-left','brigadnik-right'}
# Correct concise per-person briefs for the current medical progression.
medical={
'P9W1':'Daniel vpravo sedí bez košile v tmavých kraťasech, pásku a obou plátěnkách. Pravá poraněná paže vede přes hruď, pravá dlaň pod levým klíčkem. Čistá levá paže dozadu, levá dlaň na sedátku. Dvě celé vlastní paže a ruce. Staré suché oděrky pouze vpravo.',
'P9W2':'Daniel vpravo sedí bez košile v tmavých kraťasech s páskem a obou plátěnkách. Poraněná pravá paže přes hruď, pravá dlaň pod levým klíčkem. Čistá levá paže dozadu, levá dlaň na sedátku. Obě vlastní ruce anatomicky propojené. Staré pravé oděrky, levá strana čistá.',
'P9W3':'Daniel vpravo sedí bez košile v tmavých kraťasech s páskem. Pravá noha zvednutá a bosá, levá stále v plátěnce. Pravá paže přes hruď, pravá dlaň pod levým klíčkem; čistá levá dlaň opírá sedátko. Staré suché oděrky pouze vpravo. Sejmutá pravá bota patří Petře, není v Danielově vrstvě.',
'P9W4':'Daniel vpravo stojí bosý bez košile v neprůhledných bílých slipech; jen malé roztržení na pravém vnějším boku, střed zakrytý. Pravá poraněná paže přes hruď, pravá dlaň pod levým klíčkem. Čistá levá paže volně visí s prázdnou dlaní. Staré oděrky pouze vpravo. Tmavé kraťasy drží pouze zdravotnice.',
'P9W5':'Daniel vpravo stojí bosý bez košile v neprůhledných bílých slipech s malým pravým vnějším roztržením; střed zakrytý. Pravá poraněná paže přes hruď, pravá dlaň pod levým klíčkem; čistá levá paže visí s prázdnou dlaní. Dvě vlastní úplné paže a ruce, staré suché odřeniny pouze vpravo.',
'P8W5':'Daniel sedí bez košile v tmavých kraťasech, s oběma vlastníma plátěnkama. Levá dlaň podpírá pravý loket. Pravé předloktí vede šikmo přes klín za levou paží, pravá dlaň spočívá na čistém levém stehně (vpravo na obraze). Dvě vlastní celé paže a ruce, staré oděrky pouze vpravo.',
}
with planning.locked(root):
 for path in (root/'02_pages').glob('page*.xml'):
  before=path.read_bytes();doc=xml.parse(before);old=render_signature(doc);windows={w.get('id'):w for w in doc.findall('windows/window')};layers=doc.findall('render/layer')
  for n in layers:
   v=creation.read(n)
   if v is None:continue
   image=n.get('image','');subject=v['subject'];window=n.get('window')
   if 'chest-hair' in image:
    if image.startswith('04_objects/daniel/'):
     v['kind']='character';v['draft']=medical.get(window,compact('Daniel: '+n.get('label','samostatná postava')+'.'))
     for e in v['storyboard']['entities']:e['kind']='character'
    elif image.startswith('03_composition/'):
     v['kind']='composition';v['draft']=creation.read(windows[window])['draft']
   if subject in ('bublina','bubliny','paper','frames') or any(t in image.lower() for t in ('hairs-root','dense-irregular','silhouette')):
    v['kind']='layout';v['draft']=compact('Sazební nebo pomocná vrstva: '+n.get('label',n.get('id',''))+'.')
    for e in v['storyboard']['entities']:e['kind']='layout';e['pose']='none'
   elif v['kind']=='character' and subject=='daniel' and window in medical:
    v['draft']=medical[window]
    for e in v['storyboard']['entities']:e['pose']='seated' if window in ('P8W5','P9W1','P9W2','P9W3') else 'arms-crossed'
   creation.write(n,v)
  for identifier,w in windows.items():
   value=creation.read(w);board=value['storyboard'];bw,bh=board['width'],board['height']
   # Scene membership, not incidental mention in dialogue/history, determines depicted people.
   intended=[]
   for obj in w.findall('scene/object'):
    oid=obj.get('id','').lower();src=obj.get('source','');parts=Path(src.removeprefix('/my-red-star/')).parts
    if obj.get('disabled')=='true' or any(t in oid for t in ('reference','dense-irregular','hairs-root','root02')):continue
    name=next((k for k in character_subjects if oid==k or re.search(r'(?:^|-)'+re.escape(k)+r'(?:-|$)',oid)),None)
    if name is None and len(parts)>2 and parts[0]=='04_objects' and parts[1] in character_subjects:name=parts[1]
    if name and name not in intended:intended.append(name)
   # Known current joined crop: preserve its two actual people, never pretend it is independent.
   if identifier=='P10W5':intended=['daniel','nurse','petra']
   if identifier=='P9W3':intended=['petra','daniel']
   if identifier=='P12W4':intended=['daniel','spike','petra']
   entities=[e for e in board['entities'] if e['kind'] not in ('character','layout') and e['id'] not in ('bublina','bubliny')]
   entities=[e for e in entities if e['id'] not in character_subjects]
   existing={e['id']:e for e in board['entities'] if e['kind']=='character'}
   for i,name in enumerate(intended):
    if name in existing:entities.append(existing[name]);continue
    # A missing separate placement has only a coarse layout, explicitly derived.
    box=(bw*(.05+.85*i/max(1,len(intended))),bh*.12,bw*min(.3,.85/max(1,len(intended))),bh*.8)
    entities.append(entity(name,'character',bw,bh,value['draft'],box))
   # Prop entities never include lettering. An empty environment remains its own unit.
   board['entities']=entities or [entity('environment','background',bw,bh)]
   creation.write(w,value)
   for n in layers:
    if n.get('window')==identifier and creation.read(n)['kind']=='composition':
     v=creation.read(n);v['storyboard']=copy.deepcopy(board);creation.write(n,v)
  proposed=xml.serialize_preserving_snapshots(doc,before).encode();assert render_signature(xml.parse(proposed))==old
  if proposed!=before:save_page(root,path,proposed,before=before)
  records.append({'page':path.name,'painted_structure_exact':True,'snapshots_raw_exact':True})
(archive/'refinement.json').write_text(json.dumps(records,indent=2)+'\n')
print('Refined',len(records),'pages')
