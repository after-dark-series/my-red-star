# P5W2 — samostatná zdravotnice s volnou rukou na koleni,09

2026-11-23. Vestavěný ImageGen, editace/extrakce a nová póza. Autor výslovně použil samostatného Daniela17 v P5W2 a požádal potom samostatnou zdravotnici s volně položenou rukou na zdviženém koleni. Celá zdravotnice včetně obou vlastních rukavic je samostatný objekt, bez jakéhokoli Danielova těla. Nová09 je vypnutá k posouzení.

## Přesný prompt

```text
Use case: precise-object-edit / independent character extraction and repose.
Asset type: ONE separate transparent nurse layer for current P5W2.

Input image 1: NURSE IDENTITY AND WARDROBE reference, the previous joined15 drawing. Use only the adult nurse's own dark hair bun, light rolled-sleeve two-pocket shirt, belt, long plain skirt, low shoes, two gloves and three-quarter BACK view. Do not include Daniel or the towel from image 1.
Input image 2: REGISTERED FITTING CONTEXT ONLY. It shows the newly active independent Daniel17 on the original cot, with his raised right knee. It is mapped to the requested 1536 x 1024 output coordinates. Keep all of that patient, towel, cot and foreground Petra OUT of the output; use only the patient's exact knee position and floor perspective for fitting the nurse.
Input image 3: actual tent_ink pen technique ONLY: variable hand contours, selective black shadow shapes, quiet white areas and sparse directional hatching. Do not copy its people, hairstyles, furniture, arrangement or paper.

Primary request: depict ONLY the SAME nurse, an adult EXACTLY 18 YEARS OLD with fresh smooth youthful adult features and an ordinary young build, standing at the near edge of the cot, to IMAGE LEFT of Daniel's raised knee, seen three-quarter from behind and facing right. She leans forward only slightly with her head lowered gently toward the knee.
Her nearer own RIGHT gloved hand rests LOOSELY and LIGHTLY on the TOP of his raised anatomical RIGHT knee. Relaxed palm and gently draped fingers, a reassuring resting contact with no gripping, pressing, lifting or straightening his leg. In image 2 the top of that knee is approximately x575/y345. Position the underside of the whole relaxed glove at that actual sloping knee surface so it will contact it naturally when composited.
Her OTHER complete own LEFT arm hangs naturally relaxed beside the front/side of her own skirt, with its empty whole glove visible. She holds no tweezers, tool, towel or other prop. She does not touch or adjust the towel. Exactly TWO own coherent complete arms, TWO gloves and all their own fingers, naturally connected through the correct shoulders, sleeves, elbows and wrists.

Fitting: place the nurse's main torso and skirt somewhat LEFT of the old image1 position so the raised knee remains visible beside her, rather than hidden behind her chest. On this1536canvas a useful guide is head around x500/y100, torso mostly x290–520, both shoes around x260–510/y970–1010, and the resting right glove at x575/y345. Preserve her original comparable standing height and floor depth; no enlargement of the nurse relative to the patient. Both whole shoes stand on the same foreground floor beside the cot, not in the basin or on the chair. Keep the registered target hand/knee contact exact; do not add or reposition a patient to meet her glove.

Ownership: output the WHOLE NURSE as one independent object, including BOTH own whole arms/hands/gloves and BOTH shoes. At the knee contact output her GLOVE ONLY: no patch of Daniel's skin, knee, thigh, leg, towel or body outline. All those patient parts already belong to his separate unchanged PNG. This explicit independent nurse layer is requested even at the contact.
Output ONE full1536 x1024 landscape RGBA PNG on a genuinely transparent background, same coordinate canvas as image2. Opaque white face/clothing/glove interiors and black ink, transparent exterior and all empty arm/leg gaps. No other person or patient silhouette, no fabric prop, medical instrument, cot, furniture, floor, basin, foreground Petra, shadow, paper tint, gray halo, translucent rectangle, checkerboard, guide, lettering, frame, crop or recentering.
```

## Vstupy a registrace

1. `04_objects/daniel/foglar/P5W2-daniel-15.png` — pouze původní zdravotnice: identita, oblečení, zadní tříčtvrteční postavení. Nerozdělený originál zůstává vypnutou historií.
2. `00_draft/storyplot/P5W2-daniel17-nurse-knee-22/nurse-registered-context.png` — odvozený registrační náhled projektového rendereru s novým Danielem17 v souřadnicích původního1536×1024 plátna. Referenční převzorkování není produkční kresba.
3. `04_objects/tent/ink/tent_ink.png` — jen skutečná technika pera.

Výstup `04_objects/nurse/foglar/P5W2-nurse-09.png`, nativní1536×1024 RGBA, bytes/alpha zachované. Pouze XML registrace: x1141.9019138755983, y259.19425837320583, scale0.29; stejné clip/pořadí před Petrou a stolkem. Oproti prvnímu návrhu y+7 stránkových pixelů usadilo celou volnou dlaň na horní plochu kolene bez změny PNG. Druhá vlastní ruka visí prázdná, bez pinzety nebo ručníku. Asi1034 efektivníchPPI; produkční tiskové schválení zůstává otevřené. Přesné hashe, nativní grid, plné XML, kontakt a kontroly: `00_draft/storyplot/P5W2-daniel17-nurse-knee-22/nurse-creation.json`. Náhled `exports/P5W2-daniel17-nurse-knee-22/P5W2-nurse09-proposal.png`; zvětšený detail kontaktu je pouze kontrolní náhled.
