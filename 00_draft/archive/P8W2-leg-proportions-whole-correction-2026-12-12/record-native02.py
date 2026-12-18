from pathlib import Path
from PIL import Image
import hashlib,json,shutil
from orchestrator.openai_usage import add
R=Path.cwd();T='P8W2-leg-proportions-whole-correction-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
source=Path('/Users/landrisek/.codex/generated_images/01a242a6-e24b-7e90-bb8d-6817ddbd0149/exec-a09635e8-1fba-4e2a-9e40-b150f23f6157.png');n=C/'P8W2-whole-leg-proportions-corrected-native02.png'
if n.exists():assert sha(n)==sha(source)
else:shutil.copyfile(source,n)
j=json.loads((P/'index.json').read_text());q=j['calls'][1]
assert hashlib.sha256((R/q['prompt']).read_text().rstrip().encode()).hexdigest()==q['submitted_prompt_sha256']
for inp in q['direct_inputs']:assert sha(Path(inp['actual_path']))==inp['sha256']
q.update(status='successful-final-whole-proportions-correction-unplaced',source_file=str(source),native_output=str(n.relative_to(R)),native_sha256=sha(n),native_size=list(Image.open(n).size),mode=Image.open(n).mode,native_pixel_alpha_operations=0,qa='Whole Petra head/neck/chest/abdomen/pelvis connection reads longer and more balanced; folded knees/shins remain continuous and gain space. Corrected Daniel longer knee-to-ankle axes/seated adult lower-body reading retained qualitatively. Three own18-year-old adults/current clothes/6 own hands retained, jug handle/base and one stream into one floor basin, small gloved dish/gauze contacts distinct, both Daniel shoes dry behind basin, closed entry/no Spike/no cot/no baked lettering/frame. Whole connected regenerated scene, other native pixels NOT identical. The abstract guide was a suggestion, not exact joint or pixel-position compliance. Qualitative perspective-sensitive assessment; pending exact author review.')
write(A/'creation02.json',q)
changes=dict(calls=1,failed_calls=0,prompt_bytes=len((R/q['prompt']).read_text().rstrip().encode()),input_images=len(q['direct_inputs']),image_bytes=sum(Path(i['actual_path']).stat().st_size for i in q['direct_inputs']))
receipt=A/'usage-receipt02.json'
if receipt.exists():assert json.loads(receipt.read_text())['status']=='counted-once'
else:
 record=dict(task=T,attempt=2,month='2026-12',status='pending',changes=changes,token_usage_available=False,LOCAL_guide_model_calls=0)
 write(receipt,record);add(R,'2026-12',changes);record['status']='counted-once';write(receipt,record)
j.update(actual_calls=2,actual_direct_image_uses=10,activation=False,review_status='whole-leg-proportion-correction02-pending-exact-author-review',native_pixel_alpha_operations=0,final_native=q['native_output'])
write(P/'index.json',j)
print(json.dumps(dict(native=q['native_output'],sha256=q['native_sha256'],size=q['native_size'],actual_total_calls=2,direct_total_inputs=10,new_usage_counted_once=True),ensure_ascii=False))
