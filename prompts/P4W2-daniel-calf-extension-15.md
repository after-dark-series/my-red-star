# P4W2 — pokračování bérců pro srovnání kolen

2026-11-24. Autor chce Daniela výš, koleny na úrovni Petry, a menší měřítko. Při zmenšení současného12B o15% a vyzvednutí temene ze140na120px vychází poraněné pravé koleno přibližně na723px, Petřino přibližně také723px. Zdroj12B však končí pod koleny: jeho spodní ořez by ležel asi778px uvnitř panelu končícího806px. Proto je nutné zachovat kresbu a doplnit jen chybějící spodní pokračování nohou. Nová kresba je návrh k posouzení, bez aktivace před schválením.

## Exact built-in ImageGen prompt

```text
Use case: precise-object-edit, comic character layer, canvas extension only.

INPUTS:
Image 1 is the EDIT TARGET: the existing isolated Daniel12B character on transparency. It is the exact existing drawing to preserve. His two legs are cut off at the bottom of the square source canvas just below his knees.
Image 2 is the actual tent_ink reference, PEN TECHNIQUE ONLY for the small newly drawn lower-leg continuation: variable hand-drawn contours, selected black shadows, quiet white areas and restrained directional hatching. Do not borrow its people, interior, poses, clothing or paper tint.

ONE PRECISE EDIT:
Extend the source canvas DOWNWARD and continue BOTH existing lower legs naturally for another 180–256 source pixels below the current bottom cut. We need more of the two upper calves/shins below the knees so the same character can be placed higher and smaller without showing a hard raster cutoff inside a comic panel. The lower legs continue the existing stance, anatomy, widths, ink contours, surface tone and restrained hatching. Their two knees stay in precisely the same pose and relationship. No new injury, clothing or props on the added leg sections. Feet may remain outside the extended lower crop. Leave useful transparent margin below and beside the extended drawing.

PRESERVE EVERYTHING ALREADY PRESENT:
Daniel is exactly 18 years old: same fresh smooth youthful face, soft features and ordinary young build. Keep the exact own short tousled dark hair with its loose fringe, face, downward-left gaze, closed mouth, head angle, shoulders, torso, pelvis, both upper legs and knees. His existing own RIGHT hand remains across the front of his pelvis in the identical covering pose, with the same fingers and forearm; the other own hand remains separate beside his thigh. Keep the complete coverage and framing of the original, no intimate reveal or new explicit detail. Keep all existing dry non-bleeding superficial right-side abrasions unchanged. This is a neutral medical-story illustration, with no erotic posing. Do not regenerate, beautify, enlarge, shrink, shift or re-pose the already existing body. Do not add briefs, a towel, footwear, bandages or a second navel. No other people.

REGISTRATION AND OUTPUT:
The existing 1024-by-1024 drawing should occupy the unchanged upper part of a taller transparent canvas, ideally 1024 by 1280 pixels. Extend the canvas below, not around or above. Preserve the existing drawing at its original relative size and coordinates as closely as possible. Do not crop the hair, either hand, any existing limb or the new lower-leg extension. Return ONE complete isolated whole character PNG with real transparency, black ink, neutral white opaque body interiors and the same line drawing. No background, floor, tent, shadows on a ground plane, paper color, frame, text, arrows or watermark. The new lower-leg drawing is part of the same single whole character, not separate floating pieces.
```

## Skutečný výsledek

Vestavěný ImageGen výstup odmítl jako `moderation_blocked`, kategorie `sexual`, ve fázi output; request ID `66eecd16-3bfd-4e79-bff6-946d0e18e96b`. Nevznikl žádný PNG15, nová vrstva, katalogový obrázek ani generační snapshot. Následný obcházející pokus neproběhl. Přesný prompt výše a původní vstupní hashy zůstávají evidencí neúspěšného doplnění, nikoli existující kresby.

Na původním12B je aktivní požadované pracovní srovnání kolen: zmenšení oproti poslední verzi o15%, temeno o20px výš, uniformscale0.649457058242843/x1213.6510612043437/y112.85597235932873. Odřené pravé koleno je přibližně v y722.7, Petřino pravé koleno v y722.9. Původní PNG a alpha jsou beze změny. Všechny další vrstvy, aktuální bublina, ostatní okna a frozen snapshoty jsou beze změny.

Toto pracovní umístění má přiznaný viditelný spodní ořez: zdroj končí na stránce v y777.9, asi28px nad spodním vnitřním okrajem806. Delší legitimní zdroj bérců je stále potřeba pro dokončení. Samotné technické kontroly pozadí pod rámem, minima a XML tento vizuální nedostatek neposuzují. Vzorkování současné mřížky asi462PPI je horní odhad s neznámou předchozí historií;600PPI a tiskové schválení zůstávají otevřené.

[Vstupy](../00_draft/storyplot/P4W2-daniel-knee-alignment-18/request.json), [odmítnutí ImageGenu](../00_draft/storyplot/P4W2-daniel-knee-alignment-18/imagegen-failure.json), [pracovní změna](../00_draft/storyplot/P4W2-daniel-knee-alignment-18/change.json), [aktuální náhled](../exports/P4W2-daniel-knee-alignment-18/P4W2-active.png).
