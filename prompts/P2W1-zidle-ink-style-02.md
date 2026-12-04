# Židle — převod ke schválenému stanu

2026-11-21. Autor schválil nový stan a požádal: „Ano, pouzij novy stan a
pokracuj prevodem zidle do stejneho stylu.“ Nová židle je další samostatný
kandidát; její případná aktivace počká na schválení konkrétního výstupu.

## Přesné zadání vestavěnému ImageGenu

Use case: style-transfer.
Asset type: one registered transparent wooden-chair layer for an existing layered graphic novel.

Image 1 is the EDIT TARGET and binding geometry/registration source: P2W1-zidle.png. Image 2 is the approved new tent layer, P2W1-tent-02.png, for matching the already accepted drawing treatment of timber. Image 3, tent_ink.png, is the primary pen-technique reference only. Do not copy people, furniture arrangement, camera, paper color, frame or scenery from the style references.

Redraw only the same small wooden chair from image 1 with the economical pen technique of images 2 and 3. Use lively variable-width black contours, selective black wedges where chair members overlap or turn away from light, broad white painted interiors and a few directional hand-drawn hatches. Keep the timber construction recognizable while reducing the dense fine woodgrain, repeated tiny scratches, stippling and gray modeling. Avoid a uniform heavy coloring-book outline, smooth shaded rendering, glossy volume, artificial paper grain or a simple contrast filter. The result should belong with the approved new tent while keeping this original chair intact.

Preserve the entire LANDSCAPE 3:2 source canvas and the exact normalized chair position, footprint, size, angle and perspective inside it. The image is intentionally mostly transparent: DO NOT crop to the chair, enlarge it to fill the image, recenter it, change the margins or turn it into a portrait product drawing. On the original 1536 by 1024 canvas the visible chair is around the middle-lower region, roughly x=605..864 and y=454..801. Its top backrest is around 45 percent of canvas height and its lowest front foot around 78 percent. These coordinates describe image 1, not text to put in the drawing.

Keep the same slanted back posts, single rectangular horizontal back board, open gap below that board, same seat corners and edge thickness, all four original legs and their original ground-contact positions, and the same crossbars with correct joins and openings. Do not change the chair family, add a second backrest board, make a stool or armchair, shift a leg, rotate the seat or attach another object. All holes between the back posts, under the seat and between legs/crossbars remain genuinely transparent. The wooden pieces themselves have white covering interiors, black strokes and sparse hatches. Crisp natural alpha at the silhouette; no broad gray/white glow, painted background rectangle or added cast-shadow patch.

One empty chair only. No person, body part, gloves, basin, fabric, table, floor, tent, text, signature, border, extra views or contact sheet. Leave all the rest of the original full canvas transparent.

Request newly drawn native detail at 3072 by 2048 if supported, keeping exact 3:2 full-canvas registration. Do not resize, sharpen or interpolate a finished low-resolution drawing to meet that number. If the native returned canvas is smaller, preserve its actual sampling truthfully. The intended production target remains 600 effective PPI; do not print any resolution mark or measurement in the artwork.

## Výsledek a kontrola

První výstup 02 měl závoj alpha v otvoru pod opěradlem. Následovalo níže
uvedené cílené zadání opravy; úplné výsledky a kontrola jsou na konci souboru.

## Přesné zadání opravy průhlednosti

Use case: background-extraction / precise-object-edit.

Image 1 is the edited chair layer to repair. Image 2 is its original older drawing ONLY as a reference for which parts are open air and must be transparent. Keep the NEW pen drawing from image 1, not the fine engraving style from image 2.

Repair only the ALPHA/TRANSPARENCY of image 1. The open rectangle between the two back posts BELOW the horizontal back board currently contains a milky translucent gray-white veil. This is a hole through the chair, not a white panel. Make that entire hole truly transparent with alpha zero up to the natural antialiased edges of the surrounding wood. On the 1536 by 1024 source this opening is roughly x=655..722, y=529..581; for example points (700,550), (699,566) and (675,558) must be open air. The exact slanted boundaries follow the chair's posts and seat, not a new rectangular cut.

Likewise make every open triangular or polygonal gap under the seat and between legs and crossbars transparent, and remove any broad translucent glow outside the chair. Image 2 shows the same open-air regions clearly. Do not cut through a wooden rail, leg, seat or back board. Preserve white covering interiors on the WOOD itself, all black strokes, all the new sparse hatches and black overlap shadows.

Keep exactly the same chair, line art, geometry, full LANDSCAPE 1536 by 1024 canvas, chair position, scale, angle and feet. Do not redraw, recenter, crop, enlarge or add anything. One chair with clean transparent holes and surroundings, no floor, background, drop shadow, text or frame. This is an alpha-hole repair, not a new style variant. Return the same native canvas without upscaling.


## Nativní výsledky a kontrola

Oba výstupy vznikly vestavěným ImageGenem. Mají nativně 1536 × 1024 px,
RGBA, alpha 0–254. Požadavek prvního převodu na 3072 × 2048 nebyl dosažen.
PNG jsou zkopírované beze změny bajtů; bez ořezu, převzorkování, interpolace
nebo programových úprav alpha. Úpravu průhlednosti provedl ImageGen.

### P2W1-zidle-02

- Soubor: `04_objects/zidle/foglar/P2W1-zidle-02.png`
- SHA-256: `e3aa28d15696ccfd3c4b4cdc3d97b3282074385491cdef228fe9893b530a7f5f`
- Původní výstup: `/Users/landrisek/.codex/generated_images/01a1fefe-4e52-78a3-8584-2103d6f0f29a/exec-a9d6a97f-5aa5-419b-aa12-39f595674f47.png`
- SHA-256 přesného zadání: `1d90a0561db3c9c4f65df4271524dfa4126b1ed21659d0fa563bc2ec9ac2d1cd`
- Vstup: `04_objects/zidle/foglar/P2W1-zidle.png`, SHA-256 `9e8fff30345f2ff462142dc574cc5aaf635fd210efd3bad10d0e8307ed35657e`, role `geometry-and-registration-edit-target`.
- Vstup: `04_objects/tent/foglar/P2W1-tent-02.png`, SHA-256 `80d26fec906d54017b0b0f545d6fe73db0bec876aeb68839c96f23e38c95a3e8`, role `approved-converted-timber-style`.
- Vstup: `04_objects/tent/source/tent_ink.png`, SHA-256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`, role `primary-pen-technique-only`.

### P2W1-zidle-03

- Soubor: `04_objects/zidle/foglar/P2W1-zidle-03.png`
- SHA-256: `ae13d0e3bf389e62a35fbe57e71eebac509b33fe7e1ebce43ed0f607ec33a1de`
- Původní výstup: `/Users/landrisek/.codex/generated_images/01a1fefe-4e52-78a3-8584-2103d6f0f29a/exec-b2c6cd44-f1e6-4c9a-a8d1-dcc12b393f1c.png`
- SHA-256 přesného zadání: `a886fa914b899645adb872acd413970aca456112075c203fe7bd85ab963221c8`
- Vstup: `04_objects/zidle/foglar/P2W1-zidle-02.png`, SHA-256 `e3aa28d15696ccfd3c4b4cdc3d97b3282074385491cdef228fe9893b530a7f5f`, role `new-drawing-alpha-repair-target`.
- Vstup: `04_objects/zidle/foglar/P2W1-zidle.png`, SHA-256 `9e8fff30345f2ff462142dc574cc5aaf635fd210efd3bad10d0e8307ed35657e`, role `open-air-regions-and-registration-only`.

První varianta 02 zůstává neaktivní historií: v otvoru pod opěradlem měla
v kontrolních bodech alpha 83, 63 a 70. Po opravě má varianta 03 v bodech
(700,550), (699,566), (675,558) alpha přesně 0. Vizuální kontrola na šachovnici
ověřila otvory mezi příčkami a nohami. Zůstává původní rodina židle, celý canvas,
velikost a perspektiva; drobné překreslení kontur podléhá autorskému posouzení.

Porovnání: `00_draft/storyplot/ink-style-chair-02/comparison-02.jpg`.
Nahoře je shodný diagnostický výřez obou nativních pláten, dole původní
sestava P2W1 se schváleným novým stanem. Mění se pouze vrstva židle.
Náhled připravil běžný `make render` z úplné kopie XML po publikačním guardu,
bez zápisu do živé stránky. Kontrola rámu kandidáta prošla. Efektivní rozlišení
při původním umístění je přibližně 428 PPI, výrobní cíl 600 PPI zůstává otevřený.
Varianta 03 čeká na samostatné autorské schválení a není aktivovaná v oknech.

Schválený nový stan byl před porovnáním zapojen do pěti aktivních vrstev
P2W1–P2W4/P3W2, připravené vypnuté vrstvy P4W2 a osmi živých scénových referencí.
Stránky 2–4 byly vykresleny. Rámy všech tří stránek prošly; print-check stránek
2 a 3 prošel, stránka 4 nadále hlásí existující plánovací text P4W2.
Historické snapshoty a původní PNG zůstaly zachované.
