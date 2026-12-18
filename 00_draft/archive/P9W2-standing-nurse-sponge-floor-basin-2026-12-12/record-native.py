from pathlib import Path
from PIL import Image
import json,hashlib,shutil,sys
from orchestrator.openai_usage import add
R=Path.cwd();T='P9W2-standing-nurse-sponge-floor-basin-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
attempt=int(sys.argv[1]);source=Path(sys.argv[2]);n=C/sys.argv[3]
if n.exists():assert sha(n)==sha(source)
else:shutil.copyfile(source,n)
j=json.loads((P/'index.json').read_text());q=j['calls'][attempt-1];assert q['attempt']==attempt
assert hashlib.sha256((R/q['prompt']).read_text().rstrip().encode()).hexdigest()==q['submitted_prompt_sha256']
for inp in q['direct_inputs']:assert sha(Path(inp['actual_path']))==inp['sha256']
q.update(status='successful-internal-QA-parent' if attempt==1 else 'successful-correction-unplaced',source_file=str(source),native_output=str(n.relative_to(R)),native_sha256=sha(n),native_size=list(Image.open(n).size),mode=Image.open(n).mode,native_pixel_alpha_operations=0)
q['qa']=('Own nurse15 STANDS, one gloved hand holds ONE porous washing sponge/other glove empty at own hip. ONE original basin moved from left prep place to floor IN FRONT of Daniel, feet dry floor behind basin. Petra departure/two empty garments and Daniel hands in front/intact opaque briefs preserved. Tool added thin outer frame and warm textured source paper despite no-frame/white request; internal-QA parent for paper/frame-only model correction, not author-rejected.' if attempt==1 else 'Paper/frame correction of actual01 whole scene. Own nurse15 STANDS/one washing sponge/other glove empty; ONE basin on floor IN FRONT of Daniel/dry feet floor behind it. Petra carries both empty garments/departure step; Daniel hands in front/intact opaque briefs fully worn; nurse LEFT speaking toward departing Petra. No native pixel-alpha/head/body surgery/global canon promotion; regenerated pixels not identical. Separate original text/shape/tail follows in renderer.')
write(A/f'creation{attempt:02}.json',q)
changes=dict(calls=1,failed_calls=0,prompt_bytes=len((R/q['prompt']).read_text().rstrip().encode()),input_images=len(q['direct_inputs']),image_bytes=sum(Path(i['actual_path']).stat().st_size for i in q['direct_inputs']))
receipt=A/f'usage-receipt{attempt:02}.json'
if receipt.exists():assert json.loads(receipt.read_text())['status']=='counted-once'
else:
 record=dict(task=T,attempt=attempt,month='2026-12',status='pending',changes=changes,token_usage_available=False,LOCAL_guide_and_board_model_calls=0)
 write(receipt,record);add(R,'2026-12',changes);record['status']='counted-once';write(receipt,record)
success=[c for c in j['calls'] if c.get('native_output')]
j.update(actual_calls=len(success),actual_direct_image_uses=sum(len(c['direct_inputs']) for c in success),activation=False,review_status='standing-nurse-sponge-floor-basin-internal-QA' if attempt==1 else 'standing-nurse-sponge-floor-basin-pending-exact-author-review',native_pixel_alpha_operations=0,final_native=q['native_output']);write(P/'index.json',j)
print(json.dumps(dict(native=q['native_output'],sha256=q['native_sha256'],size=q['native_size'],actual_total_calls=j['actual_calls'],actual_total_direct_inputs=j['actual_direct_image_uses'],usage='counted-once'),ensure_ascii=False))
