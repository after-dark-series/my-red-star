"""Extend tent canon with an exterior proposal, keep arrival unplaced."""
from pathlib import Path
import copy,hashlib,json
import xml.etree.ElementTree as ET
import yaml
from PIL import Image
from render import xml
from render.resolution import read_registry,_store_digest
from orchestrator.planning import locked
from orchestrator.asset_storage import atomic,synchronize
from orchestrator.object_lineage import load_lineage
from orchestrator.openai_usage import add
R=Path.cwd();T='Tent-P9W1-exterior-P7W1-entry-2026-12-10';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
I='04_objects/tent/foglar/tent-P9W1-empty-environment-canon-native01.png';E='04_objects/tent/foglar/tent-P9W1-empty-exterior-canon-native01.png';K=Path(I).stem;EK=Path(E).stem
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def js(p,d):atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
assert not (A/'verification-final.json').exists(),'Already registered.'
idx=json.loads((P/'index.json').read_text());base=json.loads((A/'baseline.json').read_text())
for call in idx['calls']:
    assert sha(R/call['native_output'])==call['native_sha256']
    for inp in call['direct_inputs']:assert sha(R/inp['path'])==inp['sha256']
approval='00_draft/archive/'+T+'/interior-approval.json'
js(R/approval,dict(instruction='Ok a zvenku? Nechal bych mozna prvni window je vchazet z venku',accepted_interior=I,accepted_interior_sha256=sha(R/I),scope='Ok accepts the immediately shown empty interior environment canon and requests its exterior plus a proposed exterior arrival first window; no activation of new exterior/new scene inferred.',production_print_approval=False))
if not (A/'registration.json').exists():
    with locked(R):
        p=R/'04_objects/tent/tent.yaml';before=p.read_text();data=yaml.safe_load(before);tree=yaml.compose(before);graph_path=R/'04_objects/tent/lineage.xml';old_graph=graph_path.read_bytes()
        def pair(node,key):return next((k,v) for k,v in node.value if k.value==key)
        edits=[]
        def replace(node,key,value,indent):
            kn,vn=pair(node,key);start=before.rfind('\n',0,kn.start_mark.index)+1
            end=(before.find('\n',vn.end_mark.index)+1 if isinstance(vn,yaml.ScalarNode) else before.rfind('\n',0,vn.end_mark.index)+1)
            block=''.join(' '*indent+line+'\n' for line in yaml.safe_dump({key:value},allow_unicode=True,sort_keys=False,width=100).splitlines());edits.append((start,end,block))
        master=copy.deepcopy(data['styles']['foglar'][K]);master['status']='approved';master['review']['exact_new_pixels_author_reviewed']=True;master['author_approval']=dict(record=approval,scope='empty interior environment canon only',source_sha256=sha(R/I),production_print_approved=False)
        styles=pair(tree,'styles')[1];foglar=pair(styles,'foglar')[1];replace(foglar,K,master,4)
        ext=dict(image=E,name='Stan P9W1 — venkovní podoba, návrh',sha256=sha(R/E),native_size=[1536,1024],mode='RGB',canonical=False,status='generated-exterior-canon-proposal-pending-review',content='empty-exterior-environment',referenced_in=[],provenance=dict(type='MODEL builtin image_gen; exact one direct new interior master',record='00_draft/archive/'+T+'/creation01.json',actual_model_calls=1,actual_direct_input_uses=1,parent_images=[I],native_png_unchanged=True,geometry='Newly inferred exterior shell of same interior; not a measured facade.'),review=dict(author_requested=True,exact_new_pixels_author_reviewed=False,page_activation=False,production_print_approved=False),shared_lineage='04_objects/tent/lineage.xml')
        at=before.rfind('\n',0,foglar.end_mark.index)+1;block=''.join('    '+line+'\n' for line in yaml.safe_dump({EK:ext},allow_unicode=True,sort_keys=False,width=100).splitlines());edits.append((at,at,block))
        env=copy.deepcopy(data['environment_canon']);env.update(status='author-approved-empty-interior; exterior-proposal-pending-review',interior_approval_record=approval,exterior_image=E,exterior_sha256=sha(R/E),exterior_status='new-inferred-shell-author-review-pending',exterior_creation_record='00_draft/archive/'+T+'/creation01.json')
        contract=copy.deepcopy(data['canonical_input_contract']);contract['exterior_reference']=E;contract['exterior_status']='proposed same tent, exact pixels not yet approved'
        replace(tree,'identity_status','author-approved-P9W1-empty-interior-environment-canon',0);replace(tree,'environment_canon',env,0);replace(tree,'canonical_input_contract',contract,0)
        after=before
        for a,b,text in sorted(edits,key=lambda e:(e[0],e[1]),reverse=True):after=after[:a]+text+after[b:]
        parsed=yaml.safe_load(after)
        for k,v in data.items():
            if k not in ('styles','identity_status','environment_canon','canonical_input_contract'):assert parsed[k]==v,k
        for st,entries in data['styles'].items():
            if not isinstance(entries,dict):assert parsed['styles'][st]==entries;continue
            for k,v in entries.items():
                if st=='foglar' and k==K:continue
                assert parsed['styles'][st][k]==v,(st,k)
        assert parsed['styles']['foglar'][EK]==ext
        graph=ET.fromstring(old_graph);ev=graph.find('evidence');nodes=graph.find('nodes');edges=graph.find('edges')
        for key,path,text in [('interior-approved',approval,'Ok accepts the last-shown exact empty interior environment reference only; new exterior and entering scene remain unplaced proposals.'),('exterior-creation','00_draft/archive/'+T+'/creation01.json','One actual built-in request / one interior-master input creates new empty exterior shell. No previous exterior source, no pixel edits, no measured geometry claim.')]:
            n=ET.SubElement(ev,'record',id='tent-outside-'+key,source=path,sha256=sha(R/path),locator='whole-file');ET.SubElement(n,'excerpt').text=text
        old_empty=nodes.find("image[@id='tent-P9W1-empty']");old_empty.set('evidence',old_empty.get('evidence')+' tent-outside-interior-approved');old_empty.find('label').text='Author-approved empty interior tent master'
        ref=graph.find("references/reference[@role='body-master']");ref.set('evidence',ref.get('evidence')+' tent-outside-interior-approved');ref.text='Current author-approved EMPTY INTERIOR environment master; no character identity master change.'
        n=ET.SubElement(nodes,'image',id='tent-outside-empty',source=E,sha256=sha(R/E),width='1536',height='1024',style='foglar',scope='reference',entry=EK,evidence='tent-outside-exterior-creation');ET.SubElement(n,'label').text='New empty exterior — inferred same shell, pending exact review'
        prompt=(P/'01-empty-exterior.txt').read_text();n=ET.SubElement(nodes,'prompt',id='tent-outside-prompt',origin='recorded',source='prompts/'+T+'/01-empty-exterior.txt',sha256=hashlib.sha256(prompt.encode()).hexdigest(),evidence='tent-outside-exterior-creation');ET.SubElement(n,'label').text='Actual submitted one-input exterior prompt';ET.SubElement(n,'text').text=prompt
        for name,parent,role in [('parent','tent-P9W1-empty','parent'),('prompt','tent-outside-prompt','prompt')]:ET.SubElement(edges,'edge',id='tent-outside-edge-'+name,**{'from':parent,'to':'tent-outside-empty'},role=role,certainty='documented',evidence='tent-outside-exterior-creation')
        ET.SubElement(graph.find('references'),'reference',node='tent-outside-empty',role='proposed-exterior-master',evidence='tent-outside-exterior-creation').text='Unplaced exterior proposal of same approved interior, not automatic page activation.'
        gp=R/'04_objects/tent/source/tent-P9W1-environment-canon-v01.yaml';old_design=gp.read_bytes();design=yaml.safe_load(old_design);design['status']='author-approved-empty-interior; exterior-proposal-pending-review';design['interior_approval_record']=approval;design['exterior']=dict(image=E,sha256=sha(R/E),status='generated-proposal-pending-review',geometry='Newly inferred oblique front shell, high canvas sides, pitched ridge, one tied-open entrance, guy ropes/pegs and low sill.',medical_mark='New proposed dark cross on pale cloth above entrance.',creation_record='00_draft/archive/'+T+'/creation01.json',no_measured_dimensions=True)
        try:
            atomic(p,after.encode());ET.indent(graph,space='  ');atomic(graph_path,ET.tostring(graph,encoding='utf-8',xml_declaration=True));atomic(gp,yaml.safe_dump(design,allow_unicode=True,sort_keys=False,width=100).encode());checked=load_lineage(R,graph_path);assert not checked['warnings'],checked['warnings'];sync=synchronize(R)
        except Exception:
            atomic(p,before.encode());atomic(graph_path,old_graph);atomic(gp,old_design);raise
        js(A/'registration.json',dict(status='PASS',interior_approved=I,exterior_proposal=E,scene_proposal_unplaced=idx['calls'][2]['native_output'],previous_other_catalog_entries_and_root_fields_exact=True,existing_source_creation_history_preserved=True,lineage_added_nodes=2,lineage_added_edges=2,lineage_validation='PASS',source_storage_sync=sync,character_canon_changes=False))

registry_before=read_registry(R)
for call in idx['calls'][:1]:
    path=call['native_output'];size=call['native_size'];_store_digest(R,sha(R/path),dict(path=path,output_px=size,returned_px=size,operation='fit',samples_per_output_pixel=[1.0,1.0],evidence='Actual built-in returned native byteexact; no post-tool resampling; '+str((A/f"creation{call['attempt']:02}.json").relative_to(R))))
assert all(read_registry(R)[h]==v for h,v in registry_before.items())
changes=dict(calls=3,prompt_bytes=sum(len((R/c['prompt']).read_bytes()) for c in idx['calls']),input_images=5,image_bytes=sum((R/i['path']).stat().st_size for c in idx['calls'] for i in c['direct_inputs']))
receipt=A/'usage-receipt.json';assert not receipt.exists();js(receipt,dict(status='prepared-once',month='2026-12',changes=changes));add(R,'2026-12',changes);js(receipt,dict(status='counted-once',month='2026-12',changes=changes,extra_MODEL_preparations=0))
changed={p:dict(before=h,after=sha(R/p)) for p,h in base['controlled'].items() if sha(R/p)!=h}
assert not set(changed)-{'04_objects/tent/tent.yaml','04_objects/tent/lineage.xml','04_objects/nurse/nurse.yaml'},changed
assert all(sha(R/p)==h for p,h in base['controlled'].items() if p.startswith('02_pages/'))
places=json.loads((A/'placement.json').read_text());js(A/'verification-final.json',dict(status='exterior-canon-and-P7W1-arrival-proposals-created',interior_accepted=True,exterior_approval_pending=True,scene_approval_pending=True,actual_model_calls=3,actual_direct_file_uses=5,preprocessing='one lossless headless native garment crop, zero MODEL',current_page_XML_and_layout_exact=True,P9W1_exact=True,no_native_pixel_alpha_edits=True,new_page_snapshots=0,no_page_activation=True,scene_created_as_one_whole_native=True,anatomical_right_leg_near_Spike_in_final_rear_view=True,all_six_shoes_and_support_contacts_visible=True,lineage='PASS',placements=places,external_metadata_changes={p:v for p,v in changed.items() if p=='04_objects/nurse/nurse.yaml'},native_sampling='exterior actual returned1:1 globally registered; cache scene natives measured through staged XML only; old registry records preserved',repository_usage='3calls5files counted once',print_approval=False))
print(json.dumps(dict(status='READY-unplaced',exterior=E,scene=idx['calls'][2]['native_output'],current_pages_exact=True,actual_model_calls=3,actual_direct_inputs=5)))
