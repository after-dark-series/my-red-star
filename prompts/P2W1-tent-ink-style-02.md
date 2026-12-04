# Společný stan — první převod podle tent_ink

2026-11-21. Po porovnání stylů a první zkoušce Daniela autor odpověděl
„ano, zacni“. Danielova zkouška se bere jako přijatý referenční základ;
tento první převod stanu je další samostatný kandidát ke schválení.
Zatím nepřepisuje sdílenou původní vrstvu ani žádné okno.

## Přesné zadání vestavěnému ImageGenu

Use case: style-transfer.
Asset type: one registered transparent environment layer for an existing layered graphic novel.

Image 1 is the EDIT TARGET and the binding geometry/registration source: the empty tent layer P2W1-tent.png, original full canvas 1536 by 1024, landscape 3:2. Image 2, tent_ink.png, is PEN TECHNIQUE ONLY. Do not transfer its people, furniture layout, camera, outdoor landscape, frame or beige paper.

Redraw image 1 using the actual pen language of image 2: lively variable-width hand-drawn contours, a few decisive black shadow shapes under beams and furniture, broad quiet white canvas and sheet areas, selective directional hatching. Keep natural small irregularities of a pen stroke and clear hierarchy between structural contours and secondary marks. The floor planks are readable through their original seams and a few restrained wood marks, not a carpet of tiny parallel engraving lines and repeated nail decoration. The canvas walls and roof remain mostly white with only selected folds and shadow hatches. The blankets, trunk, bench and cot retain their recognizable construction while losing dense surface microtexture. No smooth gray modeling, airbrushed gradients, glossy rounded rendering, stippling, watercolor, grain, sepia or baked paper texture. Do not merely thicken every outline uniformly; preserve the variety and economy of image 2.

Geometry is locked to IMAGE 1. Keep exactly the same camera, projection, horizon, canvas boundaries, crop and normalized positions of every structural feature. Keep the roof slope and visible timber beam intersections, the doorway and its two tied curtains at left, the one low bench at left, the trunk with exactly three folded blankets at center-right, the same narrow cot with its sheet and single pillow at right, the original plank-floor seam directions, and the lantern at its original upper position. Keep the exact contours and footprints of the furniture and their relative scale. Do not make the tent taller, rotate the cot, move the entrance, widen the bench, straighten the perspective or invent a new furnishing design. These objects must align with existing independently positioned people, chair, foreground table and near canvas flap. Only change HOW they are drawn.

This is the empty shell layer with its attached fixed cot, bench, trunk, blankets and lantern. The separate working chair, preparation table and supplies, foreground canvas flap and all characters must stay absent. No new basin, jug, bottles or other props. No people, silhouettes, text, captions, labels, panel border, signature or extra views.

Preserve image 1's transparent exterior above/outside the tent roof and the open doorway. These openings remain clear alpha, without a gray field, new scenery or a painted background. Draw white interiors of canvas and furnishings as white covering paint, with genuine transparent surroundings. Preserve the whole source canvas and its registration, without recentering, margin changes or cropping.

Produce native detailed artwork at 3072 by 2048 if supported, keeping the exact 3:2 ratio and the same normalized full-canvas registration. This requests newly drawn native detail, not an enlargement or sharpening of the old image. If the returned native canvas is smaller, preserve it truthfully. The intended print target remains 600 effective PPI; do not add a resolution label, DPI mark, measurement or diagram to the artwork.

## Výsledek a kontrola

Vestavěný ImageGen, 2026-11-21. Vrácený nativní canvas je 1536 × 1024 px,
RGBA, alpha 0–254. Požadavek na 3072 × 2048 nebyl dosažen; výstup se
nezvětšoval, neořezal ani jinak nepřevzorkoval. Kopie je shodná po bajtech.

- Nový soubor: `04_objects/tent/foglar/P2W1-tent-02.png`
- SHA-256: `80d26fec906d54017b0b0f545d6fe73db0bec876aeb68839c96f23e38c95a3e8`
- Původní výstup: `/Users/landrisek/.codex/generated_images/01a1fefe-4e52-78a3-8584-2103d6f0f29a/exec-4ebf8a70-69e4-4c29-8baf-a2c3ac039291.png`
- SHA-256 přesně odeslaného zadání: `bfddb832cfafac1b787714b75f88340c834e8eccad78ceffa9c564db2cb5a865`
- Vstup: `04_objects/tent/foglar/P2W1-tent.png`, SHA-256 `015b9e537474fda79979e9fb7efecc191fe29780be591460d217fba3a2698c46`, role `edit-target-and-full-canvas-geometry`.
- Vstup: `04_objects/tent/source/tent_ink.png`, SHA-256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`, role `author-selected-pen-technique-only`.

Náhled je v `00_draft/storyplot/ink-style-tent-02/comparison-02.jpg`.
Horní řada porovnává samostatné vrstvy, dolní stejnou sestavu P2W1. K
porovnání vznikly úplné revize stránky v `cache/ink-style-tent-02/before`
a `candidate`. Publikační guard ověřil návrh proti původní celé stránce.
Oba náhledy vykreslil běžný `make render` s odděleným zdrojem a výstupem.

V kandidátním XML se mění pouze obrazový zdroj P2W1-tent a jeho hashová
metadata/nativní rozměry. Umístění, měřítko, výřez, všechny ostatní vrstvy,
scény a historické snapshoty zůstávají shodné. Živé XML není změněné.
Kontrola rámů kandidátní stránky prošla bez mezer. Měřené efektivní PPI
nové vrstvy je přibližně 428, pod výrobním cílem 600; nejde o tiskové schválení.

Vizuální kontrola: výrazně méně mikročárek na plátně a podlaze, větší bílé
plochy a černé stíny pod nábytkem. Hlavní kamera a uspořádání zůstávají
rozpoznatelně shodné. Překreslení má dílčí změny obrysů nábytku a kresby
prken, proto se netvrdí pixelově přesná geometrie. Shoda alpha půdorysu při
prahu 128 je 0,9928; tento údaj popisuje vnější průhlednost a dveřní otvor,
nikoli vnitřní geometrii nábytku. Konečné přijetí kresby a geometrie čeká
na autora. Kandidát nepřepisuje původní sdílený PNG a není aktivován v oknech.
