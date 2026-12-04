# P5W2 — Zdravotnice a stolek jako jeden kontaktní objekt

2026-11-22. Autor v aktuálních Layers požádal spojit zdravotnici se stolem, protože při jejich oddělení vzniká kaz. Nová společná vrstva vychází z původní schválené kompletní P5W2-06, kde jsou kontakty rukavic, misky a desky souvislé. Nejde jen o zapečení už poškozeného polygonového ořezu. Ponechat zdravotnici se všemi vlastními končetinami, rukavicemi, celou miskou a pinzetou společně s celým stolkem a jeho původním kelímkem a svinutou látkou v její knihovně. Společná trojice přátel, pevné kulisy a židle se nemění. Původní samostatné PNG a historické schválené/frozen inventury se zachovávají.

Vestavěný ImageGen jako následná autorem požadovaná oprava pracovní extrakce ve stejném stylu. Výslovné sloučení platí pro tuto dvojici v P5W2, nikoli jiné postavy nebo okna. Zachovat plné plátno, skutečné nativní PNG/alpha a stránkovou registraci; žádné produkční tiskové schválení.

## Přesné generační zadání

```text
Use case: background-extraction / precise-object-edit.
Asset: ONE transparent full-canvas JOINT OBJECT for the existing comic panel P5W2. This is a repair of a bad separation seam between nurse and table, not a new scene or style conversion.

ATTACHMENT ROLES:
1. P5W2-06.png is the AUTHOR-APPROVED ORIGINAL COMPLETE COMPOSITION and the binding extraction source. It shows the nurse, her hands/dish/tweezers and the preparation table with their CORRECT continuous original occlusion. Extract that WHOLE NURSE-AND-TABLE UNIT together, never splitting their contacts.
2. tent_ink.png is the actual pen-technique target ONLY, confirming the existing variable hand contours, selected solid black shadows, white areas and sparse directional hatching. Do not borrow its people, furniture placement, poses or paper tint. The first attached completed artwork remains binding in every detail.

KEEP ONLY:
The ONE NURSE AT THE RIGHT FOREGROUND from head/bun down through every visible part of her rolled-sleeve shirt, belt, long skirt and her OWN TWO COMPLETE ARMS AND GLOVED HANDS. Include the ONE whole shallow dish, ONE metal tweezers and BOTH of her own glove contacts as drawn, and the ENTIRE ORIGINAL PREPARATION TABLE in the lower-right foreground, with its visible tabletop, front rim, supports/legs cut by the original canvas edge, the single little cup and rolled cloth. This is ONE ordinary object owned by the nurse library, including the furniture she contacts.
The nurse is an ADULT EXACTLY 18 YEARS OLD, with her own fresh smooth young adult face, dark bun/loose strands and ordinary young build. Keep the exact existing face, downward working gaze, hair, body, two hand poses, gloves, dish/tweezers, shirt and skirt from source 1. Do not redraw her older or change anatomy.

CRITICAL JOIN:
Preserve the original continuous source drawing where sleeves, wrists, BOTH gloves, dish and tabletop meet. The table occludes the lower skirt exactly as in source 1; both complete own gloves and the dish/tweezers remain in front of/above the desk surface as drawn. Include ALL table and hand contacts in this SINGLE image. No cut seam across a glove, missing finger, bitten desk edge, jagged polygon through cloth, duplicate tabletop line, white gap or floating dish. Do not reconstruct hidden nurse legs or hidden tabletop under her body. No new objects or additional dish/tools.

REMOVE EVERYTHING ELSE to REAL ALPHA TRANSPARENCY:
All three friends Daniel, Spike and Petra, every one of their hands, shirts, towel, feet and shoes; all cot/mattress/pillow, tent and supports, curtain, lamp, chest/blankets, floor, floor basin, separate left chair, and every detached line of this background. Do not retain a piece of the cot or pillow behind the nurse. Actual empty spaces around her silhouette and any gap between her arm/body/table must be transparent rather than filled with old background linework. Preserve OPAQUE WHITE INTERIORS of her skin, hair highlights, clothes, gloves, dish, table and supplies. No gray/white rectangular veil, checkerboard painting, colored key background or shadow halo.

REGISTRATION:
Keep the ENTIRE ORIGINAL near-square full canvas 1294 x 1216 and exact normalized positions, size and original right/bottom cropping of the retained nurse-plus-table. Empty left/top regions stay empty. DO NOT recenter, zoom, crop, rotate, mirror, move any furniture, change camera, or invent uncropped feet/legs outside the image. If native return canvas differs by one pixel, preserve full-canvas normalized registration and genuine native output; do not upscale or add resolution labels.
No unrelated character fragment, second nurse, extra arm, extra glove, second cup/roll/dish/tweezers, new line style, gray wash or paper tint. No text, balloons, labels, frame, watermark, comparison or collage.

Return ONE full-canvas RGBA TRANSPARENT CUTOUT containing exactly the original nurse + her complete contact props + the whole original preparation table and its stationary supplies as ONE connected ordinary layer. The requested working fix will replace only the former separate nurse/table render passes.
```

Přesné zdroje, hashe, nativní výstup, původní plná revize a následná pracovní transakce: `00_draft/storyplot/P5W2-nurse-table-join-09/`.

## Nativní výsledek a pracovní použití

`04_objects/nurse/foglar/P5W2-nurse-02.png`, nativní RGBA 1293 × 1216 px, SHA-256 `29afbdbfa0b569b54fa8bffb0a2bed24167b983afa6f0d015e8b7b71d56f744b`. Původní odpověď: `/Users/landrisek/.codex/generated_images/01a202f6-6886-7891-934b-0c1754c6568b/exec-51902733-d6ec-4f4b-9171-2027034926ee.png`. Vrácené PNG byty a alpha jsou zachované beze změny. Celé plátno a původní společné stránkové x/y/scale jsou zachované; jen prázdné vnější okraje s velmi slabými alpha zbytky jsou oříznuté v XML. Nový řez neprochází mezi postavou, rukavicemi, miskou a stolkem.

Jedna společná vrstva nyní aktivně nahrazuje oba předchozí oddělené průchody v P5W2. Obě rukavice, celá miska s jednou pinzetou a deska mají souvislé vlastní překryvy, stolek přirozeně zakrývá dolní sukni. Původní nurse PNG, table PNG a jejich starý polygon/transformy jsou zachované ve vypnutých historických vrstvách. Nativní plátno, kresba a alpha trojice přátel, kulis a židle se nemění. Živá scéna a katalogy mají jeden dominantní objekt nurse se stolkem, nikoli duplicitní table objekt. Čtyři aktivní obyčejné objekty v Layers; rám a tón papíru jsou technické vrstvy navíc.

Generativní extrakce má drobné odlišnosti kontur a není zdrojově pixelově totožná. Kontrola přes společný renderer prokázala přesně stejné pixely mimo P5W2, stejné původní vrstvy a všechny frozen snapshoty. V levé části W2 mizí zbytky alpha=1 starých oddělených PNG: rozdíl je nejvýše jedna úroveň RGB, bez změny kresby. Publikační guard, pokrytí rámu a pracovní minimum samplingu prošly. Asi 509 efektivních PPI, cíl 600 a tiskové schválení zůstávají otevřené.

Evidence: `00_draft/storyplot/P5W2-nurse-table-join-09/creation.json` a `working-use.json`. Původní plná revize: `page5-before-working-use.xml` tamtéž. Aktivní náhled: `exports/P5W2-nurse-table-09/active-panel.png`; detail kontaktu: `exports/P5W2-nurse-table-09/active-detail.png`. Toto je výslovně požadovaná lokální pracovní oprava, nikoli všeobecné schválení budoucích náhrad nebo tisku.
