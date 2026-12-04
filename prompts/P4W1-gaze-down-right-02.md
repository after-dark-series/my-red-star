# P4W1 — pohled zdravotnice i Petry doprava dolů

2026-11-22. Autor výslovně opravil oba pohledy: do pravého dolního rohu ke stolečku s dezinfekcí mimo výřez, nikoli doleva ke Spikeovi.

Vestavěný ImageGen, jeden samostatný edit pro každou postavu. Původní ženské PNG byly cílem úpravy; skutečný tent_ink sloužil pouze jako reference techniky pera. Danielova vrstva ani celá kompozice nebyly generačním vstupem. Mění se směr hlavy, očí a nezbytné napojení krku. Původní tělesná poloha, obě zdravotničina gesta/rukavice a celá Petřina látka s holými úchopy zůstávají. Není provedeno zrcadlení celé postavy.

## Zdravotnice — přesný odeslaný prompt

```text
Use case: precise-object-edit / identity-preserve. IMAGE 1 is the exact transparent character layer to edit; IMAGE 2 is actual tent_ink used ONLY for pen technique, not its identities, poses, hairstyles, furniture or paper tint.
ONLY CHANGE THE HEAD, FACE AND NECESSARY UPPER NECK: turn the head to the VIEWER'S RIGHT and tip it gently DOWN. Nose/face point right; both eyes look diagonally toward the BOTTOM-RIGHT CORNER OF THE WHOLE CANVAS, at the offscreen disinfection table. The target is down-right, NOT up-right, not the viewer and not left. Clearly readable right-facing three-quarter/profile view with naturally lowered gaze. Preserve the exact person's recognizable identity and hairstyle while drawing the reverse head angle, a quiet focused expression, no smile or dramatic emotion. This woman is an adult EXACTLY 18 YEARS OLD, fresh smooth young adult face, soft youthful features and ordinary young build.
Keep ALL existing body drawing below the neck, clothing, own arms/hands, contact props, scale, seating/standing height and canvas registration unchanged as closely as possible. NO horizontal mirroring of the whole object. No body rotation, pose change, repositioning, enlargement or zoom. Preserve the FULL original 1294 x 1216 canvas and empty margins; no crop or centering. Return the same ONE character layer on real TRANSPARENT ALPHA, opaque whites inside skin/clothing. No scenery, other person, table, chair, text, speech bubbles, border, paper tint or watermark. Retain source contours and hatching except the small head edit; variable hand ink contours, selective black shadows, quiet white areas and sparse directional hatching consistent with source and actual tent_ink.

This is the seated dark-haired NURSE. Keep her same dark bun and loose cheek strands, pocket shirt, rolled sleeves, belt, skirt, original seated silhouette and both COMPLETE OWN GLOVED HANDS exactly in their existing gestures: the extended glove points LEFT and the other remains near her knee toward lower right. Only her head and eyes now look DOWN-RIGHT. Do not mirror or redirect the arms, no third hand, no towel in this layer, no Petra, and do not draw the chair. Preserve the bun volume but naturally relocate its visible silhouette for the head turn. Her shoulders, collar attachment and seated body remain registered.
```

## Petra — přesný odeslaný prompt

```text
Use case: precise-object-edit / identity-preserve. IMAGE 1 is the exact transparent character layer to edit; IMAGE 2 is actual tent_ink used ONLY for pen technique, not its identities, poses, hairstyles, furniture or paper tint.
ONLY CHANGE THE HEAD, FACE AND NECESSARY UPPER NECK: turn the head to the VIEWER'S RIGHT and tip it gently DOWN. Nose/face point right; both eyes look diagonally toward the BOTTOM-RIGHT CORNER OF THE WHOLE CANVAS, at the offscreen disinfection table. The target is down-right, NOT up-right, not the viewer and not left. Clearly readable right-facing three-quarter/profile view with naturally lowered gaze. Preserve the exact person's recognizable identity and hairstyle while drawing the reverse head angle, a quiet focused expression, no smile or dramatic emotion. This woman is an adult EXACTLY 18 YEARS OLD, fresh smooth young adult face, soft youthful features and ordinary young build.
Keep ALL existing body drawing below the neck, clothing, own arms/hands, contact props, scale, seating/standing height and canvas registration unchanged as closely as possible. NO horizontal mirroring of the whole object. No body rotation, pose change, repositioning, enlargement or zoom. Preserve the FULL original 1294 x 1216 canvas and empty margins; no crop or centering. Return the same ONE character layer on real TRANSPARENT ALPHA, opaque whites inside skin/clothing. No scenery, other person, table, chair, text, speech bubbles, border, paper tint or watermark. Retain source contours and hatching except the small head edit; variable hand ink contours, selective black shadows, quiet white areas and sparse directional hatching consistent with source and actual tent_ink.

This is standing light-haired PETRA, in her same low wavy ponytail, pocket shirt, rolled sleeves, belt and cuffed shorts. Keep both complete OWN BARE ARMS/HANDS and the WHOLE FOLDED CLEAN CLOTH in her current waist-level grip exactly where they are. Her other bare arm stays down. Her legs continue naturally beyond the same lower canvas edge. Only her head/eyes turn DOWN-RIGHT toward the offscreen disinfection table. No gloves, no nurse, no furniture, no shortened legs, no new face identity. Preserve her ponytail and loose strands while naturally redrawing their head-turn attachment. Standing pose and shoulders remain registered.
```

## Výstupy a registrace

Oba výstupy se vracejí jako 1293 × 1216 RGBA, původní editované zdroje měly 1294 × 1216. Nativní soubory ani alpha se neořezávají a nepřevzorkovávají. Prázdné plátno zůstává zachované; rozdíl jednoho krajního sloupce se nepřepisuje interpolací. Původní scale 0.5896381578947368 a stránkové polohy se nemění: zdravotnice x=79.50411184210526, y=89; Petra x=79.50411184210526, y=137. Petra tedy zůstává o 48 page px níže za židlí. Původní clip=(80,89,842,806), pořadí, viditelnost a sed jsou zachované.

- `04_objects/nurse/foglar/P4W1-nurse-02.png` — SHA-256 `af6b07cb3f7153ab1cc2fc7cc72c5a4b4e90b27153a6529cae12e7f8f855e80c`.
- `04_objects/petra/foglar/P4W1-petra-02.png` — SHA-256 `3b04bbdb1ea6837d1d35484a2999e95fe734371ea0cab160e08cdd109854509c`.

Hlavní úprava je v hlavách; mimo ně zůstávají drobné generované konturové a šrafové rozdíly, nikoli pixelová identita. V sestavené stránce jsou oba nové pohledy doprava dolů a původní napojení na židli/ruce zkontrolované. Pět obrazových vrstev zůstává tent, petra-02, zidle, nezměněný Daniel 05B, nurse-02. Ostatní okna, zmrazené inventáře a původní PNG se nemění. Jde o požadovanou pracovní opravu pohledů v témže stylu; bez tiskového schválení nebo povolení dalších konverzí. Asi 509 efektivních PPI obě vrstvy; 600 PPI zůstává produkčním cílem.

Přesné vstupy, celé předchozí stránky, nativní záznam a pracovní transakce: `00_draft/storyplot/P4W1-gaze-down-right-02/`. Kontextový náhled: `exports/P4W1/P4W1-gaze-down-right-02.png`.
