from pathlib import Path
import copy,gzip,hashlib,json
import xml.etree.ElementTree as ET
import yaml
from PIL import Image
from render import xml,assets
from orchestrator.planning import locked
from orchestrator.asset_storage import atomic
from orchestrator.object_lineage import load_lineage
R=Path.cwd();T='P9W1-canon-briefs-author-approved-2026-12-13';A=R/'00_draft/archive'/T;W='P9W1';S='03_composition/foglar/008_009/P9W1-Daniel-pulling-up-canon-briefs-native02.png';K=Path(S).stem;APP='00_draft/archive/'+T+'/approval.json';CR='00_draft/archive/P9W1-Daniel-pulling-briefs-up-thighs-2026-12-13/creation02.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def js(p,d):atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
assert not (A/'registration.json').exists(),'Already registered.'
ap=json.loads((R/APP).read_text());cr=json.loads((R/CR).read_text());assert sha(assets.resolve(R,S))==ap['source_sha256']==cr['native_sha256']
old=xml.parse(gzip.decompress((A/'page9-before.xml.gz').read_bytes()));retired={n.get('image') for n in old.findall('render/layer') if n.get('window')==W and n.get('key') in ap['retired_active_layers']};retired.add(old.find("windows/window[@id='P9W1']/generation").get('output').removeprefix('/my-red-star/'))
approval=dict(status='approved-for-current-window-use',record=APP,window=W,page='02_pages/page9.xml',source_sha256=sha(assets.resolve(R,S)),global_canon_promoted=False,production_print_approved=False)
entry=dict(image=S,name='P9W1 — Daniel natahuje slipy v předklonu, opravený kanonický střih',sha256=sha(assets.resolve(R,S)),native_size=[1536,1024],mode='RGB',canonical=False,status='approved',content='whole-native-composition-not-decomposed',members=['daniel','petra','nurse','tent'],age_years=18,referenced_in=[dict(page='02_pages/page9.xml',window=W,active=True,role='active-whole-native-composition')],current_page_use=dict(page='02_pages/page9.xml',window=W,layer=ap['layer'],active=True,mode='layers',approval=APP),provenance=dict(type='MODEL builtin immutable whole native; historical actual creation published byteexact after approval',record=CR,prompt=cr['prompt'],shared_actual_call_id='P9W1-pulling-up-20261213-call02',actual_model_calls=1,actual_direct_input_uses=5,usage_counted_previously=True,parent_images=[i['path'] for i in cr['inputs']],native_png_unchanged=True,activation_model_calls=0,original_creation_output=cr['native_output']),review=dict(author_requested=True,exact_new_pixels_author_reviewed=True,activated=True,global_master_changed=False,production_print_approved=False),author_approval=approval,shared_lineage='04_objects/tent/lineage.xml')
with locked(R):
    catalog_changes=[]
    for path in (R/'04_objects').glob('*/*.yaml'):
        before=path.read_text();js(A/(path.parent.name+'-catalog-before.json'),dict(path=str(path.relative_to(R)),sha256=sha(path),text=before));data=yaml.safe_load(before);tree=yaml.compose(before);updates=[];add=path.parent.name in ('daniel','petra','nurse','tent')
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
                    item.setdefault('page_use_history',[]).append(copy.deepcopy(use));item['current_page_use']=dict(page='02_pages/page9.xml',window=W,active=False,role='retained-approved-alternative',superseded_by=S,approval=APP);changed=True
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
    proposal='00_draft/archive/P9W1-Daniel-pulling-briefs-up-thighs-2026-12-13';calls=[json.loads((R/proposal/f'creation{i:02}.json').read_text()) for i in (1,2)]
    assert all(c['actual_builtin_calls']==1 and c['actual_direct_input_uses']==5 and c['status']=='succeeded' for c in calls)
    ancestry='00_draft/archive/'+T+'/actual-upstream-creations.json';js(R/ancestry,dict(actual_calls=calls,total_calls_previously_counted_once=2,total_direct_files_previously_counted_once=10,activation_new_calls=0,existing_registered_parent_boundary=calls[0]['inputs'][1]['path']))
    path=R/'04_objects/tent/lineage.xml';raw=path.read_text();atomic(A/'tent-lineage-before.xml.gz',gzip.compress(raw.encode(),mtime=0));graph=ET.fromstring(raw);groups={k:[] for k in ('evidence','nodes','edges')};existing={n.get('id'):n for n in graph.find('nodes')};prefix='P9W1-canon-briefs-approved-20261213-'
    def evidence(key,source,note):
        key=prefix+key;n=ET.Element('record',id=key,source=source,sha256=sha(R/source),locator='whole-file');ET.SubElement(n,'excerpt').text=note;groups['evidence'].append(n);return key
    ec=evidence('actual-creations',ancestry,'Two actual previously counted builtin calls, five direct attached files each. Actual01 author requests garment-cut correction, actual02 is the approved final. No new model call or usage recount during activation; existing registered old P9W1 parent ancestry reused.')
    ea=evidence('approval',APP,'Author explicitly activates exact last-shown corrected native02 and unchanged original seven editable lettering views at the same whole registration. No global identity/style/print promotion.')
    def node(source,ev,chapter=False):
        canonical=S if source==calls[1]['native_output'] else source;f=assets.resolve(R,canonical);hs=sha(f)
        found=next((n for n in existing.values() if n.tag=='image' and n.get('source')==canonical and n.get('sha256')==hs),None)
        if found is not None:return found.get('id')
        key=prefix+'image-'+str(len(groups['nodes'])+1);im=Image.open(f);attrs=dict(id=key,source=canonical,sha256=hs,width=str(im.width),height=str(im.height),style='foglar',scope='chapter' if chapter else 'support',evidence=ev)
        if chapter:attrs['entry']=K
        n=ET.Element('image',**attrs);ET.SubElement(n,'label').text=Path(canonical).stem;ET.SubElement(n,'note').text='Actual retained original native bytes; source creation/provenance unchanged. Scope does not promote a global identity.';groups['nodes'].append(n);existing[key]=n;return key
    def edge(parent,child,role,note,ev=ec):
        n=ET.Element('edge',id=prefix+'edge-'+str(len(groups['edges'])+1),**{'from':parent,'to':child},role=role,certainty='documented',evidence=ev);ET.SubElement(n,'note').text=note;groups['edges'].append(n)
    for i,call in enumerate(calls,1):
        child=node(call['native_output'],ec+' '+ea if i==2 else ec,i==2)
        for item in call['inputs']:
            assert sha(assets.resolve(R,item['path']))==item['sha256'];text=item.get('role','');lower=text.lower();role='style' if 'pen' in lower or 'garment' in lower else 'parent' if 'target' in lower else 'face' if 'head' in lower and 'board' not in lower else 'identity'
            edge(node(item['path'],ec),child,role,'Actual direct attached file '+item['path']+': '+text)
        source=call['prompt'];text=(R/source).read_text().removesuffix('\n');hs=hashlib.sha256(text.encode()).hexdigest();assert hs==call['actual_submitted_prompt_sha256']
        key=prefix+'prompt-'+str(i);n=ET.Element('prompt',id=key,origin='recorded',source=source,sha256=hs,evidence=ec);ET.SubElement(n,'label').text=Path(source).name;ET.SubElement(n,'text').text=text;groups['nodes'].append(n);edge(key,child,'prompt','Exact submitted prompt text, original three-sentence definition first; no reconstructed source.')
    cp=proposal+'/LOCAL-crop02.json';crop=json.loads((R/cp).read_text());ev=evidence('native-garment-crop',cp,'Actual LOCAL lossless headless garment-only crop175,555–470,760 of approved original live P9W1; zero model calls. No old face/pose transfer or unavailable original restoration.')
    assert sha(assets.resolve(R,crop['source']))==crop['source_sha256'];assert sha(assets.resolve(R,crop['output']))==crop['output_sha256']
    assert Image.open(assets.resolve(R,crop['source'])).crop(tuple(crop['box'])).tobytes()==Image.open(assets.resolve(R,crop['output'])).tobytes()
    edge(node(crop['source'],ev),node(crop['output'],ev),'parent','Actual LOCAL native crop '+str(crop['box'])+' without resampling; wardrobe cut only.',ev)
    for group,items in groups.items():
        assert raw.count('</'+group+'>')==1;raw=raw.replace('</'+group+'>',''.join('    '+ET.tostring(n,encoding='unicode')+'\n' for n in items)+'  </'+group+'>')
    candidate=A/'tent-lineage-candidate.xml';atomic(candidate,raw.encode());checked=load_lineage(R,candidate);assert not checked['warnings'],checked['warnings'];atomic(path,raw.encode())
    js(A/'registration.json',dict(status='PASS',catalogs=catalog_changes,new_lettering_sources=0,all_seven_original_lettering_sources_reused=True,global_catalog_fields_and_character_masters_exact=True,actual_upstream_calls_registered=2,cumulative_task_calls_recorded=2,cumulative_task_direct_inputs_recorded=10,new_local_reference_crops_registered=1,lineage_added={k:len(v) for k,v in groups.items()},lineage_warnings=checked['warnings'],old_lineage_roots_and_policy_exact=True,new_model_calls=0,new_image_input_uses=0,global_usage_recounted=False))
print('Registered four current scene entries and actual two-call ancestry plus native garment crop; zero new MODEL or usage recount.',flush=True)
