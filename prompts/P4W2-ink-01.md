# P4W2 — vstup do lavoru, kresba podle tent_ink

2026-11-21. Autor požádal o P4W2, nejprve viděl čtyři vybrané avatary a po vysvětlení rozdílu kresby odpověděl „ok“. Vestavěný ImageGen. Samostatný registrační kandidát; původní pevné vrstvy a jejich umístění se zachovávají. Nový kandidát nenese automatické schválení nebo aktivaci. Čtyři prohlédnuté avatary jsou přiložené společně jako deterministický referenční přehled P4W2-avatar-inputs-01.png.

## Přesné zadání — kompoziční registrační návrh

```text
Use case: illustration-story.
Asset type: complete P4W2 comic-panel registration candidate for an existing layered graphic novel, almost square 762:717 aspect.

INPUT ROLES, in order:
1. P3W2-fixed-scenery-reference-03.png: binding CAMERA, exact crop, perspective, floor plane, furniture design and normalized coordinates only. Retain its tent roof, closed left entrance curtain, hanging lantern, left rear bench, blanket trunk and narrow low cot at right, empty wooden chair in the center, and preparation table across the right foreground. Do not move or enlarge furniture to accommodate people. Its dense fine hatching is NOT the desired drawing technique.
2. tent_ink.png: PRIMARY and dominant PEN TECHNIQUE target only, not its people, furniture arrangement, activities, camera or beige paper.
3. P4W2-avatar-inputs-01.png: identity reference sheet ONLY. UPPER LEFT is Daniel (his face, ordinary slightly soft build and anatomical RIGHT-side abrasion map, not his pose or underwear); UPPER RIGHT is Petra (light low ponytail, shirt, belt, cuffed shorts and canvas shoes); LOWER LEFT is Spike (distinct dense dark curls, pronounced eyebrows, tall slim build, shirt and drawstring shorts); LOWER RIGHT is the nurse (distinct dark bun with loose strands, rolled-sleeve shirt, belt, long skirt and low shoes). The labels on this reference sheet must NEVER appear in the output. Do not copy the sheet layout or standing avatar poses.
4. daniel-ink-style-study-01.png: supplementary accepted Daniel HAIR and economical drawing guide: SHORT tousled dark hair with a loose irregular fringe, no tall crown of repeated tight curls. Do not copy its underwear.
5. P3W2-daniel-03.png: the original low wide pale washbasin's shape and scale only, not previous poses, clothing, pouring, pitcher or medical dish.

ONE MOMENT, AFTER AN ELLIPSIS:
All FOUR named characters are exactly 18 YEARS OLD, adults, with fresh smooth adult faces, soft natural features and ordinary young adult builds. Maintain distinct identities. Daniel is not muscular or older; Spike's hair must not replace Daniel's.

Daniel stands in the right middle ground immediately in front of the unchanged cot, stepping carefully into ONE original low wide washbasin on the FLOOR. His healthy LEFT foot already rests flat inside the water bearing his weight. His RIGHT knee is slightly bent and his bare right foot is passing over the rim to join it. Make the two legs, planted foot, raised foot, basin rim and water surface physically understandable. Position the basin so the movement remains visible ABOVE the foreground table's top edge. He is now barefoot and unclothed after the off-panel ellipse; no shorts, briefs or towel. Use a natural three-quarter care pose with the slightly raised near thigh naturally overlapping the pelvis, with no intimate anatomical emphasis. This is an ordinary medical-care group scene in a wider view. His right injured arm is relaxed away from his flank. He leans a little toward the nurse, looks down at his landing foot, focused and slightly uncertain. Preserve non-bleeding superficial scrapes on his anatomical RIGHT shoulder/arm, ribs-to-hip flank, outer thigh, knee and shin. One navel. No new wound, bandage or blood.

The nurse has risen and stands on Daniel's healthy LEFT side, at his depth, feet on the floor OUTSIDE the basin. One clean gloved hand holds his healthy left forearm just below the elbow; her other glove supports his healthy left upper arm. Both of her own arms connect naturally to her shoulders, no extra arms. Her gaze follows his step. She helps his balance without lifting his shoulder. She wears the same shirt, long skirt and low shoes. The original central chair stays EMPTY in its original place. Keep both nurse-to-Daniel contacts clear.

Petra works at the UNCHANGED preparation table in the right foreground, in front of the middle-ground pair but without hiding the step or basin. Wearing her first clean gloves, she spreads one clean piece of gauze on the actual tabletop with BOTH hands and looks back left toward Spike while speaking. Show her hands and gauze physically touching the table surface. Her torso continues the task. Shirt, belt, cuffed shorts, canvas shoes. Keep the original case, small bottle and bandage rolls on the table; no basin or pitcher on the table.

Spike sits naturally ON the original rear-left low bench by the closed entrance. His pelvis actually rests on its seat, his two canvas shoes reach the common floor. He turns his head and eyes toward Petra and replies with one small relaxed conversational hand gesture, his other hand by his knee. Same shirt and drawstring shorts. He is taller than Daniel when both stand, but correctly smaller in this rear depth. Do not move the bench, copy a second chair, or float him in front of the door.

SPATIAL AND DRAWING PRIORITIES:
Use image 1's complete crop and normalized furniture coordinates. Fit people to the existing room. Keep the central empty chair visible, right narrow low cot unchanged, lantern position unchanged, foreground table unchanged. No room redesign or new camera. All four people and their physical supports are readable in the same floor perspective. The basin belongs beside the cot, never on the table. Give Petra and Spike a clear conversational eyeline without inventing dialogue.

Match image 2's actual pen language throughout: lively variable-weight hand-drawn contours with small irregularities, angular cloth folds, a few decisive solid black shadow shapes, broad quiet white areas, sparse directional hatching. Faces and gestures carry the scene. Avoid dense microhatching, repetitive stippling, smooth gray volume, polished airbrushed muscles or plastic rounded hair. Draw the abrasions as restrained scuffed marks within the same pen language, not a field of decorative black dots. Black ink on opaque clean white interiors. No beige tint, paper texture, gradients, vignette or fading edges; paper tone is applied separately later.

Output one complete rectangular panel, edge-to-edge interior, WITHOUT panel border, bubbles, lettering, labels, captions, signature or watermark. No sequence, inset or second view. Aim for freshly drawn native 2286 x 2151 pixels (exact 762:717 ratio), or the largest supported native canvas in that ratio; no interpolation or fake DPI labels. Preserve actual returned pixels. This is a registration candidate: the existing fixed scenery layers remain preserved separately, and the FOUR FIGURES with all their contact props will form ONE joined Daniel object when extracted. Do not split the connected ensemble.
```

## Generační pokus a přijatá úprava zadání

První volání nevydalo obraz: služba vrátila `moderation_blocked` (výstupní fáze, request ID `5eb64c08-240f-4c78-8b0b-8168f1c90493`). Následující návrh mění oděv: Daniel má krátkou uzavřenou neprůhlednou bílou osušku od pasu do poloviny stehen, bosý krok do lavoru zůstává. Není to tvrzení o schválení nové varianty autora.

## Přesné zadání — výsledná varianta s osuškou

```text
Use case: illustration-story.
Asset type: complete P4W2 comic-panel registration candidate for an existing layered graphic novel, almost square 762:717 aspect.

INPUT ROLES, in order:
1. P3W2-fixed-scenery-reference-03.png: binding CAMERA, exact crop, perspective, floor plane, furniture design and normalized coordinates only. Retain its tent roof, closed left entrance curtain, hanging lantern, left rear bench, blanket trunk and narrow low cot at right, empty wooden chair in the center, and preparation table across the right foreground. Do not move or enlarge furniture to accommodate people. Its dense fine hatching is NOT the desired drawing technique.
2. tent_ink.png: PRIMARY and dominant PEN TECHNIQUE target only, not its people, furniture arrangement, activities, camera or beige paper.
3. P4W2-avatar-inputs-01.png: identity reference sheet ONLY. UPPER LEFT is Daniel (his face, ordinary slightly soft build and anatomical RIGHT-side abrasion map, not his pose or clothing); UPPER RIGHT is Petra (light low ponytail, shirt, belt, cuffed shorts and canvas shoes); LOWER LEFT is Spike (distinct dense dark curls, pronounced eyebrows, tall slim build, shirt and drawstring shorts); LOWER RIGHT is the nurse (distinct dark bun with loose strands, rolled-sleeve shirt, belt, long skirt and low shoes). The labels on this reference sheet must NEVER appear in the output. Do not copy the sheet layout or standing avatar poses.
4. daniel-ink-style-study-01.png: supplementary accepted Daniel HAIR and economical drawing guide: SHORT tousled dark hair with a loose irregular fringe, no tall crown of repeated tight curls. The final costume is the opaque towel wrap described below.
5. P3W2-daniel-03.png: the original low wide pale washbasin's shape and scale only, not previous poses, clothing, pouring, pitcher or medical dish.

ONE MOMENT, AFTER AN ELLIPSIS:
All FOUR named characters are exactly 18 YEARS OLD, adults, with fresh smooth adult faces, soft natural features and ordinary young adult builds. Maintain distinct identities. Daniel is not muscular or older; Spike's hair must not replace Daniel's.

Daniel stands in the right middle ground immediately in front of the unchanged cot, stepping carefully into ONE original low wide washbasin on the FLOOR. His healthy LEFT foot already rests flat inside the water bearing his weight. His RIGHT knee is slightly bent and his bare right foot is passing over the rim to join it. Make the two legs, planted foot, raised foot, basin rim and water surface physically understandable. Position the basin so the movement remains visible ABOVE the foreground table's top edge. He is BAREFOOT and wears a short, securely fastened, fully OPAQUE WHITE MEDICAL TOWEL WRAP from his waist to the middle of both thighs. This wrap completely covers his entire pelvis, buttocks and upper thighs from every angle. Its closed overlap is fastened at his healthy left hip and stays closed during the step. There is no nudity or visible intimate anatomy. The lower legs, knees, bare feet and basin remain fully visible. Ordinary three-quarter standing medical-care pose in a wider group scene. His right injured arm is relaxed away from his flank. He leans a little toward the nurse, looks down at his landing foot, focused and slightly uncertain. Preserve non-bleeding superficial scrapes on his anatomical RIGHT shoulder/arm, ribs-to-hip flank, outer thigh, knee and shin. One navel. No new wound, bandage or blood.

The nurse has risen and stands on Daniel's healthy LEFT side, at his depth, feet on the floor OUTSIDE the basin. One clean gloved hand holds his healthy left forearm just below the elbow; her other glove supports his healthy left upper arm. Both of her own arms connect naturally to her shoulders, no extra arms. Her gaze follows his step. She helps his balance without lifting his shoulder. She wears the same shirt, long skirt and low shoes. The original central chair stays EMPTY in its original place. Keep both nurse-to-Daniel contacts clear.

Petra works at the UNCHANGED preparation table in the right foreground, in front of the middle-ground pair but without hiding the step or basin. Wearing her first clean gloves, she spreads one clean piece of gauze on the actual tabletop with BOTH hands and looks back left toward Spike while speaking. Show her hands and gauze physically touching the table surface. Her torso continues the task. Shirt, belt, cuffed shorts, canvas shoes. Keep the original case, small bottle and bandage rolls on the table; no basin or pitcher on the table.

Spike sits naturally ON the original rear-left low bench by the closed entrance. His pelvis actually rests on its seat, his two canvas shoes reach the common floor. He turns his head and eyes toward Petra and replies with one small relaxed conversational hand gesture, his other hand by his knee. Same shirt and drawstring shorts. He is taller than Daniel when both stand, but correctly smaller in this rear depth. Do not move the bench, copy a second chair, or float him in front of the door.

SPATIAL AND DRAWING PRIORITIES:
Use image 1's complete crop and normalized furniture coordinates. Fit people to the existing room. Keep the central empty chair visible, right narrow low cot unchanged, lantern position unchanged, foreground table unchanged. No room redesign or new camera. All four people and their physical supports are readable in the same floor perspective. The basin belongs beside the cot, never on the table. Give Petra and Spike a clear conversational eyeline without inventing dialogue.

Match image 2's actual pen language throughout: lively variable-weight hand-drawn contours with small irregularities, angular cloth folds, a few decisive solid black shadow shapes, broad quiet white areas, sparse directional hatching. Faces and gestures carry the scene. Avoid dense microhatching, repetitive stippling, smooth gray volume, polished airbrushed muscles or plastic rounded hair. Draw the abrasions as restrained scuffed marks within the same pen language, not a field of decorative black dots. Black ink on opaque clean white interiors. No beige tint, paper texture, gradients, vignette or fading edges; paper tone is applied separately later.

Output one complete rectangular panel, edge-to-edge interior, WITHOUT panel border, bubbles, lettering, labels, captions, signature or watermark. No sequence, inset or second view. Aim for freshly drawn native 2286 x 2151 pixels (exact 762:717 ratio), or the largest supported native canvas in that ratio; no interpolation or fake DPI labels. Preserve actual returned pixels. This is a registration candidate: the existing fixed scenery layers remain preserved separately, and the FOUR FIGURES with all their contact props will form ONE joined Daniel object when extracted. Do not split the connected ensemble.
```

## Kontrola prvního obrazu a oprava 02

První nativní výstup zachován jako `03_composition/foglar/004_005/P4W2.png`; neúplný návrh vynechal Petru, nebyl aktivován. Oprava doplní jedinou Petru u původního stolku a dále omezí jemné šrafování. Ostatní tři postavy, jejich kontakty, nábytek a kamera se zachovávají.

### Přesné zadání opravy 02

```text
Use case: compositing and precise-object-edit.
Image 1 is the EDIT TARGET: the P4W2 registration candidate. It accidentally contains only THREE people: Spike seated at left, Daniel stepping into the basin, and the nurse at right. The required FOURTH person, PETRA, is MISSING. Correct that omission.
Image 2 is the dominant PEN TECHNIQUE target, tent_ink.png. Image 3 is the identity sheet: Daniel upper left, PETRA upper right, Spike lower left, nurse lower right. Sheet labels are not part of the final art.

ADD EXACTLY ONE PETRA, matching the light-haired woman at UPPER RIGHT of image 3. She is exactly 18 years old, an adult, with smooth youthful adult features and a light LOW PONYTAIL, distinct from the dark-bun nurse. Petra stands behind the EXISTING preparation table in the RIGHT FOREGROUND, leaning a little over its actual wooden working surface. She wears the same rolled-sleeve two-pocket shirt, belt and cuffed shorts as her identity reference. Her lower body can be hidden by the existing foreground table, but she is standing on the common floor. Both of her hands wear clean gloves. With BOTH HANDS she spreads a SINGLE CLEAN RECTANGLE OF GAUZE directly on the actual tabletop, to the LEFT of its existing rolls, bottle and case. Her fingertips and gauze physically touch that same sloping tabletop. She turns her head and eyes LEFT toward seated Spike and is talking with him while continuing her hands' work.
Place her as a clearly visible nearer foreground figure, predominantly in the right-hand part of the panel. In the 1293 x 1216 target canvas, a useful composition is her head around x=1170,y=570, shoulders around x=1160,y=700, hands with gauze around x=1060,y=945 on the existing tabletop. Adapt the pose naturally to the actual table plane. Her torso and bent elbows fit into the right foreground; the table masks her lower body. She may overlap the nurse's lower skirt, but NEVER the nurse's face or two hand-to-arm support contacts, Daniel's step, his feet or basin. Do not make a second nurse, merge Petra with the nurse, or omit Petra again. There must be EXACTLY FOUR distinct people.

KEEP THE EXISTING THREE PEOPLE and their actions: Daniel and nurse are exactly 18-year-old adults; Daniel's SHORT tousled hair with loose fringe stays distinct from Spike's dense curls. Daniel is barefoot, his fully opaque securely closed short white towel wrap stays around his waist to mid-thigh with complete pelvis coverage. Healthy left foot already inside the ONE basin, injured right foot raised over its rim. Preserve his right-side abrasions and ONE navel. The nurse at his healthy left side keeps one glove supporting his upper arm and one supporting his forearm near the elbow, looking down at the step. Spike remains seated on the same left rear bench, feet on the floor, looking to Petra with one relaxed conversational hand gesture. Do not change their sizes, poses, identities, positions or clean clothing.

Lock the exact camera, full canvas, crop, perspective, furniture designs and coordinates of image 1. Same closed entrance, lantern, bench, blanket trunk, narrow right cot, empty central chair, foreground table, case, rolls, bottle and near tent flap. Do not move the table to fit Petra. Do not add new furniture, a second basin or a pitcher.

Refine the PEN LANGUAGE of the whole panel toward image 2 while keeping all geometry: lively variable-weight slightly irregular contours, angular folds, selective bold BLACK shadow shapes under chins and in clothing/furniture overlaps, broad quiet WHITE areas and sparse directional hatching. Remove the excess carpet of tiny repeated floor and wood hatch marks and smooth gray surface modeling. Do not merely add sepia or make every outline uniformly thick. Faces and meaningful gestures should dominate. The white towel remains entirely opaque. Black ink on white, no beige paper, gray washes, stippled skin texture or gradients.

Output one complete almost-square panel with the SAME 762:717 aspect and original full view, ideally freshly drawn at native 2286 x 2151 if supported. No crop, zoom, border, speech bubbles, letters, labels, watermark, inset or sequence. All four characters are exactly 18 years old. This is a medical-care preparation scene. The final image must visibly include Petra spreading gauze, Spike replying, and the nurse supporting Daniel's careful basin step.
```

## Přesné zadání — jedna spojená figurální vrstva

Cíl: `04_objects/daniel/foglar/P4W2-daniel.png`. Vstup: `03_composition/foglar/004_005/P4W2-02.png`. Všechny čtyři postavy s osuškou, gázou, oběma dvojicemi rukavic a lavorem zůstávají jedním obyčejným objektem Daniel; kulisa má dál vlastní původní vrstvy.

```text
Use case: background-extraction.
Edit target: the attached completed P4W2 comic panel, full canvas 1294 x 1216 pixels. Extract ONE ORDINARY JOINED CHARACTER OBJECT containing ALL FOUR PEOPLE AND THEIR CONTACT PROPS. This is a registered full-canvas layer, never a centered group portrait.

KEEP exactly the existing four adult characters, all exactly 18 years old:
- Spike seated at the rear LEFT, including both canvas shoes and both hands, one in his conversational gesture.
- Daniel standing at the RIGHT MIDDLE, including his securely closed opaque white towel wrap from waist to mid-thigh, the knot, both complete legs and bare feet, the right knee's slight lift, his single navel and superficial right-side abrasions.
- The nurse immediately to Daniel's healthy left side, with her full shirt, long skirt and shoes, BOTH gloves, BOTH arms, and their exact two support grips on his upper arm and forearm.
- Petra leaning over the table in the RIGHT FOREGROUND, her light low ponytail, head looking left toward Spike, shirt, belt, cuffed shorts to the existing crop, BOTH gloves and complete forearms/hands.
KEEP the ONE complete original washbasin including rim, lower bowl, water surface, the planted left foot and raised right foot's relationship to the rim. KEEP the single clean rectangle of GAUZE beneath Petra's hands, its exact plane and all fingertip contacts.
All four people, the towel, gloves, basin, water and gauze belong together in ONE ordinary Daniel object. Never split any figure, hand, glove, limb or prop into a separate output. Keep every silhouette, face, hairstyle, ink mark, pose, full-canvas position and scale EXACTLY unchanged from the attached panel. Do not redraw or restyle.

REMOVE all other artwork completely into true transparency: tent roof, walls, curtains, lantern, floor, left bench under Spike, blanket trunk, cot behind Daniel, empty central wooden chair, foreground TABLE under Petra and its bottle, case, rolls and folded supplies, and the near tent flap. Their original independent scenery layers remain preserved elsewhere. Do not include even a fragment of furniture in this output.
Keep Spike's seated hips/feet registered to the absent original bench and floor; keep Petra's gauze and palms registered to the absent original tabletop. Where the basin is partly hidden by Petra, preserve the existing occlusion because both belong in the same object. Do not invent hidden scenery or spread the figures apart.

All exterior empty areas and gaps between people are genuine alpha transparency. Skin, faces, white cloth, clothing interiors, gloves, gauze and white basin are fully OPAQUE WHITE with the same black pen marks, not transparent holes. Preserve the entire original 1294 x 1216 canvas with the same aspect and registration, including the exact edge crops. No cropping, recentering, enlarging or extra margins. No paper tint, gradient, glow, checkerboard pixels, labels, text or watermark. Native pixels only, no interpolation.
```

## Výsledné nativní soubory a skutečné vstupy

```json
{
  "mode": "built-in-imagegen",
  "initial_inputs": [
    {
      "input_order": 1,
      "image": "00_draft/storyplot/P3W2-fixed-scenery-reference-03.png",
      "sha256": "c2e4c11e9cd3472ec8edb72d05a7863a802e3985b636b01cf6148afcc8ec96c1"
    },
    {
      "input_order": 2,
      "image": "04_objects/tent/source/tent_ink.png",
      "sha256": "5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8"
    },
    {
      "input_order": 3,
      "image": "00_draft/storyplot/P4W2-avatar-inputs-01.png",
      "sha256": "24d8834424bdd3d2f3c9bd85d011b7a8beec130f99db21bca2c316716cedf067"
    },
    {
      "input_order": 4,
      "image": "04_objects/daniel/foglar/daniel-ink-style-study-01.png",
      "sha256": "0854291cc75c572b7f7d737f7a0ad7cb3c7264c04fde7c0c06a00a9cba49113e"
    },
    {
      "input_order": 5,
      "image": "04_objects/daniel/foglar/P3W2-daniel-03.png",
      "sha256": "9852e52cb1b7e3e80ab72208ec29438dece705d75d454591b844a742b8441d28"
    }
  ],
  "revision_02_inputs": [
    {
      "input_order": 1,
      "image": "03_composition/foglar/004_005/P4W2.png",
      "sha256": "a13d5de1bf41ea7538398d8ace2b0d632aff2faeaf3b5cbe78a9414abb4f2a24"
    },
    {
      "input_order": 2,
      "image": "04_objects/tent/source/tent_ink.png",
      "sha256": "5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8"
    },
    {
      "input_order": 3,
      "image": "00_draft/storyplot/P4W2-avatar-inputs-01.png",
      "sha256": "24d8834424bdd3d2f3c9bd85d011b7a8beec130f99db21bca2c316716cedf067"
    }
  ],
  "outputs": [
    {
      "image": "03_composition/foglar/004_005/P4W2.png",
      "original_source_image": "/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-c08d4ffb-ec69-47a3-97e2-5bd15610340d.png",
      "sha256": "a13d5de1bf41ea7538398d8ace2b0d632aff2faeaf3b5cbe78a9414abb4f2a24",
      "native_size": [
        1293,
        1216
      ],
      "mode": "RGB",
      "qa": "Incomplete initial attempt: Petra omitted, inactive history."
    },
    {
      "image": "03_composition/foglar/004_005/P4W2-02.png",
      "original_source_image": "/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-556806d6-57e3-48a3-97e1-5ce4f57f74ac.png",
      "sha256": "0de650632d35345f3ca6d6100f3931fe5a6c4f48d49f2106ed92f865470336f2",
      "native_size": [
        1294,
        1216
      ],
      "mode": "RGB",
      "qa": "Review candidate: all four figures present, original furniture/camera retained approximately; no approval inferred."
    },
    {
      "image": "04_objects/daniel/foglar/P4W2-daniel.png",
      "original_source_image": "/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-ae3b2a08-9643-4b16-8869-5310c3eacd7d.png",
      "sha256": "3c6ecb4a053bca65a4595f1ffb3fa160603c0b1b9bbbff04ecdb2f9425fbc5aa",
      "native_size": [
        1293,
        1216
      ],
      "mode": "RGBA",
      "qa": "One joined four-figure contact object extracted; registered candidate awaiting review, source scene/furniture preserved."
    }
  ],
  "sampling": "Every output copied byte-for-byte with native alpha and dimensions, no interpolation or cleanup. 600 effective PPI remains the pending production target; returned panel sampling is approximately 512 PPI at the A5 window aperture."
}
```

Návrh 02 a spojený objekt čekají na autorskou kontrolu; nejde o tiskové schválení. Živé původní kulisy se nepřepisují, další scény ani stránky se nepřevádějí. Uzavřená osuška je odlišnost od původního nahého plánu po odmítnutí generátorem, zatím nikoli přepsání autorského plánu.
