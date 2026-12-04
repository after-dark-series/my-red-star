# P4W1 — kontrola ink stylu, ukázání doleva a pokyn s pytlem

2026-11-23. Autor žádá pečlivě zkontrolovat Foglar styl zdravotnice a Petry, vrátit ukazování doleva a bublinu změnit na pokyn, aby Petra se Spikem dali všechny sedřené věci do pytle. Skutečným cílem pera je tent_ink, nikoli hladká stará kresba jen podle slugu foglar. Nová zdravotnice je převod stylu a potřebuje vlastní vizuální schválení před aktivací podle AGENTS.md. Petra05 už má odpovídající ink tělo: upravuje se jen hlava/pohled k levému cíli, bez nové celkové konverze. Text a geometrie bubliny se připravují deterministicky, bez AI lettering.

## NURSE04 — přesný prompt

```text
Use case: style-transfer with a registered gesture correction. Asset: one independent transparent seated nurse layer for CURRENT P4W1.
IMAGE1 actual tent_ink.png is the PRIMARY PEN-TECHNIQUE AUTHORITY. Use visibly hand-drawn variable contours, selected solid black shadow shapes, broad quiet white shirt/skirt planes, short sparse directional hatching. No smooth grey modeling, airbrush, pencil shading, dense fine engraving, glossy sculpted hair or repeated fine stripes across every fold. Do not borrow its people, furniture, hairstyles or paper tint.
IMAGE2 P4W1-nurse.png is GEOMETRY AND LEFT-POINTING POSE ONLY: it already has the needed seated body position, left-facing head, right arm pointing to IMAGE LEFT, the other lowered glove, skirt/knees crop and full canvas registration. Replace its smooth densely shaded drawing with IMAGE1's quieter ink. Keep all body/clothing contours, folds topology and contacts as close as possible. IMAGE3 P4W1-nurse-03.png is the currently active same nurse IDENTITY ONLY; do not copy its rightward pointing direction or smooth shaded technique.

The nurse is an adult EXACTLY18 YEARS OLD, fresh smooth youthful adult face, soft young features, ordinary young build, no older glamorous facial modeling. Same own dark wavy bun with loose strands, same facial identity, light two-pocket shirt with rolled sleeves, dark belt and long skirt. Keep the pelvis, seated body and knees on their ORIGINAL registered positions; lower legs/feet remain outside the source crop. No standing pose or shifted seat.

Her HEAD AND EYES FACE IMAGE LEFT toward the offscreen entrance/Spike. Her own anatomical RIGHT ARM extends LEFT as in IMAGE2, with one clearly extended gloved index finger aimed toward the LEFT edge, other fingers naturally curled. Pointing fingertip entirely INSIDE canvas with a small margin. No pointing to viewer or image right, no mirror-flipping the whole body. Her OTHER complete own gloved hand remains lowered near the same knee on IMAGE RIGHT, same modest reach toward patient. Exactly two own arms, two wrists and two gloves, both anatomically continuous through sleeves/shoulders. Calm practical speaking expression, lips naturally slightly parted giving an instruction. No anger, flirtation or broad smile.

Same original FULL1294x1216 canvas framing and normalized registration, head/body at their existing coordinates; arm may occupy its original leftward span. Prefer a genuinely native result at least1536px wide on that SAME aspect/framing for sampling, with no after-generation upscaling; if tool returns original size retain its honest native pixels. Preserve crop/margins, no zoom/recentering. Translate only technique and requested direction, not body proportions or chair contact.

Output ONLY the COMPLETE cropped nurse with both whole own arms/gloves in one ordinary object, opaque white skin/clothes interiors, black ink, genuine alpha0 exterior and gaps. NO chair, furniture, other people, patient fragment, props, floor, paper tone, grey halo, checkerboard, cast shadow, text, speech bubble, guides or border. The dialogue is added separately outside the art.
```

## PETRA06 — přesný prompt

```text
Use case: precise-object-edit. Edit IMAGE1 P4W1-petra-05.png, the currently approved independent Petra with her whole folded clean cloth. IMAGE2 actual tent_ink.png is pen-technique ONLY: variable hand contours, selected black shadow shapes, quiet whites and sparse directional hatching. The target's existing ink body already follows this; DO NOT redraw/restyle its body or copy people/setting/paper from IMAGE2.

Petra is an adult EXACTLY18 YEARS OLD, same fresh smooth youthful adult face, soft features and ordinary young build. Keep recognizable identity, light wavy hair with low ponytail, shirt with rolled sleeves/two pockets, belt, rolled shorts, complete own bare arms/hands and whole folded cloth. The anatomical LEFT forearm/hand retains its complete original folded cloth at waist; her own right bare arm hangs relaxed. Same standing body/legs and bottom crop; she stands behind the original chair, but chair is NOT part of this image.

ONLY CHANGE: make her head turn subtly three-quarter toward IMAGE LEFT and eyes look OFFSCREEN LEFT, following the seated nurse's newly leftward pointing gesture toward Spike/entrance. Chin stays naturally level, no gaze at floor/body/patient, no direct stare to reader. Calm attentive response to an instruction, no smile/teasing or melodrama. Keep her actual facial identity and low ponytail, allowing only the tiny head/neck silhouette changes necessary for leftward orientation. Do NOT mirror the body, swap the cloth to other arm or move hands.

Preserve all body contours outside the small head/upper-neck edit as closely as possible, all existing shirt/shorts sparse ink and full cloth-hand contacts. No additional detail or grey shading. Preserve EXACT full1024x1536 native portrait canvas, the same crown height, figure scale/location, margins and leg continuation to its original bottom crop. No recentering, rescaling, zoom, rotation or full new figure.

Return ONE transparent RGBA PNG of Petra and the entire cloth as one ordinary contact object. Opaque white interiors/black pen lines and genuine alpha0 exterior/gaps. Do not reproduce any exterior grey RGB as a halo. No chair, nurse, Daniel, furniture, background, ground shadow, tint, checkerboard, captions, speech bubble, guides or frame.
```

## Replika

## NURSE05 — oprava registrace po meziverzi04

Varianta04 měla dobrou redukci šrafury, ale nežádoucí větší a výše položenou hlavu a tělo. Zůstává neaktivní historií;05 znovu vychází z přesné původní levé pózy a její registrace.

```text
EDIT IMAGE1 P4W1-nurse.png. Its EXACT EXISTING DRAWING GEOMETRY and full1294x1216 canvas are authoritative. Re-ink it with the simpler handmade pen technique of IMAGE2 actual tent_ink.png. IMAGE3 nurse04 is a useful pen treatment but its enlarged/repositioned body is WRONG: never copy its framing, head size or body proportions.

The nurse is an adult EXACTLY18 years old, same youthful smooth adult face and ordinary build. Keep IMAGE1's source contour positions: dark bun/head stays around x335..610,y275..515; pointing glove fingertip stays near x30,y610; seated waist/belt remains near y900; skirt/knees continue down into the ORIGINAL bottom1216crop. Maintain original normalized point positions, no zoom, centering or larger head. Do not bring the crown upward to the top of the canvas. This is a registered full-canvas edit, not a character portrait composition.

Preserve IMAGE1's LEFT-FACING eyes/head, own RIGHT gloved arm pointing horizontally IMAGE LEFT with one clear index finger and curled other fingers. Keep the other complete own gloved hand in its existing lowered position at IMAGE RIGHT. Exactly two own complete arms/gloves connected through own shoulders/sleeves. Same shirt, rolled sleeves, belt, long skirt, seated pelvis/knees and all source pose/contact locations. No mirror flip or standing pose.

CHANGE ONLY DRAWING TECHNIQUE: variable imperfect human pen contours, selected solid black pockets of shadow, calm white shirt/skirt planes, short sparse directional hatching. Remove the dense smooth fine gray modeling and uniform dark hatching bands of IMAGE1. No glossy sculpted hair, airbrush, pencil shading or photographic volume. IMAGE2 is pen technique only, not its people/furniture/paper. Keep IMAGE1's recognizable nurse face, hair bun/loose strands, practical calm slightly open speaking mouth and exact pose, without older glamour.

Return ONLY the one independent nurse on transparent RGBA, the SAME FULL1294x1216 framing and same source registration/empty margins. Original lower knees/skirt are cropped at the same canvas bottom; do not invent feet. Opaque white skin and clothes/black pen, true alpha0 outside. No scene, chair, other people, patient fragment, background, paper tone, halo, floor shadow, text, bubble, guides or frame. Only re-ink existing original contours; do not invent a new composition.
```

## Finální replika

## PETRA07 — místo látky roztrhané kraťasy

Autor schválil obě nové figury a následně upřesnil: „Místo ručníků má Petra držet roztrhané kraťasy“. Jde o zadanou lokální změnu rekvizity v už schválené kresbě06, nikoli další převod stylu. Zachovává se pohled doleva, figura, pravá volná ruka i výška levého předloktí. Levý úchop se váže na pas jedněch prázdných Danielových tmavých kraťasů, celá původní bílá látka je pryč.

```text
Use case: precise-object-edit. Edit IMAGE1 P4W1-petra-06.png, the author-approved Petra already looking LEFT, on its exact full1024x1536 transparent canvas. Petra is an adult EXACTLY18 YEARS OLD, fresh smooth youthful adult face, soft features and ordinary young build.

ONLY PROP CHANGE: replace the entire folded WHITE CLEAN TOWEL/CLOTH in her LEFT forearm/hand at waist with ONE EMPTY PAIR OF DANIEL'S TORN DARK SHORTS. Her existing left forearm cradles the gathered waistband/upper section at the SAME waist height and her own left fingers clearly grip the cloth waistband. The dark shorts drape naturally over that forearm with TWO distinct EMPTY short trouser legs and recognizable ragged/torn edges, especially the damaged right side. No body inside them. Use one coherent whole garment, not two separate garments. A few opaque white negative gaps/creases may break the dark fabric in the ink drawing, but absolutely NO remaining white towel behind, inside or under the shorts. No extra bundle, shirt, briefs, bag or tool.

IMAGE2 P4W2-petra-04.png is GARMENT CONTINUITY ONLY: the same empty damaged DARK SHORTS among the garments she later puts in the sack. Do NOT copy its posture, downturned head, other clothes being carried, hands or scene. Keep IMAGE1's own light shorts worn normally on her body, rolled cuffs, shirt, belt and complete standing figure unchanged. Do not darken, tear or remove HER clothing.
IMAGE3 actual tent_ink.png is pen technique ONLY: variable hand contours, selected black shadow shapes, quiet white and sparse directional hatching; not people, furniture or paper tint.

Preserve IMAGE1's exact recognized face, LEFTWARD eyes/head, mouth/expression, light wavy hair and low ponytail; no head/body redesign or style conversion. Keep her complete own right arm hanging relaxed at IMAGE LEFT and right bare hand unchanged. Keep the left forearm at its original place and adjust ONLY the left-hand finger/garment contact as minimally needed for a clear waistband grip. Exactly two own complete arms/hands, no added limb/floating hand. Full torn shorts and every left-hand contact remain ONE ordinary Petra object.

Maintain current body dimensions, crown height, position, bottom-cropped legs and all empty margins. Same native1024x1536 portrait, no crop, recentering, zoom, mirroring, rotation, artificial enlargement or new pose. Return ONE transparent RGBA PNG: ONLY the whole same Petra holding the entire empty torn dark shorts. Opaque white skin/clothes interiors, black ink, true alpha0 exterior/gaps; no grey halo, background, ground shadow, chair, nurse, Daniel, furniture, text, bubble, guides or frame.
```

## Aktuální replika

Petro, se Spikem hoďte všechny sedřené věci do pytle.

Písmo zůstává editovatelným XML textem; beze změn Daniela, židle, stanu či jiných oken a zmrazených generačních inventářů. Nurse a Petra zůstávají samostatné, každá se svými vlastními úplnými pažemi a kontaktními rekvizitami.

