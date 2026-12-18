"""Register one real historical creation/shared approval; no model recount."""
from pathlib import Path
import copy,gzip,hashlib,json
import xml.etree.ElementTree as ET
import yaml
from PIL import Image
from render import xml,assets
from orchestrator.planning import locked
from orchestrator.asset_storage import atomic,synchronize
from orchestrator.object_lineage import load_lineage
R=Path.cwd();T='P7W1-definition-author-approved-2026-12-10';A=R/'00_draft/archive'/T;W='P7W1';S='03_composition/foglar/004_005/P7W1-exterior-entry-tent-ink-definition-native01.png';K=Path(S).stem;APP='00_draft/archive/'+T+'/approval.json';CR='00_draft/archive/P7W1-tent-ink-definition-2026-12-10/creation01.json';BOARD='00_draft/archive/P7W1-tent-ink-definition-2026-12-10/reference-board.json';PHOTO='00_draft/archive/Tent-observed-ink-bench-P7W1-2026-12-10/creation01.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def js(p,d):atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
assert not (A/'registration.json').exists(),'Already registered.'
ap=json.loads((R/APP).read_text());cr=json.loads((R/CR).read_text());assert sha(assets.resolve(R,S))==ap['source_sha256']==cr['native_sha256']
old=xml.parse(gzip.decompress((A/'page7-before.xml.gz').read_bytes()));retired={n.get('image') for n in old.findall('render/layer') if n.get('window')==W and n.get('key') in ap['retired_active_layers']};retired.add(old.find("windows/window[@id='P7W1']/generation").get('output').removeprefix('/my-red-star/'))
approval=dict(status='approved-for-current-window-use',record=APP,window=W,page='02_pages/page7.xml',source_sha256=sha(assets.resolve(R,S)),global_canon_promoted=False,production_print_approved=False)
entry=dict(image=S,name='P7W1 — venkovní příchod podle definice tent_ink',sha256=sha(assets.resolve(R,S)),native_size=[1294,1216],mode='RGB',canonical=False,status='approved',content='whole-native-composition-not-decomposed',members=['daniel','petra','spike','tent','outside-waiting-bench'],age_years=18,referenced_in=[dict(page='02_pages/page7.xml',window=W,active=True,role='active-whole-native-composition')],current_page_use=dict(page='02_pages/page7.xml',window=W,layer=ap['layer'],active=True,mode='layers',approval=APP),provenance=dict(type='MODEL builtin immutable whole native; historical actual creation published byteexact after approval',record=CR,prompt=cr['prompt'],shared_actual_call_id='P7W1-tent-ink-definition-20261210-call01',actual_model_calls=1,actual_direct_input_uses=2,usage_counted_previously=True,parent_images=[i['path'] for i in cr['direct_inputs']],native_png_unchanged=True,activation_model_calls=0,original_creation_output=cr['native_output']),review=dict(author_requested=True,exact_new_pixels_author_reviewed=True,activated=True,global_master_changed=False,production_print_approved=False),author_approval=approval,shared_lineage='04_objects/tent/lineage.xml')
with locked(R):
    catalog_changes=[]
    for path in (R/'04_objects').glob('*/*.yaml'):
        before=path.read_text();data=yaml.safe_load(before);tree=yaml.compose(before);updates=[];add=path.parent.name in ('daniel','petra','spike','tent')
        if not isinstance(data,dict) or not isinstance(data.get('styles'),dict):continue
        def pair(node,key):return next((k,v) for k,v in node.value if k.value==key)
        styles=pair(tree,'styles')[1];edits=[]
        def replace(parent,key,value,indent):
            kn,vn=pair(parent,key);a=before.rfind('\n',0,kn.start_mark.index)+1;b=before.rfind('\n',0,vn.end_mark.index)+1;block=''.join(' '*indent+l+'\n' for l in yaml.safe_dump({key:value},allow_unicode=True,sort_keys=False,width=100).splitlines());edits.append((a,b,block))
        for st,entries in data['styles'].items():
            if not isinstance(entries,dict):continue
            stnode=pair(styles,st)[1]
            for key,prior in entries.items():
                if not isinstance(prior,dict) or prior.get('image') not in retired:continue
                item=copy.deepcopy(prior);changed=False
                for ref in item.get('referenced_in',[]):
                    if isinstance(ref,dict) and ref.get('window')==W and ref.get('active') is True:
                        ref['active']=False;ref['role']='retained-approved-alternative';changed=True
                use=item.get('current_page_use')
                if isinstance(use,dict) and use.get('window')==W and use.get('active') is True:
                    item.setdefault('page_use_history',[]).append(copy.deepcopy(use));item['current_page_use']=dict(page='02_pages/page7.xml',window=W,active=False,role='retained-approved-alternative',superseded_by=S,approval=APP);changed=True
                if changed:replace(stnode,key,item,4);updates.append((st,key))
        if add:
            foglar=pair(styles,'foglar')[1];assert K not in data['styles']['foglar'];at=before.rfind('\n',0,foglar.end_mark.index)+1;block=''.join('    '+l+'\n' for l in yaml.safe_dump({K:entry},allow_unicode=True,sort_keys=False,width=100).splitlines());edits.append((at,at,block))
        if not edits:continue
        after=before
        for a,b,block in sorted(edits,key=lambda e:(e[0],e[1]),reverse=True):after=after[:a]+block+after[b:]
        result=yaml.safe_load(after);assert {k:v for k,v in data.items() if k!='styles'}=={k:v for k,v in result.items() if k!='styles'}
        for st,entries in data['styles'].items():
            if not isinstance(entries,dict):assert result['styles'][st]==entries;continue
            for k,v in entries.items():
                if (st,k) not in updates:assert result['styles'][st][k]==v
                else:assert result['styles'][st][k].get('provenance')==v.get('provenance')
        atomic(path,after.encode());catalog_changes.append(dict(path=str(path.relative_to(R)),added_shared_entry=K if add else None,retired_current_use_flags=updates))
    path=R/'04_objects/tent/lineage.xml';raw=path.read_text();graph=ET.fromstring(raw);groups={k:[] for k in ('evidence','nodes','edges')};existing={n.get('id'):n for n in graph.find('nodes')};prefix='P7W1-approved-definition-20261210-'
    def evidence(key,path,text):
        key=prefix+key;n=ET.Element('record',id=key,source=path,sha256=sha(R/path),locator='whole-file');ET.SubElement(n,'excerpt').text=text;groups['evidence'].append(n);return key
    ec=evidence('creation',CR,'Historical actual built-in request once, TWO direct files and same immutable whole native. Activation creates zero model calls/inputs/snapshots.')
    eb=evidence('board',BOARD,'Actual single LOCAL native board: whole original pen left and same AI photographic composition study right, zero resampling/model calls.')
    ep=evidence('photo',PHOTO,'Actual prior AI photographic working study creation, four direct files, never a historical archive photograph.')
    ea=evidence('approval',APP,'Author explicitly Ok, pouzij approves exact last-shown whole drawing for current P7W1 only, no global master or print promotion.')
    def image(source,label,ev,scope='support',entry=None):
        f=assets.resolve(R,source);h=sha(f);found=next((n for n in existing.values() if n.tag=='image' and n.get('source')==source and n.get('sha256')==h),None)
        if found is not None:return found.get('id')
        key=prefix+'image-'+str(len(groups['nodes'])+1);im=Image.open(f);attrs=dict(id=key,source=source,sha256=h,width=str(im.width),height=str(im.height),style='foglar',scope=scope,evidence=ev)
        if entry:attrs['entry']=entry
        n=ET.Element('image',**attrs);ET.SubElement(n,'label').text=label;ET.SubElement(n,'note').text='Actual retained immutable bytes. Historical creation or native preparation is documented separately; no global identity authority inferred.';groups['nodes'].append(n);existing[key]=n;return key
    def edge(parent,child,role,ev,note):
        n=ET.Element('edge',id=prefix+'edge-'+str(len(groups['edges'])+1),**{'from':parent,'to':child},role=role,certainty='documented',evidence=ev);ET.SubElement(n,'note').text=note;groups['edges'].append(n)
    br=json.loads((R/BOARD).read_text());board=image(br['output'],'Actual original-ink/working-photo native board',eb)
    for source in br['sources']:edge(image(source['path'],source['role'],eb),board,'parent',eb,'Actual LOCAL native placement '+json.dumps(source['placement'])+', no resampling/model call.')
    photo=json.loads((R/PHOTO).read_text());photo_node=image(photo['native_output'],'Actual AI working photographic study',ep)
    for source in photo['direct_inputs']:edge(image(source['path'],source['role'],ep),photo_node,'context',ep,'One of FOUR actual files attached to the earlier working-photo request; '+source['role'])
    output=image(S,'Author-approved P7W1 exterior arrival, definition-faithful ink',ec+' '+ea,scope='chapter',entry=K)
    for i,source in enumerate(cr['direct_inputs']):edge(image(source['path'],source['role'],ec),output,'parent' if i==0 else 'identity',ec,'One of TWO actual direct inputs, counted once at historical creation: '+source['role'])
    prompt=(R/cr['prompt']).read_text().rstrip('\n');assert hashlib.sha256(prompt.encode()).hexdigest()==cr['submitted_prompt_sha256'];key=prefix+'prompt';n=ET.Element('prompt',id=key,origin='recorded',source=cr['prompt'],sha256=hashlib.sha256(prompt.encode()).hexdigest(),evidence=ec);ET.SubElement(n,'label').text='Exact submitted prompt prefixed by the existing three-sentence pen definition';ET.SubElement(n,'text').text=prompt;groups['nodes'].append(n);edge(key,output,'prompt',ec,'Exact submitted prompt, no reconstructed source.')
    for group,nodes in groups.items():
        assert raw.count('</'+group+'>')==1;raw=raw.replace('</'+group+'>',''.join('    '+ET.tostring(n,encoding='unicode')+'\n' for n in nodes)+'  </'+group+'>')
    atomic(path,raw.encode());checked=load_lineage(R,path);assert not checked['warnings'],checked['warnings'];sync=synchronize(R)
    js(A/'registration.json',dict(status='PASS',catalogs=catalog_changes,global_catalog_fields_and_character_masters_exact=True,lineage_added={k:len(v) for k,v in groups.items()},old_lineage_elements_roots_and_policy_exact=True,lineage_validation='PASS',new_model_calls=0,new_image_input_uses=0,global_usage_recounted=False,source_storage_sync=sync,source_creation_board_and_photo_records_preserved=True))
print('Registered shared approved scene, true ancestry and current usage; no model calls or canon promotion.',flush=True)
