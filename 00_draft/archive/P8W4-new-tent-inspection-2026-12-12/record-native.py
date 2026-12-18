from pathlib import Path
from PIL import Image
import json,hashlib,shutil
from orchestrator.openai_usage import add
R=Path.cwd();T='P8W4-new-tent-inspection-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
source=Path('/Users/landrisek/.codex/generated_images/01a242a6-e24b-7e90-bb8d-6817ddbd0149/exec-4283f85b-93f3-4cea-bbcf-c8782b27d990.png');n=C/'P8W4-original-inspection-new-tent-native01.png'
if n.exists():assert sha(n)==sha(source)
else:shutil.copyfile(source,n)
j=json.loads((P/'index.json').read_text());q=j['calls'][0]
assert hashlib.sha256((R/q['prompt']).read_text().rstrip().encode()).hexdigest()==q['submitted_prompt_sha256']
for inp in q['direct_inputs']:assert sha(Path(inp['actual_path']))==inp['sha256']
q.update(status='successful-next-scene-unplaced',source_file=str(source),native_output=str(n.relative_to(R)),native_sha256=sha(n),native_size=list(Image.open(n).size),mode=Image.open(n).mode,native_pixel_alpha_operations=0,qa='Three own18-year-old adults in coherent original inspection action: Daniel now stands/both bare feet dry/right arm up/left hand low/own loose waves/white opaque briefs fully worn at waist/right dry injury map; nurse15 sits on same single low seat and two gloves hold only two different dark outer shorts waistband portions lowered at thighs, no underwear contact; Petra stands deeper left/short dark skirt/two empty bare hands. Same closed-entry new tent/chests/towels/single lamp/one partial floor basin/left table, no cot or extra person. Whole joined regenerated scene, no native pixel-alpha/headpaste edits/no baked balloon or text/frame. Original reply to remain separate. Other regenerated pixels not identical, qualitative likeness/proportion review only.')
write(A/'creation01.json',q)
changes=dict(calls=1,failed_calls=0,prompt_bytes=len((R/q['prompt']).read_text().rstrip().encode()),input_images=len(q['direct_inputs']),image_bytes=sum(Path(i['actual_path']).stat().st_size for i in q['direct_inputs']))
receipt=A/'usage-receipt.json'
if receipt.exists():assert json.loads(receipt.read_text())['status']=='counted-once'
else:
 record=dict(task=T,month='2026-12',status='pending',changes=changes,token_usage_available=False,LOCAL_guide_and_board_model_calls=0)
 write(receipt,record);add(R,'2026-12',changes);record['status']='counted-once';write(receipt,record)
j.update(actual_calls=1,actual_direct_image_uses=5,activation=False,review_status='original-inspection-scene-pending-exact-author-review',native_pixel_alpha_operations=0,final_native=q['native_output']);write(P/'index.json',j)
print(json.dumps(dict(native=q['native_output'],sha256=q['native_sha256'],size=q['native_size'],actual_calls=1,direct_inputs=5,usage='counted-once'),ensure_ascii=False))
