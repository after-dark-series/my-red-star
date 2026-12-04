# P4W2 Daniel12 — Flux: odstranit slipy, zachovat postoj a zakrytí rukou, zelený klíč

2026-11-24. Pouze příprava anglického editačního promptu pro Flux. PNG, aktivní vrstvy a katalog se tímto krokem nemění.

## Obrazové vstupy

1. `04_objects/daniel/foglar/P4W2-daniel-12.png` — jediný editovaný obraz; závazná identita, výraz, postoj, obě vlastní ruce, odřeniny a celé plátno. Nativní1133×1388 RGBA; SHA-256 `114072b2f3267fd31103076c72b540989e47807a010a31451d469850774975fb`.
2. `04_objects/tent/ink/tent_ink.png` — pouze skutečný cíl techniky pera, bez převzetí osob, zařízení nebo papíru. SHA-256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.

## Prompt

```text
Edit IMAGE 1, P4W2-daniel-12.png. Daniel is an adult, EXACTLY 18 YEARS OLD. This is a neutral, nonsexual medical-care comic illustration.

Remove ONLY the white briefs, including their waistband, seams, leg openings and fabric folds. Replace the removed fabric with natural skin contours matching the surrounding drawing. Keep his own anatomical RIGHT hand in exactly its current position across the front of his pelvis, retaining its existing modest coverage. Preserve every finger, wrist, elbow and shoulder position. Do not move, enlarge or replace the covering hand; do not expose or emphasize intimate details. His anatomical LEFT hand stays exactly where it is, relaxed in front of his left thigh.

LOCK the original standing posture, weight distribution, pelvis, leg spacing, torso angle, head angle, gaze, restrained expression, youthful smooth face, short tousled dark hair, body proportions and every existing abrasion. Keep the original knee/lower-leg crop; do not invent feet or extend the canvas. Do not redraw, beautify or restyle the rest of the figure. No replacement clothing, towel, prop, extra hand or other person.

IMAGE 2, tent_ink.png, is PEN TECHNIQUE ONLY: variable hand-drawn contours, selective black shadow shapes, quiet white areas and sparse directional hatching. Use it only to match any small reconstructed skin area to the existing drawing; do not import its people, furniture, scene or paper tint.

Replace the transparent exterior with perfectly flat chroma-key green: EXACT RGB (0, 255, 0), HEX #00FF00. Apply this same green to all four corners, all exterior canvas edges and every genuine empty gap between limbs and torso. Preserve opaque white/light figure interiors and all original ink and abrasion marks. No green inside skin, eyes, hair highlights or other foreground areas. No green spill, halo, gradients, texture, cast shadows, checkerboard or transparency.

Return one fully opaque RGB PNG on the original 1133 x 1388 canvas. Preserve exact subject scale, placement, framing and crop. No recentering, zoom, rotation, text, border or watermark. Change only the briefs and the technical background.
```

Zelený klíč je určený pro následné místní `make background`. Případný vrácený výsledek uložit jako novou variantu, například `P4W2-daniel-12B.png`; původní12 tímto promptem nepřepisovat. Před zpracováním ověřit zachování vlastní krycí ruky, plátna, postoje, odřenin a skutečných zelených mezer. Flux ani odstraňování pozadí nebyly v tomto kroku spuštěny.
