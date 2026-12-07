from pathlib import Path
from copy import deepcopy
import hashlib,json,re,sys,textwrap,xml.etree.ElementTree as ET
import yaml
root=Path('/Users/landrisek/workspace/my-red-star');sys.path.insert(0,str(root))
from orchestrator.object_lineage import load_lineage
e=Path(__file__).parent;erel=e.relative_to(root).as_posix()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(n,v):(e/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
c=json.loads((e/'creation06.json').read_text());place=json.loads((e/'placement06.json').read_text())
call='P16W5-reading-first-layout-fuller-Adela-thighs-20261205-06'
newkey=Path(c['native_output']).stem;oldkey='P16W5-reading-D15-face-Adela-one-navel-QA-contact-native04'
entry={
 'image':c['native_output'],'name':'P16W5 návrh06 — první poloha vedle sebe, plnější stehna Adély',
 'sha256':c['native_sha256'],'native_size':c['native_size'],'mode':c['mode'],
 'status':'generated-author-preferred-parallel-layout-fuller-Adela-thighs-proposal-OFF-P16W5',
 'canonical':False,'candidate':True,'content':'whole-coherent-two-person-contact-composition',
 'members':['adela','daniel'],'adult':True,'age_years':18,
 'referenced_in':[{'page':'02_pages/page16.xml','window':'P16W5','object':place['key'],
    'role':'disabled-whole-MODEL-proposal-both-modes','active':False}],
 'provenance':{
  'type':'builtin-fresh-WHOLE-D15-and-SAME-native-HEAD-plus-approved-chmel-A12-and-actual-pen',
  'shared_actual_MODEL_call_id':call,'actual_builtin_calls':1,'actual_direct_input_uses':4,
  'same_single_actual_call_shared_in_two_subject_catalogs_NOT_two_calls':True,
  'actual_inputs':c['actual_inputs'],'actual_prompt':c['actual_prompt'],'actual_prompt_sent_sha256':c['prompt_sha256'],
  'actual_request':erel+'/request06.json','creation_record':erel+'/creation06.json','native_original':c['native_original'],
  'native_byteexact_copy':True,'previous_person_scene_candidate_input':False,
  'native_retouch_resize_alpha_repair':False,
  'layout_04_described_only_in_text':True,
 },
 'review':{'status':'awaiting-author-review','author_approved_exact_new_pixels':False,'active_in_pages':False,
  'global_canon_promoted':False,'production_print_approved':False,'record':erel+'/visual-review06.json'},
 'proposed_placement':place,
}
def replace(raw,key,value):
 token='    '+key+':\n';start=raw.index(token)
 match=re.search(r'(?m)^(?:    [^ \n][^\n]*:|  [^ \n][^\n]*:|[^ \n][^\n]*:)',raw[start+len(token):])
 end=start+len(token)+match.start() if match else len(raw)
 return raw[:start]+textwrap.indent(yaml.safe_dump({key:value},allow_unicode=True,sort_keys=False,width=110),'    ')+raw[end:]
notes=[]
if not (e/'catalog-updates.json').exists():
 for subject in ('adela','daniel','workday-refs'):
  p=root/f'04_objects/{subject}/{subject}.yaml';raw=p.read_text();baseline=raw
  (e/f'write-before-{subject}.yaml').write_text(raw)
  data=yaml.safe_load(raw);expected=deepcopy(data);entries=expected['styles']['foglar'];changes={}
  if subject in ('adela','daniel'):
   old=entries[oldkey];prov=deepcopy(old['provenance']);old.setdefault('review_history',[]).append(deepcopy(old['review']))
   old['status']='author-preferred-side-by-side-layout04-Adela-thigh-width-change-requested'
   old['review']={'status':'author-layout-concept-preferred-fuller-thighs-requested',
    'record':erel+'/author-feedback04.json','original_internal_QA_preserved_in_history':True,
    'head_on_belly_contact_constraint_superseded_for_this_selected_layout':True,
    'author_approved_exact_new_pixels':False,'active_in_pages':False,'global_canon_promoted':False,
    'production_print_approved':False,'superseded_by':c['native_output']}
   assert old['provenance']==prov;changes[oldkey]=old
   assert newkey not in entries;entries[newkey]=deepcopy(entry)
   raw=raw.replace('  foglar:\n','  foglar:\n'+textwrap.indent(yaml.safe_dump({newkey:entry},allow_unicode=True,sort_keys=False,width=110),'    '),1)
  uses=0
  for source in c['actual_inputs']:
   if source['path'].split('/')[1]!=subject:continue
   matches=[(k,v) for k,v in entries.items() if v.get('image')==source['path']];assert len(matches)==1
   key,value=matches[0]
   use={'output':c['native_output'],'role':source['role'],'input_sha256':source['sha256'],
    'request':erel+'/request06.json','shared_actual_call_id':call,'actual_direct_files_from_this_source':1,
    'not_an_additional_model_call':True}
   if source.get('native_crop'):use['native_crop']=source['native_crop']
   value.setdefault('generation_uses',[]).append(use);changes[key]=value;uses+=1
  for key,value in changes.items():raw=replace(raw,key,value)
  assert yaml.safe_load(raw)==expected
  assert {k:v for k,v in data.items() if k!='styles'}=={k:v for k,v in expected.items() if k!='styles'}
  assert p.read_text()==baseline,'Concurrent catalog update, reload required'
  p.write_text(raw)
  notes.append({'subject':subject,'new_output_entries':int(subject!='workday-refs'),
    'actual_source_uses_appended':uses,'old_actual_provenance_and_global_roots_exact':True})
 write('catalog-updates.json',notes)
else:notes=json.loads((e/'catalog-updates.json').read_text())

p=root/'04_objects/daniel/lineage.xml';raw=p.read_text();old=ET.fromstring(raw)
(e/'write-before-daniel-lineage.xml').write_text(raw)
previous={n.get('id'):ET.tostring(n) for n in old.iter() if n.get('id')}
oldrefs=[ET.tostring(n) for n in old.find('references')]
policy={tag:ET.tostring(old.find(tag)) for tag in ('drawingPolicy','scope','construction')}
suffix='P16W5-first-layout-fuller-Adela-thighs06-20261205';eid='ev-'+suffix;iid='img-'+suffix;pid='prompt-'+suffix;fid=eid+'-feedback04'
def node(tag,**attrs):return ET.Element(tag,attrs)
ev=node('record',id=eid,source=erel+'/creation06.json',sha256=sha(e/'creation06.json'),locator='whole-file')
ET.SubElement(ev,'excerpt').text='ONE actual fresh built-in whole06, FOUR direct original files: whole D15, EXACT SAME native D15 head, whole approved chmel A12, actual NONCHARACTER pen. Author selects previous04 nearly parallel layout, requests fuller Adela thighs; layout described only in text, no04 scene input. Native exact, proposal OFF.'
fb=node('record',id=fid,source=erel+'/author-feedback04.json',sha256=sha(e/'author-feedback04.json'),locator='whole-file')
ET.SubElement(fb,'excerpt').text='Author prefers first of latest two = side-by-side04 and requests slightly fuller Adela thighs. Supersedes only earlier internal contact-direction concern, not original actual creation or global canons.'
img=node('image',id=iid,source=c['native_output'],sha256=c['native_sha256'],width='1536',height='1024',style='foglar',scope='chapter',entry=newkey,evidence=eid)
ET.SubElement(img,'label').text='P16W5 návrh06 — první poloha vedle sebe, plnější stehna Adély'
ET.SubElement(img,'note').text='Native unchanged, author new-pixel review pending; no previous04-to06 generation edge.'
prompt=node('prompt',id=pid,origin='recorded',source=c['actual_prompt'],sha256=c['prompt_sha256'],evidence=eid)
ET.SubElement(prompt,'label').text='Actual fresh prompt06 — parallel rest, fuller Adela thighs'
ET.SubElement(prompt,'text').text=(root/c['actual_prompt']).read_text()
edges=[]
for index,source in enumerate(c['actual_inputs'],1):
 matches=[n for n in old.findall('nodes/image') if n.get('source')==source['path'] and n.get('sha256')==source['sha256']];assert matches
 edge=node('edge',id=f'edge-{suffix}-input{index}',**{'from':matches[-1].get('id'),'to':iid},
  role=('identity' if index in (1,3) else 'face' if index==2 else 'style'),certainty='documented',evidence=eid)
 ET.SubElement(edge,'note').text=source['role'];edges.append(edge)
edges.append(node('edge',id='edge-'+suffix+'-prompt',**{'from':pid,'to':iid},role='prompt',certainty='documented',evidence=eid))
ref=node('reference',node='img-P16W5-one-navel-D15-face04-20261205',role='author-preferred-parallel-layout04-fuller-thighs-requested',evidence=fid)
ref.text='Scoped layout concept preferred; prior internal QA retained, fresh06 from canonical avatars only. No global or unseen-pixel approval.'
for tag,items in [('evidence',[ev,fb]),('nodes',[img,prompt]),('edges',edges),('references',[ref])]:
 raw=raw.replace('</'+tag+'>','\n'.join(ET.tostring(n,encoding='unicode') for n in items)+'\n  </'+tag+'>',1)
new=ET.fromstring(raw)
assert all(ET.tostring(next(n for n in new.iter() if n.get('id')==key))==value for key,value in previous.items())
assert [ET.tostring(n) for n in new.find('references')][:len(oldrefs)]==oldrefs
assert all(ET.tostring(new.find(tag))==value for tag,value in policy.items())
assert p.read_text()==(e/'write-before-daniel-lineage.xml').read_text();p.write_text(raw)
validation={'new_actual_MODEL_nodes':1,'new_recorded_prompt_nodes':1,'actual_direct_input_edges':4,'prompt_edges':1,
 'previous04_to06_generation_edge':False,'all_old_nodes_edges_prompts_refs_policy_construction_exact':True}
try:load_lineage(root,p);validation['valid']=True
except ValueError as ex:
 validation['valid']=False;validation['baseline_preexisting_global_inventory_error']=str(ex)
 try:load_lineage(root,e/'write-before-daniel-lineage.xml')
 except ValueError as baseline:
  assert str(ex)==str(baseline),(str(ex),str(baseline))
  validation['same_error_on_actual_prewrite_baseline']=True
 else:raise AssertionError('New lineage error, baseline passed')
 validation['new_nodes_prompt_edges_passed_validation_before_that_check']=True
write('lineage-validation.json',validation)
print(json.dumps({'catalogs':notes,'lineage':validation},ensure_ascii=False))
