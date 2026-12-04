# P4W6 — oprava délky spodní levé nohy, 07

2026-11-22. Built-in ImageGen; edit s průhledným pozadím. Varianta 06 zkrátila nohu jen částečně a zůstává neaktivní meziverzí. Tento pokus opravuje stejný původní objekt 05, s explicitně celým chodidlem za nezměněnou sukní. Kandidát vyžaduje autorskou vizuální kontrolu, aktivace ani tiskové schválení se nepředpokládají.

## Přesný prompt

```text
Use case: precise-object-edit.
Asset: transparent joined comic object for P4W6. Edit image 1 on exactly its existing 1254 x 1254 canvas and registration, no recentering or scaling.

Inputs: 1 = P4W6-daniel-05.png, the EDIT TARGET. 2 = original scene crop for support height/camera only; DO NOT draw its furniture, background or other people. 3 = actual tent_ink.png, pen technique ONLY: variable hand contours, selective solid black shadows, quiet white, sparse directional hatching. 4 = accepted Daniel ink guide, short tousled dark hair with loose fringe, identity guide only.

Daniel and nurse are both exactly 18 years old, fresh smooth youthful adult faces, ordinary young builds. Preserve their faces, hair, expressions and identities. Preserve the entire nurse, her two complete arms and gloved hands, dress, original skirt outline, two shoes and their exact positions from image 1. Keep both people and the whole towel ONE joined object.

THE ONE ESSENTIAL CORRECTION IS DANIEL'S SEVERELY OVERLONG LOWER STRAIGHT LEFT LEG.
Keep his head and torso at image right, pelvis, upper bent injured right leg and nurse's knee-support glove unchanged. The upper bent leg defines the correct anatomical leg length: hip around x850/y565, knee around x710/y380, ankle around x590/y565. The lower leg must have comparable femur and shin lengths, NOT the enormous straight length in image 1.

Reconstruct the healthy lower left leg from its hip in the same pelvis: thigh roughly 230-250 canvas pixels, shin roughly 220-240 pixels, with a natural knee. It lies toward image left on the existing mattress plane. Its knee should be around x600/y630 and its ankle around x380/y650. This brings the entire lower FOOT BEHIND THE NURSE'S ORIGINAL SKIRT, hidden in the interval roughly x300-440. DO NOT DRAW ANY TOES, FOOT OR SHIN PROJECTING TO THE LEFT OF HER SKIRT. The long protruding horizontal calf and foot at the far left in image 1 must disappear into genuine transparent exterior; their old location becomes empty. Do not lengthen this leg merely to make its toes visible. Do not add fabric or widen/move the nurse to conceal it. Correct the bone proportions underneath the existing natural occlusion. The lower thigh's visible outline between towel and existing skirt must connect coherently to the hidden knee and shin. Both legs come from ONE coherent pelvis. No extra limbs or amputation, no change of pose of the bent leg, no stretching torso/pelvis.

Keep the original entire small clean towel and its hand grip, draped over the TOP of the lower lying left thigh and over fully opaque white briefs. Briefs stay safely at the waist under the towel. No clothing removal. Maintain superficial nonbleeding right-side abrasions, torso support on healthy left forearm, right arm resting across the chest, and glance toward nurse. Nurse's one glove gently supports bent right knee, other glove lays towel on thigh. All these contact points and both people's overall placement remain the same.

Output ONLY the full joined pair and towel in black ink with opaque white skin/clothes interiors, truly transparent alpha=0 exterior. Preserve transparent canvas and original nurse floor contacts. No scenery, furniture, paper tint, grey/black rectangle, checkerboard, shadow, text, frame or guides. ONLY shorten/reconstruct the overlong lower leg and restore its correct natural occlusion. In particular, NO FOOT AT ALL VISIBLE LEFT OF THE SKIRT.
```

