# P4W1 — Petra s pěstí pod bradou a nurse sledující rameno

2026-11-23. Vestavěný ImageGen, dvě samostatné místní úpravy na přímé zadání autora, zatím návrh. Všechny osoby přesně18leté. Petra zvedne vlastní pravou holou ruku pod bradu; levá zachovává celé držené prázdné roztrhané kraťasy a úchop. Nurse mění pouze hlavu/oči k odřenému rameni, obě rukavice dále v klíně. Daniel10B, bublina, pevný nábytek a ostatní vrstvy se nemění.

## Prohlédnuté vstupy

- petra, vstup1: `04_objects/petra/foglar/P4W1-petra-09.png`; SHA256 `2be6f2f091797e833610ef4db8523d056fc12fe2aee98ee5f365d752dfa3019b`; vlastní nezávislý edit target.
- petra, vstup2: `04_objects/tent/ink/tent_ink.png`; SHA256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`; skutečná kreslířská technika, žádná identita/scéna.
- nurse, vstup1: `04_objects/nurse/foglar/P4W1-nurse-07.png`; SHA256 `149885f38aeb609823e51cf00984ebe00db92234e580b891c52eee5c92844bd5`; vlastní nezávislý edit target.
- nurse, vstup2: `04_objects/tent/ink/tent_ink.png`; SHA256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`; skutečná kreslířská technika, žádná identita/scéna.

## Petra10 — přesný prompt

```text
Use case: precise-object-edit. Edit ONLY the anatomical RIGHT ARM/HAND gesture of the FIRST attached standing Petra layer. Petra is EXACTLY 18 YEARS OLD, a young adult with the same smooth fresh face, soft youthful features and ordinary build.

Requested gesture: Petra SUPPORTS HER CHIN WITH HER OWN CLOSED RIGHT FIST in a quiet thoughtful waiting pose. The anatomical RIGHT arm is on IMAGE LEFT in this front three-quarter source. Raise that own forearm naturally across the front of her upper chest, elbow softly bent down close to her own ribs/waist, right shoulder relaxed. The BARE RIGHT HAND is a loosely CLOSED FIST with fingers curled, thumb relaxed, NO extended index. Knuckles gently support the central UNDERSIDE of her chin, slightly IMAGE LEFT of the chin tip, near her throat rather than sticking out to the right of her face. Show coherent shoulder/sleeve/upper arm/elbow/forearm/wrist/fist anatomy and gentle real chin contact. No punching, biting, finger against lips or leaning on another person/furniture. Keep a calm pensive closed-mouth expression, no smile or flirtation.

Preserve the exact existing head position, identity, light wavy hair/low ponytail, down-right gaze, torso/pelvis/legs, clothing, full portrait canvas and original scale/placement. Only the right rolled sleeve/arm/fist and tiny chin contact need change; do not move the head to the hand. The LEFT arm on IMAGE RIGHT stays EXACTLY in its current position holding ONE WHOLE EMPTY TORN DARK SHORTS GARMENT with its complete own bare-hand/waistband contact. Preserve those whole hanging shorts, all tears, folds, empty leg openings and the source left fingers. They are a held prop, not her worn clothes. Her own pale rolled shorts/shirt/belt remain intact. Exactly TWO own arms/hands: left owns held garment, right fist supports chin. Remove the source's entire old hanging right arm/hand so no duplicate remains.

SECOND attached actual tent ink is mandatory PEN TECHNIQUE ONLY: variable hand-drawn black contours, selective solid black shadow wedges, quiet white areas and sparse directional hatching. Do not copy its people/furniture/paper tint. Preserve Petra's own source identity, not tent faces; avoid gray smooth modeling and dense engraving.

Return ONLY Petra plus her complete own arms/hands and ONE whole held empty torn dark shorts as one ordinary independent object. ORIGINAL1024x1536 full portrait canvas, same head/torso/pelvis positions and scale, original lower-leg crop; do not center, zoom, stretch, add feet or change garment/hand ownership. True transparent alpha0 exterior/gaps and opaque white figure/fabric interiors, black ink. No nurse, Daniel, other figure, chair, furniture, tent, floor, cast shadow, paper, gray veil, backdrop, text, bubble or border.
```

## Nurse08 — přesný prompt

```text
Use case: precise-object-edit. Edit ONLY the head/gaze direction of the FIRST attached independent SEATED NURSE layer. She is EXACTLY 18 YEARS OLD, a young adult with the same smooth fresh face, soft youthful features and ordinary build.

Requested eye target: look clearly at the patient's INJURED RIGHT SHOULDER/UPPER ARM offscreen to IMAGE RIGHT, rather than down toward his lower body. Raise her chin slightly from the current bowed source pose, reduce the downward head tilt and aim BOTH pupils mostly IMAGE RIGHT with just a SMALL downward angle about10-12 degrees below horizontal. In the unchanged page placement her eyes are around page(366,351), and the injured shoulder is around(594,394): this means gaze RIGHT+228 and DOWN only43, approximately horizontal-right/slightly-down. Use these as orientation evidence, not labels or drawn marks. Do not retain the steep downward gaze. Do not look at viewer, floor, own lap, patient's pelvis or his face. Keep a calm focused clinical expression and gently closed lips, no smile, surprise or romantic attention. Preserve coherent head/neck anatomy and own dark wavy bun/loose face strands; chin/eye change only.

Keep the SAME entire seated body, shoulders/torso, shirt, rolled sleeves, belt, long skirt, hips/knees and BOTH complete OWN ARMS/GLOVED HANDS resting on her OWN LAP. Exactly two own gloves remain unchanged with relaxed fingers; no added tool, reaching gesture or treatment contact. Her separate chair must not be drawn. Original head/torso/pelvis positions, scale and lower crop remain the same, preserve all empty canvas margins.

SECOND attached actual tent ink is mandatory PEN TECHNIQUE ONLY: variable hand-drawn black contours, selective solid black shadow wedges, quiet white areas and sparse directional hatching. Do not copy its people, gestures, furniture or paper tint. Retain source nurse's youthful face identity; avoid smooth gray modeling or dense engraving.

Return ONLY this same whole independent seated nurse with complete own arms/gloves and skirt, on ORIGINAL1293x1216 full landscape-ish canvas with original absolute figure position, large transparent top/right areas and same lower knee crop. Do not center, zoom, stretch, enlarge or move the body. True transparent alpha0 exterior/gaps, opaque white figure/fabric interiors, black ink. No patient/body part, Daniel, Petra, other people, chair/bed, furniture, tent, basin, tool, floor, shadow, paper, gray veil, background, text, speech bubble, frame or watermark.
```

## Nativní výsledky, registrace a návrh

- `04_objects/petra/foglar/P4W1-petra-10.png`: 1024×1536RGBA, SHA256`b66427c284dba40f0050c30932d48e0d45b8fbb52b257f0259613b13afbb1bf1`, alpha[0, 254], přesné nativní bytes/alpha. Umístění x-20.0/y143/uniformscale0.47, asi638.3efektivníchPPI.
- `04_objects/nurse/foglar/P4W1-nurse-08.png`: 1409×1116RGBA, SHA256`841de71d7aa76d25f2a4a6ade779c707dc799fe8a67707fa538c70edc8cfa048`, alpha[0, 255], přesné nativní bytes/alpha. Umístění x62.56541566985641/y99.35887036483246/uniformscale0.6331909763755982, asi473.8efektivníchPPI.

Petra zůstává na původním stejně velkém plátně a v původním transformu. Nurse má od ImageGenu jiné nativní plátno; pouze uniformní umístění vyrovnává původní výšku/centrum siluety a spodní ořez rámem. Žádný crop, převzorkování nebo úprava alpha. Obrysy/šrafy mimo záměr se mohou lišit, nejde o pixelovou totožnost. Vizuálně ověřena zavřená pravá pěst pod bradou vedle drdolu nurse, levý úchop a celé kraťasy, směrování očí nurse k odřenému rameni a obě její rukavice v klíně. Připraveny dvě vypnuté karty, aktivní Petra09/nurse07/Daniel10B i live story/scene se nemění. Celá aktivní stránka po přidání karet pixelově totožná, návrh mění jen P4W1. Nové vizuální ani tiskové schválení se neodvozuje;600PPI produkční cíl zůstává. Kompletní náhled: `exports/P4W1-petra-chin-nurse-shoulder-47/P4W1-proposal.png`; nativní, registrační, guard a pixelové důkazy ve složce `00_draft/storyplot/P4W1-petra-chin-nurse-shoulder-47/`.
