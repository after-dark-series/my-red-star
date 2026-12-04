# P4W4 — Flux: odstranit slipy, zachovat stud a přímý pohled, zelený klíč

2026-11-22. Autorské zadání: připravit prompt pro Flux na `P4W4-daniel-06.png`, jako vzor bez prádla použít `P4W3-danielB.png`, zachovat výraz studu, přímý pohled a styl a připravit zelené pozadí pro místní `make background`. Pouze příprava promptu; žádné generování, úprava PNG, spuštění background ani změna aktivní stránky.

## Přílohy v tomto pořadí

1. `04_objects/daniel/foglar/P4W4-daniel-06.png` — editovaný obraz a závazná tvář, pohled, póza, měřítko a registrace. RGBA 1294 × 1216; SHA-256 `3720d2de4afd4374fadb545352f60d2e343cbc50681c50a41664aec601ac7b37`.
2. `04_objects/daniel/foglar/P4W3-danielB.png` — pouze stav bez prádla a neutrální anatomický vzor, nikoli sklopená hlava nebo jiná póza. RGBA 1024 × 1024; SHA-256 `b65f4213e90cd3ed3f47f7a10416ea934d3a15d29d05bd14348149bbd653d39c`.
3. `04_objects/tent/ink/tent_ink.png` — skutečný cíl techniky pera, bez převzetí obsahu nebo tónu papíru. SHA-256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.
4. `04_objects/daniel/foglar/daniel-ink-style-study-01.png` — přijaté krátké vlasy a mladá identita, bez převzetí úsměvu. SHA-256 `0854291cc75c572b7f7d737f7a0ad7cb3c7264c04fde7c0c06a00a9cba49113e`.

## Prompt k vložení

```text
Edit IMAGE 1, P4W4-daniel-06.png. Daniel is an adult, exactly 18 years old. This is a neutral, nonsexual medical-care illustration.

REFERENCE PRIORITY:
IMAGE 1 is authoritative for Daniel's identity, face, expression, gaze, hairstyle, upright standing pose, body proportions, injuries, both arms and hands, feet, basin, water, drawing style and exact canvas placement.
IMAGE 2, P4W3-danielB.png, is a reference ONLY for the absence of underwear and the neutral anatomical treatment of the newly visible area. Adapt that anatomy to IMAGE 1's existing upright pelvis. Do not copy IMAGE 2's bowed head, downward gaze, expression, torso lean, arm positions or square framing.
IMAGE 3, tent_ink.png, is a pen-technique guide ONLY: variable hand-drawn contours, selective solid black shadows, quiet white areas and sparse directional hatching. Do not borrow its people, scene, furniture or paper tint.
IMAGE 4, daniel-ink-style-study-01.png, is a guide ONLY to Daniel's short tousled dark hair with a loose irregular fringe and youthful identity. Do not copy its smile, pose or clothing.

Make only these changes:
1. Remove Daniel's white briefs completely, including the waistband, seams, leg openings and fabric folds. Reconstruct the newly visible area with natural, neutral anatomy consistent with IMAGE 2, adapted to the unchanged pelvis and leg positions of IMAGE 1, without emphasizing intimate details or adding extra detail. Preserve all existing superficial abrasions. Do not add replacement clothing, a towel, covering hands or other props.
2. Replace the transparent exterior with a perfectly flat chroma-key green background, EXACT RGB (0, 255, 0), HEX #00FF00.

FACE AND GAZE ARE LOCKED TO IMAGE 1:
Keep exactly the same quiet embarrassed expression: restrained closed lips, subtle brow tension and the existing sparse monochrome blush hatching on his cheeks. His head remains upright, chin nearly horizontal, eyes open and looking straight ahead, slightly toward IMAGE RIGHT at Petra's eye level. Preserve the original eye direction and facial features. Do not lower his eyes, bow his head, tuck his chin, make him look at his body or basin, introduce a smile, or exaggerate shame. Do not redraw his face.

Preserve everything outside the briefs area and technical background: the same fresh smooth youthful face, ordinary young build, complete torso and limbs, all existing right-side abrasions, EMPTY relaxed anatomical RIGHT hand on IMAGE LEFT, anatomical LEFT palm extended toward its existing offscreen support on IMAGE RIGHT, both feet in the original basin, every basin rim and water line. Keep the existing black-and-white pen-and-ink style, contour weights, sparse hatching and opaque WHITE skin interiors. No furniture or other figures.

All unobstructed exterior pixels, all four corners, every canvas edge outside the silhouette and every genuine empty gap between arms, torso and legs must be EXACT #00FF00. The body, eyes, highlights, basin and water remain opaque white and black; no green inside them. No gradients, texture, noise, paper grain, vignette, cast shadows, green spill, green outlines or checkerboard.

Return ONE fully opaque RGB PNG, retaining the original full 1294 x 1216 canvas, framing, crop, subject size and registration from IMAGE 1. No recentering, scaling, rotation, new margins, text, border or watermark. The green is only a removable technical color key.
```

## Zelený klíč a následný výstup

Barva odpovídá `prompts/background.md` a místnímu `scripts/background.py`: nominální klíč RGB (0,255,0), `#00FF00`. Bílé vnitřky postavy, umyvadla a vody nejsou pozadí. Zelená musí vyplnit i skutečné průchozí mezery, nikoli bílé plochy objektu.

Budoucí dodaný výstup je vhodné uložit zvlášť jako RGB PNG a potom použít místní `make background` s rozdílnými vstupními a výstupními cestami. V tomto kroku žádný nový výstup neexistuje. Před případným použitím zkontrolovat původní výraz a směr očí, plátno, celý objekt včetně umyvadla a bílé vnitřky po odstranění zelené. Prompt nic neaktivuje a nepotvrzuje tiskovou připravenost.

