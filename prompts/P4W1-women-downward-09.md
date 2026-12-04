# P4W1 — Petra a zdravotnice hledí více dolů k Danielovi

2026-11-23. Přímý autorský pokyn: „Petra a nurse se divaji vic dolu na Daniela“.
Vestavěný ImageGen, dvě nezávislé úpravy stávajících vrstev. Zachovat celé
vlastní postavy a jejich kontakty; mění se pouze hlava, brada a směr očí.
Daniel09, stan, židle a skutečně vysazená bublina zůstávají beze změny.
Nové kresby připravit jako vypnuté kandidáty pro posouzení.

## Petra09 — přesný prompt

```text
Use case: precise-object-edit. Asset: registered transparent character layer for comic P4W1.

Image1 is the EDIT TARGET: approved standing Petra08. Image2 is actual tent_ink, PEN TECHNIQUE ONLY. It supplies variable hand-drawn contours, selected black shadow shapes, quiet white areas and sparse directional hatching; do not import its people, poses, furniture or paper tint.

Petra is EXACTLY18 YEARS OLD, a young adult with smooth fresh face, soft youthful features and ordinary young build. Preserve her own exact identity and light wavy low ponytail.

CHANGE ONLY HEAD PITCH AND EYE DIRECTION. She already faces image right. Lower her chin naturally about15–20 degrees, and place BOTH pupils clearly down and to image right, toward Daniel's lowered upper-body position in the right foreground of the scene. Her attention must visibly slope downward, instead of the current almost horizontal/slightly upward gaze. Calm ordinary attentive expression and gently closed lips. Keep the same three-quarter right yaw, same head size, crown position and neck/shoulder attachment; make only the small coherent head/neck adjustment needed to lower her gaze. No exaggerated bow or emotion.

LOCK everything below the collar: same standing torso, shirt and rolled sleeves, belt, intact cuffed shorts, own complete arms and bare hands, leg placement and lower crop. Her own LEFT hand holds the SAME ONE WHOLE EMPTY TORN DARK SHORTS at her waist, including waistband, both empty torn leg openings and every finger/fabric contact. Her own RIGHT arm hangs relaxed down. No towel, new gesture or new object. Do not redraw or rearrange her body/held garment.

Return ONLY this same independent Petra object and whole held shorts. Preserve the FULL original1024x1536 canvas, absolute body registration and scale, all original empty margins and lower-leg crop. No recentering, zoom, enlargement, added feet or perspective change. True transparent alpha0 exterior and gaps; opaque white figure/clothing interiors and black ink. No other person, Daniel, nurse, furniture, chair, floor, tent, paper, gray background, glow, shadow, text, speech balloon or frame. Output native detailed PNG without resampling. Only the lowered head/eyes should change visibly.
```

## Zdravotnice07 — přesný prompt

```text
Use case: precise-object-edit. Asset: registered transparent character layer for comic P4W1.

Image1 is the EDIT TARGET: approved seated nurse06. Image2 is actual tent_ink, PEN TECHNIQUE ONLY. It supplies variable hand-drawn contours, selected black shadow shapes, quiet white areas and sparse directional hatching; do not import its people, poses, furniture or paper tint.

The nurse is EXACTLY18 YEARS OLD, a young adult with smooth fresh face, soft youthful features and ordinary young build. Preserve her own exact face identity, dark wavy bun and loose face strands.

CHANGE ONLY HEAD PITCH AND EYE DIRECTION. She currently raises her face toward the upper right. Clearly lower the chin about20 degrees from that source pose, and make BOTH eyes look down and to image right, toward Daniel's lowered upper-body position in the right foreground. Her gaze must descend rather than look up into empty space. Keep a calm attentive practical expression and gently closed lips. Same three-quarter right yaw, same head size/crown anchor and neck/shoulder attachment; only a small coherent head/neck adjustment. Do not bend the torso or tip her whole seated figure.

LOCK everything below the collar: original seated torso, shoulders, pelvis, lap and knees; rolled-sleeve two-pocket shirt, belt and long skirt. Keep EXACTLY TWO complete own connected arms and BOTH entire GLOVED HANDS resting in the SAME relaxed overlap on her own lap, with the same fingers and contacts. No pointing, reaching, tool or treatment gesture. The original supporting chair is separate and must remain absent from this PNG.

Return ONLY this same independent seated nurse, all own limbs/gloves and skirt. Preserve the FULL original1294x1216 canvas, exact absolute body registration and scale, large original transparent top/right margins, seat support and lower crop. No recentering, zoom, enlargement, stretching or figure relocation. True transparent alpha0 exterior and gaps; opaque white figure/clothing interiors and black ink. No other person, Daniel, Petra, chair, cot, tent, floor, paper, gray background, glow, shadow, text, speech balloon or frame. Output native detailed PNG without resampling. Only the lowered head/eyes should change visibly.
```

Přesné hashe vstupů, nativní návraty, registrace, kontrolní sestavení a stav
posouzení: `00_draft/storyplot/P4W1-women-downward-09/`.

## Nativní výsledky a schválené použití

Vestavěný ImageGen vytvořil Petru09 (1024×1536 RGBA) a zdravotnici07
(1293×1216 RGBA). PNG bytes i alpha jsou zkopírované beze změny. Petra
zachovává scale0.47/x−20/y143; nurse scale0.5896381578947368/y89,
x79.79893092105263 kompenzuje pouze rozdíl jednoho nativního pixelu šířky.
Drobné generované kontury se liší; nejde o pixelovou totožnost.

Autor předložený společný náhled schválil pokynem „pouzi“2026-11-23. Obě
nové vrstvy jsou aktivní,08/06 vypnuté. Během přípravy byl souběžně nezávisle
schválen Daniel10; náhled i aktivace přebírají tento aktuální výběr beze změny.
Kresby všech ostatních postav/nábytku, TTF lettering a frozen snapshoty se nemění.
[Native/hashes](../00_draft/storyplot/P4W1-women-downward-09/native.json),
[aktivace](../00_draft/storyplot/P4W1-women-downward-09/activation.json).
600PPI pro veškerou výrobní kresbu a tiskové schválení zůstávají otevřené.
