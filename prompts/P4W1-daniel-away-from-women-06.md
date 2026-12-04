# P4W1 — Daniel zády k Petře a zdravotnici, návrh 06

2026-11-23. Vestavěný ImageGen, samostatná neaktivní zkouška na přímé zadání autora. Současný Daniel05B ani ostatní vrstvy se neaktivují nebo nemění. Všechny osoby jsou přesně 18leté.

## Obrazové vstupy v pořadí

- `04_objects/daniel/foglar/care-waiting-daniel-05B.png` — current separate Daniel, pose/briefs contact and identity edit source; SHA256 `95991d1e384610b01e3b7c1f24e167c19b9b9510e660d0d849cd047639bfac78`.
- `exports/P4W1-daniel-away-from-women-36/P4W1-before.png` — current scene position/orientation context only; women and set are NOT output; SHA256 `7f5d3b096e59270ce01f7a2db0f16c121ded54b27ab112edb74695ab3bfffbc5`.
- `04_objects/daniel/foglar/daniel-ink-style-study-01.png` — approved youthful Daniel identity and short loose tousled fringe only; SHA256 `0854291cc75c572b7f7d737f7a0ad7cb3c7264c04fde7c0c06a00a9cba49113e`.
- `04_objects/tent/ink/tent_ink.png` — mandatory actual pen technique only, not identities/scene/color; SHA256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.

## Přesný prompt

```text
Use case: identity-preserving pose edit for an adult clinical adventure-comic scene. Produce ONE independent transparent Daniel layer, a trial replacement of FIRST attached current Daniel. Daniel, Petra and the nurse are each EXACTLY 18 YEARS OLD. Depict Daniel as a young adult with smooth fresh features, ordinary young adult build, short tousled dark hair with a loose fringe, no tight repeated curls.

CHANGE ONLY DANIEL'S ORIENTATION: in the SECOND image's unchanged composition the women sit/stand on IMAGE LEFT and Daniel stands on IMAGE RIGHT. Turn Daniel's whole torso AND pelvis AWAY FROM THE WOMEN, so his BACK is toward IMAGE LEFT / the women, and his face/chest point toward IMAGE RIGHT and slightly away from the viewer. Clear natural rear three-quarter / rear-side view: show his back, back shoulder and rear hip, with a small downturned right-facing facial profile. He must NOT look back at the women or show a frontal chest/pelvis. Keep his head bowed and eyes DOWN toward his own hands/clothing. Calm, matter-of-fact medical waiting moment, no sexual expression or erotic presentation.

Retain the original forward bend, ordinary shoulder/limb proportions, body height, knee level and overall figure location on the right of the square canvas. Both OWN arms descend naturally; both OWN hands keep holding the SAME ONE whole white briefs garment lowered together at his KNEES. The briefs are already down as in the source, not being removed further. Keep connected hand/fabric contacts and exactly two own hands. Preserve the source clothing state and superficial abrasion map on his anatomical RIGHT shoulder, arm/forearm, lateral flank, thigh and knee, adapting those visible surfaces coherently to the turned body. Ordinary shallow scraped skin only. This is a nonsexual medical scene; rear orientation naturally conceals all genitals. Do not depict visible genitals or emphasize intimate anatomy. No new cloth, towel, underwear at the waist, props or different action.

FIRST image is the actual transparent source object. Preserve its full 1024x1024 canvas registration: large transparent LEFT half, whole figure in roughly x500..950, hair near y90, knees cut by bottom edge as originally. Head and upper torso remain at comparable source height/scale; do not center, zoom, stretch, add feet or expand the crop. SECOND image is only context for where the women and cot are; do NOT paint them. THIRD image supplies Daniel's approved hair and youthful identity, not its upright pose/clothes/background. FOURTH image is the mandatory actual pen target: variable hand-drawn black contours, selective solid black shadow wedges, quiet white areas, sparse directional hatching. Use it only for drawing technique, not its people, poses, furniture or paper tint. Avoid dense engraving/gray smooth volume.

Return ONLY this whole independent Daniel, his complete own arms/hands and the entire held briefs as ONE ordinary character object. Black ink and opaque white figure/garment interiors; true transparent alpha0 exterior and gaps. No other person, tent, cot, furniture, floor, cast shadow, paper, gray veil, background, text, speech bubble, frame or watermark. Do not output the full scene. Preserve the source canvas registration and native transparent PNG, with the turned whole figure clearly legible.
```

## Výsledek

Vestavěný ImageGen odmítl první a jediný pokus ve fázi output (`moderation_blocked`, sexual). Žádný PNG nevznikl, žádná aktivace ani úprava kanonické stránky/katalogu neproběhla. Přesný výsledek: `00_draft/storyplot/P4W1-daniel-away-from-women-36/result.json`.
