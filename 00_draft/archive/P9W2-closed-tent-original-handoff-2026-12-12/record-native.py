from pathlib import Path
from PIL import Image
import json,hashlib,shutil
from orchestrator.openai_usage import add
R=Path.cwd();T='P9W2-closed-tent-original-handoff-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
source=Path('/Users/landrisek/.codex/generated_images/01a242a6-e24b-7e90-bb8d-6817ddbd0149/exec-d89f225a-c33f-4c1e-88b9-131f9f1bdd9d.png');n=C/'P9W2-original-handoff-closed-tent-native01.png'
if n.exists():assert sha(n)==sha(source)
else:shutil.copyfile(source,n)
j=json.loads((P/'index.json').read_text());q=j['calls'][0]
assert hashlib.sha256((R/q['prompt']).read_text().rstrip().encode()).hexdigest()==q['submitted_prompt_sha256']
for inp in q['direct_inputs']:assert sha(Path(inp['actual_path']))==inp['sha256']
q.update(status='successful-next-scene-unplaced',source_file=str(source),native_output=str(n.relative_to(R)),native_sha256=sha(n),native_size=list(Image.open(n).size),mode=Image.open(n).mode,native_pixel_alpha_operations=0,qa='Actual original approved P9W2 whole MODEL edit; closed entrance/no outside figures, original rear-view handoff and original square camera. Daniel LEFT hand/Petra RIGHT bare hand share opposite corners of ONE old empty torn white pair, intact opaque white briefs fully worn at waist, own RIGHT injury side predominantly imageRIGHT; Petra LEFT bare hand holds one separate empty dark torn outer shorts, own short A-line skirt stays on body. Own nurse15 seated RIGHT/LEFT speaking with both empty gloves on OWN lap. Three own18-year-old adults/6 own hands/current one-seat no-cot tent/chests/towels/single lamp/one left preparation place. Larger tousled wavy masses present, a few tighter tips remain; no global hair/likeness promotion. Whole regenerated scene/other pixels not identical/no native pixel-alpha/body/head edits. One original independent nurse reply remains separate. Pending exact author review; live original MODEL, unplaced cleaning alternatives and global canons untouched.',tool_result_delivery='functions result exceeded context; actual generated PNG recovered and visually inspected at original built-in saved path; no repeated generation')
write(A/'creation01.json',q)
changes=dict(calls=1,failed_calls=0,prompt_bytes=len((R/q['prompt']).read_text().rstrip().encode()),input_images=len(q['direct_inputs']),image_bytes=sum(Path(i['actual_path']).stat().st_size for i in q['direct_inputs']))
receipt=A/'usage-receipt.json'
if receipt.exists():assert json.loads(receipt.read_text())['status']=='counted-once'
else:
 record=dict(task=T,month='2026-12',status='pending',changes=changes,token_usage_available=False,LOCAL_guide_and_board_model_calls=0)
 write(receipt,record);add(R,'2026-12',changes);record['status']='counted-once';write(receipt,record)
j.update(actual_calls=1,actual_direct_image_uses=5,activation=False,review_status='original-P9W2-closed-tent-handoff-pending-exact-author-review',native_pixel_alpha_operations=0,final_native=q['native_output']);write(P/'index.json',j)
print(json.dumps(dict(native=q['native_output'],sha256=q['native_sha256'],size=q['native_size'],actual_calls=1,direct_inputs=5,usage='counted-once'),ensure_ascii=False))
