# Daniel — boční pohled se zády a jedním prsním svalem

2026-11-24. Vestavěný ImageGen, editace varianty02. Autor: „Natočit víc z profilu tak aby byli videt záda ale i jeden prsní sval“. Nová samostatná varianta04 je neaktivní a neumístěná; předchozí02 i živé stránky zůstávají beze změny.

## Skutečné vstupy

- `04_objects/daniel/foglar/daniel-tent-ink3-pose-02.png` — Edit target: full-body Daniel02, identity, white briefs fully worn, hands, bruising and injuries; change viewing angle only. SHA-256 `999d9f0fd1f746b0bfac03910b9f62007788637e1bb98245d4e9cddd6d80bf45`.
- `04_objects/tent/ink/tent_ink.png` — Actual pen technique only: variable hand contours, selective black shapes, quiet whites and sparse directional hatching; no people, scenery, pose or paper tint. SHA-256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.
- `04_objects/daniel/foglar/daniel-ink-style-study-01.png` — Approved Daniel hair/face/ordinary youthful build guide only; do not transfer the frontal pose or shorts. SHA-256 `0854291cc75c572b7f7d737f7a0ad7cb3c7264c04fde7c0c06a00a9cba49113e`.

## Přesný prompt

```text
Use case: identity-preserve, comic character pose edit.
Input 1 is the edit target: the existing standalone full-body Daniel02. Input 2 is the actual hand-ink technique reference ONLY: variable hand-drawn contours, selective solid black shadow shapes, quiet white areas and sparse directional hatching. Input 3 is Daniel's approved own hair and youthful face/build guide only; do not copy its frontal pose or shorts.
Make one revised standalone Daniel. Daniel is an adult exactly 18 years old, with a smooth youthful adult face, soft features, an ordinary slim young build, and his own short tousled dark hair with a loose fringe, not repeated tight curls.
Requested change: rotate the view from the rear three-quarter view of input 1 toward his ANATOMICAL RIGHT SIDE PROFILE, still facing image right, so we can see both his back and ONE near-side pectoral muscle. The important result is a natural SIDE-dominant three-quarter view: the back contour, a small visible back/shoulder-blade plane and injured right flank remain readable, while the near right pectoral with its chest contour is visibly revealed toward the image-right front of the torso. The far pectoral stays hidden. A small natural turn of shoulders relative to the hips is fine; keep the shoulder girdle, rib cage, waist and pelvis coherent, not a broad rear view with an impossible chest pasted onto it. The face stays down/right in profile.
Keep all other established details: the whole body from hair to BOTH complete bare feet, both knees, calves, ankles, heels and toes fully inside the canvas with clear margins; the open supporting own LEFT palm extended toward image left at hip height and his other own RIGHT arm relaxed beside him, allowing the near chest contour to be seen. Preserve the extensive irregular non-graphic bruise along the anatomical right flank from lower ribs down toward hip and the existing superficial right shoulder, arm, forearm, outer thigh and knee abrasions. Preserve his single intact opaque WHITE BRIEFS fully worn at the waist with normal full coverage, exactly as in input 1. The briefs stay in place.
Black-and-white hand-ink comic drawing on a true transparent background, with no gray halo, backdrop, paper tint or ground shadow. One Daniel only, no other people, furniture, props, captions, bubbles, letters or watermark. Keep the identity, injury map, clothing and gestures; change only the requested natural viewing angle. Portrait full-body framing, no cropped feet.
```

## Nativní výsledek

`04_objects/daniel/foglar/daniel-tent-ink3-pose-04.png`, 1024 × 1536 RGBA. SHA-256 `b79f9a63368a3f6cf68b660e2a47baeda6622959a557f161922d14f374a82d3d`. Původní vrácené PNG bajty i alpha jsou přesně zachovány. Bez ořezu, převzorkování nebo čištění alpha; jemné nativní okrajové/exteriérové vzorky zůstávají. Vizuálně ověřený boční tříčtvrteční pohled odhaluje záda i jeden bližší prsní sval, druhý zůstává skrytý. Obě chodidla jsou celá v plátně. Rozsáhlá podlitina na pravém boku a odřeniny zůstávají, bílé slipy jsou celé oblečené v pase. Drobné generované kontury se liší; nejde o pixelově shodnou opravu.

Přesné role/hash vstupů, nativní rozměry/alpha a kontrola: `00_draft/storyplot/daniel-tent-ink3-pose-04/inputs.json`, `native.json`, `creation.json`. EfektivníPPI závisí na případném budoucím umístění;600PPI produkční cíl ani tiskové schválení se neodvozují z existence souboru.
