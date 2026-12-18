from pathlib import Path
from PIL import Image
import json,hashlib,shutil,sys
from orchestrator.openai_usage import add
R=Path.cwd();T='P9W2-Petra-departs-both-garments-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
attempt=int(sys.argv[1]);source=Path(sys.argv[2]);n=C/sys.argv[3]
if n.exists():assert sha(n)==sha(source)
else:shutil.copyfile(source,n)
j=json.loads((P/'index.json').read_text());q=j['calls'][attempt-1];assert q['attempt']==attempt
assert hashlib.sha256((R/q['prompt']).read_text().rstrip().encode()).hexdigest()==q['submitted_prompt_sha256']
for inp in q['direct_inputs']:assert sha(Path(inp['actual_path']))==inp['sha256']
q.update(status='successful-internal-QA-parent' if attempt==1 else 'successful-correction-unplaced',source_file=str(source),native_output=str(n.relative_to(R)),native_sha256=sha(n),native_size=list(Image.open(n).size),mode=Image.open(n).mode,native_pixel_alpha_operations=0)
q['qa']=('Petra now alone carries two separate empty garments and steps toward actual closed entry; Daniel faces nurse with two empty hands at own abdomen/wrist contact. Both own nurse gloves on own lap. Nurse gaze still reads toward nearby Daniel, so retained internal-QA parent for targeted whole-scene head/eye correction, not an author rejection.' if attempt==1 else 'Whole scene corrected from actual01 with original pen and own nurse15 LEFT head/whole board. Petra carries both empty garments/departure step, Daniel hands front/own wrist contact/intact opaque briefs fully worn, own nurse speaks toward farther-left Petra with near-level gaze rather than up toward nearby Daniel; both gloves on own lap. Final qualitative likeness/geometry review only, no global canon promotion, no native pixel-alpha/head/body edit. Other model regenerated pixels not identical.')
write(A/f'creation{attempt:02}.json',q)
changes=dict(calls=1,failed_calls=0,prompt_bytes=len((R/q['prompt']).read_text().rstrip().encode()),input_images=len(q['direct_inputs']),image_bytes=sum(Path(i['actual_path']).stat().st_size for i in q['direct_inputs']))
receipt=A/f'usage-receipt{attempt:02}.json'
if receipt.exists():assert json.loads(receipt.read_text())['status']=='counted-once'
else:
 record=dict(task=T,attempt=attempt,month='2026-12',status='pending',changes=changes,token_usage_available=False,LOCAL_guide_and_board_model_calls=0)
 write(receipt,record);add(R,'2026-12',changes);record['status']='counted-once';write(receipt,record)
success=[c for c in j['calls'] if c.get('native_output')]
j.update(actual_calls=len(success),actual_direct_image_uses=sum(len(c['direct_inputs']) for c in success),activation=False,review_status='Petra-departs-both-garments-correction-internal-QA' if attempt==1 else 'Petra-departs-both-garments-pending-exact-author-review',native_pixel_alpha_operations=0,final_native=q['native_output']);write(P/'index.json',j)
print(json.dumps(dict(native=q['native_output'],sha256=q['native_sha256'],size=q['native_size'],actual_total_calls=j['actual_calls'],actual_total_direct_inputs=j['actual_direct_image_uses'],usage='counted-once'),ensure_ascii=False))
