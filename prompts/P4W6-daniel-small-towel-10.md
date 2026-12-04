# P4W6 — menší přeložený ručník podle aktuálního P5W2

2026-11-23. Autor požaduje změnu pouze Danielovy vrstvy v aktuálním P4W6, s ručníkem odpovídajícím aktuálnímu P5W2. Po reflow je editovaným vstupem historicky pojmenovaný P4W5-daniel-12.png; nesmí se zaměnit za staré P4W6-daniel-05 až09, které patří nyní do P5W1. Vestavěný ImageGen; jeden Daniel s celým malým ručníkem, bez jiných postav či nábytku. Nové kresbě se nepřisuzuje tiskové schválení.

## Přesný prompt

```text
Use case: precise-object-edit. Output asset: ONLY the independent Daniel character with his one whole contact towel, for CURRENT P4W6 after the page reflow.

IMAGE1 P4W5-daniel-12.png is the EDIT TARGET despite its older filename. It shows the current seated Daniel in P4W6. Preserve his exact sitting pose, raised head looking LEFT, original face/expression and short tousled dark hair, all right-side superficial abrasions, both own complete arms/hands, both knees, calves and whole bare feet. His healthy anatomical LEFT palm at IMAGE RIGHT keeps exactly the same offscreen mattress-support position. His own RIGHT hand rests at the same upper-thigh position. One coherent torso/pelvis/legs. He is exactly18 years old: fresh smooth youthful adult face, soft young features and ordinary build.

IMAGE2 P5W2-daniel-08.png is ONLY a towel-size/folding reference, relative to Daniel's body. Do NOT copy its reclining pose, speaking mouth, arm position, long canvas or faint exterior grey glow.
IMAGE3 actual tent_ink.png is ONLY pen-technique reference: variable hand-drawn contours, selective black shapes, quiet white and sparse directional hatching. Do NOT borrow its people, hair, scenery or paper tint.
IMAGE4 accepted Daniel ink study is ONLY the established short tousled dark hair/loose fringe and youthful identity guide. Do not replace IMAGE1's face or expression with its smile or pose.

THE ONLY OBJECT CHANGE: make the currently enormous wrapped bath towel MUCH SMALLER, consistent with the single small FOLDED towel in IMAGE2. Remove the broad band winding around Daniel's waist, the big skirt over the outer hips, and the long fabric covering his thighs toward the knees. Replace it with ONE compact opaque WHITE towel, folded and laid only over the central lap/groin and between the upper inner thighs of the seated pose. It must fully and securely cover the intimate area. A short natural front fold can hang between the upper thighs; no long skirt or dangling corners to the knees. The exposed outer waist, right flank/hip and outer upper thighs are naturally bare skin consistent with his unchanged seated anatomy. Keep the existing injury map. This is ordinary neutral first aid, no intimate detail or emphasis.

The towel's scale relative to his pelvis must read like IMAGE2's small folded hand towel, NOT a bath towel wrapped around his waist. Adapt the fold/perspective to IMAGE1's upright seated pelvis. Preserve the current position and anatomy of the right hand/five fingers: the nearest edge of the same small towel may sit under its fingertips without widening the cloth across both thighs. No extra hand, no hand moving over the groin, no new underwear, waistband, seams, fabric sash or second cloth. All visible white cloth belongs to the ONE WHOLE small towel in this same Daniel object.

Keep all existing non-cloth contours, body proportions and every support point in the same relative source-canvas position. Do not redraw/restyle his head or alter pose. Preserve the original square framing with Daniel on the RIGHT half and the same empty LEFT margins; no recentering, zoom, rotation, new pose or tight crop. Prefer a genuinely native1536x1536 PNG on this same square framing/registration for sampling, without synthetic after-the-fact enlargement. If the native tool returns another size, keep the entire square and relative placement.

Output ONE transparent RGBA PNG: ONLY Daniel with his entire small towel. True alpha0 outside silhouette and in empty gaps; opaque white skin/towel interiors and black pen lines. No grey halo, white/black rectangle, paper color, checkerboard, ground shadow, mattress, furniture, basin, nurse, Petra, Spike, tools, text, guide, frame or comparison. The seated body stays as in IMAGE1; only the cloth area and newly uncovered outer skin change.
```

## Skutečné vstupy v pořadí

1. `04_objects/daniel/foglar/P4W5-daniel-12.png` — stávající sedící Daniel P4W6, póza, tvář a registrace.
2. `04_objects/daniel/foglar/P5W2-daniel-08.png` — pouze malý přeložený ručník, nikoli ležící póza či šedé alpha zbytky.
3. `04_objects/tent/ink/tent_ink.png` — skutečný cíl techniky pera.
4. `04_objects/daniel/foglar/daniel-ink-style-study-01.png` — vlastní krátké rozcuchané vlasy a mladá identita.

