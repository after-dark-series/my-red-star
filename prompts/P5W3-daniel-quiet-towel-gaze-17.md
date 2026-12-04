# P5W3 Daniel17 — nemluvící kopie s pohledem na ručník

2026-11-23. Vestavěný ImageGen, editace. Autor požádal kopii samostatného Daniela16 se zdviženým pravým kolenem: pouze zavřená ústa a pohled na ručník. Následně výslovně požádal17 použít v aktuálním P5W2 a připravit zdravotnici samostatně. Původní16 zůstává bokem, široké P5W3 zůstává nezměněné.

## Přesný generační prompt

```text
Use case: precise-object-edit.
Asset type: a separate non-destructive character-and-towel copy for the Daniel library, for possible current P5W3 use; no placement in a page yet.
Image 1 is the ONLY edit target and identity/body/pose master: P5W3-daniel-16.png, the isolated reclining Daniel with raised upper right knee and one complete covering towel.
Image 2 is the actual tent_ink pen-technique target ONLY: variable hand-drawn contours, selective black shadows, quiet white areas and sparse directional hatching. Do not copy its people, hairstyle, scene, furniture or paper color.

Make ONLY TWO local facial changes:
1. Close his currently speaking mouth naturally. Relaxed closed lips, no visible teeth or dark open mouth gap. He is silently attentive, not speaking; no broad smile or new emotion.
2. Redirect BOTH eyes clearly DOWN AND TO IMAGE LEFT onto his OWN EXISTING WHITE TOWEL at his lap/pelvis, approximately x750/y665 on this 1536 x 1024 canvas. His gaze should visibly meet that cloth, rather than looking offscreen left, at the reader or at his raised knee. Adjust pupils/irises and eyelids coherently; only a tiny natural lowering of the chin/face is allowed if needed to make this gaze readable, while preserving his head's canvas position, hair outline and selected likeness.

Daniel is an adult EXACTLY 18 YEARS OLD, with a fresh smooth youthful adult face, soft youthful features and an ordinary young build. Preserve the selected image 1 face, short dark tousled hair and existing pen drawing outside these mouth/gaze edits.
LOCK the entire reclining pose: healthy LEFT side and own left forearm support, upper anatomical RIGHT thigh/knee raised in its exact existing bend, lower LEFT leg stretched left, both complete bare feet, both own hands and all fingers, torso and pelvis contours, original shoulder/flank/arm/leg superficial non-graphic abrasions. No restyling, changes of anatomy, body size, camera, framing, limbs or contacts.
Keep the ONE WHOLE opaque white folded towel EXACTLY where it is, with the same size, edges, folds and overlap, completely covering the central groin. The raised knee must not disturb this modest coverage. No intimate anatomy exposed; no added clothing or second towel. Do not put a hand on the towel or add a nurse.

Return ONE full 1536 x 1024 landscape RGBA PNG, the exact same canvas, scale, subject registration and transparent margins as image 1. True transparent alpha exterior and gaps, opaque white body and towel interiors. Only Daniel and his own whole towel; no other person, cot, furniture, floor, prop, background, paper tint, rectangular veil, halo, checkerboard, text, frame, watermark, crop, recentering or enlargement. Preserve everything except the closed mouth and down-left gaze at the existing towel.
```

Vstupy: `04_objects/daniel/foglar/P5W3-daniel-16.png` (jediný editovaný zdroj), `04_objects/tent/ink/tent_ink.png` (jen skutečná technika pera).

Výstup `04_objects/daniel/foglar/P5W3-daniel-17.png`, nativní1536×1024 RGBA bytes/alpha beze změny. Jen zavřená ústa a oči/hlava k ručníku, s drobnými generovanými rozdíly kontur; netvrdíme pixelovou totožnost. Zdvižené koleno, obě vlastní ruce/nohy a jeden úplný krycí ručník zachované. Kopie aktivní pouze na následný výslovný pokyn; současné P5W2 scale0.29, asi1034 efektivníchPPI, bez produkčního tiskového schválení. Přesná nativní a referenční evidence v `00_draft/storyplot/P5W3-daniel-quiet-towel-gaze-17/`; aktivace v `00_draft/storyplot/P5W2-daniel17-nurse-knee-22/activation.json`.
