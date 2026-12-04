# P4W6 — více oděrek na odhaleném boku, kandidát15

2026-11-23. Režim: **vestavěný ImageGen, editace**. Autor požádal nejprve použít sedící11 v aktuálním P4W6 a potom zkusit další variantu s více oděrkami na odhaleném boku.11 je aktivní; nový15 je samostatný vypnutý kandidát k posouzení. Jeden Daniel a celý ručník zůstávají jedním objektem.

## Přesný prompt

```text
Use case: precise-object-edit
Asset type: isolated transparent character-and-towel layer for the current P4W6 comic panel.
Input image 1: edit target, the author-selected seated Daniel. Preserve this image's face, hairstyle, expression, complete anatomy, seated pose, hands, bare feet, proportions, framing and single towel.
Input image 2: pen-technique reference ONLY. Use variable hand-drawn contours, selective black shadow shapes, quiet white interiors and sparse directional hatching. Do not copy its people, their hair, furniture, arrangement, paper color or background.

Primary request: make the existing superficial abrasions on Daniel's EXPOSED ANATOMICAL RIGHT FLANK more numerous and more visible. This is the side at IMAGE LEFT, below the right lower ribs and above the outer hip, between the right arm and the front abdomen. Add several irregular small dry surface scuffs and short scratch clusters around and between the existing flank marks, extending across the visible side plane from just below the ribs down toward the exposed outer hip. Follow the ribcage-to-waist curvature, keep patches of clean skin between clusters, and make the scratches readable at comic-panel scale. Keep this a non-graphic depiction of ordinary surface scrapes: no active bleeding, deep wounds, gore, bruised swelling or solid black tattoo-like patch.

Subject: Daniel is an adult EXACTLY 18 YEARS OLD, with a fresh smooth young face, soft youthful features and an ordinary young build. Keep the supplied selected likeness exactly, including his leftward speaking gaze and slightly open mouth.
Locked pose and coverage: right hand rests directly on his bare injured right thigh at image left; healthy left palm remains braced beside the left hip at image right; both full feet remain visible. One whole opaque folded white towel rests ONLY on the healthy anatomical LEFT thigh at image right. Its inner corner and overlap COMPLETELY cover the central groin. Preserve this exact modest coverage and all towel folds, edges and position. Do not expose intimate anatomy. Do not add briefs or a second towel.
Change ONLY the surface scrape drawing on the exposed right flank. Preserve the existing shoulder, arm, thigh, knee and shin abrasions without enlarging or moving them. Preserve all body contours, hair, face, hands, feet, white skin interiors and towel.
Output: same 1024 x 1536 portrait canvas and registration as input 1, one complete isolated figure with his own complete towel, on a genuinely transparent alpha background. White skin and cloth interiors must be opaque; transparent exterior and all gaps between limbs, with no gray halo, translucent rectangular veil, drawn checkerboard, backdrop, floor, furniture, text, frame, watermark, other person or new prop.
```

## Vstupy a výsledek

1. `04_objects/daniel/foglar/P5W2-daniel-11.png` — editovaný sedící Daniel11, tvář, tělo, póza, všechny končetiny a úplný krycí ručník.
2. `04_objects/tent/ink/tent_ink.png` — pouze skutečná technika pera.

Výstup `04_objects/daniel/foglar/P4W6-daniel-15.png`, nativní1024×1536 RGBA, uložený byte-for-byte včetně alpha. Zachovaný sed a krytí, drobné generované rozdíly kontur; netvrdíme pixelovou totožnost. Bez retuše Pythonem. Přesné vstupní/výstupní hashe, registrační transformace a kontroly jsou v `00_draft/storyplot/P4W6-daniel-flank-abrasions-16/creation.json`. Náhled používá původní scénu bez změny Petry, zdravotnice a kulis; v živé stránce zůstává11.
