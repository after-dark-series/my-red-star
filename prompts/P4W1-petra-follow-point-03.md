# P4W1 — Petra sleduje cíl ukazováku zdravotnice

2026-11-22. Autor odpověděl „Proveď.“ na návrh: mírně zvednout Petře bradu a pootočit hlavu vpravo dopředu, oči vést na cíl gesta trochu vedle čtenáře, postoj i úchop látky zachovat.

Vestavěný ImageGen, lokální edit Petry 02. Nurse 03 slouží pouze jako vodítko směru jejího ukazováku a společného blízkého cíle. Její identita se Petře nepřenáší. Actual tent_ink určuje pouze techniku pera. Zdravotnice samotná, Daniel, nábytek a stan se negenerují znovu.

## Přesný odeslaný prompt

```text
Use case: precise-object-edit / identity-preserve. IMAGE 1 is the exact transparent PETRA character layer to edit. IMAGE 2 is the current nurse only as a guide to the SHARED GAZE TARGET indicated by her pointing index; never copy her identity, hairstyle, clothes, gesture or body. IMAGE 3 is actual tent_ink for PEN TECHNIQUE ONLY, not its people, poses, hairstyles, furniture or paper tint.
CHANGE ONLY PETRA'S HEAD, EYES AND NECESSARY UPPER NECK. She follows the target of the nurse's pointing finger: turn her face gently FRONT-RIGHT toward the near foreground, slightly to the reader's right. Lift her chin a little from its currently lowered position. Show a recognizable OPEN THREE-QUARTER FACE, not a right-facing flat profile. Both eyes look at the SAME NEAR-CAMERA TARGET JUST TO THE READER'S RIGHT as the nurse indicates in image 2. Petra does not look down at the floor, at the nurse, at a patient or straight into the camera. Her attention naturally follows the instruction and gesture. Keep a calm attentive expression, no new smile, no exaggerated emotion.
Petra is an adult EXACTLY 18 YEARS OLD, fresh smooth youthful adult face, soft features and ordinary young build. Preserve her own exact recognizable identity from image 1: light wavy hair in a LOW PONYTAIL, loose cheek strands, same facial features; naturally redraw only the hair/face angle needed for the turn. Do NOT give her the nurse's dark bun or face.
LOCK all body artwork below the neck as closely as possible: original standing shoulders/torso, pocket shirt and rolled sleeves, belt, cuffed shorts, complete own BARE arms/hands, WHOLE FOLDED CLEAN CLOTH in her waist-level grip, and other bare arm hanging down. Her original legs continue beyond the same lower canvas edge; no shorter legs, no shoes or new full-body framing. No gloves. Keep all her own finger/cloth contacts and opaque interiors intact. No arm/hand/cloth movement, body rotation, mirroring, zoom, centering, translation or enlargement.
Preserve the FULL original 1293 x 1216 registered canvas and empty margins; output ONLY this single Petra with her whole own cloth and both bare hands, on actual TRANSPARENT ALPHA. No nurse, other person, chair, table, background, text, speech bubble, frame, paper tint or watermark. Opaque white skin/clothing/cloth interiors. Retain the source ink character with variable hand contours, selective black shadows, quiet whites and sparse directional hatching consistent with source and actual tent_ink. This is a local gaze/head edit, not a whole-body style conversion.
```

## Nativní výstup a kontrola

`04_objects/petra/foglar/P4W1-petra-03.png`, 1294 × 1216 RGBA, SHA-256 `3a31a8b58d4ab8ba1947dd9d2bc809b28c0b79e0823d2cb88649c9a05c9e8fcb`. Nativní bajty/alpha a celé plátno jsou nezměněné, bez ořezu/interpolace. Editovaný zdroj Petra 02 má 1293 × 1216; krajní sloupec se nepřevzorkovává. Původní page-level poloha a scale zůstávají x=79.50411184210526, y=137, scale=0.5896381578947368, clip=(80,89,842,806). Petra stále stojí o 48 page px níže za původní židlí. Obě vlastní holé ruce a celá vlastní složená látka jsou zachované jako jeden kontaktní objekt; nejde o pixelově totožný zbytek původní kresby, drobné konturové/šrafové rozdíly z generování zůstávají.

V sestavené stránce jsou hlava a oči vpravo dopředu k cíli ukazováku, mírně vedle čtenáře; společná pozornost se zdravotnicí je čitelná. Nurse 03, Daniel, židle, stan, všechny ostatní vrstvy/okna a zmrazené inventáře jsou nezměněné. Původní Petra a Petra 02 zůstávají historií. Jde o výslovně požadovanou pracovní opravu stejného stylu, bez tiskového schválení nebo schválení dalších budoucích konverzí. Asi 509 efektivních PPI; cíl 600 PPI pro produkční výtvarné podklady zůstává otevřený.

Přesné vstupy/role, plné revize stránky, nativní záznam a pracovní transakce: `00_draft/storyplot/P4W1-petra-follow-point-03/`. Kontextový náhled: `exports/P4W1/P4W1-petra-follow-point-03.png`.
