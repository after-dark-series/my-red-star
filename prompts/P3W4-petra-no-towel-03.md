# P3W4 — Petra bez ručníku

2026-11-23. Autor požádal, aby Petra v P3W4 byla bez ručníku. Zdroj je aktivní společná figurální vrstva P3W4-daniel-02. Nová03 zachovává všechny tři postavy jako jeden běžný Daniel objekt; odstraňuje pouze Petřinu složenou látku a přirozeně uvolňuje její vlastní holé ruce před pasem. Původní zdravotnické úchopy tmavých kraťasů, bílé slipy, pózy, kulisa a židle se nemění. Nová kresba se připraví jako vypnutý kandidát k posouzení.

Cíl: `04_objects/daniel/foglar/P3W4-daniel-03.png`.

## Přesný prompt vestavěnému ImageGenu

```text
Use case: precise-object-edit. Edit the FIRST attached transparent comic character layer with ONE local correction: REMOVE the entire folded white towel/clean cloth from standing Petra's hands at IMAGE LEFT.

Daniel, Petra and the nurse are all EXACTLY18 YEARS OLD, young adults with smooth fresh faces, soft youthful features and ordinary young builds. This is an ordinary nonsexual medical-care scene.

Preserve the first image's exact full-canvas composition, mutual placement, scale, crops, identities, clothing, expressions and ink drawing. Petra keeps her original standing pose behind the seated nurse, same low light-blonde ponytail, focused downward gaze, rolled-sleeve two-pocket shirt, belt and cuffed shorts. Remove ONLY the folded towel that her two bare hands currently cradle at her waist. Her two own bare hands are now EMPTY and relaxed together before her waist: one hand resting lightly across the other with natural fingers and wrists. Retain her upper-arm/elbow positions as closely as possible. No towel/cloth fragments, replacement object or new action. Reconstruct only the small shirt/belt/hand areas formerly hidden by that towel.

Daniel at image right must stay unchanged, looking down with uncertainty, own short tousled dark hair, same superficial right-side abrasions, original ordinary young torso, own right arm lowered and own LEFT palm at the exact far-right cot-support position. His original opaque white briefs stay AT THE WAIST with intact covering front/back; keep the existing small outer-side cloth tears only, with no new exposed body or genital detail. His original unbuttoned dark shorts stay ONLY on the UPPER THIGHS, not moved lower or removed.

The seated nurse and her two own complete forearms/gloves MUST remain unchanged. Both original gloved hands still hold ONLY the same two waist sides of Daniel's DARK SHORTS, keeping every original glove/fabric/body contact. No hand touches or lowers the white briefs. Keep her original seated pose, bun, face, gaze, shirt, belt and long skirt. Do not split or crop these contacting people.

The second attached actual tent_ink is pen technique only: variable hand-drawn contours, selected black shadows, quiet opaque white skin/fabric areas and sparse directional hatching. Do not import its people, furniture, poses or paper. The third accepted Daniel guide is hair/ink continuity only, not a replacement pose or outfit; keep source Daniel identity.

Output ONE ordinary joined transparent object containing ALL THREE original figures, every own hand/glove and all existing shorts/briefs contacts, but NO held towel/clean cloth at Petra. Preserve original1294x1216 full canvas, no zoom, recentering, rearrangement or extra limbs. Tent, cot, mattress, chair, floor, basin and other furniture remain ABSENT; the original complete support palm stays in place for the separate cot. True alpha0 outside and in real gaps, opaque white figure/garment interiors. Black/white ink only, no colored background, paper, glow, text, frame or new shadows. Change only Petra's towel and the small hand/garment area it concealed; keep everything else as in the first image.
```

## Nativní výsledek a návrh ve vrstvách

Vestavěný ImageGen vrátil `04_objects/daniel/foglar/P3W4-daniel-03.png`,
1293 × 1216 RGBA, SHA256
`66b42a9ca3fb237587fa402eef61a22c80471c5ef5a406b126dcc4bd82c007eb`.
Nativní bytes/alpha0–255 jsou zachované beze změny. Petra nemá v rukou žádnou
látku a vlastní holé ruce drží volně přes sebe před pasem. Všechny tři postavy
a jejich oděvní kontakty zůstávají jeden běžný objekt. Nové generativní obrysy,
drobné proporce a rukavice nejsou pixelově totožné se zdrojem02.

V P3W4 je nová karta `P3W4-petra-no-towel-03` vypnutá k vlastnímu posouzení.
Původní aktivní02, prostředí, židle, jejich transformy, ostatní okna a frozen
inventury jsou nezměněné. Všechny živé obrazové pixely zůstaly přesně stejné.
Náhled zapíná03 a vypíná02 jen v kontrolním XML. Původní x/y/clip a pořadí
jsou zachované; uniformní scale0.5896381578947368 dorovnává rozdíl jediného
nativního pixelu šířky. Žádné uložené PNG není převzorkováno. Publikační
guard, rámování a vzorkování staged náhledu prošly. Asi509 efektivních PPI;
cíl600 PPI a tiskové schválení čekají.

Náhled: `exports/P3W4-petra-no-towel-03/candidate-panel.png`.
Reference, hashe, původní XML/katalog, nativní záznam a návrhová transakce:
`00_draft/storyplot/P3W4-petra-no-towel-03/`.

## Aktivace schválené03

2026-11-23 — Autor „Pouzi“: společná figurální03 je aktivní v P3W4 v přesně
posouzeném umístění, měřítku, ořezu a pořadí.02 zůstává zachovaná vypnutá.
Živý scene a katalog jsou synchronizované s03. Petra má prázdné holé ruce
před pasem; všechny tři postavy zůstávají společně v jednom Daniel objektu.
PNG bytes/alpha, prostředí, židle, ostatní okna a frozen inventury se nemění.
Aktivní obraz přesně odpovídá schválenému náhledu; všechny pixely mimo P3W4
jsou nezměněné. Aktivace nezahrnuje schválení výrobního tisku.
Záznam: `00_draft/storyplot/P3W4-petra-no-towel-03/activation.json`.
Náhled: `exports/P3W4-petra-no-towel-03/P3W4-active.png`.

