from pathlib import Path
from PIL import Image
import json,hashlib,shutil
from orchestrator.openai_usage import add
R=Path.cwd();T='P9W2-four-separated-layers-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
actual={'petra':'exec-b1b9648f-8054-4ef2-8775-79946e05e63e.png','daniel':'exec-d56da0e6-e1ae-4a60-a8f4-9d45ef6ac949.png','nurse':'exec-fc367082-7032-41e1-a111-db137d060f6b.png','background':'exec-206dd43e-528d-45fb-af9e-9368b4295e75.png'}
j=json.loads((P/'index.json').read_text())
for q in j['calls']:
 name=q['member'];source=Path('/Users/landrisek/.codex/generated_images/01a242a6-e24b-7e90-bb8d-6817ddbd0149')/actual[name];n=C/f'P9W2-{name}-separated-native01.png'
 if n.exists():assert sha(n)==sha(source)
 else:shutil.copyfile(source,n)
 assert hashlib.sha256((R/q['prompt']).read_text().rstrip().encode()).hexdigest()==q['submitted_prompt_sha256']
 for inp in q['direct_inputs']:assert sha(Path(inp['actual_path']))==inp['sha256']
 im=Image.open(n);a=im.convert('RGBA').getchannel('A')
 q.update(status='successful-separated-native-pending-registration-review',source_file=str(source),native_output=str(n.relative_to(R)),native_sha256=sha(n),native_size=list(im.size),mode=im.mode,alpha_extrema=list(a.getextrema()),occupied_alpha_bbox=list(a.getbbox()) if a.getbbox() else None,native_pixel_alpha_operations=0,exact_requested_full_canvas_registration_returned=im.size==(1254,1254),qa='Actual built-in extraction/inpaint. Whole native/alpha preserved byteexact; generated silhouette/ink may differ from approved whole parent. Uniform whole-object registration in XML only; no local head/body surgery. Original whole parent remains immutable.')
 assert name=='background' or (im.mode=='RGBA' and a.getextrema()[0]==0 and a.getextrema()[1]>250)
 write(A/f'creation-{name}01.json',q)
 changes=dict(calls=1,failed_calls=0,prompt_bytes=len((R/q['prompt']).read_text().rstrip().encode()),input_images=len(q['direct_inputs']),image_bytes=sum(Path(i['actual_path']).stat().st_size for i in q['direct_inputs']))
 receipt=A/f'usage-receipt-{name}01.json'
 if receipt.exists():assert json.loads(receipt.read_text())['status']=='counted-once'
 else:
  record=dict(task=T,member=name,month='2026-12',status='pending',changes=changes,token_usage_available=False);write(receipt,record);add(R,'2026-12',changes);record['status']='counted-once';write(receipt,record)
 print(json.dumps({k:q[k] for k in ['member','native_output','native_sha256','native_size','mode','alpha_extrema','occupied_alpha_bbox']},ensure_ascii=False))
j.update(actual_calls=4,actual_direct_image_uses=8,activation=False,review_status='four-native-separated-layers-pending-whole-registration-and-visual-review',native_pixel_alpha_operations=0);write(P/'index.json',j)
