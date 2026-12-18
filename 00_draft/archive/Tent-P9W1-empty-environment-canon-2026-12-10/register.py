"""Create the author-requested tent reference without changing existing artwork."""
from pathlib import Path
import copy,hashlib,json
import xml.etree.ElementTree as ET
import yaml
from PIL import Image
from render import assets,xml
from orchestrator.planning import locked
from orchestrator.asset_storage import atomic,synchronize
from orchestrator.object_lineage import load_lineage

R=Path.cwd();T='Tent-P9W1-empty-environment-canon-2026-12-10';A=R/'00_draft/archive'/T;P=R/'prompts'/T
N='04_objects/tent/foglar/tent-P9W1-empty-environment-canon-native01.png';S='03_composition/foglar/006_007/P9W1-original-tent-three-cast-soft-abdomen-native01.png';K=Path(N).stem
CR='00_draft/archive/'+T+'/creation01.json';REQ='00_draft/archive/'+T+'/author-request.json';G='04_objects/tent/source/tent-P9W1-environment-canon-v01.yaml';PB='prompts/'+T+'/canon-prompt-block-v01.md'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def js(p,d):atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
assert not (A/'verification-final.json').exists(),'Canon already registered.'
cr=json.loads((R/CR).read_text());baseline=json.loads((A/'baseline.json').read_text());assert sha(R/N)==cr['native_sha256'];assert sha(R/S)==baseline['source_sha256']
js(R/REQ,dict(date='2026-12-10',instruction='Udelal bych novy kanon stanu podle P9W1',scope='Create new tent environment canon from exact approved P9W1, including an empty working master. No automatic existing page activation or new character masters.',new_empty_pixels_author_reviewed=False))
design=dict(version=1,id='tent-P9W1-environment-v01',status='author-requested-environment-canon; new-empty-pixels-await-review',source_scene=S,source_sha256=sha(R/S),empty_reference=N,empty_sha256=sha(R/N),authority='Exact author-selected approved P9W1 environment/camera/pen; newly completed occluded room surfaces are a generated derivative, not observed measurements.',coordinate_system='Positions below refer to the master image; they are not physical left/right coordinates of a measured floor plan.',physical_dimensions='Not established or measured; do not inherit old 4x6m proposal dimensions as facts.',anchors=dict(entrance='Single open canvas entrance at the left of the master, distant tents/conifers outside.',structure='Pitched canvas roof and walls with rough timber support poles, tied joints, high rear crosspole and center-right vertical support.',lantern='One kerosene lamp upper right, hanging from the same structural bay; project its actual position when camera changes.',supplies='Stack of rectangular wooden supply chests at rear center-right, folded towels above; same silhouettes, straps and order.',preparation='Small cropped foreground table at left with basin, closed first-aid case/cross, medicine bottles, folded cloth and bandage roll.',seat='One low wooden work seat in the foreground center, where the nurse sits in approved P9W1.',working_space='Clear floor between the near worktable and back-wall supplies.'),cot=dict(visible_in_master=False,rule='The master does not establish a cot location. For treatment panels requiring a cot, use the relevant author-approved scene placement as an explicitly separate continuity input; do not infer an extra visible cot from this empty view.'),drawing=dict(primary=S,empty_master=N,technique='Variable dry ink contours, selected black shadows, economical diagonal hatching, quiet light areas and warm pale cream paper.',character_identity_authority='Separate current own cast canons; environment image never supplies a person identity.'),reuse=dict(required_direct_reference=N,secondary_scene_reference=S,source_viewport_excluding_drawn_outer_border=[20,20,1516,1004],source_border_note='The actual returned native retains a thin drawn border despite the prompt. Keep native immutable; exclude it only by whole-view crop in XML when needed.',transforms='Uniform scale/rotation/clip in canonical XML, disposable previews; no per-position flattened variants.',new_camera='Project the same fixed scene anchors into the requested camera; never reset furniture to image-left/image-right after reversing a view.'),forbidden_drift=['No extra entrance, window, cabinet, working table or lamp.','No generic symmetric catalog room or inherited older production-tent camera.','No people or discarded clothes in the reusable empty master.','No exact production print/DPI certification from this reference alone.'],creation_record=CR,request_record=REQ)
atomic(R/G,yaml.safe_dump(design,allow_unicode=True,sort_keys=False,width=100).encode())
block='''# Stan ošetřovny — kánon odvozený z P9W1

Povinná přímá obrazová předloha prostředí: `04_objects/tent/foglar/tent-P9W1-empty-environment-canon-native01.png`.
Autoritou pro původní prostor a kresbu je schválené `03_composition/foglar/006_007/P9W1-original-tent-three-cast-soft-abdomen-native01.png`.

Zachovej tentýž plátěný stan, konstrukční pole a vazby: vstup v levém okraji základního záběru, lampa pod pravým horním konstrukčním polem, kufry s ručníky vzadu, pracovní stolek s mísou a léky v levém popředí, nízké pracovní sedátko před kufry. Při změně kamery promítej stejné fyzické vztahy; nepřesouvej vybavení jen proto, aby zůstalo na stejné straně obrázku. Polohu lehátka tato předloha neukazuje; případné potřebné lehátko řídí konkrétní schválený záběr jako samostatný návaznostní vstup.

Kresli nepravidelnou živou perokresbou P9W1, se selektivními černými plochami, úsporným směrovým šrafováním a klidnými světlými místy na teplém krémovém papíru. Postavy mají vlastní současné kánony. Nevymýšlej další vstup, okna, lampu ani skříně. Prázdná předloha je nové dokreslení zakrytých ploch, nikoli přesný půdorys nebo změřené rozměry. Nová prázdná kresba čeká na autorskou pixelovou kontrolu.

Native PNG ponech beze změn. Tenký kreslený obvod předlohy při sazbě vyluč celkovým XML ořezem; polohy/měřítka/klipy drž v XML a náhledy v cache. Tato změna kánonu sama nepřepíná žádné hotové okno.
'''
atomic(R/PB,block.encode())

with locked(R):
    catalog=R/'04_objects/tent/tent.yaml';before=catalog.read_text();data=yaml.safe_load(before);tree=yaml.compose(before)
    def pair(node,key):return next(v for k,v in node.value if k.value==key)
    foglar=pair(pair(tree,'styles'),'foglar');assert K not in data['styles']['foglar']
    entry=dict(image=N,name='Stan ošetřovny — nový prázdný kánon podle P9W1',sha256=sha(R/N),native_size=[1536,1024],mode='RGB',canonical=True,status='author-requested-environment-canon-pending-exact-pixel-review',content='empty-environment-master',members=['tent','supply-chests','work-seat','preparation-table'],referenced_in=[],reference_roles=['current-author-requested-empty-environment-master'],provenance=dict(type='MODEL builtin image_gen; exact one direct approved P9W1 source; people removal and hidden-surface completion',record=CR,prompt='prompts/'+T+'/01-empty-master.txt',actual_model_calls=1,actual_direct_input_uses=1,parent_images=[S],native_png_unchanged=True,source_pixel_identity_claimed=False),review=dict(author_requested=True,source_scene_author_approved=True,exact_new_pixels_author_reviewed=False,page_activation=False,production_print_approved=False),environment_contract=G,shared_lineage='04_objects/tent/lineage.xml')
    additions=dict(identity_reference=N,identity_status='author-requested-new-empty-environment-canon-awaiting-pixel-review',identity_notes='Nový kánon STANU odvozený přímo ze schváleného P9W1. Nejde o kánon postav. Historické kresby a jejich schválení zůstávají platnou historií; žádné okno se automaticky nepřekresluje.',environment_canon=dict(version=1,id='tent-P9W1-environment-v01',image=N,sha256=sha(R/N),geometry=G,prompt_block=PB,approved_scene_authority=S,approved_scene_sha256=sha(R/S),status='author-selected-P9W1-source; new-empty-master-created-pending-pixel-review',request_record=REQ,creation_record=CR,character_identity_authority='Separate current own character canons, unchanged'),canonical_input_contract=dict(required_direct_reference=N,environment_rules=G,prompt_block=PB,source_scene_authority=S,no_old_production_tent_substitution=True,character_sources='Use each current own character master separately.',existing_page_activation=False))
    assert not set(additions)&set(data),set(additions)&set(data)
    pos=before.rfind('\n',0,foglar.end_mark.index)+1
    new_entry=''.join('    '+line+'\n' for line in yaml.safe_dump({K:entry},allow_unicode=True,sort_keys=False,width=100).splitlines())
    after=before[:pos]+new_entry+before[pos:]
    after+='\n'+yaml.safe_dump(additions,allow_unicode=True,sort_keys=False,width=100)
    parsed=yaml.safe_load(after)
    for k,v in data.items():
        if k!='styles':assert parsed[k]==v,k
    for st,entries in data['styles'].items():
        if isinstance(entries,dict):
            for k,v in entries.items():assert parsed['styles'][st][k]==v,(st,k)
        else:assert parsed['styles'][st]==entries
    graph=ET.Element('objectLineage',version='1',subject='tent',catalog='04_objects/tent/tent.yaml')
    scope=ET.SubElement(graph,'scope',chapter='00_draft/plot.md',firstPage='9',lastPage='9')
    ET.SubElement(scope,'page',source='02_pages/page9.xml')
    ET.SubElement(scope,'note').text='Actual new empty-master creation anchored to source P9W1; existing P9 tent operands are observed support only, not inferred ancestry. Existing upstream creation remains in its source lineage.'
    ev=ET.SubElement(graph,'evidence')
    for key,path,text in [('request',REQ,'Author explicitly requests new tent canon based on approved P9W1. Empty native exact pixels have not been independently approved.'),('creation',CR,'ONE actual built-in request, ONE direct image file, unchanged native output; occluded surface completion, no local pixel edits.'),('source-approval','00_draft/archive/P9W1-original-tent-author-approved-2026-12-10/approval.json','Exact P9W1 author-approved active source scene; this approval does not independently approve new empty native pixels.')]:
        e=ET.SubElement(ev,'record',id='tent-P9W1-'+key,source=path,sha256=sha(R/path),locator='whole-file');ET.SubElement(e,'excerpt').text=text
    nodes=ET.SubElement(graph,'nodes')
    for key,path,label,evidence in [('source',S,'Approved P9W1 — actual sole direct source','tent-P9W1-source-approval'),('empty',N,'Author-requested empty tent master — new pixels pending review','tent-P9W1-creation tent-P9W1-request')]:
        im=Image.open(R/path);attrs=dict(id='tent-P9W1-'+key,source=path,sha256=sha(R/path),width=str(im.width),height=str(im.height),style='foglar',scope='reference',evidence=evidence)
        attrs['entry']=Path(path).stem;n=ET.SubElement(nodes,'image',**attrs);ET.SubElement(n,'label').text=label
        ET.SubElement(n,'note').text='Native original immutable. Source outer border and generated completion are recorded in the environment contract; no source-pixel identity claim.'
    prompt=(P/'01-empty-master.txt').read_text();n=ET.SubElement(nodes,'prompt',id='tent-P9W1-prompt',origin='recorded',source='prompts/'+T+'/01-empty-master.txt',sha256=hashlib.sha256(prompt.encode()).hexdigest(),evidence='tent-P9W1-creation');ET.SubElement(n,'label').text='Actual submitted one-input removal/completion prompt';ET.SubElement(n,'text').text=prompt
    observed=[]
    p9=xml.read(R/'02_pages/page9.xml')
    old_sources=sorted({l.get('image') for l in p9.findall('render/layer') if l.get('image','').startswith('04_objects/tent/')})
    for i,path in enumerate(old_sources):
        physical=assets.resolve(R,path)
        if not physical.is_file():continue
        im=Image.open(physical);record=dict(path=path,sha256=sha(physical),native_size=list(im.size),role='observed P9 legacy support only; not a new-master generation input or parent');observed.append(record)
        n=ET.SubElement(nodes,'image',id=f'tent-P9W1-observed-support-{i+1}',source=path,sha256=record['sha256'],width=str(im.width),height=str(im.height),style='foglar',scope='support',evidence='tent-P9W1-observed-library')
        ET.SubElement(n,'label').text='Observed prior P9 room operand — '+Path(path).name
        ET.SubElement(n,'note').text='Library/render observation only. Source bytes and actual original history unchanged. ZERO edge to new master; never attached to this model call.'
    observed_path='00_draft/archive/'+T+'/observed-source-page9-operands.json'
    js(R/observed_path,dict(operands=observed,model_calls=0,new_master_inputs=[S],no_inferred_creation_or_ancestry=True))
    e=ET.SubElement(ev,'record',id='tent-P9W1-observed-library',source=observed_path,sha256=sha(R/observed_path),locator='whole-file');ET.SubElement(e,'excerpt').text='Observed old P9 tent operands only, required by scoped library validation. No source was restored, generated, altered or attached to the new model call.'
    edges=ET.SubElement(graph,'edges')
    for key,parent,role in [('source','tent-P9W1-source','parent'),('prompt','tent-P9W1-prompt','prompt')]:ET.SubElement(edges,'edge',id='tent-P9W1-edge-'+key,**{'from':parent,'to':'tent-P9W1-empty'},role=role,certainty='documented',evidence='tent-P9W1-creation')
    refs=ET.SubElement(graph,'references');ET.SubElement(refs,'reference',node='tent-P9W1-empty',role='body-master',evidence='tent-P9W1-request').text='Current author-requested ENVIRONMENT master only, new pixels pending review; no character identity master change.'
    ET.SubElement(refs,'reference',node='tent-P9W1-source',role='style-and-geometry-authority',evidence='tent-P9W1-source-approval').text='Exact source camera/environment/pen selected by author.'
    ET.SubElement(graph,'drawingPolicy').text='Use actual new empty master plus relevant own current characters. Do not copy old production tent to new scenes; maintain visible anchors and refer to source-room contract. Native PNGs immutable, no automatic page activation.'
    graph_path=R/'04_objects/tent/lineage.xml';assert not graph_path.exists()
    try:
        atomic(catalog,after.encode());ET.indent(graph,space='  ');atomic(graph_path,ET.tostring(graph,encoding='utf-8',xml_declaration=True))
        checked=load_lineage(R,graph_path);assert not checked['warnings'],checked['warnings']
        sync=synchronize(R)
    except Exception:
        atomic(catalog,before.encode());graph_path.unlink(missing_ok=True);raise
    js(A/'registration.json',dict(status='complete',new_catalog_entry=K,new_environment_reference=N,new_root_fields=list(additions),all_old_catalog_entries_and_root_fields_exact=True,lineage_nodes=len(nodes),lineage_edges=2,lineage_validation='PASS',storage_sync=sync,old_pages_changed=False,exact_new_pixels_author_approved=False))

controlled=baseline['controlled'];changed={name:dict(before=value,after=sha(R/name)) for name,value in controlled.items() if sha(R/name)!=value}
assert not set(changed)-{'04_objects/tent/tent.yaml'},changed
assert sha(R/S)==baseline['source_sha256'];assert sha(R/N)==cr['native_sha256']
js(A/'verification-final.json',dict(status='author-requested-new-environment-canon-created',source_scene=S,source_sha256=sha(R/S),empty_master=N,empty_sha256=sha(R/N),native_size=[1536,1024],actual_model_calls=1,actual_direct_image_uses=1,native_pixel_alpha_operations=0,new_creation_snapshots=0,all_live_pages_and_layout_exact=True,P9W1_exact=True,all_previous_catalog_entries_and_root_fields_exact=True,all_other_checked_catalogs_lineages_exact=True,lineage_validation='PASS',new_empty_exact_pixels_author_review_pending=True,page_activation=False,character_canon_changes=False,print_approval=False,contract=G,prompt_block=PB,observed_native_outer_border=True,source_drawn_border_exclusion_by_XML_only=[20,20,1516,1004]))
print(json.dumps(dict(status='new-empty-tent-canon-created',native=N,lineage='PASS',all_live_pages_exact=True,new_empty_pixels_approval='pending'),ensure_ascii=False))
