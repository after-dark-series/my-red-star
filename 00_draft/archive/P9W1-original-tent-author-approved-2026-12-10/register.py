"""Register the historical real creation once; activation itself uses no model."""
from pathlib import Path
import copy, hashlib, json
import xml.etree.ElementTree as ET
import yaml
from PIL import Image
from render.assets import resolve
from orchestrator.planning import locked
from orchestrator.asset_storage import atomic, synchronize

R=Path.cwd();T='P9W1-original-tent-author-approved-2026-12-10';A=R/'00_draft/archive'/T
S='03_composition/foglar/006_007/P9W1-original-tent-three-cast-soft-abdomen-native01.png'
B='04_objects/bublina/foglar/P9W1-original-tent-nurse-speech-geometric01.png';KEY=Path(S).stem
CR='00_draft/archive/P9W1-tent-ink-three-cast-soft-abdomen-TEMP-2026-12-10/creation01.json'
REV='00_draft/archive/Tent-ink-original-composition-current-cast-TEMP-2026-12-10/creation01.json'
DP='00_draft/archive/P9W1-tent-ink-three-cast-soft-abdomen-TEMP-2026-12-10/native-reference-board.json'
BOARDS='00_draft/archive/P7W1-vs-tent-ink-study-2026-12-10/native-reference-boards.json'
APP='00_draft/archive/'+T+'/approval.json'
RECIPE='00_draft/archive/P9W1-tent-ink-fit-existing-window-TEMP-2026-12-10/render-preview.py'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def js(p,d):atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def register():
    cr=json.loads((R/CR).read_text());app=json.loads((R/APP).read_text())
    assert sha(resolve(R,S))==cr['native_sha256']==app['source_sha256']
    approval=dict(status='approved-for-current-page-use',evidence=APP,evidence_sha256=sha(R/APP),page='02_pages/page9.xml',window='P9W1',preview_sha256=app['preview_sha256'],global_canon_promoted=False)
    entry=dict(image=S,sha256=sha(resolve(R,S)),native_size=[1536,1024],mode='RGB',canonical=False,status='approved',members=['daniel','petra','nurse'],age_years=18,referenced_in=[dict(page='02_pages/page9.xml',window='P9W1',active=True,role='whole-native-scene')],provenance=dict(type='MODEL builtin immutable whole native; historical TEMP creation, byteexact publication after author approval',record=CR,shared_actual_call_id=cr['call_id'],actual_model_calls=1,actual_direct_input_uses=5,usage_counted_previously=True,prompt=cr['prompt'],parent_images=[x['path'] for x in cr['inputs']],native_grid_and_alpha_unedited=True,original_creation_output=cr['native_output'],activation_record=APP,activation_model_calls=0),review=dict(author_requested=True,exact_new_pixels_author_reviewed=True,activated=True,global_master_changed=False,production_print_approved=False),author_approval=approval,current_page_use=dict(page='02_pages/page9.xml',window='P9W1',layer=app['layer'],active=True,mode='layers',approval=APP),shared_lineage='04_objects/daniel/lineage.xml')
    metadata_changes={}
    retired={'daniel':'04_objects/daniel/foglar/P8W1-Daniel-canon-hair-coarse-ink-edit-native03.png','petra':'04_objects/petra/foglar/P8W1-Petra-attentive-Daniel-gaze-neutral-proposal-native04.png','nurse':'04_objects/nurse/foglar/P6W1-own-nurse-speaking-gaze-transparent-edit-native03.png','tent':'04_objects/tent/foglar/P4W1-tent.png'}
    before_entries={}
    for who in ('daniel','petra','nurse','tent','bublina'):
        path=R/f'04_objects/{who}/{who}.yaml';before=yaml.safe_load(path.read_text());data=copy.deepcopy(before)
        if who=='bublina':
            name=Path(B).stem;item=dict(image=B,sha256=sha(resolve(R,B)),native_size=[972,700],canonical=False,status='approved',referenced_in=[dict(page='02_pages/page9.xml',window='P9W1',active=True,role='shared-lettering')],provenance=dict(type='LOCAL procedural600-grid vector geometry, zero MODEL; immutable existing TEMP PNG published byteexact',record=RECIPE,actual_model_calls=0,actual_direct_image_uses=0,parent_images=[],svg=B.replace('.png','.svg')),review=dict(exact_new_pixels_author_reviewed=True,activated=True,global_master_changed=False,production_print_approved=False),author_approval=approval)
        else:name=KEY;item=copy.deepcopy(entry)
        style=data.setdefault('styles',{}).setdefault('foglar',{})
        if name in style:assert style[name]==item
        else:style[name]=item
        affected=[]
        for style_name,style in data['styles'].items():
            if not isinstance(style,dict):continue
            for key,old in style.items():
                if key==name or not isinstance(old,dict) or old.get('image')!=retired.get(who):continue
                use=old.get('current_page_use')
                if isinstance(use,dict) and use.get('active') is True:
                    before_entries[f'{who}:{style_name}:{key}']=copy.deepcopy(old)
                    old.setdefault('page_use_history',[]).append(copy.deepcopy(use))
                    old['current_page_use']=dict(page='02_pages/page9.xml',window='P9W1',active=False,role='retained-approved-alternative',superseded_by=S,approval=APP)
                    affected.append(key)
        assert {k:v for k,v in before.items() if k!='styles'}=={k:v for k,v in data.items() if k!='styles'}
        for st,entries in before.get('styles',{}).items():
            if not isinstance(entries,dict):
                assert entries==data['styles'][st]
                continue
            for key,old in entries.items():
                if key not in affected:assert old==data['styles'][st][key]
                else:assert old.get('provenance')==data['styles'][st][key].get('provenance')
        atomic(path,yaml.safe_dump(data,allow_unicode=True,sort_keys=False,width=100).encode())
        metadata_changes[who]=dict(added_entry=name,retired_current_use_flags=affected,global_fields_unchanged=True)
    js(A/'previous-current-use-metadata.json',before_entries)

    # Append only; all original graph bytes/nodes/prompts/roots stay unchanged.
    path=R/'04_objects/daniel/lineage.xml';raw=path.read_text();graph=ET.fromstring(raw)
    additions={k:[] for k in ('evidence','nodes','edges')};prefix='P9W1-original-tent-20261210-'
    existing={n.get('id'):n for n in graph.find('nodes')};evs={n.get('id') for n in graph.find('evidence')};edge_ids={n.get('id') for n in graph.find('edges')}
    def evidence(key,source,excerpt):
        key=prefix+key;assert key not in evs
        node=ET.Element('record',id=key,source=source,sha256=sha(R/source),locator='whole-file');ET.SubElement(node,'excerpt').text=excerpt
        additions['evidence'].append(node);evs.add(key);return key
    evnew=evidence('creation',CR,'Historical actual built-in call01, five direct files counted once then; activation makes zero new calls. Source native retained byteexact.')
    evrev=evidence('reverse-creation',REV,'Historical original tent_ink reverse composition experiment: one actual call, three direct files. This is the actual edit parent, not the current production tent.')
    evdp=evidence('DP-board',DP,'Actual lossless own Daniel/Petra native member crops and SAME own head placements, no resampling or model.')
    evboards=evidence('prior-boards',BOARDS,'Actual lossless shared D/P/Spike and own nurse15 whole/SAME-head boards; Spike is only an ancestor input and is absent from approved P9W1.')
    evapp=evidence('approval',APP,'Author explicitly activates exact lastshown yellow-filtered P9W1; current-window scope, no global character canon/print promotion.')
    evshape=evidence('balloon-recipe',RECIPE,'Actual procedural vector speech shape, original cloud views, editable font text and XML native-paper filter; no model inputs or scene raster assembly.')
    def image(source,label,ev,scope='support',entry=None):
        checksum=sha(resolve(R,source))
        found=next((n for n in existing.values() if n.tag=='image' and n.get('source')==source and n.get('sha256')==checksum),None)
        if found is not None:return found.get('id')
        key=prefix+'image-'+str(len(additions['nodes'])+1)
        im=Image.open(resolve(R,source));node=ET.Element('image',id=key,source=source,sha256=checksum,width=str(im.width),height=str(im.height),style='foglar',scope=scope,evidence=ev)
        if entry:node.set('entry',entry)
        ET.SubElement(node,'label').text=label
        ET.SubElement(node,'note').text='Actual retained source bytes. Current P9W1 use only where explicitly approved; source creation history remains unchanged.'
        additions['nodes'].append(node);existing[key]=node;return key
    def edge(parent,child,role,ev,note):
        key=prefix+'edge-'+str(len(additions['edges'])+1);assert key not in edge_ids
        n=ET.Element('edge',id=key,**{'from':parent,'to':child},role=role,certainty='documented',evidence=ev);ET.SubElement(n,'note').text=note
        additions['edges'].append(n);edge_ids.add(key)
    boards=json.loads((R/BOARDS).read_text())['boards']
    for board in boards:
        dest=image(board['output'],'Actual lossless native reference board',evboards)
        for src in board['sources']:
            parent=image(src['path'],src['role'],evboards)
            edge(parent,dest,'parent',evboards,'Actual LOCAL board preparation; native source placement '+json.dumps(src['box'])+'; no model call or interpolation.')
    dp=json.loads((R/DP).read_text());dest=image(dp['output'],'Only own Daniel/Petra native members and SAME heads',evdp)
    groups={}
    for op in dp['operations']:groups.setdefault(op['source'],[]).append(op)
    for src,ops in groups.items():edge(image(src,'Own canonical pixel source',evdp),dest,'parent',evdp,'Actual lossless native crop/placement operands: '+json.dumps(ops,ensure_ascii=False))
    rev=json.loads((R/REV).read_text());reverse=image(rev['native_output'],'Original tent_ink current-cast reverse TEMP actual parent',evrev)
    for inp in rev['inputs']:edge(image(inp['path'],inp['role'],evrev),reverse,'style' if inp['path']=='04_objects/tent/ink/tent_ink.png' else 'identity',evrev,'One of THREE actual direct files attached to the historical reverse call: '+inp['role'])
    output=image(S,'P9W1 author-approved three-cast native in original tent',evnew+' '+evapp,scope='chapter',entry=KEY)
    for i,inp in enumerate(cr['inputs']):edge(image(inp['path'],inp['role'],evnew),output,'parent' if i==0 else 'style' if i==1 else 'identity' if i in (2,3) else 'context',evnew,'One of FIVE actual direct files attached once to historical call01: '+inp['role'])
    prompt=(R/cr['prompt']).read_text().rstrip('\n');assert hashlib.sha256(prompt.encode()).hexdigest()==cr['submitted_prompt_sha256']
    key=prefix+'prompt';n=ET.Element('prompt',id=key,origin='recorded',source=cr['prompt'],sha256=hashlib.sha256(prompt.encode()).hexdigest(),evidence=evnew);ET.SubElement(n,'label').text='Actual submitted five-input content adaptation prompt';ET.SubElement(n,'text').text=prompt;additions['nodes'].append(n);existing[key]=n
    edge(key,output,'prompt',evnew,'Exact submitted prompt bytes, independently bound by creation record hash.')
    image(B,'P9W1 separate procedural speech shape',evshape+' '+evapp)
    assert all(n.get('from') in existing and n.get('to') in existing for n in additions['edges'])
    for group,nodes in additions.items():
        fragment=''.join('    '+ET.tostring(n,encoding='unicode').strip()+'\n' for n in nodes)
        assert raw.count('</'+group+'>')==1
        raw=raw.replace('</'+group+'>',fragment+'  </'+group+'>')
    updated=ET.fromstring(raw)
    def content(node):
        node=copy.deepcopy(node);node.tail=None
        return ET.tostring(node)
    for group in ('nodes','edges','evidence','references','drawingPolicy','scope','construction'):
        old=graph.find(group);new=updated.find(group)
        if group in additions:
            assert all(content(x)==content(y) for x,y in zip(old,list(new)[:len(old)]))
        elif old is not None:assert ET.tostring(old)==ET.tostring(new)
    atomic(path,raw.encode())
    sync=synchronize(R)
    js(A/'registration.json',dict(status='complete',catalogs=metadata_changes,lineage_added={k:len(v) for k,v in additions.items()},old_graph_elements_and_current_masters_exact=True,shared_actual_creation_call_id=cr['call_id'],new_model_calls=0,new_direct_inputs=0,new_source_pixels=0,no_usage_counter_recount=True,registered_input_boards_preserved_in_cache=True,source_storage_sync=sync,known_preexisting_Daniel_lineage_error='Duplicitní note v image'))
    print('Registered exact historical creation and P9W1 approval; global cast canons unchanged.',flush=True)

if not (A/'registration.json').exists():
    with locked(R):register()
