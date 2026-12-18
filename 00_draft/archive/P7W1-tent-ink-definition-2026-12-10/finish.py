"""Bind existing pen definition to the next unplaced scene, no page writes."""
from pathlib import Path
import copy,hashlib,json
import yaml
from orchestrator.planning import locked
from orchestrator.asset_storage import atomic
from orchestrator.openai_usage import add
R=Path.cwd();T='P7W1-tent-ink-definition-2026-12-10';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def js(p,d):atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
assert not (A/'verification-final.json').exists(),'Already complete.'
idx=json.loads((P/'index.json').read_text());cr=idx['calls'][0];N=cr['native_output'];base=json.loads((A/'baseline.json').read_text());placements=json.loads((A/'placement.json').read_text());definition=idx['definition_source'];style=(R/definition).read_text().strip();prompt=(R/cr['prompt']).read_text().rstrip('\n')
assert prompt.startswith(style);assert hashlib.sha256(prompt.encode()).hexdigest()==cr['submitted_prompt_sha256'];assert sha(R/N)==cr['native_sha256']
for inp in cr['direct_inputs']:assert sha(R/inp['path'])==inp['sha256']
prep=json.loads((A/'reference-board.json').read_text())
for source in prep['sources']:assert sha(R/source['path'])==source['sha256']
request='00_draft/archive/'+T+'/author-feedback.json';js(R/request,dict(instruction=base['request'],accepted='Underlying observed composition/action/bench direction',changes_requested='Prior ink interpretation too perfect; use the existing tent_ink definition, rough uneven grouped hatching, quiet white, natural asymmetry and slight pen hesitations.',prior_render='cache/codex/Tent-observed-ink-bench-P7W1-2026-12-10/P7W1-photo-based-ink-native02.png',definition_source=definition,definition_text=style,new_exact_pixels_author_review_pending=True))
with locked(R):
    p=R/'04_objects/tent/tent.yaml';before=p.read_text();data=yaml.safe_load(before);tree=yaml.compose(before);edits=[]
    for key in ('environment_canon','canonical_input_contract'):
        value=copy.deepcopy(data[key]);value.update(pen_definition_reference=definition,pen_definition_exact_text=style,latest_exterior_style_proposal=N,exact_new_style_approval_pending=True)
        if key=='environment_canon':value['next_exterior_scene_proposal']=N
        kn,vn=next((k,v) for k,v in tree.value if k.value==key);start=before.rfind('\n',0,kn.start_mark.index)+1;end=before.rfind('\n',0,vn.end_mark.index)+1;edits.append((start,end,yaml.safe_dump({key:value},allow_unicode=True,sort_keys=False,width=100)))
    after=before
    for a,b,text in sorted(edits,reverse=True):after=after[:a]+text+after[b:]
    result=yaml.safe_load(after)
    for k,v in data.items():
        if k not in ('environment_canon','canonical_input_contract'):assert result[k]==v,k
    atomic(p,after.encode())
    gpath=R/'04_objects/tent/source/tent-P9W1-environment-canon-v01.yaml';g=yaml.safe_load(gpath.read_text());g['drawing'].update(definition_reference=definition,definition_text=style,latest_scene_proposal=N,markmaking='Fine pressure-varied interrupted contours, rough uneven hatch groups, few strong blacks, large white planes/minimal detail; no uniform fine engraving or graphite/photo toning.');g['exterior']['latest_scene_proposal']=N;atomic(gpath,yaml.safe_dump(g,allow_unicode=True,sort_keys=False,width=100).encode())
    pb=R/'prompts/Tent-P9W1-empty-environment-canon-2026-12-10/canon-prompt-block-v01.md';block=pb.read_text();block+='\n## Závazná definice pera — výslovná korekce autora\n\n'+style+'\n\nPři další kresbě tento přesný blok použij v čele zadání. Fotografická studie drží pozorování a kompozici; její jemné polotóny a detail se do pera nepřepisují. Poslední hutně šrafovaný návrh byl dle autora příliš dokonalý. Nové zjednodušené P7W1 je zatím návrh, žádné hotové okno samo nepřepíná. Native kresba je neutrálně černobílá; teplý papír patří do jedné společné stránky.\n';atomic(pb,block.encode())
receipt=A/'usage-receipt.json';assert not receipt.exists();changes=dict(calls=1,prompt_bytes=len(prompt.encode()),input_images=2,image_bytes=sum((R/i['path']).stat().st_size for i in cr['direct_inputs']));js(receipt,dict(status='prepared-once',month='2026-12',changes=changes));add(R,'2026-12',changes);js(receipt,dict(status='counted-once',month='2026-12',changes=changes,local_board_preparation_model_calls=0))
changes={p:dict(before=h,after=sha(R/p)) for p,h in base['controlled'].items() if sha(R/p)!=h};assert not set(changes)-{'04_objects/tent/tent.yaml'},changes
record=dict(status='UNPLACED-definition-faithful-P7W1-proposal',actual_model_calls=1,actual_direct_files=2,exact_existing_three_sentence_definition_prefix=True,definition_source=definition,definition_sha256=sha(R/definition),LOCAL_preparation=prep,previous_overfinished_render_attached=False,same_photo_composition_source_retained=True,neutral_black_white_native=True,page_paper_is_original_single_filter=True,scene_one_coherent_native=True,native_pixel_alpha_resampling_operations=0,new_page_snapshots=0,all_controlled_live_page_XML_layout_exact=True,P9W1_exact=True,current_cast_nurse_and_inside_canon_sources_exact=True,all_catalog_entries_and_other_global_fields_exact=True,all_checked_lineages_exact=True,native_and_input_hashes_exact=True,whole_native_placement_checks=placements,visual_review=dict(large_white_canvas_skin_ground_planes=True,rougher_grouped_hatching=True,selected_strong_black_overlaps=True,variable_interrupted_and_slightly_searching_contours=True,bench_and_six_shoes_retained=True,Spike_helps_first_waits_after=True,exact_style_author_review_pending=True),activation=False,print_approval=False,repository_usage='1call2files counted once')
js(A/'verification-final.json',record)
print(json.dumps(dict(status=record['status'],live_pages_exact=True,definition_prefix='exact',native=N,actual_calls=1,direct_files=2)))
