# P4W6 — větší viditelná plocha poškrábaného stehna, 13

2026-11-23. Autor: „Tohle použij do generátoru dej požadavek na větší zobrazenou plochu levého (poskorabeneho) stehna“. Jako vstup se použije poslední předložená12, nikoli aktivní stará vrstva s velkým ručníkem. Levé se vztahuje ke straně obrázku; podle schválené mapy jde o anatomicky pravé poraněné stehno. Lokálně se zvedá jen vnější spodní lem nad tímto stehnem. Krytí klína, přední pánve, vnitřních stehen, opačného boku a odkrytý proužek pravého vnějšího boku12 se zachovávají. Žádná aktivace se z požadavku použít12 jako generační vstup neodvozuje.

## Přesný prompt

```text
Use case: precise-object-edit. Edit IMAGE1, P4W6-daniel-12.png, the independent transparent seated Daniel layer. This is a neutral first-aid comic illustration.

Daniel is an adult EXACTLY 18 YEARS OLD, fresh smooth youthful adult face and ordinary young build. Keep his current identity, expression, short tousled dark hair, raised head and gaze LEFT. Keep his exact seated pose, coherent torso/pelvis, both complete own arms/hands, the supporting left palm at IMAGE RIGHT, existing towel-holding right fingers, both knees/calves and whole bare feet. Preserve the same full1254x1254 canvas, scale/position and empty margins, Daniel on the RIGHT half.

THE ONE NEW REQUEST: SHOW A LARGER AREA OF THE SCRAPED THIGH ON THE LEFT SIDE OF THE PICTURE. This is Daniel's anatomical RIGHT injured thigh, NOT the uninjured thigh at image right. Lift/shorten ONLY the OUTER LATERAL PART OF THE TOWEL'S LOWER HEM above that image-left thigh, exposing a clearly larger continuous area of its ordinary front/outer upper thigh, connecting naturally to the currently visible scraped knee. Raise that lateral hem by roughly60-80source pixels, with a smooth asymmetric drape that rises over the outer thigh but returns to the existing longer central lap fold. It should visibly reveal more of the scraped quadriceps area, not merely shift a line by a few pixels.

Keep Daniel's own right hand and fingers in EXACTLY the same position: the same one towel remains under their existing contact. Do not make him pull a new gesture or add hands. The newly exposed outer thigh uses the same ordinary anatomy and superficial nonbleeding scrape treatment as his existing injured leg. Preserve the original visible marks rather than altering their severity or adding deep wounds.

PRESERVE ALL COVERAGE AT THE FRONT CENTRE: the entire front pelvis, central lap, inner upper thighs and opposite hip remain securely hidden by the same fully opaque white towel. No central gap, transparent cloth, intimate anatomy or buttocks. Only MORE OUTER THIGH is visible. Preserve the small exposed outer-hip crescent from IMAGE1 above the cloth; do NOT lower the waistband farther or reveal more waist. The source12 short towel and its one whole connected fabric stay; no underwear or second cloth. This is a local asymmetric lifting of the outer lower hem only, no change in body pose, pelvis or hands.

IMAGE2 actual tent_ink.png is PEN TECHNIQUE ONLY: variable hand contours, selective solid black shadows, quiet white, sparse directional hatching; no borrowing its people/scenery/paper tint. IMAGE3 accepted Daniel ink guide is his own short hair/youthful identity only; preserve IMAGE1's actual face and expression. Maintain the existing black-and-white drawing rather than a broad style conversion.

Output ONE complete independent Daniel plus the entire towel as a transparent RGBA PNG. True alpha0 exterior and empty gaps; opaque white skin/cloth interiors and black pen lines. Same full square framing and registration, no recentering, crop, zoom, mirroring, rotation, artificial enlargement or anatomical reposing. No furniture, bed, mattress, basin, other figures, tools, grey halo, paper tint, cast ground shadow, checkerboard, text, arrow, guide, border or comparison. Only the cloth's image-left outer hem and the newly visible scratched outer thigh change.
```

## Vstupy v pořadí

1. `04_objects/daniel/foglar/P4W6-daniel-12.png` — editovaný samostatný Daniel12 s jedním celým krátkým ručníkem.
2. `04_objects/tent/ink/tent_ink.png` — skutečný cíl techniky pera.
3. `04_objects/daniel/foglar/daniel-ink-style-study-01.png` — vlastní mladá identita a krátké vlasy.

