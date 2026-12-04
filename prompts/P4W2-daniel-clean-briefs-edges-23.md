# Daniel — sjednocení zdvojených okrajů slipů

2026-11-24. Autor navazuje na odstranění svatozáře: „Vyhlaď i ty zdvojené okraje slipů“. Target22 už nemá oddělený stín pod rukou. Vyčistit jen přebytečné paralelní/zdvojené obrysy slipů, zachovat jejich střih, krytí a všechny vlastní ruce/kontakty i celý zbytek postavy.

## Exact English prompt

```text
Precise small LOCAL INK CLEANUP of Image 1, full-length Daniel22 in white briefs. Image 2 is actual tent_ink for pen technique only, not for people, pose, clothing design, room or paper tint.

Clean ONLY the DOUBLED/REPEATED OUTLINES OF THE WHITE BRIEFS. Smooth and consolidate the extra parallel echo lines along the waistband and both leg openings into clear, tidy, continuous ink edges. At each actual fabric boundary use ONE clean main contour, not stacked, offset or doubled tracing. Keep any genuinely necessary waistband/seam definition minimal and neatly drawn; remove surplus parallel piping/duplicate strokes. Smooth small jagged or wobbly repeated segments without blurring the ink. Preserve exactly the same briefs' cut, fit, waistband height, leg-opening shape and opaque white coverage. Do not widen the openings, change the garment or reveal additional skin.

The area UNDER THE LOWER HAND IS ALREADY CLEAN: retain its quiet plain white fabric. Do not reintroduce the detached curved cast-shadow patch, halo, fuzzy aura, glow or dark crescent beneath the fingers. Do not redraw hidden clothing lines through the hands.

Keep EVERYTHING ELSE as Image 1: Daniel is exactly18years old, same smooth fresh youthful face, soft features, ordinary young build, short tousled hair/loose fringe, slightly higher leftward gaze, closed mouth, torso, pelvis, existing dry superficial right-side scrapes, stance, whole legs and BOTH COMPLETE BARE FEET/toes. Preserve both own hands, fingers, wrists, forearms and their exact contact: the hand from image-right rests gently on top of the other wrist, while the lower hand stays forward in the same position. No movement or reshaping of the hands, no extra digit or limb. Keep the opaque white briefs fully worn at waist. No other garment/body changes, new injury, people or props.

Return ONE complete isolated head-to-toes neutral black-and-white pen PNG on genuine TRANSPARENT BACKGROUND, opaque white body/briefs interiors, the same tall source-like framing/native detail. Complete hair/hands/feet inside with margin. No background, floor, shadow, text, frame, watermark or paper tint. Only tidy the duplicated briefs contours; no general redraw or restyling.
```

## Skutečný výstup

Vestavěný ImageGen vrátil nativní948×1659RGBA23, uložené beze změny bajtů a alpha jako `04_objects/daniel/foglar/P4W2-daniel-23.png`, bez ořezu, převzorkování nebo čištění průhlednosti.

Pas a nohavičkové okraje slipů mají sjednocené čisté hlavní kontury, přebytečné souběžné obrysy/lemování jsou odstraněné. Celý neprůhledný střih a krytí zůstávají. Látka pod svěšenými prsty zůstává bílá bez oddělené svatozáře, ruce v kontaktu dlaň na zápěstí, vyšší pohled a obě celé bosé nohy zůstávají vizuálně zachované. Drobné generované kontury a slabé nativní okrajové vzorky se mohou lišit; není tvrzena pixelová identita.

23 je samostatný neaktivní návrh bez render karty/živé reference;22 je neaktivní meziverze. Každý starší PNG i všechny stránky/umístění jsou nezměněné. Efektivní PPI se určí až ze skutečného umístění;600PPI výrobní cíl a tiskové schválení čekají.

[Přesný request a zdroje](../00_draft/storyplot/P4W2-daniel-briefs-edges-27/request.json), [nativní výstup](../00_draft/storyplot/P4W2-daniel-briefs-edges-27/native.json), [ověření](../00_draft/storyplot/P4W2-daniel-briefs-edges-27/verification.json).
