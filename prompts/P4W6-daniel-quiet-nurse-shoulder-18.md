# P4W6 — nemluvící Daniel a samostatná zdravotnice u ramene

2026-11-23. Režim: **vestavěný ImageGen, editace**. Autor: „Změnit ho na nemluvicicho jinak zachovat a nurse se ho jemně dotýká ramene (v samostatne vrstvě) a druhou mu ukazuje aby si lehnul“. Poslední Daniel15 je výtvarný rodič16; první registrační náhled ještě zachoval novější autorské umístění Daniela x1000 v bývalém P4W6. Finální náhled používá po společném přesunu scény aktuální P5W1: Daniel x174/y166/scale0.42 a zdravotnice x55/y89/scale0.6076555023923444, se stejnými vzájemnými kontakty. Celá zdravotnice včetně obou vlastních rukavic zůstává oddělená. Nový Daniel16 a zdravotnice02 jsou vypnuté k posouzení. Během tvorby se po vložení volného P4W2 celý tento záběr přesunul do P5W1; historická jména PNG, promptů a prvních referencí zůstávají. Výsledný náhled a karty už patří P5W1. První zdravotnice01 je pouze tvorbový mezikrok s opraveným překryvem ukazováčku.

## Daniel16 — pouze zavřená ústa

```text
Use case: precise-object-edit.
Asset type: isolated Daniel-and-towel comic layer for current P4W6.
Input image 1 is the exact edit target: P4W6-daniel-15.png, the latest seated Daniel with increased superficial right-flank scrapes. Image 2 is the actual tent_ink pen-technique target ONLY; do not copy its people, hairstyles, props, furniture or paper.

ONE CHANGE ONLY: close Daniel's mouth gently so that he is silently listening rather than speaking. Draw natural relaxed closed lips with no visible teeth or open dark mouth cavity. Keep his existing eye direction to image left, brow, head angle, youthful face, identity, hair and calm attentive expression; do not add a smile or new facial emotion.
Daniel is an adult EXACTLY 18 YEARS OLD with a fresh smooth face, soft youthful features and an ordinary young build.

Lock everything outside the small mouth area: all existing linework and right-side abrasions, including the latest many surface scrapes on the exposed right flank from the lower ribs toward the outer hip; exact seated body, contours, head position, arms and all ten fingers; right palm directly on bare injured right thigh at image left; left support palm at image right; both whole bare feet. One whole opaque white towel remains ONLY on the healthy anatomical LEFT thigh at image right, with its inner overlap COMPLETELY covering the groin. Preserve the towel's position, size, folds, edges and modest coverage. No intimate anatomy exposed.

Preserve the selected existing drawing. Pen technique remains variable hand-drawn contours, selective black shadows, quiet white interiors and sparse directional hatching. Return ONE full 1024 x 1536 portrait PNG with the same subject scale, position, canvas and registration as image 1. Genuinely transparent alpha exterior and gaps, with opaque white body/towel interiors. No backdrop, halo, checkerboard, floor, furniture, added person, prop, text or frame. Do not crop, recenter, zoom, restyle or alter body/coverage.
```

Vstupy v pořadí:

1. `04_objects/daniel/foglar/P4W6-daniel-15.png`
2. `04_objects/tent/ink/tent_ink.png`

## Zdravotnice01 — dotyk a pokyn

```text
Use case: precise-object-edit.
Asset type: ONE independent transparent nurse layer for current P4W6; the author explicitly requires her own separate layer even while she touches Daniel.

Input image 1: exact edit target, the full isolated nurse on a 1254 x 1254 transparent canvas. Keep her head, likeness, hairstyle, clothing, torso, belt, skirt, shoe positions, scale and body placement.
Input image 2: FITTING CONTEXT ONLY, rendered in the SAME 1254 x 1254 coordinate system as image 1. It shows the current fixed cot, silent seated Daniel and foreground Petra. Use it only to position the nurse's gestures and glove contact. Do not include Daniel, Petra, cot or any context pixels in the output.
Input image 3: actual tent_ink technique ONLY: variable hand-drawn contours, selective black shadows, quiet white interiors and sparse directional hatching. Do not copy its people, hair, props, furnishings, layout or paper.

Primary request: change ONLY the nurse's two arms and gloved hands to a gentle guiding pose.
1. Her anatomical LEFT arm, the arm nearest Daniel at image right, bends upward naturally. Its complete own left glove lightly rests on the TOP of Daniel's anatomical RIGHT SHOULDER (his image-left shoulder in the context). Relaxed palm and fingertips, a reassuring light touch without gripping or pressing the scraped area. In this registered 1254 canvas the shoulder contact is approximately x520/y360. Let the curved glove settle onto that actual sloping shoulder surface in image 2, with coherent elbow/wrist lengths.
2. Her anatomical RIGHT arm, from her image-left shoulder, bends forward across the LOWER front of her own torso/waist, clearly below the upper touching arm. Its complete own right glove points diagonally to IMAGE RIGHT and slightly DOWN toward the free cot mattress and pillow: an unmistakable invitation for Daniel to lie down. The pointing hand can end around x450–505/y600–660; keep it separated from Daniel's skin and towel. Do not point into his abdomen, grab him or touch his thigh.
Exactly TWO coherent complete arms, TWO own gloves and TWO hands: one glove on the shoulder, the other pointing toward the cot. No crossed or fused arms, duplicate hands, detached fingers or limbs from the wrong shoulder. Move the existing hanging arm into this lower pointing gesture; remove the obsolete down-hanging hand and old pointing-hand pose. Preserve ordinary believable arm lengths and complete connections through sleeves, elbows, wrists and fingers.

The nurse is an adult EXACTLY 18 YEARS OLD with a fresh smooth young face, soft youthful features and an ordinary young build. Preserve her existing profile, dark pinned-up bun with loose curls, light two-pocket shirt with rolled sleeves, belt, long skirt and BOTH low shoes. Keep her current standing position and slight forward inclination, and preserve all lower-body contours and the exact head/foot registration.

Output ONLY the nurse, including BOTH whole gloved hands and all her own fingers, on the original 1254 x 1254 canvas with the same scale and margins. At the shoulder contact output the GLOVE ONLY, never any piece of Daniel's skin, shoulder or hair; the nurse layer will be composited over his independent unchanged layer. All space around her and all gaps between her arms must be truly transparent alpha. Opaque white face/clothing/glove interiors and black ink. No other person, contact skin patch, body silhouette, cot, floor, prop, paper tint, rectangle veil, halo, checkerboard, lettering, frame, guide or watermark. Do not recenter, enlarge, crop or restyle her body.
```

Vstupy v pořadí:

1. `04_objects/nurse/foglar/P4W5-nurse.png`
2. `00_draft/storyplot/P4W6-daniel-quiet-nurse-shoulder-18/nurse-registered-context.png`
3. `04_objects/tent/ink/tent_ink.png`

## Zdravotnice02 — volná mezera u ukazováčku

```text
Use case: precise-object-edit.
Image 1 is the edit target, the isolated nurse with the upper glove correctly resting on Daniel's right shoulder when composited. Image 2 is the registered 1254 x 1254 fitting preview ONLY. Image 3 is actual tent_ink pen technique only, never a source for people or scene.
The nurse is an adult EXACTLY 18 YEARS OLD, fresh smooth young face, soft youthful features and ordinary young build.

ONE LOCAL CORRECTION ONLY: slightly shorten/bend inward the LOWER anatomical RIGHT forearm and pointing glove across the front of her waist, so the pointed fingertip is about 45–60 pixels farther LEFT than in image 1, around x410–420/y605–620 on this 1254 canvas. The gloved finger still points diagonally down and right toward the cot mattress, inviting Daniel to lie down. Keep a clearly visible EMPTY AIR GAP of at least 30 pixels between this lower pointing glove and Daniel's bare right forearm in fitting image 2. This lower hand must not overlap, touch or point directly into his arm or abdomen. Rearticulate just this same forearm/wrist and glove naturally from the existing right elbow; ordinary arm and finger lengths, one whole right glove, no duplicated old hand.

LOCK the entire UPPER LEFT arm and shoulder-touching glove exactly where they already are: its relaxed fingertips and palm settle lightly on the top of Daniel's anatomical right shoulder, near his neck, no forceful grip. Do not change that contact. Preserve the head, face, profile, hair bun, shirt, belt, torso, skirt, both shoes, scale and native placement. No changes to any other contours or hatching beyond the lower pointing-arm correction.
Output ONLY this nurse on the same full 1254 x 1254 transparent RGBA canvas. She owns both complete arms, gloves and fingers. No piece of Daniel's skin/shoulder or other person in her layer; image 2 remains fitting context only. True alpha exterior and empty arm gaps, opaque white body/clothes/gloves. No floor, furniture, shadow, paper, backdrop, gray veil, halo, checkerboard, text, frame, crop, zoom or recentering.
```

Vstupy v pořadí:

1. `04_objects/nurse/foglar/P4W6-nurse.png`
2. `00_draft/storyplot/P4W6-daniel-quiet-nurse-shoulder-18/nurse-first-contact-context.png`
3. `04_objects/tent/ink/tent_ink.png`

## Uložené výstupy

- `04_objects/daniel/foglar/P4W6-daniel-16.png` — nativní1024×1536 RGBA, Daniel a celý ručník, přibližně714 efektivníchPPI v posouzeném náhledu.
- `04_objects/nurse/foglar/P4W6-nurse-02.png` — nativní1254×1254 RGBA, zdravotnice s oběma vlastníma rukama, přibližně494 efektivníchPPI.
- `04_objects/nurse/foglar/P4W6-nurse.png` — neaktivní tvorbový mezikrok, nepoužívat místo02.

Vše uloženo byte-for-byte včetně alpha; bez procedurální kresby nebo úprav alpha. Drobná generovaná změna kontur není pixelová totožnost. Registrační reference jsou odvozené náhledy z projektového rendereru, nikoli nové produkční originály. Aktivní stránka se vložením vypnutých karet obrazově nemění. Přesné requestJSON, hashe, celé XML před/po, stage a kontroly: `00_draft/storyplot/P4W6-daniel-quiet-nurse-shoulder-18/`. Návrh zatím bez aktivace a produkčního tiskového schválení.
