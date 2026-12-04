# Daniel — ruka vpravo v obraze na zápěstí druhé ruky

2026-11-24. Autor: „A tu ruku co je vpravo položit na zápěstí levé“. Strany se vztahují k obrazu: jeho anatomická levá ruka nyní visící vpravo se má zlehka položit na zápěstí předsunuté anatomické pravé ruky. Základ20, krycí předsunutá ruka zůstává na místě. Samostatný neaktivní návrh, bez změny stránky.

## Exact English prompt

```text
Precise LOCAL POSE EDIT of Image 1, full-length Daniel20 in opaque white briefs. Image 2 is actual tent_ink for PEN TECHNIQUE ONLY, never a source for people, pose, clothes, room or paper color.

Make ONE change to the hands:
Take the hand CURRENTLY HANGING DOWN ON THE RIGHT SIDE OF THE PICTURE, beside the thigh. This is Daniel's own anatomical LEFT hand. Bend that own left elbow naturally and bring its forearm inward across his lower abdomen. Gently REST THIS LEFT PALM ON TOP OF THE OTHER WRIST: the wrist of the existing forward-held anatomical RIGHT hand near the center/image-left. His left fingers drape loosely over the right wrist, with a relaxed separate thumb. This is one hand resting lightly across the other wrist, NOT a tight wrist grip, palm-to-palm clasp or interlaced fingers.

KEEP THE EXISTING FORWARD-HELD RIGHT HAND IN ITS CURRENT POSITION AND ORIENTATION. It remains loosely hanging in front of him, screening his clothed front from this camera, separated in depth from his briefs/body. Preserve its relaxed fingers, wrist and forward forearm, and the small detached shadow indicating air in front of the fabric. The only new contact is his own LEFT PALM touching his own RIGHT WRIST. Neither hand presses on his briefs or body. Adapt the moving left forearm/elbow naturally, retaining its connection to the same left shoulder. Remove the former hanging left hand from beside the thigh: exactly TWO complete own arms and TWO hands total, each with four fingers and a thumb, no duplicated or disconnected limb. All wrist/hand contacts must be clearly readable.

EVERYTHING ELSE stays as Image 1: Daniel is exactly18years old, same fresh smooth youthful face, soft features and ordinary young build; same short tousled dark hair with a loose fringe, slightly higher leftward gaze, closed mouth and reserved expression. Same shoulders, torso, pelvis, intact OPAQUE WHITE BRIEFS fully worn at waist, waistband and leg openings, existing dry superficial right-side scrapes, stance, both whole legs and BOTH COMPLETE BARE FEET/all toes. Keep source proportions and all clothing. No general restyling or redesign, no new injuries, props, gloves or other people.

Return ONE complete isolated head-to-toes neutral black-and-white pen PNG on genuine TRANSPARENT BACKGROUND with opaque white body/briefs interiors. Same tall portrait framing/source-like native detail, complete hair, both hands and both feet inside with margin. No background, floor, ground shadow, frame, text, watermark, paper tint, shoes or socks. Only the requested own left-hand-on-own-right-wrist adjustment.
```

## Skutečný výstup

Vestavěný ImageGen po prvním odmítnutém výstupu vrátil na jediný přesně nezměněný opakovaný request úspěšnou21. Zdroj, prompt i filtry zůstaly stejné; jednotlivé výsledky pokusů jsou zaznamenané samostatně v `attempt-01.json` a `attempt-02.json`.

Nativní948×1659RGBA je uložené beze změny bajtů a alpha jako `04_objects/daniel/foglar/P4W2-daniel-21.png`, bez ořezu, převzorkování nebo čištění okraje. Ruka původně vpravo v obraze (anatomická levá) zlehka spočívá přes horní plochu zápěstí vlastní předsunuté pravé ruky. Jsou čitelné právě dvě vlastní souvislé paže a dvě ruce; původní visící ruka u stehna není zdvojená. Předsunutá krycí ruka, její volné prsty a stín, mírně vyšší pohled, neprůhledné bílé slipy a obě celé bosé nohy zůstávají vizuálně zachované.

21 je samostatný neaktivní návrh bez render karty a živé scénové reference.20 i každý předchozí PNG, stránka a umístění zůstávají nezměněné. Drobné generované kontury a slabé nativní vnější/okrajové vzorky zůstávají, není tvrzena pixelová identita. Efektivní PPI závisí na budoucím umístění;600PPI a tiskové schválení čekají.

[Přesný request a zdroje](../00_draft/storyplot/P4W2-daniel-hands-wrist-25/request.json), [nativní záznam](../00_draft/storyplot/P4W2-daniel-hands-wrist-25/native.json), [ověření](../00_draft/storyplot/P4W2-daniel-hands-wrist-25/verification.json).
