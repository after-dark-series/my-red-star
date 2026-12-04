# P4W4 — Daniel cítí stud a dívá se na Petru

2026-11-22. Autorský pokyn: „Daniel ma cítit stud ale ne sklopený pohled“. Vestavěný ImageGen; cílená úprava tváře aktivního Daniela 05. Nová varianta je nejprve kandidát k obrazové kontrole.

## Přesné zadání

```text
Use case: precise-object-edit.
Asset type: registered transparent character layer for comic panel P4W4.
Primary request: change ONLY Daniel's facial expression to clear, quiet embarrassment/shame while keeping his head upright and his eyes looking straight ahead toward Petra.

Input 1 is the EDIT TARGET, P4W4-daniel-05.png, native full transparent canvas 1293 x 1216. This is the authoritative identity, pose, anatomy, intact opaque white briefs, injuries, hands, feet and basin. Input 2, tent_ink.png, is pen-technique reference ONLY: variable hand-drawn contours, selective black shadow shapes, quiet whites and sparse directional hatching. Do not borrow its people, downturned heads, hair or composition. Input 3, daniel-ink-style-study-01.png, is the accepted hair/identity guide ONLY; do not borrow its smile, clothes or pose.

LOCAL FACIAL EDIT: Daniel is an adult EXACTLY 18 YEARS OLD, with the same smooth fresh youthful face and short tousled dark hair with loose irregular fringe. He feels self-conscious and embarrassed in front of Petra but deliberately keeps looking at her. Remove the current small confident smile. Give him closed, lightly pressed lips with a slight restrained uneven tension, subtle tension in the eyebrows with their inner ends a little lifted, and faint sparse monochrome blush hatching on the cheeks. The overall expression should read as embarrassed and vulnerable, still composed and attentive. No crying, despair, angry scowl, pain grimace, broad smile or theatrical caricature.
GAZE IS ESSENTIAL: preserve the original upright head angle and height, nearly horizontal chin, open visible eyes and forward eye contact. His eyes look ahead, slightly to image right toward Petra's face at his own eye level. NO lowered pupils, NO downcast eyes, NO bowed head, NO chin tuck, NO looking at the basin, towel or floor. Keep face identity and hair silhouette unchanged. Only brows, eyelids/pupils as needed to retain the forward gaze, cheeks and mouth may change, approximately inside x=790..900, y=105..200 in the input canvas.

Everything else must stay registered exactly: same full 1293 x 1216 canvas and margins, body size and location, upright coherent torso/pelvis/legs, all original superficial non-bloody right-side abrasions, both complete own arms/hands, the EMPTY relaxed right hand and supporting left hand, intact opaque WHITE BRIEFS at the waist, both bare feet, original basin rim and water. No towel, no extra fingers or figures, no furniture, no background, no text. Do not redraw or reinterpret the body, briefs, basin or hair. No cropping, recentering, scale change, camera change or rotation.
Preserve genuine transparency around the complete silhouette and in gaps, opaque white subject interiors and black pen lines. Return one complete registered transparent PNG layer, not a head crop or comparison.
```

## Vstupy v pořadí

- `04_objects/daniel/foglar/P4W4-daniel-05.png`: editovaný obraz a původní identita/póza.
- `04_objects/tent/ink/tent_ink.png`: skutečný autorem vybraný cíl techniky pera.
- `04_objects/daniel/foglar/daniel-ink-style-study-01.png`: přijatý průvodce vlasy a mladou podobou; jeho úsměv se nepřebírá.

Nativní záznam, kontrola a kontextový náhled budou v `00_draft/storyplot/P4W4-daniel-embarrassed-forward-09/`.

## Nativní výstup a kontrola

`04_objects/daniel/foglar/P4W4-daniel-06.png`, RGBA 1294 × 1216 px, SHA-256 `3720d2de4afd4374fadb545352f60d2e343cbc50681c50a41664aec601ac7b37`. Původní soubor: `/Users/landrisek/.codex/generated_images/01a20287-1cd0-7c92-86c2-31b1d4cb0c1a/exec-1b70ec6c-20b6-459e-a7b1-43ac7ce3122b.png`. Nativní byty a alpha jsou beze změny; žádné převzorkování ani ořez. Mimo záměrně změněnou tvář zůstávají malé generační rozdíly kontur; nejde o pixelově totožné tělo.

Registrace na původní postavu v neměněném měřítku: tx=-1, ty=-6 nativních px. Stránkové umístění x=908.452302631579, y=864.2828947368421, scale=0.5896381578947368. Přibližně 509 efektivních PPI. Cíl 600 PPI a tiskové schválení čekají.

Všechny tři skutečné vstupy a jejich hashe uvádí `00_draft/storyplot/P4W4-daniel-embarrassed-forward-09/creation.json`. Porovnání tváře: `00_draft/storyplot/P4W4-daniel-embarrassed-forward-09/face-comparison.png`. Návrh v kontextu: `exports/P4W4/P4W4-embarrassed-forward-06.png`.

Kandidát je připravený jako vypnutá vrstva `P4W4-daniel-06`; schválený Daniel 05 zůstává aktivní. Živý popis již obsahuje autorovo upřesnění studu a přímého pohledu. Původní přílohy, schválení a zmrazené snapshoty zůstávají zachované.
