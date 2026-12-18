from pathlib import Path
from PIL import Image
import hashlib,json,shutil
from orchestrator.openai_usage import add
R=Path.cwd();T='P8W2-leg-proportions-whole-correction-2026-12-12'
A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
source=Path('/Users/landrisek/.codex/generated_images/01a242a6-e24b-7e90-bb8d-6817ddbd0149/exec-e7e887fc-55e6-482a-b7a8-fc9657cbc819.png')
native=C/'P8W2-whole-leg-proportions-corrected-native01.png'
if native.exists():assert sha(native)==sha(source)
else:shutil.copyfile(source,native)
j=json.loads((P/'index.json').read_text());q=j['calls'][0]
assert hashlib.sha256((R/q['prompt']).read_text().rstrip().encode()).hexdigest()==q['submitted_prompt_sha256']
for inp in q['direct_inputs']:assert sha(Path(inp['actual_path']))==inp['sha256']
q.update(status='successful-whole-proportions-correction-unplaced',source_file=str(source),native_output=str(native.relative_to(R)),native_sha256=sha(native),native_size=list(Image.open(native).size),mode=Image.open(native).mode,native_pixel_alpha_operations=0,qa='Daniel knee-to-ankle axes visibly longer, torso/lower-body and seated support more balanced; Petra folded thigh/shin construction gains space and clearer knee/ankle continuation. Own identities/current clothes/three-person action/6 own hands retained qualitatively, jug handle/base and one stream into one floor basin, small gloved dish/gauze contacts distinct, both Daniel shoes dry behind basin, closed entry/no Spike/no cot/no baked lettering/frame. Whole connected regenerated scene, other native pixels NOT identical. Qualitative perspective-sensitive assessment, no calibrated anatomy claim; pending exact author review.')
write(A/'creation01.json',q)
changes=dict(calls=1,failed_calls=0,prompt_bytes=len((R/q['prompt']).read_text().rstrip().encode()),input_images=len(q['direct_inputs']),image_bytes=sum(Path(i['actual_path']).stat().st_size for i in q['direct_inputs']))
receipt=A/'usage-receipt.json'
if receipt.exists():assert json.loads(receipt.read_text())['status']=='counted-once'
else:
 record=dict(task=T,month='2026-12',status='pending',changes=changes,token_usage_available=False,LOCAL_guide_model_calls=0)
 write(receipt,record);add(R,'2026-12',changes);record['status']='counted-once';write(receipt,record)
j.update(actual_calls=1,actual_direct_image_uses=5,activation=False,review_status='whole-leg-proportion-correction-pending-exact-author-review',native_pixel_alpha_operations=0)
write(P/'index.json',j)
print(json.dumps(dict(native=q['native_output'],sha256=q['native_sha256'],size=q['native_size'],actual_calls=1,direct_inputs=5,usage='counted-once'),ensure_ascii=False))
