from pathlib import Path
from PIL import Image
import hashlib,json
R=Path.cwd();T='P8W2-leg-proportions-whole-correction-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
j=json.loads((P/'index.json').read_text());place=json.loads((A/'placement.json').read_text())
assert len(j['calls'])==2 and j['actual_calls']==2 and j['actual_direct_image_uses']==10
for call in j['calls']:
 assert hashlib.sha256((R/call['prompt']).read_text().rstrip().encode()).hexdigest()==call['submitted_prompt_sha256']
 for inp in call['direct_inputs']:assert sha(Path(inp['actual_path']))==inp['sha256']
 assert sha(R/call['native_output'])==call['native_sha256']==sha(Path(call['source_file']))
receipts=[json.loads((A/name).read_text()) for name in ['usage-receipt.json','usage-receipt02.json']]
assert all(x['status']=='counted-once' for x in receipts)
assert sum(x['changes']['calls'] for x in receipts)==2 and sum(x['changes']['input_images'] for x in receipts)==10
assert place['native']==j['calls'][1]['native_output']
base=json.loads((A/'baseline.json').read_text())['controlled'];drift={p:dict(before=v,after=sha(R/p) if (R/p).exists() else None) for p,v in base.items() if not (R/p).exists() or sha(R/p)!=v}
assert sha(R/'02_pages/page8.xml')==base['02_pages/page8.xml']
assert sha(R/'02_pages/page7.xml')==base['02_pages/page7.xml']
assert place['all_outside_P8W2_aperture_pixels_exact'] and place['approved_active_P8W1_framed_RGBA_exact']
j.update(final_preview=str((C/'P8W2-corrected-proportions-framed-preview.png').relative_to(R)),comparison=str((C/'P8W2-before-after-leg-proportions.png').relative_to(R)),guide_author_approved=False,author_art_approval=False,production_print_approval=False)
write(P/'index.json',j)
write(A/'verification-final.json',dict(status='UNPLACED corrected P8W2 native02 pending exact author review',actual_builtin_calls=2,actual_direct_image_uses=10,failed_model_calls=0,LOCAL_geometry_model_calls=0,native=dict(path=j['calls'][1]['native_output'],sha256=j['calls'][1]['native_sha256'],size=j['calls'][1]['native_size'],mode=j['calls'][1]['mode'],pixel_alpha_operations=0,no_baked_words_balloons_frame=True),placement=place,first_native_is_actual_internal_QA_parent=j['calls'][0]['native_output'],visible_members=j['visible_members'],offstage_members=j['offstage_members'],controlled_live_data_drift_preserved=drift,new_live_XML_asset_catalog_lineage_global_canon_writes=0,new_snapshots=0,all_model_native_files_unchanged=True,source_previous_proposal_and_approved_active_P8W1_unchanged=True,usage_receipts=[str((A/name).relative_to(R)) for name in ['usage-receipt.json','usage-receipt02.json']],final_preview=j['final_preview'],comparison=j['comparison'],native_requested_larger_but_tool_returned_1296x1214=True,reserve600=False,author_art_approval=False,production_print_approval=False,anatomy_assessment='Qualitative perspective-sensitive whole-pose review, not calibrated anatomical measurement; no exact guide pixel-position compliance claimed.'))
prior=R/'prompts/P8W2-new-tent-silent-water-preparation-2026-12-12/index.json';d=json.loads(prior.read_text())
entry=dict(date='2026-12-12',author_instruction='oprav',scope='Correct whole Daniel/Petra proportions; not activation',new_proposal_index=str((P/'index.json').relative_to(R)),new_native_sha256=j['calls'][1]['native_sha256'])
history=d.setdefault('review_history',[])
if entry not in history:history.append(entry)
d['review_status']='author-requested-leg-proportion-correction-new-native02-pending-review';write(prior,d)
prefix='''CURRENT P8W2 WHOLE LEG-PROPORTION CORRECTION02 UNPLACED 2026-12-12: Author “oprav” corrects exact priorc295d70b after short-leg feedback, not activation. TWO actual builtins/TEN direct files(5+5), countedONCE; two new original abstract whole-pose guides0MODEL, no inherited compressed guide. Actual01 edits prior whole scene+originaltent_ink PEN+OWN D/P whole/SAMEheads+OWN nurse15 whole/original SAMEhead/exact RIGHT mirror+new whole-pose guide; Daniel longer knee-to-ankle axes/seated reading improved, Petra insufficiently changed in internalQA, no author rejection inferred. Actual02 uses exact01+same originalpen/own cast/nurse+new whole-Petra higher-kneel guide: whole head/neck/chest/abdomen/pelvis connection more balanced, folded thighs/shins coherent with more space; corrected Daniel longer shins/soft seated proportions retained qualitatively. Final immutable1296x1214RGB/6aebe4460c5d560170dcbbe7d6c46ad2beceffc8e476185ae3426d7ac594bcdc onlycache/codex/P8W2-leg-proportions-whole-correction-2026-12-12/P8W2-whole-leg-proportions-corrected-native02.png. Same THREE own adults exactly18; Petra short dark skirt/two BARE jug handle+base contacts/one stream into one FLOOR basin; nurse15 behind/two GLOVED small-dish/gauze contacts; Daniel RIGHT armUP/LEFT seat brace/dark fastened shorts/right dry injury map/two laced shoes dry behind basin. Same closed original entrance/Spike OFFSTAGE OUTSIDE/single left table/case/two bottles/chests/towels/one lamp/one wooden seat/no cot. Whole regenerated scene, other native pixels NOT identical/no headpaste/native pixel-alpha edits; pose guides suggestions, no calibrated-anatomy or exact pixel-position claim. NO baked words/balloons/frame; original wordless state/zero active lettering retained. Same whole uniform80.42009884678754,871/scale0.5873146622734761/original aperture82,871–840,1584/frame/ONE paper. Framed corrected preview and true previous-proposal comparison samecachetask/P8W2-corrected-proportions-framed-preview.png andP8W2-before-after-leg-proportions.png. Outside aperture/ACTIVEP8W1 exactRGBA/activepage7 exact; live hashes checked/external drift preserved, min300/frame/saveguardPASS(~510.80PPI), returned smaller than requested/no600reserve/print/art approval. ZERO activation/new snapshots/canonicalassets/catalog/lineage/globalcanon writes or fake aliases. Prompt/counts prompts same task/index.json, evidence00_draft/archive same task/verification-final.json. UNPLACED pending exact author review; approvedP8W1/livepage8/other work unchanged. Supersedes only earlier P8W2 proposal as latest correction, not its real creation/feedback history.

'''
ag=R/'AGENTS.md';s=ag.read_text()
if not s.startswith(prefix):ag.write_text(prefix+s)
print(json.dumps(dict(status='UNPLACED corrected native02, pending exact author review',actual_calls=2,direct_inputs=10,controlled_live_drift=drift,ppi=place['effective_native_ppi'],preview=j['final_preview']),ensure_ascii=False))
