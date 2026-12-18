from pathlib import Path
import copy,gzip,hashlib,json
import xml.etree.ElementTree as ET
import yaml
from PIL import Image
from render import xml,assets
from orchestrator.planning import locked
from orchestrator.asset_storage import atomic
from orchestrator.object_lineage import load_lineage
R=Path.cwd();T='P7W5-proportions-author-approved-2026-12-12';A=R/'00_draft/archive'/T;W='P7W5';S='03_composition/foglar/004_005/P7W5-proportions-corrected-tent-ink-native02.png';K=Path(S).stem;APP='00_draft/archive/'+T+'/approval.json';CR='00_draft/archive/P7W5-proportions-construction-ink-correction-2026-12-12/creation02.json'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def js(p,d):atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
assert not (A/'registration.json').exists(),'Already registered.'
ap=json.loads((R/APP).read_text());cr=json.loads((R/CR).read_text());assert sha(assets.resolve(R,S))==ap['source_sha256']==cr['native_sha256']
old=xml.parse(gzip.decompress((A/'page7-before.xml.gz').read_bytes()));retired={n.get('image') for n in old.findall('render/layer') if n.get('window')==W and n.get('key') in ap['retired_active_layers']};retired.add(old.find("windows/window[@id='P7W5']/generation").get('output').removeprefix('/my-red-star/'))
approval=dict(status='approved-for-current-window-use',record=APP,window=W,page='02_pages/page7.xml',source_sha256=sha(assets.resolve(R,S)),global_canon_promoted=False,production_print_approved=False)
entry=dict(image=S,name='P7W5 — opravené proporce Petry/zdravotnice a původní tři repliky',sha256=sha(assets.resolve(R,S)),native_size=[1843,853],mode='RGB',canonical=False,status='approved',content='whole-native-composition-not-decomposed',members=['daniel','petra','spike','nurse','tent'],age_years=18,referenced_in=[dict(page='02_pages/page7.xml',window=W,active=True,role='active-whole-native-composition')],current_page_use=dict(page='02_pages/page7.xml',window=W,layer=ap['layer'],active=True,mode='layers',approval=APP),provenance=dict(type='MODEL builtin immutable whole native; historical actual creation published byteexact after approval',record=CR,prompt=cr['prompt'],shared_actual_call_id='P7W5-proportions-construction-ink-20261212-call02',actual_model_calls=1,actual_direct_input_uses=5,usage_counted_previously=True,parent_images=[i['path'] for i in cr['direct_inputs']],native_png_unchanged=True,activation_model_calls=0,original_creation_output=cr['native_output']),review=dict(author_requested=True,exact_new_pixels_author_reviewed=True,activated=True,global_master_changed=False,production_print_approved=False),author_approval=approval,shared_lineage='04_objects/tent/lineage.xml')
with locked(R):
    catalog_changes=[]
    for path in (R/'04_objects').glob('*/*.yaml'):
        before=path.read_text();data=yaml.safe_load(before);tree=yaml.compose(before);updates=[];add=path.parent.name in ('daniel','petra','spike','nurse','tent')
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
    # Actual published procedural source, never a model-generated text asset.
    path=R/'04_objects/bublina/bublina.yaml';raw=path.read_text();data=yaml.safe_load(raw);tree=yaml.compose(raw)
    def pair2(n,k):return next(v for key,v in n.value if key.value==k)
    fog=pair2(pair2(tree,'styles'),'foglar');key='P7W5-proportions-corrected-mouth-tails-600'
    source='04_objects/bublina/foglar/'+key+'.png';svg=Path(source).with_suffix('.svg').as_posix()
    tail=dict(image=source,sha256=sha(R/source),native_size=[1560,1040],mode='RGBA',canonical=False,status='approved',content='procedural600-grid-three-curved-speech-tails',referenced_in=[dict(page='02_pages/page7.xml',window=W,active=True)],provenance=dict(type='PROCEDURAL',construction_svg=svg,construction_sha256=sha(R/svg),actual_original_builder='cache/codex/P7W5-proportions-construction-ink-correction-2026-12-12/render-preview.py',model_calls=0,native_png_unchanged=True),author_approval={**approval,'source_sha256':sha(R/source)})
    assert key not in data['styles']['foglar'];at=raw.rfind('\n',0,fog.end_mark.index)+1;block=''.join('    '+l+'\n' for l in yaml.safe_dump({key:tail},allow_unicode=True,sort_keys=False,width=100).splitlines());atomic(path,(raw[:at]+block+raw[at:]).encode())
    external='/Users/landrisek/workspace/graphic-novel/04_objects/eli/storyboard/eli-standing-arms-down.png'
    local='cache/codex/P7W5-proportions-author-approved-2026-12-12/actual-external-storyboard-line-reference.png'
    (R/local).parent.mkdir(parents=True,exist_ok=True);atomic(R/local,Path(external).read_bytes());assert sha(R/local)==sha(Path(external))
    external_map={external:local};js(A/'external-input-retention.json',dict(original_actual_attached_path=external,retained_local_byteexact_copy=local,sha256=sha(R/local),model_calls=0,note='Real native input copy only for project-scoped genealogy; actual original call/prompt path stays unchanged. No identity promotion or claimed new model input.'))
    # Collect only actual upstream creation calls, not every discarded candidate.
    registry={}
    for index in (R/'prompts').glob('P7W5-*/index.json'):
        for call in json.loads(index.read_text()).get('calls',[]):
            if call.get('native_output') and call.get('actual_model_call') is not False:
                registry[call['native_output']]=dict(call=call,index=str(index.relative_to(R)))
    final=cr['native_output'];reachable={}
    def walk(source):
        if source in reachable or source not in registry:return
        reachable[source]=registry[source]
        for item in registry[source]['call']['direct_inputs']:walk(item['path'])
    walk(final);ancestry='00_draft/archive/'+T+'/actual-upstream-creations.json';js(R/ancestry,reachable)
    path=R/'04_objects/tent/lineage.xml';raw=path.read_text();graph=ET.fromstring(raw);groups={k:[] for k in ('evidence','nodes','edges')};existing={n.get('id'):n for n in graph.find('nodes')};prefix='P7W5-proportions-approved-20261212-'
    def evidence(key,source,note):
        key=prefix+key;n=ET.Element('record',id=key,source=source,sha256=sha(R/source),locator='whole-file');ET.SubElement(n,'excerpt').text=note;groups['evidence'].append(n);return key
    ec=evidence('actual-creations',ancestry,'Only actual reachable native creation calls/direct files; original sources/prompts/outputs retained, previously counted once. No activation model call.')
    ea=evidence('approval',APP,'Author explicitly uses exact lastshown P7W5 native, same placement and editable lettering. No global identity/style/print promotion.')
    ee=evidence('retained-external-input','00_draft/archive/'+T+'/external-input-retention.json','Original actual external storyboard line-only input path/hash preserved; graph uses a real verified byte-identical local retained source, no new model input or identity promotion.')
    def node(source,ev,chapter=False):
        if source in external_map:ev+=' '+ee
        canonical=S if source==final else external_map.get(source,source);f=assets.resolve(R,canonical);h=sha(f)
        found=next((n for n in existing.values() if n.tag=='image' and n.get('source')==canonical and n.get('sha256')==h),None)
        if found is not None:return found.get('id')
        key=prefix+'image-'+str(len(groups['nodes'])+1);im=Image.open(f);attrs=dict(id=key,source=canonical,sha256=h,width=str(im.width),height=str(im.height),style='foglar',scope='chapter' if chapter else 'support',evidence=ev)
        if chapter:attrs['entry']=K
        n=ET.Element('image',**attrs);ET.SubElement(n,'label').text=Path(canonical).stem;ET.SubElement(n,'note').text='Actual retained native bytes; source creation/provenance unchanged. Scope does not promote a global identity.';groups['nodes'].append(n);existing[key]=n;return key
    def edge(parent,child,role,note,ev=ec):
        n=ET.Element('edge',id=prefix+'edge-'+str(len(groups['edges'])+1),**{'from':parent,'to':child},role=role,certainty='documented',evidence=ev);ET.SubElement(n,'note').text=note;groups['edges'].append(n)
    for output,record in reachable.items():
        call=record['call'];child=node(output,ec+' '+ea if output==final else ec,output==final)
        for item in call['direct_inputs']:
            assert sha(R/item['path'])==item['sha256'];role=item.get('role','');edge(node(item['path'],ec),child,'parent' if 'target' in role.lower() else 'identity' if any(k in role.lower() for k in ('identity','same head','own head')) else 'context','Actual direct attached file '+item['path']+': '+role+(' (node stores documented byte-identical retained input, original path preserved in creation record)' if item['path'] in external_map else ''))
        source=call['prompt'];text=(R/source).read_text().rstrip('\n');h=hashlib.sha256(text.encode()).hexdigest();assert h==call['submitted_prompt_sha256']
        key=prefix+'prompt-'+str(len(groups['nodes'])+1);n=ET.Element('prompt',id=key,origin='recorded',source=source,sha256=h,evidence=ec);ET.SubElement(n,'label').text=Path(source).name;ET.SubElement(n,'text').text=text;groups['nodes'].append(n);edge(key,child,'prompt','Exact actual submitted prompt, no reconstructed source.')
    # Only new P7W5 actual reference preparations; existing earlier graph roots reused.
    preps=[]
    for task in ('P7W5-tent-ink-new-tent-dialogue-2026-12-11','P7W5-proportions-construction-ink-correction-2026-12-12'):
        p=R/'00_draft/archive'/task/'reference-preparation.json';r=json.loads(p.read_text())['board'];preps.append((r['path'],[x['path'] for x in r['sources']],str(p.relative_to(R))))
    known={n.get('source') for n in existing.values() if n.tag=='image'}
    for i,(output,parents,recipe) in enumerate(preps):
        if output not in known:continue
        ev=evidence('native-preparation-'+str(i),recipe,'Actual lossless native board placement/headless crop; zero model calls. No scene headpaste or per-position raster variant.')
        for parent in parents:edge(node(parent,ev),node(output,ev),'parent','Actual LOCAL native component/crop; exact recipe at '+recipe,ev)
    et=evidence('procedural-lettering','04_objects/bublina/foglar/P7W5-proportions-corrected-mouth-tails-600.svg','Actual approved procedural600-grid tail source, zero model calls. Three original replies remain separate; corrected own15 nurse mouth endpoint838,1855; two other tips unchanged.');node('04_objects/bublina/foglar/P7W5-proportions-corrected-mouth-tails-600.png',et)
    for group,nodes in groups.items():
        assert raw.count('</'+group+'>')==1;raw=raw.replace('</'+group+'>',''.join('    '+ET.tostring(n,encoding='unicode')+'\n' for n in nodes)+'  </'+group+'>')
    atomic(path,raw.encode());checked=load_lineage(R,path)
    js(A/'registration.json',dict(status='PASS' if not checked['warnings'] else 'warnings-recorded',catalogs=catalog_changes,tail_catalog='04_objects/bublina/foglar/P7W5-proportions-corrected-mouth-tails-600.png',global_catalog_fields_and_character_masters_exact=True,actual_upstream_calls_registered=len(reachable),lineage_added={k:len(v) for k,v in groups.items()},lineage_warnings=checked['warnings'],old_lineage_roots_and_policy_exact=True,new_model_calls=0,new_image_input_uses=0,global_usage_recounted=False))
print('Registered approved shared scene and actual upstream creation ancestry; no new model calls.',flush=True)
