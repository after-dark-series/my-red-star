# P4W5 — pravá paže z viditelného ramene a původní výška

2026-11-22. Autor upozornil na příliš vysoké umístění Petry a pravou ruku působící jako vyrůstající zezadu. Výška se vrací na registraci Petry 02, měřítko se nemění. Vestavěný ImageGen opravuje pouze souvislé vedení pravé paže, s loktem z pravé strany a rukou přicházející k uchu zprava. Levá ruka s celou miskou a jedinou pinzetou zůstává. Technický diagram není umělecká předloha nebo Marker a nemá se objevit ve výstupu.

## Přesné zadání

```text
Use case: precise-object-edit.
Correct ONLY the RIGHT ARM anatomy of the transparent Petra cutout in IMAGE 1 (P4W5-petra-04.png). Preserve her current coherent left-facing profile, face, hair/ponytail, torso, waist/hips, full left arm/hand and the complete dish with its one tweezers. The current hair-tucking hand seems to originate behind her back; replace the ENTIRE near/right shoulder-to-hand chain with a visibly connected natural arm coming from her RIGHT SIDE.

Petra is an adult EXACTLY 18 YEARS OLD, smooth youthful face and ordinary young build. She faces image left toward Daniel. The viewer sees her anatomical RIGHT SIDE.
IMAGE 2 (P4W5-petra-02.png) is the original identity, size and HEIGHT baseline only, not its old supporting arm gesture.
IMAGE 3 actual tent_ink.png is pen technique ONLY: variable hand-drawn contours, selective dark shapes, quiet white, sparse hatching; do not import its people, furnishings or tint.
IMAGE 4 is ONLY A TECHNICAL ARM-PATH DIAGRAM. Do not copy any black diagram line, dots, labels, gray body/head ellipse or background into the result. Use it solely to understand the joint order and the outboard elbow.

KEY CHANGE — RIGHT HAND APPROACHES THE EAR FROM IMAGE RIGHT:
Show her own near RIGHT SHOULDER clearly at the upper-right side of her actual chest, roughly x=1020,y=490. Its rolled sleeve and upper arm extend OUTWARD TO IMAGE RIGHT to an elbow near x=1190,y=465, approximately shoulder height; it is a normal raised-side upper arm, not a sleeve behind the back.
From that same outboard RIGHT ELBOW, a clearly separate forearm bends upward-and-left to the RIGHT WRIST near x=1010,y=350 and the RIGHT FINGERS just behind her visible right ear near x=950,y=330. The approximate coordinates describe topology, not a rigid shape. Use correct natural joint proportions, a normal open elbow bend and believable foreshortening. Show all three links: SHOULDER -> visible sleeve/upper arm -> OUTBOARD ELBOW -> FOREARM -> WRIST/HAND AT EAR. The raised elbow and sleeve sit on the RIGHT OUTSIDE OF HER SILHOUETTE, not at the front-left ribs. The hand reaches the ear FROM THE RIGHT SIDE of the image. It should not look like a hand emerging from the collar, back, ponytail or opposite shoulder.
Gently tuck one strand behind that same right ear with five relaxed fingers. This is one continuous complete RIGHT arm, not a third arm, detached forearm, backwards elbow or extra sleeve. REMOVE the previous right forearm/elbow at the front-left of her ribs. Do not retain both old and new arm shapes. Reconstruct only the small shirt contour that the old misplaced arm covered.

The LEFT arm remains the other, far arm at waist level, with its own left bare palm and fingers supporting ONE WHOLE small shallow metal DISH in front of her abdomen toward image left. ONE small tweezers remains inside. Do not swap hands, raise the dish hand, put the utensil in her hair hand, or connect the dish forearm to the right sleeve. Keep existing body/profile and left-hand contacts unchanged. Two own arms and two hands total, no gloves.
Preserve her head crown position, face/hair size, eye line, torso size, waist and occupied area on the FULL 1254 x 1254 original canvas. In particular DO NOT move her UP or change her height inside this image. We will restore the original scene placement of Petra 02 with XML, at the same original scale. Her head must not rise toward Daniel's height. No recentering, crop, zoom or new camera.

Output only Petra with both complete own arms/hands, the whole dish and its single tweezers, genuine transparent alpha=0 outside and in gaps, opaque white skin/clothes interiors. The original foreground table will be rendered separately IN FRONT of her lower body; output NO table, background, floor, cot, supplies or other people. Keep ordinary shirt/belt/cuffed shorts and low light-wavy ponytail. No text, diagram marks, color, frame, paper tint, shadow box or watermark. Same source ink and actual pen target. One native square PNG, no interpolation.
```

## Nativní výstup a výšková registrace

`04_objects/petra/foglar/P4W5-petra-05.png`, 1254 × 1254 RGBA, SHA-256 `e4b7d20760031ccea2247c8200ece84d7ab9344f546f7a06f587c63c326fc85c`. Původní výstup: `/Users/landrisek/.codex/generated_images/01a20287-1cd0-7c92-86c2-31b1d4cb0c1a/exec-739733ba-8487-49b3-b56d-0a4ec44918d4.png`. Nativní byty i alpha zachované. Stejné měřítko 0.4253588516746411; původní x=323.0622009569378, y=1888.963157894737. Temeno 02 a 05 je shodně na stránkovém y=1936.6033492822967. Proti 04 se obnovuje asi 99 px dolů. Technický diagram je pouze vodítko cesty paže a není součástí výstupu. Původní stolek, Daniel a zdravotnice jsou beze změny; levá ruka drží celou misku s jedinou pinzetou.
