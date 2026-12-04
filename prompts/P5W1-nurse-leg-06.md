# P5W1 — nová samostatná zdravotnice ošetřuje koleno

2026-11-22. Autor požádal: „vygeneruj novou zdravotnici, ktera bude osetrovat nohu v samostatne vrstve“ pro P5W1 Layers. Výslovná nová nezávislá vrstva platí pro tuto zdravotnici; Daniel03 s celým ručníkem, dvojice na lavici a původní pevné kulisy zůstávají beze změny. Cílem je poraněné pravé koleno, podpořené druhou vlastní rukavicí, a jedna pinzeta. Původní zdravotnice04 byla uživatelem vypnutá již před zahájením práce. Nová kresba bude samostatným kandidátem k posouzení, nikoli automaticky schváleným stylem nebo tiskovým výstupem.

Cíl: `04_objects/nurse/foglar/P5W1-nurse-05.png`.

## Přesné zadání vestavěnému ImageGenu

```text
Use case: new independent character layer for an existing medical comic scene.

Create ONLY ONE FULL-LENGTH NURSE as a true transparent cutout, working on the patient's INJURED RIGHT KNEE in the THIRD attachment. The nurse is an adult woman EXACTLY 18 YEARS OLD, fresh smooth young adult face, soft youthful features and ordinary young build.

REFERENCE ROLES:
1) Actual tent_ink.png is the PRIMARY HANDMADE PEN TECHNIQUE: variable human-drawn contours, selective black shadow shapes, quiet opaque white areas, sparse directional hatching. No dense polished engraved modeling, airbrush shading or gray glow. Do not copy its people or furniture.
2) nurse-avatar-01.png supplies ONLY this nurse's identity and clothes: dark wavy hair in a practical bun, loose temple strands, light blouse with sleeves rolled to the elbows, narrow belt, long plain skirt and practical low lace-up shoes. Its older-looking facial modeling does not override her exact age18. Do not copy the upright avatar pose.
3) The rendered P5W1 scene is the FIXED CAMERA, furniture, scale and patient-position reference. Daniel lies on the original cot, head RIGHT, feet LEFT, upper injured anatomical-right leg relaxed above the other. His approved small folded towel stays at the groin. Nothing in that scene is to be redrawn or included in your output.

NEW ACTION AND VIEW:
The nurse stands on the common foreground floor at the NEAR LONG EDGE of the cot, just to the RIGHT OF THE ORIGINAL FLOOR BASIN. Both entire shoes are firmly on the floor, outside the basin. Her continuous long skirt is in front of the near cot rail, never behind/through it. She is LEFT OF DANIEL'S PELVIS, facing toward IMAGE LEFT and leaning naturally forward over his KNEE, shown three-quarter from her back/right side. Her youthful profile and downturned focused eyes are readable as she looks at the exact work site. Ordinary natural balance, one coherent torso/waist/pelvis, slightly bent knees if needed.

Her own RIGHT gloved hand holds ONE small metal tweezers in a precise working grip. The two fine tips reach the EXISTING SCRAPED OUTER SURFACE AT THE UPPER RIGHT KNEE, near the transition from thigh to shin. In the scene this target is approximately crop-relative x1002,y361 (full page x1068,y436), on the upper leg LEFT of the groin towel, not on the torso. Her own LEFT gloved hand lightly steadies the uninjured adjacent side of that same knee/upper shin, leaving the abrasion and tweezer tips visible. Both complete arms, sleeves, wrists, gloves and all fingers belong to her and connect correctly to the two shoulders. This is gentle superficial wound care, no new wound or blood. Do not lift or reposition the patient's leg. Her hands are lowered far enough to work on the knee, not raised toward his ribs.

OUTPUT AND REGISTRATION:
Return the NURSE ALONE with BOTH COMPLETE OWN GLOVES, ONE WHOLE TWEEZERS and all their contact gestures as one ordinary object. No Daniel, fragments of his knee/skin/leg, other people, towel, bowl, cot, mattress, basin, floor, tent, furniture or cast shadow. The depicted support glove may curve around the absent knee, but no patient pixels may remain. Full PORTRAIT canvas 1024x1536, whole bun to both shoe soles visible, generous narrow clear margins. Favor approximately: tweezer TIP around x275,y530; supporting glove around x330,y555; head around x530,y170; shoes around x575,y1470 and x760,y1450. These are registration cues only, NOT marks to draw. Keep adult proportions and the reference scene's perspective. White skin, blouse, skirt and gloves are opaque white; black ink remains black. All exterior and real internal gaps have genuine alpha=0. No green, paper tint, gray backdrop, glow, text, guide marks, frame or checkerboard.
```


## Nativní výsledek a samostatná vrstva

Vestavěný ImageGen vrátil `04_objects/nurse/foglar/P5W1-nurse-05.png`,
1024×1536 RGBA, alpha0–254, sha256 `62a627e4913e39dc69dae016e81a4a5a90736e148900f3bd95e0e30dc452064a`. Nativní soubor je v knihovně
zkopírovaný byte-for-byte, bez ořezu, změny alpha nebo převzorkování. Objekt
obsahuje pouze celou zdravotnici se dvěma vlastními úplnými pažemi/rukavicemi
a jedinou pinzetou. Neobsahuje Daniela, cizí části nohy, ručník, nábytek nebo
dvojici na lavici. Nová kresba není pixelovou extrakcí starší zdravotnice.

Kontakt s pravým kolenem a výšku podlahy registruje pouze uniformní XML
transform: x=1014.0252004581902, y=211.39518900343643, scale=0.34822451317296677.
Hroty míří k existující odřenině u page(1068,436), obě podrážky jsou na podlaze
vpravo od lavoru a před hranou předního stolku, bez kontaktu s miskou na něm.
První zkušební registrace byla větší a boty kolidovaly se stolkem; nová
registrace zachovala přesný bod pinzety a upravila jen jednotné měřítko.
Nativní rastr při této poloze má asi862 efektivních PPI;
600PPI cíl ostatních kreseb a produkční tiskové schválení zůstávají otevřené.

V P5W1 Layers je nová samostatná karta `P5W1-nurse-leg-05`, vypnutá k autorskému
posouzení. Starší zdravotnice04 byla vypnutá už před zadáním a zůstala tak.
Daniel03 s celým ručníkem, rozhovor Petry a Spikea, staré PNG a jejich
transformy, ostatní okna i frozen inventury jsou beze změny. Živé pixely celé
stránky se přidáním vypnutého návrhu nezměnily. Autorské schválení nové
zdravotnice zatím neproběhlo a její generace ji neaktivuje.

Přesné vstupy, referenční role/hashes, prompt/hash, nativní výstup, celá
předchozí stránka, umístění a guarded přidání karty:
`00_draft/storyplot/P5W1-nurse-leg-06/creation.json` a `candidate-layer.json`.
Kontrolní náhled se zapnutým návrhem:
`exports/P5W1-nurse-leg-06/candidate-panel.png`.

## Schválení a aktivace05 po přečíslování

Autor výslovně požádal „Aktivuj novou zdravotnici 05 v P5W1.“.
Podle jeho mezitím provedené strukturální změny je původní široká P5W1
nyní P5W2; právě v této stejné scéně s Danielem03 je05 aktivní. Nová
čtvercová P5W1 zůstává nedotčená. PNG i alpha, jednotné měřítko a ořez05
jsou beze změny; celá scéna včetně05 má pouze autorův reflow posun825px dolů.
Původní zdravotnice04 zůstává vypnutá, rozhovor z jejího původního levého
výřezu, Daniel03/towel, nábytek, rám, ostatní vrstvy a frozen inventury se
nemění. Žádná další generace nebo split PNG při aktivaci.

Aktivační záznam včetně přesné původní instrukce, mapy předchozího/současného
okna, nativního hashe, celé předchozí stránky a guarded kontrol:
`00_draft/storyplot/P5W1-nurse-leg-06/activation-05.json`.
Aktuální náhled: `exports/P5W1-nurse-leg-06/P5W2-active-nurse05.png`.
Autorské schválení této05 a jejího umístění není produkční tiskové schválení.
