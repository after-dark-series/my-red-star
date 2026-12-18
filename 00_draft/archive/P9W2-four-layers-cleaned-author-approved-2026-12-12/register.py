from pathlib import Path
import copy,gzip,hashlib,json,xml.etree.ElementTree as ET
import yaml
from PIL import Image
from render import xml,assets
from orchestrator.planning import locked
from orchestrator.asset_storage import atomic
from orchestrator.object_lineage import load_lineage
R=Path.cwd();T='P9W2-four-layers-cleaned-author-approved-2026-12-12';A=R/'00_draft/archive'/T;U='P9W2-Daniel-approved-shading-A-Python-2026-12-12';B=R/'00_draft/archive'/U;W='P9W2';APP=str((A/'approval.json').relative_to(R));LOCALAPP=str((B/'author-choice-and-local-creation.json').relative_to(R));GRAPH='04_objects/tent/lineage.xml'
sha=lambda p:hashlib.sha256(assets.resolve(R,p).read_bytes()).hexdigest()
def js(p,d):atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def rel(p):return str(Path(p).relative_to(R)) if Path(p).is_absolute() else str(p)
assert not (A/'registration.json').exists()
ap=json.loads((R/APP).read_text());la=json.loads((R/LOCALAPP).read_text());state=xml.read(R/'02_pages/page9.xml')
original_doc=xml.parse(gzip.decompress((A/'page9-before.xml.gz').read_bytes()));retired={n.get('image') for n in original_doc.findall('render/layer') if n.get('window')==W and n.get('key') in ap['retired_active_layers']}
items={}
for member,p in zip(('tent','petra','daniel','nurse'),ap['published'][:4]):
 items[member]=dict(p,layer='P9W2-approved-separated-'+('background' if member=='tent' else member)+'01')
oldD=items['daniel']['published'];newD=la['output'];ctx1=ap['context'];ctx2=json.loads((B/'activation.json').read_text())['context'];tail=ap['published'][4]['published'];body='04_objects/bublina/foglar/P9W2-nurse-speech-geometric01.png'
# Real recorded MODEL calls; do not recount any historical usage counters.
tasks=('P9W2-closed-tent-original-handoff-2026-12-12','P9W2-Petra-departs-both-garments-2026-12-12','P9W2-standing-nurse-sponge-floor-basin-2026-12-12','P9W2-four-separated-layers-2026-12-12');registry={}
for task in tasks:
 index=R/'prompts'/task/'index.json'
 for call in json.loads(index.read_text())['calls']:
  if call.get('native_output'):registry[call['native_output']]=dict(call=call,index=rel(index))
modelroots=[p['source'] for p in ap['published'][:4] if p['source'] in registry]
modelroots.append('cache/codex/P9W2-four-separated-layers-2026-12-12/P9W2-daniel-separated-native01.png');reachable={}
def walk(s):
 if s in reachable or s not in registry:return
 reachable[s]=registry[s]
 for i in registry[s]['call']['direct_inputs']:walk(i['path'])
for s in modelroots:walk(s)
assert len(reachable)==9,(len(reachable),modelroots)
ancestry=rel(A/'actual-upstream-creations.json');js(R/ancestry,reachable)
recipe_paths=[
'P9W2-Daniel-same-width-white-waist-stroke-Python-2026-12-12/cleaning-recipe02.json',
'P9W2-Daniel-waist-residual-dots-Python-2026-12-12/cleaning-recipe03.json',
'P9W2-Daniel-lower-waist-line-Python-2026-12-12/cleaning-recipe04.json',
'P9W2-Daniel-lower-waist-line-Python-2026-12-12/junction-restore-recipe04b.json',
'P9W2-Daniel-lower-waist-line-Python-2026-12-12/final-AA-cleaning-recipe04c.json',
'P9W2-Daniel-thigh-hems-Python-2026-12-12/cleaning-recipe05.json',
'P9W2-Daniel-thigh-hems-Python-2026-12-12/crease-restore-recipe05a.json',
'P9W2-Daniel-thigh-hems-Python-2026-12-12/AA-cleaning-recipe05b.json',
U+'/cleaning-recipe06d.json']
recipes=[dict(record='00_draft/archive/'+p,recipe=json.loads((R/'00_draft/archive'/p).read_text())) for p in recipe_paths]
js(A/'actual-reachable-LOCAL-cleaning.json',recipes)
# Canonical paths are byte-identical aliases of actual creation/LOCAL outputs,
# not additional MODEL calls or fictitious new image inputs.
alias={p['source']:p['published'] for p in ap['published']};alias[rel(Path(recipes[-1]['recipe']['output']))]=newD
for source,dest in alias.items():assert sha(source)==sha(dest),(source,dest)
newentries={k:{} for k in ('tent','petra','daniel','nurse','bublina')}
def add(subject,source,name,layer,provenance,active=True,approved=True,role='independent-native-layer',app=APP):
 f=assets.resolve(R,source);im=Image.open(f);entry=dict(image=source,name=name,sha256=sha(source),native_size=list(im.size),mode=im.mode,canonical=False,status='approved' if approved else 'working',content=role,referenced_in=[dict(page='02_pages/page9.xml',window=W,active=active,role=role if active else 'retained-local-history')],current_page_use=dict(page='02_pages/page9.xml',window=W,layer=layer,active=active,mode='layers',approval=app),provenance=provenance,review=dict(author_requested=True,exact_new_pixels_author_reviewed=approved,activated=active,global_master_changed=False,production_print_approved=False),author_approval=dict(status='approved-for-current-window-use' if approved else 'author-requested-active-local-correction',record=app,window=W,source_sha256=sha(source),global_canon_promoted=False,production_print_approved=False),shared_lineage=GRAPH)
 if subject in ('petra','daniel','nurse'):entry['age_years']=18
 newentries[subject][Path(source).stem]=entry;return entry
for member,p in items.items():
 if member=='daniel':continue
 call=registry[p['source']]['call'];add(member,p['published'],'P9W2 — '+{'tent':'samostatné pozadí s lavorem','petra':'Petra odchází se dvěma prázdnými kusy oděvu','nurse':'zdravotnice15 stojí s houbou'}[member],p['layer'],dict(type='MODEL builtin immutable independent native',record='00_draft/archive/P9W2-four-separated-layers-2026-12-12/creation-'+('background' if member=='tent' else member)+'01.json',original_creation_output=p['source'],prompt=call['prompt'],shared_actual_call_id='P9W2-four-separated-20261212-'+str(call['attempt']),actual_model_calls=1,actual_direct_input_uses=2,creation_counts_recorded_in_prompt_index=True,parent_images=[i['path'] for i in call['direct_inputs']],native_png_unchanged=True,activation_model_calls=0))
e=add('daniel',oldD,'P9W2 — Daniel, schválené čištění pasu a lemů LOCAL05b',items['daniel']['layer'],dict(type='LOCAL native-grid white-stroke cleaning and exact donor restorations',record=rel(A/'actual-reachable-LOCAL-cleaning.json'),cleaning_recipes=[r['record'] for r in recipes[:8]],parent_images=[rel(Path(recipes[7]['recipe']['source']))],original_MODEL_native='cache/codex/P9W2-four-separated-layers-2026-12-12/P9W2-daniel-separated-native01.png',original_creation_output=items['daniel']['source'],actual_model_calls=0,activation_model_calls=0,native_grid_alpha_exact=True),active=False)
e['page_use_history']=[dict(page='02_pages/page9.xml',window=W,layer=items['daniel']['layer'],active=True,mode='layers',approval=APP)];e['current_page_use']['superseded_by']=newD
e=add('daniel',newD,'P9W2 — Daniel, odstraněné horní dlouhé šrafy A LOCAL06d',items['daniel']['layer'],dict(type='LOCAL native-grid same-width solid white strokes',record=recipes[-1]['record'],parent_images=[oldD],effective_mask=rel(Path(recipes[-1]['recipe']['effective_mask'])),protection_mask=rel(Path(recipes[-1]['recipe']['protections'][0]['path'])),actual_model_calls=0,activation_model_calls=0,native_grid_alpha_exact=True,author_selected_target='A — horní dlouhé šrafy',B_and_rejected_triangle_preserved=True),active=True,approved=False,app=LOCALAPP)
for source,layer,current,record in ((ctx1,'P9W2-approved-four-layers-LOCAL-context01',False,A/'LOCAL-composition-recipe.json'),(ctx2,'P9W2-approved-four-layers-LOCAL-context02',True,B/'LOCAL-composition-recipe.json')):
 e=add('tent',source,'P9W2 — LOCAL rendererový kontext čtyř samostatných PNG',layer,dict(type='LOCAL exact300-grid renderer assembly, not MODEL native',record=rel(record),actual_model_calls=0,parent_images=[d['path'] if 'path' in d else d['published'] for d in json.loads(record.read_text())['source_files']],no_frame_paper_lettering=True),active=False,approved=not current,role='LOCAL-composition-context-not-primary-art',app=LOCALAPP if current else APP);e['available_composition']=current;e['current_page_use'].update(mode='composition',selected=current,available=current)
e=add('bublina',tail,'P9W2 — samostatný ocásek k ústům stojící sestry','P9W2-approved-speech-tail',dict(type='LOCAL original procedural600-grid vector/raster tail, no MODEL',record='00_draft/archive/P9W2-standing-nurse-sponge-floor-basin-2026-12-12/verification-final.json',parent_images=[],svg=tail.removesuffix('.png')+'.svg',actual_model_calls=0),role='separate-editable-lettering-tail')
# Build every mutation from current bytes under the shared lock. Semantic guards
# preserve all unrelated styles, all top-level canon fields and prior provenance.
with locked(R):
 beforepages={rel(p):sha(p) for p in (R/'02_pages').glob('*.xml')};beforecat={};candidates={};changes=[]
 for path in (R/'04_objects').glob('*/*.yaml'):
  before=path.read_text();data=yaml.safe_load(before);tree=yaml.compose(before);updates=[];additions=newentries.get(path.parent.name,{})
  if not isinstance(data,dict) or not isinstance(data.get('styles'),dict):continue
  def pair(node,key):return next((k,v) for k,v in node.value if k.value==key)
  styles=pair(tree,'styles')[1];edits=[]
  def replace(parent,key,value,indent):
   kn,vn=pair(parent,key);a=before.rfind('\n',0,kn.start_mark.index)+1;b=before.rfind('\n',0,vn.end_mark.index)+1;block=''.join(' '*indent+l+'\n' for l in yaml.safe_dump({key:value},allow_unicode=True,sort_keys=False,width=100).splitlines());edits.append((a,b,block))
  for st,entries in data['styles'].items():
   if not isinstance(entries,dict):continue
   stnode=pair(styles,st)[1]
   for key,prior in entries.items():
    if not isinstance(prior,dict):continue
    item=copy.deepcopy(prior);changed=False;source=item.get('image')
    for ref in item.get('referenced_in',[]):
     if isinstance(ref,dict) and ref.get('window')==W and ref.get('active') is True:
      if source==body:ref['role']='reused-original-editable-speech-body';ref['layer']='P9W2-approved-speech-body'
      else:ref['active']=False;ref['role']='retained-approved-alternative'
      changed=True
    use=item.get('current_page_use')
    if source==body:
     item.setdefault('page_use_history',[]).append(copy.deepcopy(use)) if isinstance(use,dict) else None
     item['current_page_use']=dict(page='02_pages/page9.xml',window=W,layer='P9W2-approved-speech-body',active=True,mode='shared-lettering',approval=APP);changed=True
    elif isinstance(use,dict) and use.get('window')==W and use.get('active') is True:
     item.setdefault('page_use_history',[]).append(copy.deepcopy(use));item['current_page_use']=dict(page='02_pages/page9.xml',window=W,active=False,role='retained-approved-alternative',superseded_by=ctx2,approval=APP);changed=True
    if changed:replace(stnode,key,item,4);updates.append((st,key))
  if additions:
   assert not set(additions)&set(data['styles']['foglar']);foglar=pair(styles,'foglar')[1];at=before.rfind('\n',0,foglar.end_mark.index)+1;block=''.join('    '+l+'\n' for l in yaml.safe_dump(additions,allow_unicode=True,sort_keys=False,width=100).splitlines());edits.append((at,at,block))
  if not edits:continue
  after=before
  for a,b,block in sorted(edits,key=lambda e:(e[0],e[1]),reverse=True):after=after[:a]+block+after[b:]
  result=yaml.safe_load(after);assert {k:v for k,v in data.items() if k!='styles'}=={k:v for k,v in result.items() if k!='styles'}
  for st,entries in data['styles'].items():
   if not isinstance(entries,dict):assert result['styles'][st]==entries;continue
   for k,v in entries.items():
    if (st,k) not in updates:assert result['styles'][st][k]==v
    else:assert result['styles'][st][k].get('provenance')==v.get('provenance')
  beforecat[path]=before;candidates[path]=after;changes.append(dict(path=rel(path),added=list(additions),updated_current_use=updates))
 path=R/GRAPH;raw=path.read_text();graph=ET.fromstring(raw);groups={k:[] for k in ('evidence','nodes','edges')};existing={n.get('id'):n for n in graph.find('nodes')};prefix='P9W2-four-independent-approved-20261212-'
 def evidence(key,source,note):
  key=prefix+key;n=ET.Element('record',id=key,source=source,sha256=sha(source),locator='whole-file');ET.SubElement(n,'excerpt').text=note;groups['evidence'].append(n);return key
 ec=evidence('actual-creations',ancestry,'Nine actual reachable upstream MODEL calls with exact prompts/native outputs/direct attached files. Existing usage recorded once; no activation/recount.')
 ea=evidence('approval',APP,'Author explicitly activates exact four independent layers with Daniel LOCAL05b. Original lettering remains separate; no new model/native/global canon/print approval.')
 el=evidence('LOCAL-cleaning-chain',rel(A/'actual-reachable-LOCAL-cleaning.json'),'Eight real same-grid LOCAL erase/restore operations yield approved Daniel05b; subsequent author-confirmed A-only final06d uses05b directly. Rejected earlier sparse LOCAL01 is not an ancestor.')
 el2=evidence('A-selected',LOCALAPP,'Author rejected small triangular patch then explicitly selected A upper long hatches. Active LOCAL correction preserves B, rejected triangle, alpha and all other source art.')
 def node(source,ev):
  canonical=alias.get(source,source);f=assets.resolve(R,canonical);h=sha(canonical);found=next((n for n in existing.values() if n.tag=='image' and n.get('source')==canonical and n.get('sha256')==h),None)
  if found is not None:return found.get('id')
  key=prefix+'image-'+str(len(groups['nodes'])+1);im=Image.open(f);entry=Path(canonical).stem;chapter=entry in newentries['tent'];attrs=dict(id=key,source=canonical,sha256=h,width=str(im.width),height=str(im.height),style='foglar',scope='chapter' if chapter else 'support',evidence=ev)
  if chapter:attrs['entry']=entry
  n=ET.Element('image',**attrs);ET.SubElement(n,'label').text=entry;ET.SubElement(n,'note').text='Actual retained native/same-grid LOCAL bytes. Canonical alias if present is byte-identical; original path/hash remains in exact creation/recipe. No global identity promotion.';groups['nodes'].append(n);existing[key]=n;return key
 def edge(parent,child,role,note,ev):
  n=ET.Element('edge',id=prefix+'edge-'+str(len(groups['edges'])+1),**{'from':parent,'to':child},role=role,certainty='documented',evidence=ev);ET.SubElement(n,'note').text=note;groups['edges'].append(n)
 for output,record in reachable.items():
  call=record['call'];assert sha(output)==call['native_sha256'];child=node(output,ec)
  for i in call['direct_inputs']:
   assert sha(i['path'])==i['sha256'];role=i.get('role','');kind='style' if 'PEN' in role else 'parent' if 'TARGET' in role else 'identity' if 'OWN' in role else 'context';edge(node(i['path'],ec),child,kind,'Actual direct attached file '+i['path']+': '+role,ec)
  source=call['prompt'];text=(R/source).read_text().rstrip();h=hashlib.sha256(text.encode()).hexdigest();assert h==call['submitted_prompt_sha256'];key=prefix+'prompt-'+str(len(groups['nodes'])+1);n=ET.Element('prompt',id=key,origin='recorded',source=source,sha256=h,evidence=ec);ET.SubElement(n,'label').text=Path(source).name;ET.SubElement(n,'text').text=text;groups['nodes'].append(n);edge(key,child,'prompt','Exact submitted UTF8 trimEnd text/hash, original full prompt file retained.',ec)
 for j,task in enumerate(tasks[:3]):
  p=R/'00_draft/archive'/task/'reference-preparation.json';r=json.loads(p.read_text());board=r['board'];ev=evidence('board-'+str(j),rel(p),'Actual zero-MODEL native room/new original guide board attached in reachable call. Real sources/placements retained.')
  for i in board['sources']:assert sha(i['path'])==i['sha256'];edge(node(i['path'],ev),node(board['path'],ev),'parent','Actual LOCAL board component at '+str(i['placement']),ev)
 for j,item in enumerate(recipes):
  r=item['recipe'];ev=evidence('LOCAL-recipe-'+str(j),item['record'],'Actual native-grid helper '+r['operation']+'; original masks/protections/donor/output hashes, no MODEL.');child=node(rel(Path(r['output'])),ev);source=rel(Path(r['source']));assert sha(source)==r['source_sha256'];assert sha(rel(Path(r['output'])))==r['output_sha256'];edge(node(source,ev),child,'parent','Actual direct native-grid LOCAL parent.',ev)
  if r.get('donor'):edge(node(rel(Path(r['donor'])),ev),child,'source','Actual same-grid RGB donor for exact restored pixels only; alpha remains source.',ev)
  for name in ('mask_input','effective_mask'):
   f=rel(Path(r[name]));assert sha(f)==r[name+'_sha256'];edge(node(f,ev),child,'geometry','Actual '+name+' operand, not identity/source anatomy.',ev)
  for mask in r['protections']:
   f=rel(Path(mask['path']));assert sha(f)==mask['sha256'];edge(node(f,ev),child,'geometry','Actual native protective mask; no pixels supplied.',ev)
 for j,record in enumerate((A/'LOCAL-composition-recipe.json',B/'LOCAL-composition-recipe.json')):
  r=json.loads(record.read_text());ev=evidence('context-recipe-'+str(j),rel(record),'Actual renderer LOCAL composition view of exactly four source views. Excludes frame/paper/lettering,758x713 true300-grid, no MODEL/600-native claim.');child=node(r['output'],ev)
  for i in r['source_files']:
   source=i.get('path',i.get('published'));assert sha(source)==i['sha256'];edge(node(source,ev),child,'parent','Actual source view and full transform/clip recorded in renderer recipe.',ev)
 node(tail,ea)
 for group,nodes in groups.items():
  assert raw.count('</'+group+'>')==1;raw=raw.replace('</'+group+'>',''.join('    '+ET.tostring(n,encoding='unicode')+'\n' for n in nodes)+'  </'+group+'>')
 originalgraph=path.read_bytes();js(A/'registration-plan.json',dict(catalogs=changes,added_lineage={k:len(v) for k,v in groups.items()},actual_reachable_model_calls=9,actual_reachable_LOCAL_helper_calls=9,new_model_calls=0))
 try:
  for p,s in candidates.items():atomic(p,s.encode())
  candidate=A/'lineage-candidate.xml';atomic(candidate,raw.encode());checked=load_lineage(R,candidate);assert not checked['warnings'],checked['warnings'];assert path.read_bytes()==originalgraph
  atomic(path,raw.encode())
 except Exception:
  for p,s in beforecat.items():atomic(p,s.encode())
  raise
 assert all(sha(R/p)==h for p,h in beforepages.items())
 result=dict(status='PASS',catalogs=changes,lineage_added={k:len(v) for k,v in groups.items()},lineage_warnings=checked['warnings'],actual_upstream_MODEL_calls_registered=9,actual_upstream_direct_inputs_registered=sum(len(i['call']['direct_inputs']) for i in reachable.values()),actual_reachable_LOCAL_helper_calls=9,new_model_calls=0,new_image_input_uses=0,global_usage_recounted=False,global_catalog_fields_and_character_masters_exact=True,old_lineage_roots_policy_existing_nodes_exact=True,all_pages_unchanged_by_registration=True)
 js(A/'registration.json',result);js(B/'registration.json',result)
print('Registered four independent sources, original lettering, actual nine upstream MODEL calls and nine reachable LOCAL helper records; no recount/new MODEL.')
