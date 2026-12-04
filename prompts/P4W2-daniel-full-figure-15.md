# Daniel — celá postava podle přiložené oblečené předlohy

2026-11-24. Autor: „Vygeneruj tohle s celou postavou“ a nová přiložená předloha1133×1388RGBA s plně oblečenými bílými slipy. Vestavěný ImageGen, doplnění postavy včetně obou bosých chodidel. Nový samostatný obrázek do Danielovy knihovny; nejde o aktivaci v okně. Předchozí neúspěšné zadání doplnění jiného zdroje zůstává samostatnou historií.

## Exact English prompt

```text
Use case: precise-object-edit / canvas extension of a comic character.

Image 1 is the exact EDIT TARGET: Daniel in opaque white briefs, an isolated black-and-white pen drawing on a transparent canvas, currently cropped below his knees. Image 2 is the actual tent_ink reference for PEN TECHNIQUE ONLY in the added lower-leg drawing: hand-varied contours, selected black shadows, quiet white areas, restrained directional hatching. Do not copy its people, poses, room or paper tint.

Complete Image 1 as ONE FULL-LENGTH WHOLE FIGURE, from the top of his hair to BOTH complete bare feet and all toes. Extend the two existing legs downward with naturally connected calves, shins and ankles continuing the same balanced, slightly relaxed standing stance. Both bare feet rest naturally on the same implied level plane. Leave a little transparent margin below the toes, above the hair and on both sides so nothing is cropped. Use a tall portrait canvas.

Daniel is exactly 18 years old, with the same fresh smooth young face, soft youthful features and ordinary young build. Preserve the source identity, short tousled dark hair with a loose fringe, downward-left gaze, closed mouth, head angle, slight three-quarter stance, shoulders, torso, pelvis, thighs and knees. Keep BOTH OWN ARMS AND HANDS exactly in their source poses: right hand resting across the front of his clothed briefs, left hand relaxed beside his own thigh. Keep the SAME OPAQUE WHITE BRIEFS fully worn at the waist, with the same intact waistband, shape and leg openings. Retain the existing small dry superficial right-side abrasions on shoulder, arm, flank, thigh and knee; do not invent additional wounds or bleeding. Calm neutral character-sheet presentation.

Match the existing drawing, proportions, contour weight and sparse hatching closely. Make only the continuation needed for the complete body, without redesigning the already visible upper figure. Exactly two whole legs, two arms and two own hands. No clothing change, shoes, socks, accessories or other people. No background, floor drawing, cast shadow, frame, caption, text, signature, watermark or paper tint. The black void in the displayed source is transparency, not a black painted background.

Return ONE complete isolated black-and-white PNG with REAL TRANSPARENT BACKGROUND and opaque neutral white interiors inside the figure and briefs. Prefer a tall native canvas around 1024 x 1792 or comparable genuine portrait detail. Preserve all of the head, both hands and both complete feet within the image.
```

## Skutečný výstup

Vestavěný ImageGen vrátil kompletní celou postavu včetně obou bosých chodidel a prstů jako nativní948×1659RGBA. Uložená kopie `04_objects/daniel/foglar/P4W2-daniel-15.png` je bajtově shodná s návratem, bez ořezu, převzorkování nebo čištění alpha. SHA-256: `0f6f694b501400e6f4ff11a1f8a01087210aac9346dbfe41d517b94d97694279`.

Neprůhledné bílé slipy, původní vlastní ruce a výraz i pravostranné oděrky jsou vizuálně zachované; drobné vygenerované kontury se liší a není tvrzena pixelová identita předlohy. Průhledné pozadí má alpha0 ve všech rozích, několik velmi slabých nenulových vnějších vzorků zůstává bez retuše. Obě celá chodidla a hlava mají rezervu uvnitř plátna podle neprůhledného obrysu.

Obrázek je samostatný neaktivní návrh v knihovně bez umístění, render karty a živé scénové reference. Současné P4W2 s původním12B je nezměněné. Efektivní PPI se přiřadí až skutečnému umístění;600PPI výrobní cíl a tiskové schválení zůstávají otevřené.

[Vstupy a přesný prompt](../00_draft/storyplot/P4W2-daniel-full-figure-19/request.json), [nativní výstup](../00_draft/storyplot/P4W2-daniel-full-figure-19/native.json), [ověření](../00_draft/storyplot/P4W2-daniel-full-figure-19/verification.json).
