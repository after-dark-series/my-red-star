from pathlib import Path
from copy import deepcopy
import hashlib, json, re, sys, textwrap, xml.etree.ElementTree as ET
import yaml

root = Path('/Users/landrisek/workspace/my-red-star')
sys.path.insert(0,str(root))
from orchestrator.object_lineage import load_lineage
evidence = Path(__file__).parent
erel = evidence.relative_to(root).as_posix()
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(name,value): (evidence/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
creations = {n:json.loads((evidence/f'creation{n:02}.json').read_text()) for n in (4,5)}
calls = {n:f'P16W5-reading-single-navel-D15-face-20261205-{n:02}' for n in (4,5)}
placement = json.loads((evidence/'placement05.json').read_text())
old03 = 'P16W5-reading-fresh-D15-A12-natural-leg-chains-whole-native03'
sources = creations[5]['actual_inputs']

def raw_replace_entry(raw,key,value):
    token = '    '+key+':\n'
    start = raw.index(token)
    match = re.search(r'(?m)^(?:    [^ \n][^\n]*:|  [^ \n][^\n]*:|[^ \n][^\n]*:)',raw[start+len(token):])
    end = start+len(token)+match.start() if match else len(raw)
    chunk = textwrap.indent(yaml.safe_dump({key:value},allow_unicode=True,sort_keys=False,width=110),'    ')
    return raw[:start]+chunk+raw[end:]

catalog_notes=[]
for subject in (() if (evidence/'catalog-updates.json').exists() else ('daniel','adela','workday-refs')):
    path=root/f'04_objects/{subject}/{subject}.yaml'
    raw=path.read_text(); data=yaml.safe_load(raw); expected=deepcopy(data)
    backup=evidence/f'before-{subject}.yaml'
    if not backup.exists(): backup.write_text(raw)
    changes={}
    entries=expected['styles']['foglar']
    if subject in ('adela','daniel'):
        entry=entries[old03]
        original_provenance=deepcopy(entry['provenance'])
        entry.setdefault('review_history',[]).append(deepcopy(entry['review']))
        entry['status']='author-changes-requested-Adela-duplicate-navel-and-Daniel-apparent-face-age-reading03'
        entry['candidate']=False
        entry['review']={
            'status':'scoped-navel-and-Daniel-face-age-changes-requested',
            'author_feedback':erel+'/author-feedback03.json',
            'superseded_by':creations[5]['native_output'],
            'native_and_original_creation_provenance_preserved':True,
            'author_approved_exact_new_pixels':False,'global_canon_promoted':False,
            'production_print_approved':False,
        }
        assert entry['provenance']==original_provenance
        changes[old03]=entry
        for n in (4,5):
            c=creations[n]; key=Path(c['native_output']).stem
            assert key not in entries
            entry={
                'image':c['native_output'],
                'name':('P16W5 QA04 — jeden pupík a Daniel15, nevyhovující vzájemná poloha' if n==4 else 'P16W5 návrh05 — jediný pupík, Daniel15 a čtení s hlavou na břiše'),
                'sha256':c['native_sha256'],'native_size':c['native_size'],'mode':c['mode'],
                'status':('internal-QA-contact-missed-not-author-rejection' if n==4 else 'generated-one-navel-D15-own-face-belly-headrest-proposal-OFF-P16W5'),
                'canonical':False,'candidate':n==5,'content':'whole-coherent-two-person-contact-composition',
                'members':['adela','daniel'],'adult':True,'age_years':18,
                'referenced_in':([] if n==4 else [{'page':'02_pages/page16.xml','window':'P16W5',
                    'object':placement['key'],'role':'disabled-whole-MODEL-proposal-both-modes','active':False}]),
                'provenance':{
                    'type':'builtin-fresh-WHOLE-D15-and-SAME-native-HEAD-plus-approved-chmel-A12-and-actual-pen',
                    'shared_actual_MODEL_call_id':calls[n],'actual_builtin_calls':1,'actual_direct_input_uses':4,
                    'same_single_actual_call_shared_in_two_subject_catalogs_NOT_two_calls':True,
                    'actual_inputs':c['actual_inputs'],'actual_prompt':c['actual_prompt'],
                    'actual_prompt_sent_sha256':c['prompt_sha256'],'actual_request':erel+f'/request{n:02}.json',
                    'creation_record':erel+f'/creation{n:02}.json','native_original':c['native_original'],
                    'native_byteexact_copy':True,'previous_person_scene_candidate_input':False,
                    'previous_environment_or_garment_prop_image_input':False,
                    'native_retouch_resize_alpha_repair':False,
                },
                'review':{
                    'status':'internal-QA-spatial-revision' if n==4 else 'awaiting-author-review',
                    'author_approved_exact_new_pixels':False,'active_in_pages':False,
                    'global_canon_promoted':False,'production_print_approved':False,
                    'record':erel+('/creation04.json' if n==4 else '/visual-review05.json'),
                },
            }
            if n==4:
                entry['review']['note']=c['visual_QA']
                entry['review']['never_input_to05']=True
            else: entry['proposed_placement']=placement
            entries[key]=entry
            newchunk=textwrap.indent(yaml.safe_dump({key:entry},allow_unicode=True,sort_keys=False,width=110),'    ')
            raw=raw.replace('  foglar:\n','  foglar:\n'+newchunk,1)
    actual_uses=0
    for source in sources:
        if source['path'].split('/')[1] != subject: continue
        matches=[(k,v) for k,v in entries.items() if v.get('image')==source['path']]
        assert len(matches)==1, (subject,source['path'],len(matches))
        key,entry=matches[0]
        for n in (4,5):
            use={
                'output':creations[n]['native_output'],'role':source['role'],
                'input_sha256':source['sha256'],'request':erel+f'/request{n:02}.json',
                'shared_actual_call_id':calls[n],'actual_direct_files_from_this_source':1,
                'not_an_additional_model_call':True,
            }
            if source.get('native_crop'): use['native_crop']=source['native_crop']
            entry.setdefault('generation_uses',[]).append(use)
            actual_uses+=1
        changes[key]=entry
    for key,value in changes.items(): raw=raw_replace_entry(raw,key,value)
    assert yaml.safe_load(raw)==expected
    assert {k:v for k,v in data.items() if k!='styles'}=={k:v for k,v in expected.items() if k!='styles'}
    assert path.read_text()==(evidence/f'before-{subject}.yaml').read_text(), 'Concurrent catalog update: reload before writing.'
    path.write_text(raw)
    catalog_notes.append({'subject':subject,'new_output_entries':2 if subject!='workday-refs' else 0,
        'actual_source_uses_appended':actual_uses,'global_roots_unchanged':True})
if catalog_notes: write('catalog-updates.json',catalog_notes)
else: catalog_notes=json.loads((evidence/'catalog-updates.json').read_text())

lineage=root/'04_objects/daniel/lineage.xml'
raw=lineage.read_text(); old=ET.fromstring(raw)
(evidence/'before-daniel-lineage.xml').write_text(raw)
all_old={n.get('id'):ET.tostring(n) for n in old.iter() if n.get('id')}
old_refs=[ET.tostring(n) for n in old.find('references')]
old_policy={tag:ET.tostring(old.find(tag)) for tag in ('drawingPolicy','scope','construction')}
ev=[]; nodes=[]; edges=[]; refs=[]
def element(tag,attrs,text=None):
    n=ET.Element(tag,attrs)
    if text is not None: n.text=text
    return n
def add_evidence(eid,source,excerpt):
    n=element('record',{'id':eid,'source':source,'sha256':sha(root/source),'locator':'whole-file'})
    ET.SubElement(n,'excerpt').text=excerpt
    ev.append(n)
for number in (4,5):
    c=creations[number]; suffix=f'P16W5-one-navel-D15-face{number:02}-20261205'
    eid='ev-'+suffix; iid='img-'+suffix; pid='prompt-'+suffix
    add_evidence(eid,erel+f'/creation{number:02}.json',
        'ONE actual fresh built-in whole scene from FOUR direct original files: whole D15, EXACT SAME native D15 head, whole approved chmel A12, actual NONCHARACTER pen. No previous person scene/candidate input; native exact. '+('Internal spatial QA, retained without a page card, never05 input.' if number==4 else 'New unapproved OFF proposal05, single Adela navel and closer D15 face.'))
    attrs={'id':iid,'source':c['native_output'],'sha256':c['native_sha256'],
        'width':str(c['native_size'][0]),'height':str(c['native_size'][1]),'style':'foglar',
        'scope':'support' if number==4 else 'chapter','entry':Path(c['native_output']).stem,'evidence':eid}
    node=element('image',attrs)
    ET.SubElement(node,'label').text=f'P16W5 čtení{number:02} — jeden pupík, tvář Daniel15'
    ET.SubElement(node,'note').text='Whole native exact; new pixels not author approved. No03/04-to05 generation edge.'
    nodes.append(node)
    p=element('prompt',{'id':pid,'origin':'recorded','source':c['actual_prompt'],
        'sha256':c['prompt_sha256'],'evidence':eid})
    ET.SubElement(p,'label').text=f'P16W5 actual fresh prompt{number:02}'
    ET.SubElement(p,'text').text=(root/c['actual_prompt']).read_text()
    nodes.append(p)
    for index,source in enumerate(c['actual_inputs'],1):
        matches=[n for n in old.findall('nodes/image') if n.get('source')==source['path'] and n.get('sha256')==source['sha256']]
        assert matches, source['path']
        e=element('edge',{'id':f'edge-{suffix}-input{index}','from':matches[-1].get('id'),'to':iid,
            'role':('identity' if index in (1,3) else 'face' if index==2 else 'style'),
            'certainty':'documented','evidence':eid})
        ET.SubElement(e,'note').text=source['role']
        edges.append(e)
    edges.append(element('edge',{'id':'edge-'+suffix+'-prompt','from':pid,'to':iid,
        'role':'prompt','certainty':'documented','evidence':eid}))
fid='ev-P16W5-one-navel-D15-face-author-feedback03-20261205'
add_evidence(fid,erel+'/author-feedback03.json','Author identifies duplicate Adela navel and Daniel apparent age drift in03. Scoped scene correction; no global D15 or A12 canon rejection. Old03 native and actual original creation immutable.')
refs.append(element('reference',{'node':'img-P16W5-reading-clean-canon-legs03-20261205',
    'role':'author-navel-and-apparent-face-age-changes-requested-reading03','evidence':fid},
    'Scoped03 feedback only; whole native and original actual generation inputs retained unchanged.'))
for tag,items in [('evidence',ev),('nodes',nodes),('edges',edges),('references',refs)]:
    addition='\n'.join(ET.tostring(n,encoding='unicode') for n in items)+'\n  '
    assert raw.count('</'+tag+'>')==1
    raw=raw.replace('</'+tag+'>',addition+'</'+tag+'>',1)
new=ET.fromstring(raw)
assert all(ET.tostring(next(n for n in new.iter() if n.get('id')==key))==value for key,value in all_old.items())
assert [ET.tostring(n) for n in new.find('references')][:len(old_refs)]==old_refs
assert all(ET.tostring(new.find(tag))==value for tag,value in old_policy.items())
assert lineage.read_text()==(evidence/'before-daniel-lineage.xml').read_text()
lineage.write_text(raw)
validation={'new_actual_MODEL_nodes':2,'new_recorded_prompt_nodes':2,'actual_direct_input_edges':8,
    'prompt_edges':2,'previous03_or04_to05_generation_edge':False,
    'all_old_nodes_edges_prompts_refs_policy_construction_exact':True}
try:
    load_lineage(root,lineage)
    validation['valid']=True
except ValueError as exc:
    validation['valid']=False
    validation['baseline_preexisting_global_inventory_error']=str(exc)
    prior=json.loads((root/'00_draft/archive/P16W5-reading-clean-avatar-restart-legs-2026-12-05/lineage-validation.json').read_text())
    assert str(exc)==prior['baseline_preexisting_global_inventory_error'], str(exc)
    validation['new_nodes_prompt_edges_passed_validation_before_that_check']=True
write('lineage-validation.json',validation)
print(json.dumps({'catalogs':catalog_notes,'lineage':validation},ensure_ascii=False))
