from pathlib import Path
import copy,json
from render import xml,creation
from render.edit import render_signature,save_page
from orchestrator.planning import locked
from orchestrator.creation_migration import entity,compact
root=Path.cwd();records=[]
with locked(root):
 for p in (root/'02_pages').glob('page*.xml'):
  before=p.read_bytes();doc=xml.parse(before);signature=render_signature(doc);changed=0
  for n in doc.findall('render/layer'):
   v=creation.read(n);source=n.get('image','');label=n.get('label','')
   if 'paper-white.png' in source or any(t in label.lower() for t in ('tón papíru','geometrická bílá','bílá podmalba','bílý podklad','bílá krycí')):
    v['kind']='layout';v['draft']=compact('Sazební plocha: '+label+'.')
    for e in v['storyboard']['entities']:e['kind']='layout';e['pose']='none'
    creation.write(n,v);changed+=1
   if n.get('key') in ('P9W3-approved-waist-detail-native01','P10W3-Petra-author-selected-Foglar-ink01'):
    window=doc.find(f"windows/window[@id='{n.get('window')}']");whole=creation.read(window)
    names=['daniel','nurse'] if n.get('window')=='P10W5' else ['daniel','petra']
    v['kind']='group';v['subject']='-'.join(names);v['draft']=whole['draft']
    v['storyboard']=copy.deepcopy(whole['storyboard']);v['storyboard']['entities']=[e for e in v['storyboard']['entities'] if e['id'] in names]
    creation.write(n,v);changed+=1
  if changed:
   after=xml.serialize_preserving_snapshots(doc,before).encode();assert render_signature(xml.parse(after))==signature
   save_page(root,p,after,before=before)
  records.append({'page':p.name,'metadata_refined':changed,'painted_structure_exact':True,'snapshots_raw_exact':True})
(root/'00_draft/archive/Creation-blueprints-2026-12-17/final-refinement.json').write_text(json.dumps(records,indent=2)+'\n')
print('Refined layout and two known joined groups; art unchanged.')
