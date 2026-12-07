from pathlib import Path
from copy import deepcopy
import hashlib,json,re,sys,xml.etree.ElementTree as ET
import yaml
from PIL import ImageChops
root=Path('/Users/landrisek/workspace/my-red-star');sys.path.insert(0,str(root))
from render import xml
from render.edit import signature,validate_page_change
from orchestrator.proof_cache import page_proof
from orchestrator.composition_variants import catalog,authored_source
e=Path(__file__).parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(name):return json.loads((e/name).read_text())
before=(e/'before-page16.xml').read_bytes();page=root/'02_pages/page16.xml';after=page.read_bytes()
old=xml.parse(before);new=xml.parse(after)
oldnodes={n.get('key'):signature(n) for n in old.findall('render/layer')}
newnodes={n.get('key'):signature(n) for n in new.findall('render/layer')}
assert all(newnodes[k]==v for k,v in oldnodes.items())
snaps=re.findall(rb'<snapshot\b.*?</snapshot>',before,re.S)
assert all(s in after for s in snaps)
assert len(re.findall(rb'<snapshot\b',after))==len(snaps)+1
assert authored_source(old,'P16W5')==authored_source(new,'P16W5')
assert old.find("windows/window[@id='P16W5']").get('renderMode')==new.find("windows/window[@id='P16W5']").get('renderMode')=='layers'
image_before,_=page_proof(root,page,before);image_after,_=page_proof(root,page,after)
assert ImageChops.difference(image_before.convert('RGBA'),image_after.convert('RGBA')).getbbox() is None
validate_page_change(root,page,after,before=before)
c4,c5=load('creation04.json'),load('creation05.json')
for c in (c4,c5):
    assert (root/c['native_output']).read_bytes()==Path(c['native_original']).read_bytes()
    assert sha(root/c['native_output'])==c['native_sha256']
    assert c['actual_direct_input_uses']==4 and c['usage_recorded']
    for inp in c['actual_inputs']:assert sha(root/inp['path'])==inp['sha256']
    assert sha(root/c['actual_prompt'])==c['prompt_sha256']
concurrent_catalog_changes=[]
for subject in ('adela','daniel','workday-refs'):
    a=yaml.safe_load((root/f'04_objects/{subject}/{subject}.yaml').read_text())
    b=yaml.safe_load((e/f'before-{subject}.yaml').read_text())
    assert {k:v for k,v in a.items() if k!='styles'}=={k:v for k,v in b.items() if k!='styles'}
    for style,entries in b['styles'].items():
        for key,entry in entries.items():
            if key not in a['styles'][style]:
                concurrent_catalog_changes.append({'subject':subject,'style':style,'missing_now':key,
                    'note':'Concurrent catalog removal after this task optimistic write; preserved, not restored.'})
                continue
            if entry.get('provenance') is not None:
                assert a['styles'][style][key]['provenance']==entry['provenance'],(subject,key,'provenance changed')
assert not load('frame-audit05.json')
assert load('quality-audit05.json')['print_quality_pass']
assert any(not i['active'] and i['image']==c5['native_output'] for g in catalog(root,new,'P16W5') for i in g['items'])
lineage=load('lineage-validation.json')
pages=load('before-pages-sha256.json')
concurrent=[p for p,digest in pages.items() if p!='02_pages/page16.xml' and (not (root/p).exists() or sha(root/p)!=digest)]
verification={
    'status':'single-Adela-navel-D15-own-face-whole05-proposal-OFF',
    'native_output':c5['native_output'],'native_sha256':c5['native_sha256'],'native_size':c5['native_size'],
    'native_bytes_equal_tool_original':True,'actual_new_MODEL_calls':2,'actual_new_direct_image_inputs':8,
    'inputs_each_call':'DIRECT whole D15 + EXACT SAME D15 native head + DIRECT whole approved additional chmel A12 + actual NONCHARACTER pen',
    'previous_person_scene_candidate_input':False,'native_edit_resize_alpha_repair':False,
    'internal04_QA_contact_failure_retained_unchanged_not_author_rejection_never05input':True,
    'old03_scoped_duplicate_navel_and_apparent_face_age_changes_requested':True,
    'old_actual_creation_provenance_preserved':True,
    'reading_proposal_chain_totals':{'actual_calls':5,'actual_direct_input_uses':21},
    'usage_counted_once_not_per_catalog':True,'new05_OFF_both_modes_and_available_in_composition_picker':True,
    'current_live_solo_C09_and_full_page_RGBA_exact':True,'all_old_rendernodes_geometry_flags_exact':True,
    'all_old_frozen_RAW_exact':True,'old_snapshot_count':len(snaps),'new_actual_MODEL_snapshots':1,
    'actual_MODEL_snapshot_inputs':4,'new_LOCAL_snapshots':0,'internal04_page_cards_or_snapshots':0,
    'source_hashes_and_global_Adela_Daniel_roots_exact':True,'guard_frame_min300_pass':True,
    'native_sampling_ppi':load('placement05.json')['native_sampling_ppi'],
    'lineage_old_nodes_edges_refs_policy_construction_exact':lineage['all_old_nodes_edges_prompts_refs_policy_construction_exact'],
    'lineage_full_graph':lineage,
    'other_pages_written_by_task':0,'concurrent_other_page_changes_observed':concurrent,
    'concurrent_other_catalog_entry_removals_observed':concurrent_catalog_changes,
    'new_exact_native_author_approved':False,'production_print_approved':False,
    'visual_review':'visual-review05.json','framed_proposal':load('placement05.json')['framed_preview'],
}
(e/'verification-final.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n')
agents=root/'AGENTS.md';raw=agents.read_text()
note='CURRENT P16W5 SINGLE NAVEL / DANIEL15 OWN FACE WHOLE05 PROPOSAL 2026-12-05: Author "Adela ma 2 pupíky a Daniel nám zase nejak omládl" requests scoped03 navel/face-age correction. TWOactualfresh builtins/EIGHTtrue inputuses total; EACH ONLY DIRECTwholecurrentD15 + EXACT SAME ownnativeHEAD370x330/crop330,0,700,330 +WHOLEapprovedchmelA12 +actualNONCHARpen. ZEROprevious03/04/people-scene/candidate/ground/shirtprop inputs. Actual04 native1536x1024RGB/789bc7b9d4ea67b7eff5eebb34711b76a4c386b4912689159ae35592a891fbb0 retained unchanged in04_objects/daniel/foglar/P16W5-reading-D15-face-Adela-one-navel-QA-contact-native04.png INTERNALspatialQA: better navel/face but parallel heads/contactmiss, no card/snapshot/notauthorrejected/NEVER05input. Final05 native1536x1024RGB/33ec0e1b6b4df187ed2d88912db66091a17416b68ff60d0ab5481fadb1370379 byteexact 03_composition/foglar/016_017/P16W5-reading-D15-own-face-one-Adela-navel-belly-headrest-whole-native05.png: ONE A navel, D facecloserto own15 nativeHEAD, headatnearupperbelly/Dshouldersground/book; Acontinuousbody/tworaisedknees/plantedbarefeet. Returned BOTH A hands atDhair, foregroundextendedDleg nativebottomcropped; honest manualQA/occludedjoints uncalibrated/exactlikenessawaitsreview. ONE new05 OFF BOTHmodescard/sameuniform758/1536~607.92PPI +ONEactual4inputMODELsnapshot, ZEROnewLOCALsnapshots. CurrentACTIVE soloC09/fullpageRGBA/selected/mode/ALLoldrendernodes/frozenRAW and globalD15/A11/additionalchmelA12 roots EXACT. Old03native/actualcreation retained with scopednavel/faceagechangesrequested only. A/D catalogs shareTWOcalls NOTfour; EIGHTactualparentuses appended; usageONCE2/8, totalreadingchainFIVEcallsTWENTYONEinputs. Dlineage rawappend actual04/05/prompt/8trueinputedges/2promptedges/scoped03feedback, ZERO04to05 generationedge/oldnode-policy-masterrefs-constructionedits. Fullgraph SAME unrelated missingP4W1 inventorynode baselineerror; newnode/edge checks pass beforethatcheck. Guard/frame/min300 PASS/noactivation/globalpromotion/nativeedit/garment-removal/productionprintapproval. Evidence00_draft/archive/P16W5-reading-single-navel-D15-face-2026-12-05/ incl request04-05/creation04-05/placement05/visual-review05/lineage-validation/verification-final; promptprompts/P16W5-reading-D15-own-face-one-Adela-navel-clear-belly-headrest-whole05.md; framedproposalexports/P16W5-Adela-Daniel-reading/P16W5-one-navel-D15-face-proposal05.png. Supersedes only03current navel/apparent-face-age/proposal direction, notliveC09 or actualcreationhistory.'
assert note not in raw
prefix='## Pracovní data Codexu\n\n';assert raw.startswith(prefix)
agents.write_text(prefix+note+'\n\n'+raw[len(prefix):])
print(json.dumps({'verified':True,'new_calls':2,'new_inputs':8,'page_live_RGBA_exact':True,'proposal05_OFF':True,'otherpage_concurrent':concurrent},ensure_ascii=False))
