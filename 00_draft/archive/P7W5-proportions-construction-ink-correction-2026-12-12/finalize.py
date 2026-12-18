from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,io
from render import xml
from render.edit import staged_root,validate_page_change
from render.coverage import audit_frames
from orchestrator.composition import render_preview
from orchestrator.openai_usage import add
R=Path.cwd();T='P7W5-proportions-construction-ink-correction-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
j=json.loads((P/'index.json').read_text());q=j['calls'][1];n=C/'P7W5-proportions-corrected-tent-ink-native02.png'
q.update(status='successful-final-unplaced-preview',source_file='/Users/landrisek/.codex/generated_images/01a242a6-e24b-7e90-bb8d-6817ddbd0149/exec-b51e3421-f780-45f0-852f-cd6c3bbaa123.png',native_output=str(n.relative_to(R)),native_sha256=sha(n),native_size=list(Image.open(n).size),mode=Image.open(n).mode,native_pixel_alpha_operations=0,qa='Petra chest/abdomen now longer and waist intermediate between original compressed pose and overlong first construction. Own nurse15 whole head visibly smaller with coherent neck/shoulder/chest, own speaking LEFT profile/low bun retained. Whole-scene original economical pen restored, dark short A-line skirt/shorts and soft Daniel abdomen/right dry abrasion fields retained qualitatively, same four people/contacts/one-table/no-cot room. No baked balloon/text/frame. Other regenerated native pixels NOT claimed identical. All THREE original spoken turns remain separate editable lettering. Pending exact author review; no global canon promotion.')
write(A/'creation02.json',q)
for call in j['calls']:
    assert hashlib.sha256((R/call['prompt']).read_text().rstrip('\n').encode()).hexdigest()==call['submitted_prompt_sha256']
    for inp in call['direct_inputs']:assert sha(Path(inp['actual_path']))==inp['sha256'],inp['path']
    assert sha(R/call['native_output'])==call['native_sha256']==sha(Path(call['source_file']))
placement=json.loads((A/'placement.json').read_text())
corrected=C/'P7W5-proportions-corrected-artwork-only-preview.png'
old=R/'cache/codex/P7W5-tent-ink-new-tent-dialogue-2026-12-11/P7W5-artwork-only-no-balloons-preview.png'
one=Image.open(old).convert('RGB');two=Image.open(corrected).convert('RGB');assert one.size==two.size
pair=Image.new('RGB',(one.width,2*one.height+88),'white');d=ImageDraw.Draw(pair);font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',26)
d.text((12,8),'Předchozí návrh — zkrácený trup / větší hlava zdravotnice',font=font,fill='black');pair.paste(one,(0,40));d.text((12,one.height+52),'Oprava přes konstrukční storyboard — výsledný tent_ink',font=font,fill='black');pair.paste(two,(0,one.height+88));pair.save(C/'P7W5-proportions-before-after.png')
# Put the actual intermediate in the SAME frame, without any artwork editing.
page=R/'02_pages/page7.xml';before=page.read_bytes();doc=xml.parse((C/'page7-P7W5-proportions-corrected-TEMP.xml').read_bytes())
native=C/'P7W5-proportion-construction-native01.png';nw,nh=Image.open(native).size
oldalias='03_composition/foglar/TEMP/P7W5-proportions-corrected-tent-ink-native02.png';alias='03_composition/storyboard/TEMP/P7W5-proportion-construction-native01.png';s=max(1579/nw,713/nh)
art=next(x for x in doc.findall('render/layer') if x.get('image')==oldalias)
for k,v in dict(image=alias,x=84.5+(1579-nw*s)/2,y=1651+(713-nh*s)/2,scale=s).items():art.set(k,str(v))
art.find('nativeSize').set('width',str(nw));art.find('nativeSize').set('height',str(nh))
for l in doc.findall('render/layer'):
    if l.get('window')=='P7W5' and l.get('group')=='lettering':l.set('disabled','true')
quality=next(x for x in doc.findall('printQuality/asset') if x.get('image')==oldalias)
for k,v in dict(image=alias,sha256=sha(native),width=nw,height=nh,returnedWidth=nw,returnedHeight=nh,evidence='actual immutable construction native01, internal QA only, not author approval').items():quality.set(k,str(v))
raw=xml.serialize(doc).encode();tail=C/'P7W5-proportions-corrected-mouth-tails-600.png';files={R/alias:native.read_bytes(),R/'04_objects/bublina/TEMP/P7W5-proportions-corrected-mouth-tails-600.png':tail.read_bytes()}
with staged_root(R,page,raw,files) as (stage,sp):
    proof=render_preview(stage,sp,raw);errors=audit_frames(stage,sp,documents={sp:raw},required_windows=('P7W5',));assert not errors,errors
validate_page_change(R,page,raw,before=before,files=files);assert page.read_bytes()==before
Image.open(io.BytesIO(proof)).crop((68,1635,1680,2380)).save(C/'P7W5-construction-in-original-frame-preview.png')
receipt=A/'usage-receipt.json';changes=dict(calls=2,failed_calls=0,prompt_bytes=sum(len((R/x['prompt']).read_text().rstrip('\n').encode()) for x in j['calls']),input_images=10,image_bytes=sum(Path(i['actual_path']).stat().st_size for x in j['calls'] for i in x['direct_inputs']))
if receipt.exists():assert json.loads(receipt.read_text())['status']=='counted-once'
else:
    data=dict(task=T,month='2026-12',status='pending',changes=changes,token_usage_available=False,LOCAL_native_board_model_calls=0)
    write(receipt,data);add(R,'2026-12',changes);data['status']='counted-once';write(receipt,data)
j.update(actual_calls=2,actual_direct_image_uses=10,activation=False,review_status='corrected-proportions-pending-exact-author-review',construction_author_approved=False,construction_inspected_internally=True,final_artwork_only_preview=str(corrected.relative_to(R)),final_original_lettered_preview=str((C/'P7W5-proportions-corrected-original-balloons-preview.png').relative_to(R)),comparison=str((C/'P7W5-proportions-before-after.png').relative_to(R)))
write(P/'index.json',j)
base=json.loads((A/'baseline.json').read_text())['controlled'];drift={p:dict(before=v,after=sha(R/p) if (R/p).exists() else None) for p,v in base.items() if not (R/p).exists() or sha(R/p)!=v}
assert not any(p.startswith('02_pages/') for p in drift),drift
write(A/'verification-final.json',dict(status='UNPLACED corrected proposal pending author review',author_request='Oprav',actual_builtin_calls=2,actual_direct_image_uses=10,LOCAL_preparation_model_calls=0,construction=dict(path=j['calls'][0]['native_output'],sha256=j['calls'][0]['native_sha256'],size=j['calls'][0]['native_size'],role='Actual generated whole construction, internally inspected, NOT author-approved; slight waist moderation explicitly in final prompt'),final_native=dict(path=str(n.relative_to(R)),sha256=sha(n),size=list(Image.open(n).size),mode=Image.open(n).mode,pixel_alpha_operations=0,no_baked_balloons_text=True),placement=placement,controlled_live_data_drift_preserved=drift,new_live_XML_asset_catalog_lineage_global_canon_writes=0,new_snapshots=0,final_artwork_only_preview=j['final_artwork_only_preview'],final_original_lettered_preview=j['final_original_lettered_preview'],comparison=j['comparison'],all_model_native_files_unchanged=True,source_previous_proposal_unchanged=True,native_requested_larger_but_tool_returned_1843x853=True,reserve600=False,author_art_approval=False,production_print_approval=False))
prior=R/'prompts/P7W5-tent-ink-new-tent-dialogue-2026-12-11/index.json';pj=json.loads(prior.read_text());pj.setdefault('author_feedback',[]).append(dict(date='2026-12-12',text='Oprav',scope='Authorizes P7W5 local whole proportion correction/new draft, not activation/global migration',correction_task=str((P/'index.json').relative_to(R)),activation_approved=False));write(prior,pj)
ag=R/'AGENTS.md';oldtext=ag.read_text();prefix='''CURRENT P7W5 WHOLE PROPORTION CONSTRUCTION→INK02 CORRECTION UNPLACED 2026-12-12: Author “Oprav” authorizes correction after torso/head feedback, not activation or global migration. TWO actual builtins/TEN direct files(5+5), countedONCE; native own nurse15 whole/SAMEhead board prep0MODEL. Construction01 edits exact prior P7W5 ddf0738 with OWN DPS whole/SAMEheads+OWN nurse15 whole/SAMEhead+current empty tent+actual graphic-novel Eli storyboard LINE ONLY; no borrowed identity/body. Actual immutable1844x853RGB sketch shows smaller nurse head/longer Petra torso, internally QA only/NOT author-approved; final prompt explicitly moderates overlong first waist. Final02 uses actual sketch+originaltent_ink PEN+prior P7W5 injury/dark-wardrobe continuity NOT flawed proportions+OWN DPS whole/SAMEheads+OWN nurse15 whole/SAMEhead. Exact three-sentence pen definition leads final. Immutable1843x853RGB/dad0cd5b82643ecb8a91f553c8d564fb04d3e23b4fc855ea2c5fbabe931b247b only cache/codex/P7W5-proportions-construction-ink-correction-2026-12-12/P7W5-proportions-corrected-tent-ink-native02.png. Petra whole chest/abdomen/pelvis coherent/pas~525/short dark A-line skirt; own nurse15 head~145px vs prior~163/whole neck-shoulder-chest connection/LEFT speaking profile/low bun retained; soft seated Daniel/right dry injury map and relaxed background Spike/empty shirt outside bench/same one-table/no-cot tent qualitative. NO baked balloons/text/frame, no headpaste/native pixel-alpha edits; other regenerated pixels NOT identical. Whole uniform84.5,1642.0938686923494/scale0.8567552902875746/original wide aperture. Original THREE editable replies/bodyPNGs/font/XY/scale exact SEPARATE lettering; previous reversible body clips retained, ONE actual temporary procedural600-grid tailPNG+SVG remaps own nurse tip838,1855; other tips580,1860/1323,1957. Same frame/ONE paper. Artwork-only/lettered/original-frame sketch/true before-after previews in same cache task. Outside aperture/ACTIVEP7W2–4 RGBA exact, controlled live data checked/external drift preserved, min300/frame/saveguardsPASS(~350.16PPI); tool returned smaller than requested/no600reserve/print or art approval. ZERO activation/new snapshots/canonicalassets/catalog/lineage/globalcanon writes or fake aliases. Prompt/counts prompts same task/index.json, evidence00_draft/archive same task/verification-final.json. UNPLACED pending exact author review. Prior actual proposal/creation/approval history and all active scenes unchanged.

'''
assert not oldtext.startswith('CURRENT P7W5 WHOLE PROPORTION CONSTRUCTION→INK02 CORRECTION UNPLACED 2026-12-12:');ag.write_text(prefix+oldtext)
print(json.dumps(dict(status='corrected UNPLACED preview ready',calls=2,direct_inputs=10,final_native=sha(n),ppi=placement['effective_native_ppi'],controlled_drift=drift,live_activation=False),ensure_ascii=False))
