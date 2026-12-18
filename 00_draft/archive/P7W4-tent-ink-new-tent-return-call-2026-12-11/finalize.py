from pathlib import Path
from PIL import Image
import json, hashlib
from orchestrator.openai_usage import add
R=Path.cwd(); T='P7W4-tent-ink-new-tent-return-call-2026-12-11'
A=R/'00_draft/archive'/T; C=R/'cache/codex'/T; P=R/'prompts'/T
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d: p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
j=json.loads((P/'index.json').read_text()); q=j['calls'][1]; n=C/'P7W4-return-call-new-tent-native02.png'
q.update(status='successful-final-unplaced-preview',source_file='/Users/landrisek/.codex/generated_images/01a242a6-e24b-7e90-bb8d-6817ddbd0149/exec-9046d388-2357-42e5-bce4-9828335464e5.png',native_output=str(n.relative_to(R)),native_sha256=sha(n),native_size=list(Image.open(n).size),mode=Image.open(n).mode,native_pixel_alpha_operations=0,qa='No generated balloon remains; Petra rear-three-quarter body stopped at actual threshold and head now looks RIGHT to nurse. Own nurse15 LEFT speaking profile/two hands second-glove gesture, Daniel seated on stool/lowered arms/right injury map/tiny closed-mouth hint and relaxed Spike with empty shirt retained qualitatively. Whole scene coherent; regenerated other pixels NOT claimed identical. Final original editable command/body/font/XY/scale with procedural mouth-tail fit. Pending author review, no new global canon.')
write(A/'creation02.json',q); j.update(actual_calls=2,actual_direct_image_uses=9,activation=False,final_preview=str((C/'P7W4-original-balloon-new-tent-preview.png').relative_to(R)))
write(P/'index.json',j)
for q in j['calls']:
    assert hashlib.sha256((R/q['prompt']).read_text().rstrip('\n').encode()).hexdigest()==q['submitted_prompt_sha256']
    for inp in q['direct_inputs']: assert sha(R/inp['path'])==inp['sha256'],inp['path']
    assert sha(R/q['native_output'])==q['native_sha256']
receipt=A/'usage-receipt.json'
changes=dict(calls=2,failed_calls=0,prompt_bytes=sum(len((R/q['prompt']).read_text().rstrip('\n').encode()) for q in j['calls']),input_images=9,image_bytes=sum((R/i['path']).stat().st_size for q in j['calls'] for i in q['direct_inputs']))
if receipt.exists(): assert json.loads(receipt.read_text())['status']=='counted-once'
else:
    data=dict(task=T,month='2026-12',status='pending',changes=changes,token_usage_available=False,LOCAL_guide_and_board_model_calls=0)
    write(receipt,data); add(R,'2026-12',changes); data['status']='counted-once'; write(receipt,data)
base=json.loads((A/'baseline.json').read_text())['controlled']
drift={p:dict(before=v,after=sha(R/p) if (R/p).exists() else None) for p,v in base.items() if not (R/p).exists() or sha(R/p)!=v}
assert not any(p.startswith('02_pages/') for p in drift),drift
placement=json.loads((A/'placement.json').read_text())
verification=dict(status='UNPLACED pending author review',actual_builtin_calls=2,actual_direct_image_uses=9,LOCAL_preparation_model_calls=0,native=dict(path=str(n.relative_to(R)),sha256=sha(n),size=list(Image.open(n).size),mode=Image.open(n).mode,pixel_alpha_operations=0),placement=placement,controlled_live_data_drift_preserved=drift,live_page7_exact_since_P7W3_activation=True,new_live_page_writes=0,new_snapshots=0,canonical_asset_catalog_lineage_global_canon_writes=0,final_preview=j['final_preview'],native_requested_larger_but_tool_returned_1295x1215=True,reserve600=False,author_art_approval=False,production_print_approval=False,usage_receipt=str(receipt.relative_to(R)))
write(A/'verification-final.json',verification)
# Finish the independent approved P7W3 activation evidence; no activation rerun.
AT='P7W3-own-nurse15-author-approved-2026-12-11'; AA=R/'00_draft/archive'/AT
active=json.loads((AA/'activation.json').read_text()); reg=json.loads((AA/'registration.json').read_text()); http=json.loads((AA/'http-proof.json').read_text())
assert active['status']=='author-approved-active' and reg['status']=='PASS' and http[0]['print_RGBA_exact']
assert sha(R/'02_pages/page7.xml')==active['page_sha256']
write(AA/'verification-final.json',dict(status='author-approved-active',activation=active,registration=reg,http_proof=http,new_model_calls=0,new_image_input_uses=0,usage_recounted=False,other_windows_pages_layout_and_old_frozen_sources_preserved=True,pending_Film_C7_8_not_activated=True))
pi=R/'prompts/P7W3-own-nurse15-likeness-correction-2026-12-11/index.json'; pj=json.loads(pi.read_text())
pj['activation']=True; pj['author_approval']=dict(date='2026-12-11',request='Tohle použij do P7W3 a pojďme na P7W4. Drž stejný rukopis tent_ink, nový kánon stanu a původní bubliny.',source_sha256=active['source_native_byteexact'] and 'a7022c6da10bc2a86210d16e053cfb0d06a301e0cf4ed75c3ba3b0d3f1b89ebe',evidence=str((AA/'approval.json').relative_to(R)))
write(pi,pj)
ag=R/'AGENTS.md'; old=ag.read_text()
prefix='''CURRENT P7W3 OWN NURSE15 AUTHOR-APPROVED ACTIVE 2026-12-11: Author explicitly uses exact latest shown likeness correction. Same immutable1295x1215RGB/a7022c6 native published byteexact03_composition/foglar/004_005/P7W3-own-nurse15-likeness-native01.png; reviewed uniform81.02674897119346,871/scale0.5868312757201646/aperture unchanged. Same two original editable replies/bodyPNG/font/XY/scale, published real procedural600-grid tailPNG+SVG with own nurse mouth tip344,1176 and original Daniel path. Layers=actual selectableComposition=printPNG=HTTP8770=approved exactRGBA; old art/lettering OFF BOTH retained/all old frozenRAW exact/ZERO new snapshots. Shared current-window entries and actual TWO upstream P7W3 creation calls registered, original activeP7W2 parent/history reused/no recount; lineage valid/no warnings/global masters exact. Activation0MODEL; min300/frame/bothguardsPASS(~511.22PPI), no600reserve/print approval. Other windows/pages/layout/previous sources unchanged; pendingFilm-C7–8 untouched. Evidence00_draft/archive/P7W3-own-nurse15-author-approved-2026-12-11/verification-final.json. Supersedes only earlier exact P7W3 unplaced status.

CURRENT P7W4 NEW-TENT ORIGINAL-COMMAND02 UNPLACED 2026-12-11: Continue after approvedP7W3 with original “Okamžitě zpátky, mladá dámo!”. TWO actual builtins/NINE direct files(5+4), countedONCE; true native boards/new guide0MODEL. First uses activeP7W3+actual originaltent_ink PEN+OWN nurse15 whole+SAME head15+lossless DPS/room/new-guide board; native01 internalQA added blank balloon/Petra looked left. Second exact01+own DPS whole/SAMEhead board+originalpen+OWN nursehead15 removes balloon/turns Petra headRIGHT toward nurse; no16 input/headpaste/pixel-alpha edit. Final immutable1295x1215RGB/bfdc22978c5a02ddc92de5ff6860e1bf263e915ed0683ad1753b1e9596d89938 only cache/codex/P7W4-tent-ink-new-tent-return-call-2026-12-11/P7W4-return-call-new-tent-native02.png. Own nurse15 speakingLEFT pulls second glove cuff with two dry connected hands above same basin; Petra stopped at actual left threshold/short skirt; Daniel still seated low stool/two lowered arms/right injury map/tiny closed-mouth hint; relaxed Spike holds detached EMPTY shirt. Same simple ink/current tent/one table/no cot qualitatively; other regenerated pixels NOT identical. Whole uniform907.0267489711935,871/scale0.5868312757201646/original aperture. Original editable command/bodyPNG/font/XY/scale exact; old tail excluded by XMLclip, ONE temporary procedural600-grid PNG+SVG tail ends1082,1138 outside own nurse lips. Same frame/ONE paper. Outside aperture/ACTIVEP7W2+P7W3 RGBA exact, controlled live data checked/external drift preserved. min300/frame/saveguardPASS(~511.22PPI); requested larger but native returned1295x1215/no600reserve/print or art approval. ZERO activation/new snapshots/library/catalog/lineage/globalcanon writes or fake aliases. Prompt/counts prompts same task/index.json, evidence00_draft/archive same task/verification-final.json; original-lettered preview in same cache task/P7W4-original-balloon-new-tent-preview.png. UNPLACED pending author review; liveP7W3/other scenes/layout untouched.

'''
assert not old.startswith('CURRENT P7W3 OWN NURSE15 AUTHOR-APPROVED ACTIVE 2026-12-11:')
ag.write_text(prefix+old)
print(json.dumps(dict(P7W3='author-approved-active with exact HTTP proof',P7W4='unplaced original-lettered preview',calls=2,direct_inputs=9,quality_ppi=placement['effective_native_ppi'],controlled_drift=drift),ensure_ascii=False))
