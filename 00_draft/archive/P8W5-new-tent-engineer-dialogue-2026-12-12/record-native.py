from pathlib import Path
from PIL import Image
import json,hashlib,shutil
from orchestrator.openai_usage import add
R=Path.cwd();T='P8W5-new-tent-engineer-dialogue-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
source=Path('/Users/landrisek/.codex/generated_images/01a242a6-e24b-7e90-bb8d-6817ddbd0149/exec-8a4564bf-cfb2-4307-a94d-52ec9019ef71.png');n=C/'P8W5-engineer-dialogue-new-tent-native01.png'
if n.exists():assert sha(n)==sha(source)
else:shutil.copyfile(source,n)
j=json.loads((P/'index.json').read_text());q=j['calls'][0]
assert hashlib.sha256((R/q['prompt']).read_text().rstrip().encode()).hexdigest()==q['submitted_prompt_sha256']
for inp in q['direct_inputs']:assert sha(Path(inp['actual_path']))==inp['sha256']
q.update(status='successful-next-scene-unplaced',source_file=str(source),native_output=str(n.relative_to(R)),native_sha256=sha(n),native_size=list(Image.open(n).size),mode=Image.open(n).mode,native_pixel_alpha_operations=0,qa='Three own18-year-old adults in closer original engineer-dialogue scene: Daniel white opaque briefs still fully worn/outer right-side cloth wear/right dry injury map/own larger irregular waves/two own empty lowered hands/eyes left at Petra; Petra two bare hands hold one whole empty dark torn outer shorts, own short skirt remains distinct; nurse15 two empty gloves back on own lap/head up right speaking. Same current closed-entry tent/chests/towels/single cropped stool/partial lamp; floor/shoes/basin outside closer view/no cot. Whole joined scene, no native pixel-alpha/headpaste edits/no baked balloons/words/frame. Three original replies remain separate; paired body/text moves permitted to clear heads and hands. Other regenerated pixels not identical; qualitative likeness/proportions only.')
write(A/'creation01.json',q)
changes=dict(calls=1,failed_calls=0,prompt_bytes=len((R/q['prompt']).read_text().rstrip().encode()),input_images=len(q['direct_inputs']),image_bytes=sum(Path(i['actual_path']).stat().st_size for i in q['direct_inputs']))
receipt=A/'usage-receipt.json'
if receipt.exists():assert json.loads(receipt.read_text())['status']=='counted-once'
else:
 record=dict(task=T,month='2026-12',status='pending',changes=changes,token_usage_available=False,LOCAL_guide_and_board_model_calls=0)
 write(receipt,record);add(R,'2026-12',changes);record['status']='counted-once';write(receipt,record)
j.update(actual_calls=1,actual_direct_image_uses=5,activation=False,review_status='original-engineer-dialogue-pending-exact-author-review',native_pixel_alpha_operations=0,final_native=q['native_output']);write(P/'index.json',j)
print(json.dumps(dict(native=q['native_output'],sha256=q['native_sha256'],size=q['native_size'],actual_calls=1,direct_inputs=5,usage='counted-once'),ensure_ascii=False))
