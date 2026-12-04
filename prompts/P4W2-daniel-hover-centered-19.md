# Daniel — vystředění krycí ruky při zachování odstupu

2026-11-24. Poslední cílená iterace stejného upřesnění:18 už ukazuje volně visící ruku a oddělený vržený stín, ale ruka míří vedle středu. Překrýt v projekci centrální přední díl slipů při zachování prostorového odstupu.

## Exact English prompt

```text
Precise LOCAL edit of Image 1, full-length Daniel18 in white briefs. Image 2 is actual tent_ink for pen technique only, never for people, poses, clothing, room or paper color.

Make ONE small position correction to the existing hovering RIGHT HAND. Move the whole hand approximately 70 source pixels toward IMAGE-RIGHT and 15 pixels down on this 948x1659 source, to CENTER IT DIRECTLY OVER THE CENTER-FRONT PANEL AND FLY SEAM OF HIS WHITE BRIEFS FROM THIS CAMERA VIEW. The fly seam/center-front panel must be screened behind the palm and downward fingers, not visible beside the hand. Adapt only the lower right forearm/wrist connection naturally to this small inward shift. Keep the same relaxed downward-curled fingers and free hanging wrist. Do not move the hand next to the hip again.

KEEP THE HAND HOVERING about15cm IN FRONT OF the fabric, not touching it. Preserve the clear foreshortened forward forearm and the SMALL DETACHED OFFSET INK SHADOW ON THE WHITE FABRIC BEHIND THE HAND, moved consistently with the hand. A sliver of light fabric separates the hand's lower contour from its cast shadow. No pressure, gripping, flattened fingers, contact seam or fabric indentation. The hand overlaps the center-front in the picture while remaining separated from it in depth. Natural modest guarding gesture, ordinary hand size, four fingers plus thumb.

Everything else stays exactly as in Image 1: Daniel is exactly18years old with the same smooth youthful face, soft features and ordinary young build; same short tousled hair, slightly higher leftward gaze and closed mouth. Same intact OPAQUE WHITE BRIEFS fully worn at waist, torso/hips, right-side superficial dry scrapes, own LEFT arm/hand hanging beside thigh, stance, both whole legs and both complete bare feet/toes. No other body or clothing changes, extra limb, person or prop. Both head and complete feet remain within the same tall portrait frame.

Return ONE isolated whole-figure neutral black-and-white pen PNG with genuine transparent background and opaque white body/briefs interiors, matching the source. Preserve native detail. No ground shadow, floor, background, frame, text, watermark or paper tint. Only the small hand/forearm/its depth-shadow adjustment, no general redraw or re-pose.
```

## Skutečný výstup

Vestavěný ImageGen vrátil nativní948×1659RGBA, uložené beze změny bajtů a alpha jako `04_objects/daniel/foglar/P4W2-daniel-19.png`. SHA-256: `3b092e9749963a432e8e040d0042734fec0c599371708f9d919d409ed92288de`.

Pravá ruka z pohledu čtenáře překrývá střed předního dílu neprůhledných bílých slipů. Předsunuté předloktí, volně svěšené zápěstí/prsty a oddělený vržený stín naznačují odstup ruky od látky, bez jejího svírání nebo promáčknutí. Vyšší pohled doleva, zavřená ústa, vlastní levá ruka u stehna a obě celé nohy včetně bosých chodidel zůstávají. Drobné generované kontury i slabé původní vnější/okrajové vzorky zůstávají; není tvrzena pixelová identita ani čištění alpha.

19 je samostatný neaktivní návrh bez render karty a živé scénové reference.17/18 zůstávají neaktivními meziverzemi, všechny předchozí PNG i každá stránka jsou nezměněné. Efektivní PPI závisí na budoucím umístění;600PPI výrobní cíl a tiskové schválení čekají.

[Přesný request a zdroje](../00_draft/storyplot/P4W2-daniel-hover-centered-23/request.json), [nativní záznam](../00_draft/storyplot/P4W2-daniel-hover-centered-23/native.json), [ověření](../00_draft/storyplot/P4W2-daniel-hover-centered-23/verification.json).
