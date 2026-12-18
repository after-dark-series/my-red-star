from pathlib import Path
from PIL import Image
import json, hashlib
R=Path.cwd(); T='P7W4-tent-ink-new-tent-return-call-2026-12-11'
A=R/'00_draft/archive'/T; C=R/'cache/codex'/T; P=R/'prompts'/T
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
j=json.loads((P/'index.json').read_text()); q=j['calls'][0]
n=C/'P7W4-return-call-new-tent-native01.png'
q.update(status='successful-internal-QA-needs-no-bubble-and-Petra-lookback',source_file='/Users/landrisek/.codex/generated_images/01a242a6-e24b-7e90-bb8d-6817ddbd0149/exec-b55e1784-3640-419f-b4ae-0f3a70704f47.png',native_output=str(n.relative_to(R)),native_sha256=sha(n),native_size=list(Image.open(n).size),mode=Image.open(n).mode,native_pixel_alpha_operations=0,qa='Scene/second-glove gesture/own nurse15/seated Daniel/empty shirt succeed qualitatively. Added blank drawn balloon and Petra looks imageLEFT away from nurse; targeted whole-scene followup needed. InternalQA, not author-rejected.')
(A/'creation01.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n')
lead=(P/'01-original-return-call-new-tent.txt').read_text().split('\n\n')[0]
prompt=lead+'''

Use case: illustration-story. Image1 is whole-scene EDIT TARGET, new P7W4. Correct ONLY TWO staging mistakes while keeping the rest of this entire scene coherent in the same hand. Image2 is own current Daniel/Petra/Spike whole and SAME-head board, ONLY Petra likeness for the lookback, no new poses for other people. Image3 actual original tent_ink is PEN only. Image4 exact approved OWN nurse15 head is her identity only; PRESERVE her currently correct face/hair/nose/speaking LEFT profile in Image1. Daniel, Petra, Spike and nurse are all exactly 18-year-old adults.

1. REMOVE the entire empty drawn speech balloon AND ALL its outline/tail from the upper roof. Draw ordinary QUIET WHITE TENT CANVAS and a few sparse broken roof lines naturally behind its old position. NO speech shape, oval, tail, words, frame, lettering or labels anywhere in the returned art. The real original balloon is added later by editable typesetting.

2. At the far LEFT doorway keep Petra's whole current rear-three-quarter body/legs/empty hands/SHORT A-line skirt/one foot outside threshold EXACTLY in this position, but TURN HER HEAD BACK TOWARD IMAGE RIGHT, looking over her shoulder into the tent at the nurse. Her nose/eyes should be on the IMAGE-RIGHT side of her head; she looks at nurse to her RIGHT, NOT left outdoors. Own Petra blonde low ponytail and own subtle face from Image2, no nurse identity. Natural head-neck connection, no pasted head.

Preserve nurse foreground-left putting on second glove: RIGHT hand already gloved pulling cuff onto LEFT hand, two dry connected hands above same basin, head LEFT speaking to Petra. Preserve own swept dark sidepart, compact LOW bun, gently convex modest OWN nose, same brows/eyes/jaw/chin and uniform/cross. Preserve seated Daniel mid-right, square glasses/soft ordinary torso, both arms lowered, RIGHT hand on injured right thigh, LEFT resting by own other thigh, tiny CLOSED one-corner satisfaction (no broad grin). Same broad dry RIGHT flank/shoulder/arm/outer thigh/knee/shin scrapes on IMAGE LEFT, other side healthy; same dark opaque damaged fastened shorts. Preserve relaxed Spike deeper right holding ONE detached EMPTY damaged shirt loosely in two hands. Preserve all own contacts/proportions/current camera, same ONE prep table/basin/case/bottles/cloth, ONE stool, ONE left doorway, trunks/towels/rough poles/upper-right lamp, no cot or added furniture.

Use precisely the existing economical pen and original tent_ink: pressure-varied irregular broken contours, uneven spaced rough hatch groups, few selected blacks, LARGE WHITE planes. Do not add dense modelling or photographic microhatches. Whole coherent new image, no headpaste. BLACK INK ON WHITE, no yellow paper. NO balloons/tails/words/frame in artwork. Same near-square framing, native ideally at least1600x1504, no upscale.
'''
p=P/'02-remove-generated-balloon-Petra-lookback.txt'; p.write_text(prompt)
roles=[(n,'Whole P7W4 native01 EDIT TARGET; keep nurse15 and glove/room/other people'),(R/'cache/codex/P7W1-vs-tent-ink-study-2026-12-10/current-Daniel-Petra-Spike-whole-and-SAME-heads-native-board.png','OWN Petra whole/SAMEhead for RIGHT lookback only'),(R/'04_objects/tent/ink/tent_ink.png','Actual original pen only'),(R/'04_objects/nurse/foglar/nurse-shared-ink-author-approved-head-native15.png','Exact own approved nurse15 head preserve likeness only')]
q2=dict(attempt=2,status='prepared-not-counted',prompt=str(p.relative_to(R)),submitted_prompt_sha256=hashlib.sha256(prompt.rstrip('\n').encode()).hexdigest(),direct_inputs=[dict(path=str(x.relative_to(R)),actual_path=str(x),sha256=sha(x),native_size=list(Image.open(x).size),role=role) for x,role in roles])
j['calls'].append(q2); j['actual_calls']=1; j['actual_direct_image_uses']=5
(P/'index.json').write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n')
print('native01 preserved; actual01 recorded; followup02 prepared four direct files')
