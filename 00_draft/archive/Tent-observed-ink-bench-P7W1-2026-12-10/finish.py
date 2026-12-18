"""Record requested bench/style correction, leave new scene unplaced."""
from pathlib import Path
import copy,hashlib,json
import yaml
from orchestrator.planning import locked
from orchestrator.asset_storage import atomic
from orchestrator.object_lineage import load_lineage
from orchestrator.openai_usage import add
R=Path.cwd();T='Tent-observed-ink-bench-P7W1-2026-12-10';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def js(p,d):atomic(p,(json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
assert not (A/'verification-final.json').exists(),'Already completed.'
idx=json.loads((P/'index.json').read_text());base=json.loads((A/'baseline.json').read_text());places=json.loads((A/'placement.json').read_text())
for call in idx['calls']:
    assert sha(R/call['native_output'])==call['native_sha256']
    for inp in call['direct_inputs']:assert sha(R/inp['path'])==inp['sha256']
    submitted=(R/call['prompt']).read_text().rstrip('\n');call['submitted_prompt_sha256']=hashlib.sha256(submitted.encode()).hexdigest();call['submitted_prompt_bytes']=len(submitted.encode())
    js(A/f"creation{call['attempt']:02}.json",call)
js(P/'index.json',idx)
request='00_draft/archive/'+T+'/author-direction.json'
js(R/request,dict(style_instruction=base['request'],blocking_reply=base['blocking_reply'],interpretation='Original tent_ink feels like an observed photographic moment; reduce generic comic outlining. One outside bench for later Spike waiting. He helps Daniel to the threshold first.',new_style_pixels_author_approved=False,actual_photo_provenance='New AI-generated working composition study, not a historical archive photograph. No verified claim about original tent_ink photographic ancestry.'))
key='tent-P9W1-empty-exterior-canon-native01';ink=idx['calls'][1]['native_output'];photo=idx['calls'][0]['native_output']
with locked(R):
    path=R/'04_objects/tent/tent.yaml';before=path.read_text();data=yaml.safe_load(before);tree=yaml.compose(before);edits=[]
    def pair(node,key):return next((k,v) for k,v in node.value if k.value==key)
    def change(node,key,value,indent):
        kn,vn=pair(node,key);start=before.rfind('\n',0,kn.start_mark.index)+1;end=(before.find('\n',vn.end_mark.index)+1 if isinstance(vn,yaml.ScalarNode) else before.rfind('\n',0,vn.end_mark.index)+1)
        block=''.join(' '*indent+line+'\n' for line in yaml.safe_dump({key:value},allow_unicode=True,sort_keys=False,width=100).splitlines());edits.append((start,end,block))
    foglar=pair(pair(tree,'styles')[1],'foglar')[1]
    old=copy.deepcopy(data['styles']['foglar'][key]);old['status']='author-changes-requested-style';old['review'].update(author_changes_requested='Too comic-like per author; photographic observed pen direction and outside waiting bench requested.',feedback_record=request);change(foglar,key,old,4)
    env=copy.deepcopy(data['environment_canon']);env.update(exterior_status='prior pen changes-requested; new photo-based ink scene pending review',original_pen_authority='04_objects/tent/ink/tent_ink.png',observational_direction='Specific light, soft adult body weight, natural overlaps and irregular observed cloth/space, avoiding uniformly outlined/hatch-filled comic symbols.',outside_waiting_bench=dict(required=True,position='Outside immediately right of entrance along front wall, clear of approach/guy ropes.',design='Simple weathered plank bench with low back and sturdy legs.',blocking='Spike first helps Daniel to the threshold, then waits here.',record=request),next_exterior_scene_proposal=ink,working_camera_study=photo,working_study_provenance='New AI photo composition study only; not historical photography.')
    contract=copy.deepcopy(data['canonical_input_contract']);contract.update(original_pen_reference='04_objects/tent/ink/tent_ink.png',exterior_reference_role='Old exterior geometry only, author has requested changing its comic-like drawing style.',outside_bench_rule='Keep one permanent waiting bench beside entrance, do not block access.',Spike_blocking='Help Daniel to threshold first; wait outside on bench afterwards.',latest_exterior_style_proposal=ink,exact_new_style_approval_pending=True)
    change(tree,'environment_canon',env,0);change(tree,'canonical_input_contract',contract,0)
    after=before
    for a,b,text in sorted(edits,reverse=True):after=after[:a]+text+after[b:]
    parsed=yaml.safe_load(after)
    for k,v in data.items():
        if k not in ('styles','environment_canon','canonical_input_contract'):assert parsed[k]==v,k
    for st,entries in data['styles'].items():
        if not isinstance(entries,dict):assert parsed['styles'][st]==entries;continue
        for k,v in entries.items():
            if st=='foglar' and k==key:assert parsed['styles'][st][k]['provenance']==v['provenance'];continue
            assert parsed['styles'][st][k]==v,(st,k)
    gp=R/'04_objects/tent/source/tent-P9W1-environment-canon-v01.yaml';g=yaml.safe_load(gp.read_text());g['outside_waiting_bench']=env['outside_waiting_bench'];g['exterior']['status']='prior exterior pen changes-requested, new observed scene unplaced';g['exterior']['latest_scene_proposal']=ink;g['drawing']['observational_direction']=env['observational_direction'];g['drawing']['primary_pen_reference']='04_objects/tent/ink/tent_ink.png';g['drawing']['latest_trial_method']='New AI photographic composition study then pen translation using actual original tent_ink and own current identities; both native outputs immutable.'
    pb=R/'prompts/Tent-P9W1-empty-environment-canon-2026-12-10/canon-prompt-block-v01.md';block=pb.read_text();block=block.replace('Nová prázdná kresba čeká na autorskou pixelovou kontrolu.','Prázdná interiérová předloha je schválená; exteriér a nové scény se posuzují zvlášť.')
    block+='\n## Pozorovaná kresba a lavička před vstupem\n\nPři exteriérech přilož původní `04_objects/tent/ink/tent_ink.png` jako hlavní předlohu perokresby. Zachovej konkrétní světlo, uvěřitelnou váhu těl a nepravidelně zachycený prostor; neobtahuj všechny věci stejnoměrnou komiksovou linkou ani nešrafuj všechny plochy stejně. Před stanem vpravo vedle vstupu je jedna prostá dřevěná lavička s opěradlem, mimo přístup a napínací lana. Spike nejdřív pomůže Danielovi ke vchodu, teprve poté tu čeká. Aktuální foto-kreslený návrh P7W1 je pracovní, nikoli nově schválený stylový master. Fotostudie použitá k jeho přípravě je nově vygenerovaná a není historickým dokladem.\n'
    atomic(path,after.encode());atomic(gp,yaml.safe_dump(g,allow_unicode=True,sort_keys=False,width=100).encode());atomic(pb,block.encode())
    checked=load_lineage(R,R/'04_objects/tent/lineage.xml');assert not checked['warnings'],checked['warnings']
receipt=A/'usage-receipt.json';assert not receipt.exists();changes=dict(calls=2,prompt_bytes=sum(c['submitted_prompt_bytes'] for c in idx['calls']),input_images=7,image_bytes=sum((R/i['path']).stat().st_size for c in idx['calls'] for i in c['direct_inputs']));js(receipt,dict(status='prepared-once',month='2026-12',changes=changes));add(R,'2026-12',changes);js(receipt,dict(status='counted-once',month='2026-12',changes=changes))
changed={p:dict(before=h,after=sha(R/p)) for p,h in base['controlled'].items() if sha(R/p)!=h};assert not set(changed)-{'04_objects/tent/tent.yaml'},changed
assert all(sha(R/p)==h for p,h in base['controlled'].items() if p.startswith('02_pages/'))
record=dict(status='UNPLACED-observed-ink-P7W1-bench-proposal',actual_model_calls=2,actual_direct_files=7,real_historical_photo_used=False,original_tent_ink_as_primary_pen=True,source_photo='new AI working study only',current_P9W1_and_all_live_page_XML_layout_exact=True,current_cast_and_nurse_masters_exact=True,all_original_sources_and_new_native_hashes_exact=True,native_pixel_alpha_operations=0,new_page_snapshots=0,scene_is_one_whole_native=True,original_wordless_window_retained=True,blocking='Three friends approach; Spike helps first, bench empty for later waiting',bench_required_in_environment_contract=True,prior_exterior_marked_author_style_changes_requested_only=True,interior_master_approval_unchanged=True,all_other_catalog_entries_provenance_exact=True,all_checked_lineages_unchanged_and_own_graph_valid=True,placements=places,visual_review=dict(more_photographic_observation_than_previous_proposal=True,realistic_cloth_light_and_body_weight=True,bench_visible_in_current_and_C_view=True,six_own_shoes_retained=True,anatomical_right_scuffs_near_Spike=True,exact_style_match_not_claimed=True),activation=False,print_approval=False,author_exact_new_artwork_review_pending=True)
js(A/'verification-final.json',record)
print(json.dumps(dict(status=record['status'],live_pages_exact=True,bench=True,Spike='helps first, waits later',actual_model_calls=2,actual_direct_inputs=7)))
