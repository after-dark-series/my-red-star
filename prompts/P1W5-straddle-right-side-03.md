# P1W5 — rám mezi nohama, pád na pravý bok

Vestavěný ImageGen. Autor přijímá dynamický přednárazový směr a opravuje biomechaniku: Daniel má zůstat obkročmo nad rámem, každá noha na jiné straně kola, a padat na anatomicky pravý bok. Oba přesně18 let, plně oblečení/zdraví před dotykem země, dopad ještě neukázaný. Historická kresba s jezdcem slouží pouze k mechanice sedu, nepřebírá se stará sauna/další lidé.

## Prohlédnuté podklady v pořadí

- `03_composition/foglar/001/P1W5-02.png` — BINDING edit target: keep same dynamic pre-impact moment, own identities/full clothes, Petra after shove, tree/gravel/bicycle; correct rider-frame/legs relationship and anatomical right-side fall; SHA256 `648faef85e15cd1eedd4f1b6a4652ac4ad0d3d0f64b5182fbae8ebf80f15616b`.
- `03_composition/foglar/001/P1W1.png` — HISTORICAL RIDER MECHANICS ONLY: clothed cyclist centered astride saddle/top tube with one leg on each side; NOT the hut/other people/standing pose/view direction/old scene; SHA256 `21ad9f6cd9acce36a252b4d02762e31849d2bea311a3e98334145fddb3477c08`.
- `04_objects/tent/ink/tent_ink.png` — Actual pen TECHNIQUE ONLY, no imported characters/scenery/tint; SHA256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.

## Přesný prompt

```text
Use case: precise-object-edit. Correct the RIDER/BICYCLE POSE in the FIRST attached dynamic P1W5 proposal. Keep same two exactly18-year-old characters/own faces/hair/FULL healthy camp clothing, Petra behind-left after shove, the tree/gravel and the dynamic moment JUST BEFORE IMPACT. Daniel must STILL BE ASTRIDE HIS BICYCLE and falling onto HIS ANATOMICAL RIGHT FLANK. This is not a rider thrown completely off to the side.

CRITICAL MECHANICS — THE BIKE IS BETWEEN HIS LEGS:
Daniel's PELVIS remains CENTERED OVER THE SADDLE and the TOP TUBE. His clothed crotch straddles the top tube, with ONE THIGH/KNEE ON EACH SIDE of the bicycle frame. The TOP TUBE visibly passes BETWEEN his two upper thighs, not alongside both legs. His near ANATOMICAL RIGHT thigh is on the camera/near side of the frame; his far ANATOMICAL LEFT thigh is on the OPPOSITE side, partly hidden BEHIND the frame. Both knees naturally bent in a rider position, one foot near each corresponding pedal. The right foot may be freeing itself/reaching down while the left remains near its far pedal, but do not put BOTH feet/legs together in front of or outside the bicycle. No thigh passes through a solid tube or spokes. Keep saddle between upper thighs/under pelvis. Image2 is provided ONLY to clarify ordinary correct astride-rider mechanics, not its upright pose or old story.

ANATOMICAL RIGHT-SIDE FALL, NOT JUST SCREEN-RIGHT:
Tilt the WHOLE coupled rider+bicycle toward Daniel's OWN RIGHT SIDE, toward the NEAR FOREGROUND/gravel. His RIGHT SHOULDER, RIGHT FLANK/HIP and RIGHT forearm/knee are the LOWER side facing the ground; LEFT shoulder/left flank stay higher. Choose a slightly front/RIGHT-side three-quarter camera as needed so the viewer can read his near right thigh in front of frame and far left thigh behind it. Do NOT simply mirror the current picture or call screen-right anatomical right. The bike still generally travels toward IMAGE RIGHT; Petra stays behind/IMAGE LEFT. Both rider and bike tip together around the tire/ground line, a strong diagonal low pre-impact action. Daniel has NOT slid completely off the saddle or become a separate horizontal flying body beside the bicycle.

His OWN RIGHT arm reaches instinctively toward gravel, open right palm/soft elbow just ABOVE it, with a visible small AIR GAP. RIGHT flank low over ground, no contact/abrasion yet. His OWN LEFT hand can remain holding the far/left handlebar grip to maintain a believable rider/bike connection. Exactly TWO own arms/hands and TWO own legs/feet, all correctly connected; no extra hand, missing knee or forearm merging into handlebars. Head/face clear inside frame, startled expression/loose dark fringe from image1, no neck/waist twist. He is EXACTLY18, own soft youthful face/ordinary build, buttoned pale rolled-sleeve shirt and intact dark belted shorts/canvas shoes, no blood, torn clothes, exposed underwear or wounds.

PETRA stays in same position/wardrobe/gesture as image1: EXACTLY18, own blonde wavy low ponytail, buttoned pale rolled-sleeve shirt, intact pale belted cuffed shorts/canvas shoes. Her own LEFT pushing arm is extended in follow-through, open palm no longer touching him as he descends; other own hand near waist. Keep natural arm length and her alarm/irritation, not a malicious smile. Do not stretch her hand down to his low shoulder or add another person. Keep four correct hands total for two people.

Preserve SAME recognizable classic bicycle design, both complete coherent wheels/frame/chain/saddle/curved handlebars, now correctly positioned UNDER AND BETWEEN the rider's legs and tipping with him. A little reprojection of rider/vehicle and camera is necessary for the correct straddle; preserve identities, clothes, setting, moment and general composition rather than freezing an incorrect skeleton. Strong low diagonal near gravel, sparse cast shadow/clear gap, but NO ground impact, body already lying down, crash dust, wounds, aftermath inset or new actions. Keep full important heads/hands and readable legs inside comfortable margins. Same near-square aspect758:713 (about1.06:1), no split panels.

REFERENCE ROLES:1 sole scene/identity/wardrobe EDIT TARGET, replace its wrong both-legs-outside riding relation;2 HISTORICAL RIDER MECHANICS ONLY from oldP1W1, ignore wooden hut/other people/hair/old assignment and its LEFT-facing travel direction; do NOT import that old scene or stand the rider upright.3 actual tent_ink PEN TECHNIQUE ONLY: variable contours, selective black shadow shapes, quiet WHITE areas and sparse directional hatching, no copied people/props/tint. One coherent pen hand across people/cotton/metal/wood/gravel, no dense engraving or smooth gray volume. Complete opaque black ink on WHITE, ONE wordless natural action panel, no labels, arrows, text, bubble, caption, border, watermark or fake upscaling.
```

Vstupy před generováním zmrazené v `00_draft/storyplot/P1W5-straddle-right-side-64/frozen-inputs.json`. Obě kontaktní postavy a kolo zůstávají jedním běžným Daniel objektem, okolí zvlášť. Bez dekompozice nebo automatické aktivace.

## Výsledek a ověření

Nativní `03_composition/foglar/001/P1W5-03.png`,1293×1216RGB, SHA256 `f9d564244d0e396fc434cc26246b4c7a1079d04907eb219179bdf842f3e76f6e`. Přesná kopie vrácených bajtů/alpha, bez ořezu, převzorkování nebo retuše. Stránkový overscan2,5% skrývá generovaný obrys pod skutečným rámem; asi499effectivePPI,600PPI výrobní cíl/tiskové schválení čekají.

Horní trubka prochází mezi stehny, pánev zůstává nad sedlem, nohy jsou na opačných stranách rámu. Pravá ruka dosahuje ke štěrku, levá drží řídítka, pravý bok je níže; jde o přednárazový okamžik. Celá kontaktní skupina zachována, žádná dekompozice. Návrh beze slov, kontrola všech5 rámů a minimum300PPI prošly.

Do živého XML přibyl pouze nový snapshot a vypnutá kandidátní karta. Všech12 starších snapshotů a aktuální souběžné úpravy ostatních oken zůstaly beze změny; samostatné renderování čerstvého before/after XML je pixelově shodné. Nový PNG03 zatím není aktivovaný, všechny starší verze zůstávají historií. Náhled `exports/P1W5-straddle-right-side-64/P1W5-proposal.png`; plné doklady `00_draft/storyplot/P1W5-straddle-right-side-64/verification.json`.

## Výslovné použití — 2026-11-24

Autor „Pouzi to pro P1W5.“ schvaluje poslední03 v přesném ukázaném umístění/ořezu. Je nyní aktivní v P1W5, beze změny nativního PNG/alpha a bez nového ImageGenu. Aktivní výřez je pixelově přesně shodný s posledním schváleným náhledem; vše mimo P1W5 zachováno z čerstvé zamčené revize včetně souběžného letteringu jiných oken. Všech13 frozen snapshotů neměnných, starší01/02 neaktivní historie. Bez nových bublin nebo tiskového schválení. Doklady `00_draft/storyplot/P1W5-straddle-activation-65/activation.json`; aktuální výřez `exports/P1W5-straddle-activation-65/P1W5-active.png`.
