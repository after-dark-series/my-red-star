from pathlib import Path
import hashlib,json,re,sys
import yaml
from PIL import ImageChops
root=Path('/Users/landrisek/workspace/my-red-star');sys.path.insert(0,str(root))
from render import xml
from render.edit import signature,validate_page_change
from orchestrator.proof_cache import page_proof
from orchestrator.composition_variants import catalog,authored_source
e=Path(__file__).parent
def load(n):return json.loads((e/n).read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before=(e/'before-page16.xml').read_bytes();p=root/'02_pages/page16.xml';after=p.read_bytes()
a=xml.parse(before);b=xml.parse(after)
old={n.get('key'):signature(n) for n in a.findall('render/layer')};new={n.get('key'):signature(n) for n in b.findall('render/layer')}
assert all(new[k]==v for k,v in old.items())
snaps=re.findall(rb'<snapshot\b.*?</snapshot>',before,re.S)
assert all(s in after for s in snaps) and len(re.findall(rb'<snapshot\b',after))==len(snaps)+1
assert authored_source(a,'P16W5')==authored_source(b,'P16W5')
assert a.find("windows/window[@id='P16W5']").get('renderMode')==b.find("windows/window[@id='P16W5']").get('renderMode')=='layers'
im1,_=page_proof(root,p,before);im2,_=page_proof(root,p,after)
assert ImageChops.difference(im1.convert('RGBA'),im2.convert('RGBA')).getbbox() is None
validate_page_change(root,p,after,before=before)
c=load('creation06.json');assert (root/c['native_output']).read_bytes()==Path(c['native_original']).read_bytes()
assert sha(root/c['native_output'])==c['native_sha256']
assert c['actual_builtin_calls']==1 and c['actual_direct_input_uses']==4 and c['usage_recorded']
for source in c['actual_inputs']:assert sha(root/source['path'])==source['sha256']
assert sha(root/c['actual_prompt'])==c['prompt_sha256']
assert any(not i['active'] and i['image']==c['native_output'] for g in catalog(root,b,'P16W5') for i in g['items'])
concurrent_catalog=[]
for subject in ('adela','daniel','workday-refs'):
 x=yaml.safe_load((root/f'04_objects/{subject}/{subject}.yaml').read_text())
 y=yaml.safe_load((e/f'write-before-{subject}.yaml').read_text())
 assert {k:v for k,v in x.items() if k!='styles'}=={k:v for k,v in y.items() if k!='styles'}
 for style,entries in y['styles'].items():
  for key,entry in entries.items():
   if key not in x['styles'][style]:concurrent_catalog.append([subject,style,key]);continue
   if 'provenance' in entry:assert x['styles'][style][key]['provenance']==entry['provenance'],(subject,key)
assert not load('frame-audit06.json') and load('quality-audit06.json')['print_quality_pass']
lineage=load('lineage-validation.json')
assert lineage['all_old_nodes_edges_prompts_refs_policy_construction_exact']
baseline=load('before-pages-sha256.json')
concurrent=[name for name,digest in baseline.items() if name!='02_pages/page16.xml' and (not (root/name).exists() or sha(root/name)!=digest)]
verification={
 'status':'author-first-of-latest-pair-side-by-side-layout-fuller-Adela-thighs06-proposal-OFF',
 'native_output':c['native_output'],'native_sha256':c['native_sha256'],'native_size':c['native_size'],
 'native_bytes_equal_tool_original':True,'actual_new_MODEL_calls':1,'actual_new_direct_image_inputs':4,
 'inputs':'DIRECT whole D15 + SAME native D15 head + DIRECT whole approved additional chmel A12 + actual NONCHARACTER pen',
 'previous_person_scene_candidate_input':False,'native_edit_resize_alpha_repair':False,
 'author_selected_layout04_concept_scoped':True,'old04_internal_QA_preserved_but_contact_direction_superseded':True,
 'old_actual_creation_provenance_preserved':True,'reading_proposal_chain_totals':{'actual_calls':6,'actual_direct_input_uses':25},
 'usage_counted_once_not_per_catalog':True,'new06_OFF_both_modes_and_available_in_composition_picker':True,
 'current_live_solo_C09_and_full_page_RGBA_exact':True,'all_old_rendernodes_geometry_flags_exact':True,
 'all_old_frozen_RAW_exact':True,'old_snapshot_count':len(snaps),'new_actual_MODEL_snapshots':1,
 'actual_MODEL_snapshot_inputs':4,'new_LOCAL_snapshots':0,'source_hashes_and_global_Adela_Daniel_roots_exact':True,
 'guard_frame_min300_pass':True,'native_sampling_ppi':load('placement06.json')['native_sampling_ppi'],
 'lineage':lineage,'other_pages_written_by_task':0,'concurrent_other_page_changes_observed':concurrent,
 'concurrent_other_catalog_entry_removals_observed':concurrent_catalog,
 'new_exact_native_author_approved':False,'production_print_approved':False,
 'visual_review':'visual-review06.json','framed_proposal':load('placement06.json')['framed_preview'],
}
(e/'verification-final.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n')
agents=root/'AGENTS.md';raw=agents.read_text();prefix='## Pracovní data Codexu\n\n';assert raw.startswith(prefix)
note='CURRENT P16W5 AUTHOR FIRST-OF-LATEST-PAIR04 LAYOUT / FULLER ADELA THIGHS WHOLE06 PROPOSAL 2026-12-05: Author "Drzme se ty prvni, ale ona ma mit trochu sirsi stehna" selects first of latest two shown images04 nearlyparallel/side-by-side concept, requests modestly fuller A thighs; NOT earlier broken-belly01, not globalcanonchange/newpixelapproval. Prior04 internal contact QA retained as history but that layout concern superseded by author preference. ONEactualfreshbuiltin/FOURtruefiles ONLY DIRECTwholecurrentD15 + EXACT SAME ownnativeHEAD +WHOLEapprovedchmelA12 +actualNONCHARpen. ZERO04/05/previousscene/candidate inputs, selected layout fromTEXT only. New native1536x1024RGB/56c6a1d19bab40afbd1742a4a94a88d137f8c116bbf8073a38aee24e8cd0030c byteexact 03_composition/foglar/016_017/P16W5-reading-first-layout-Adela-fuller-thighs-whole-native06.png: nearlyparallel rest/nearA bentknees-plantedbarefeet/fullerbroadthighcontours gradualkneetaper/continuousbody/ONEownhandDhairs-otherbyhip/ONEAnavel; Dcanon15face/book/DARKshorts/canvasshoes/RIGHTscuffs/onebentoneextendedleg. Heads atfoldedclothes, notclaimedbellycontact. Manualjointlandmarks/foregroundforeshorteninguncertainty recorded, no calibratedphysiology. ONEnew06 OFF BOTHmodescard/sameuniform758/1536~607.92PPI +ONEactual4inputMODELsnapshot, ZEROnewLOCALsnapshots. CurrentACTIVE soloC09/fullpageRGBA/selected/mode/ALLoldrendernodes/frozenRAW and globalD15/A11/additionalchmelA12 roots EXACT. Source04 scopedlayoutconceptpreferred/thighchangesrequested only, immutableoriginalcreation unchanged. A/D shareONEcall NOTtwo; FOURtrueparentuses appended; usageONCE1/4, readingchainSIXcallsTWENTYFIVEinputs. Dlineage rawappend actual06/prompt/4directinputedges/promptedge/scoped04feedback, ZERO04to06generationedge/oldnode-policy-masterrefs-constructionedits. Actualprewritebaseline alreadyhas dangling P7W4 LOCAL30reference after concurrentcleanup; SAMEfullgraph error before/after, newnodes-edges checked, no unrelated restoration/repair. Guard/frame/min300 PASS/noactivation/globalpromotion/nativeedit/garment-removal/productionprintapproval. Evidence00_draft/archive/P16W5-reading-first-layout-fuller-Adela-thighs-2026-12-05/ incl feedback04/request06/creation06/placement06/visual-review06/lineage-validation/verification-final; promptprompts/P16W5-reading-first-side-by-side-layout-Adela-fuller-thighs-whole06.md; framedproposalexports/P16W5-Adela-Daniel-reading/P16W5-first-layout-fuller-thighs-proposal06.png. Supersedes only current05perpendicular proposal direction and internal04contactpreference, notliveC09 or actualcreationhistory.'
assert note not in raw
agents.write_text(prefix+note+'\n\n'+raw[len(prefix):])
print(json.dumps({'verified':True,'native06':c['native_output'],'proposal_OFF':True,'live_RGBA_exact':True,'new_calls':1,'new_inputs':4,'concurrent_other_pages':concurrent},ensure_ascii=False))
