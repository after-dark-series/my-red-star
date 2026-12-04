# P8W2 — Daniel podle aktuálního kánonu31-02

2026-11-24. Vestavěný ImageGen. Návrh k revizi, bez aktivace. První05 je mezistupeň s příliš teplou papírovou texturou. Druhý05-02 je cílená ImageGen oprava tónu; oba nativní výstupy zůstávají neměnné.

Vstupy v tomto pořadí: přesný nativní výřez240×240 z P8W2-04 (box345,0,585,240), aktuální jediný obličejový kánon `P4W2-daniel-face-P5W5-31-02.png`, skutečný `04_objects/tent/ink/tent_ink.png` pouze pro techniku pera. Originální kompozice zůstává celá a nezměněná.

```text
Use case: precise-object-edit, comic character identity consistency.
Image1 is the EDIT TARGET: an exact square 240x240 crop from current panel P8W2, showing Daniel's head, neck, shoulders and the original tent behind him. Preserve this SAME square framing and exact head scale, crown position, ear position, right-facing head angle, eye-line and shoulder registration. Return an OPAQUE full square image including the same original background. No zoom or recentering.
Image2 is the SOLE identity reference, the author's CURRENT Canon31-02. Daniel is an adult EXACTLY18 YEARS OLD. Redraw Image1's complete HEAD AND HAIR as this particular same young man, consistently adapted to Image1's right-facing three-quarter/profile view. Use the Canon's soft youthful cheeks, fine gently straight small nose, almond eyes and small lips, short dark hair formed by a few larger loose irregular waves and a relaxed fringe. Replace Image1's dense crown of many small tight ringlets with the Canon's loose wavy locks. Do not transfer the Canon's left-facing pose, surprised expression or open-mouth shape. Keep Image1's mildly questioning conversational expression, rightward gaze and slightly parted lips; no smile. Keep ordinary smooth youthful facial modeling.
Head, hair, ear, jaw and original neck must form ONE continuous coherent drawing. Maintain the original head size and neck connection; preserve the existing dark shadow below the chin and its natural connection to the neck. Integrate new jaw/face into the original skin values and original drawing. No pasted facial sticker, flat white polygon, clipped chin, rectangular edge, double jaw, ghost hair or cutout.
Image3 is PEN TECHNIQUE ONLY: variable hand-drawn black contours, selected solid black shadows, quiet white areas and sparse directional hatching. Never copy its people, faces, curls, pose, injuries, objects, tint or composition.
Change only Daniel's head/hair/face likeness and the immediately necessary neck join. Preserve Image1's shoulders, torso edge, small shoulder scuff, background tent poles/ropes and hatching. Match the original white/slightly offwhite paper and skin values. No new scratches or texture. No text, balloon, frame, labels, added people or props. Opaque original-context image, no transparency.
```

## Výsledek a registrace

Nativní1254×1254 RGB mezistupeň `04_objects/daniel/foglar/P8W2-daniel-canon-05.png`; finální stejný formát `04_objects/daniel/foglar/P8W2-daniel-canon-05-02.png`. Oba PNG zachované bajtově přesně. Cílený druhý prompt: [P8W2-daniel-canon-05-02.md](P8W2-daniel-canon-05-02.md). Jeden organický XML překryv celé hlavy při uniformscale0.13524215078646248 (cca2218PPI), bez rastrové retuše a bílého podkladu. Karta v živém page8.xml je vypnutá; zobrazený návrh čeká na schválení. Plné revize/hashe/maska/print a pixelové kontroly: `00_draft/storyplot/P8W2-daniel-canon-74/`. Srovnání: `exports/P8W2-daniel-canon-74/comparison.png`.
