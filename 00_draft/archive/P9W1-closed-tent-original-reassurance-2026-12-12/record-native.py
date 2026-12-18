from pathlib import Path
from PIL import Image
import json,hashlib,shutil
from orchestrator.openai_usage import add
R=Path.cwd();T='P9W1-closed-tent-original-reassurance-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
source=Path('/Users/landrisek/.codex/generated_images/01a242a6-e24b-7e90-bb8d-6817ddbd0149/exec-b2e93928-cb43-4f4e-8066-091f9342fcae.png');n=C/'P9W1-original-wide-closed-tent-native01.png'
if n.exists():assert sha(n)==sha(source)
else:shutil.copyfile(source,n)
j=json.loads((P/'index.json').read_text());q=j['calls'][0]
assert hashlib.sha256((R/q['prompt']).read_text().rstrip().encode()).hexdigest()==q['submitted_prompt_sha256']
for inp in q['direct_inputs']:assert sha(Path(inp['actual_path']))==inp['sha256']
q.update(status='successful-next-scene-unplaced',source_file=str(source),native_output=str(n.relative_to(R)),native_sha256=sha(n),native_size=list(Image.open(n).size),mode=Image.open(n).mode,native_pixel_alpha_operations=0,qa='Actual original approved P9W1 whole edit, same wide D-left/N-center/P-right blocking and soft ordinary abdomen; original entrance now fully closed/no outside figures, source warm paper and outer frame removed, Petra own short dark A-line skirt/one bare ear hand/other one empty dark torn shorts, Daniel own two empty waist-corner contacts on fully worn opaque white briefs with lateral right tear/front fully covered, nurse15 LEFT speaking/two empty gloves on OWN lap. Three own18-year-old adults/6 own hands/current one-seat no-cot tent/chests/towels/single lamp/left table-basin. Whole regenerated scene, other native pixels not identical/no pixel-alpha/body/head edits. Two original independent turns remain speech and thought. Pending exact author review; current already-approved P9W1 and all global canons untouched.')
write(A/'creation01.json',q)
changes=dict(calls=1,failed_calls=0,prompt_bytes=len((R/q['prompt']).read_text().rstrip().encode()),input_images=len(q['direct_inputs']),image_bytes=sum(Path(i['actual_path']).stat().st_size for i in q['direct_inputs']))
receipt=A/'usage-receipt.json'
if receipt.exists():assert json.loads(receipt.read_text())['status']=='counted-once'
else:
 record=dict(task=T,month='2026-12',status='pending',changes=changes,token_usage_available=False,LOCAL_guide_and_board_model_calls=0)
 write(receipt,record);add(R,'2026-12',changes);record['status']='counted-once';write(receipt,record)
j.update(actual_calls=1,actual_direct_image_uses=5,activation=False,review_status='original-P9W1-closed-tent-continuity-pending-exact-author-review',native_pixel_alpha_operations=0,final_native=q['native_output']);write(P/'index.json',j)
print(json.dumps(dict(native=q['native_output'],sha256=q['native_sha256'],size=q['native_size'],actual_calls=1,direct_inputs=5,usage='counted-once'),ensure_ascii=False))
