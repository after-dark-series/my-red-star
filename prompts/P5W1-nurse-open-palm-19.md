# P5W1 — otevřená dlaň zdravotnice, kandidát04

2026-11-23. Autor: „Tou rukou co ukazuje to otevřená dlaň, ne jen jeden prst“. Režim: **vestavěný ImageGen, editace**. Mění se jen spodní gesto pravé rukavice; horní dotyk ramene zůstává. Nová04 je samostatná vypnutá vrstva, Daniel16 a vše ostatní beze změny. První03 je neaktivní mezikrok s protaženou siluetou, zvolená04 je nová lokální editace přímo původní02.

## První otevřená dlaň03 — nezvolený mezikrok

```text
Use case: precise-object-edit.
Asset type: ONE isolated transparent nurse layer for current P5W1 (formerly P4W6).
Image 1: edit target, P4W6-nurse-02.png, the independent nurse.
Image 2: fitting/composition reference ONLY, the existing scene with silent seated Daniel and the nurse's correct gentle shoulder contact. Do not include any of its other people or scenery in the output.
Image 3: actual tent_ink pen-technique target ONLY: variable hand-drawn contours, selective black shadow shapes, quiet white interiors and sparse directional hatching. Do not copy its people, hairstyles, props or paper.

ONE LOCAL CHANGE: replace the LOWER pointing anatomical RIGHT glove, currently in front of her waist with just the index finger extended, with a relaxed OPEN PALM guiding gesture toward the cot. Turn that same wrist so the PALM is visibly open and faces upward and a little toward the viewer; all FOUR fingers are naturally extended together, relaxed and slightly curved, with a separate relaxed thumb. The WHOLE OPEN HAND gently indicates the mattress at IMAGE RIGHT, inviting Daniel to lie down. No clenched fist, no folded middle/ring/little fingers, and no isolated pointing index finger.
Keep this new glove in the same compact waist-level gesture area on the 1254 canvas, roughly x280–415/y520–615. Preserve a clear air gap from Daniel's right forearm in image 2; do not reach farther right or touch his arm, thigh, abdomen or towel. Rearticulate ONLY the existing right wrist and local glove contour as needed, with a coherent forearm, one wrist and exactly five fingers.

LOCK the entire upper anatomical LEFT arm and glove EXACTLY in their existing shoulder-contact position: its relaxed palm and fingertips gently rest on the top of Daniel's right shoulder near his neck. Do not move or reshape that upper glove or arm. Preserve the face, attentive profile, head angle, dark bun with loose curls, shirt, sleeves, belt, torso, skirt, both low shoes, all body contours, original scale and placement. The nurse is an adult EXACTLY 18 YEARS OLD with a fresh smooth young face, soft youthful features and an ordinary young build. Preserve her selected likeness and the existing drawing outside the one lower glove.

Output ONLY the complete nurse and BOTH own arms/gloves on the same full 1254 x 1254 RGBA canvas, same registration and margins. Genuine transparent alpha exterior and gaps, opaque white face/clothing/gloves. No piece of Daniel's shoulder, skin or hair, no other person, cot, furniture, floor, prop, backdrop, halo, gray veil, drawn checkerboard, text, frame, crop, recentering or enlargement. The shoulder-touching hand remains part of her separate layer, never merged with Daniel.
```

Vstupy v pořadí:

1. `04_objects/nurse/foglar/P4W6-nurse-02.png`
2. `exports/P4W6-daniel-quiet-nurse-shoulder-18/P5W1-proposal.png`
3. `04_objects/tent/ink/tent_ink.png`

## Finální lokální úprava04

```text
Use case: precise-object-edit.
Image 1 is the ONLY body/pose/registration master: the original nurse02 on her full 1254 x 1254 transparent canvas.
Image 2 is the actual tent_ink pen technique ONLY, never people or composition.

Perform a VERY SMALL LOCAL RETOUCH on image 1: open the LOWER right glove in front of her waist. The palm faces upward and slightly toward the viewer in a gentle inviting gesture to lie down. All FOUR fingers are unfolded together, relaxed and slightly curved, with a separate thumb. No fist and no single index-finger pointing.
Keep the new OPEN glove COMPACT and SHORT within roughly x270–415, y520–620 of this original canvas. The fingertips must end at or before x415, so this hand does not reach or touch the patient's forearm when composited. Only rotate the same wrist and relax/unfold the fingers; keep the existing right forearm and elbow in their exact original positions. Use natural hand size. No elongation.

EVERYTHING OUTSIDE THAT LOWER GLOVE IS LOCKED TO IMAGE 1. Copy the rest of image 1's existing drawing, do not redraw or regenerate the figure. In particular retain the exact upper LEFT arm and shoulder-touching glove, head, face, bun, shirt, belt, waist, skirt contours and all folds, legs and BOTH shoe silhouettes. Do not widen or lengthen the skirt, move her feet, stretch her body or enlarge her.
Registration checks on original1254canvas: crown begins near y64; both shoes end at y1166, NOT y1205. The upper shoulder-contact glove extends to about x612 at y340–400 and must remain fixed. White/transparent margins, whole figure size and placement remain exactly as original image 1.
She is an adult EXACTLY 18 YEARS OLD, with the same fresh smooth young adult face and ordinary young build. Keep all selected identity, body, head direction and original pen technique. The only requested change is the lower open glove.

Output ONE full 1254 x 1254 RGBA transparent PNG, same canvas as image 1, with only her own complete figure and both own gloves. Transparent exterior and empty gaps, opaque white interiors. No Daniel skin/body pixels, other person, furniture, floor, backdrop, gray halo, checkerboard, text, frame, crop, recentering, zoom or new drawing style.
```

Vstupy v pořadí:

1. `04_objects/nurse/foglar/P4W6-nurse-02.png`
2. `04_objects/tent/ink/tent_ink.png`

Výstup `04_objects/nurse/foglar/P4W6-nurse-04.png`, nativní1254×1254 RGBA, uložen byte-for-byte včetně alpha. Umístění x55/y89/scale0.6076555023923444, původní clip a pořadí. V náhledu asi494 efektivníchPPI;600PPI a produkční tiskové schválení zůstávají otevřené. Drobná generovaná změna kontur není pixelová totožnost. Přesné hashe, nativní záznamy, XML a kontroly jsou v `00_draft/storyplot/P5W1-nurse-open-palm-19/creation.json`.
