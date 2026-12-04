# Daniel — prohozená opěrná ruka, pravá dlaň dolů

2026-11-24. Vestavěný ImageGen, editace. Autor: „A vyměň ty ruce co se opírají“. Výsledek07: vlastní poraněná anatomicky PRAVÁ paže se opírá otevřenou dlaní dolů směrem doprava v obrázku; vlastní zdravá LEVÁ paže visí podél těla vlevo v obrázku. Zachovaný boční tříčtvrteční pohled se zády a jedním prsním svalem, rozsáhlá pravostranná podlitina, úplné nohy/chodidla a bílé slipy v pase. Nový samostatný PNG je neaktivní, neumístěný a čeká na autorské posouzení.

## Skutečné vstupy

- `/Users/landrisek/.codex/generated_images/01a2053b-2980-70c2-a760-7703e7c381f0/exec-bc7defef-3f62-4945-b21a-a1dddd4e640f.png` — Edit target: successful anatomical arm-swap trial06. Correct only right forearm/wrist so supporting palm faces down. Parent04 lineage in trial06 inputs. SHA-256 `cbb71ffe1bef628a9e7d02046921d073edc0a96c2bff3d37b300da3a1f962835`.
- `04_objects/tent/ink/tent_ink.png` — Actual hand-ink technique only; no people, scene, pose or paper tint transfer. SHA-256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.
- `04_objects/daniel/foglar/daniel-ink-style-study-01.png` — Approved Daniel own identity/hair/build only; do not transfer frontal stance or shorts. SHA-256 `0854291cc75c572b7f7d737f7a0ad7cb3c7264c04fde7c0c06a00a9cba49113e`.

06 je nativní mezivýsledek ze04 se správně prohozenými pažemi, ale dlaní nahoru. Tento poslední krok mění pronaci pravé ruky. Přesná lineage/vizuální kontrola nepoužitých05/06 je v jejich `review.json`; žádný z nich není aktivovaný ani vložený do projektových PNG. Původní04 zůstává beze změny.

## Přesný finální prompt

```text
Use case: precise-object-edit. Edit ONLY the outstretched RIGHT forearm/wrist/hand orientation in input1. This is Daniel, an adult exactly18 years old, with the same youthful adult face, ordinary slim build and short tousled dark fringe. Input2 supplies actual hand-ink technique only; input3 supplies approved Daniel identity/hair only.
The arm roles in input1 are now CORRECT: the near injured anatomical RIGHT arm extends forward toward IMAGE RIGHT; the far healthy anatomical LEFT arm hangs at IMAGE LEFT. Preserve these arm roles and their shoulder connections.
Requested final correction: rotate the extended RIGHT forearm/wrist into PRONATION so its open SUPPORTING PALM faces DOWN toward the floor, with back of the hand facing up. Fingers extend together naturally toward image right, approximately horizontal with slightly relaxed tips, ready to bear lightly on a flat surface. The palm must face DOWN, not up in an offering gesture. Keep the same right shoulder/elbow and forward-reaching arm; lower the wrist only slightly if needed for a natural support posture. No support prop or furniture is drawn. Exactly two arms/hands. All existing abrasions stay attached to the near RIGHT shoulder/upper-arm/forearm; left arm remains healthy and relaxed down.
Preserve the same full-body side-dominant three-quarter view facing right, visible back and ONE pectoral, face down/right, large right-flank bruise, right thigh/knee abrasions, stance, both whole bare feet/toes/heels inside the canvas and complete opaque WHITE BRIEFS fully worn at the waist. No clothing change, no whole-body mirroring or rotation. Black-and-white hand-ink cutout, genuine transparent background, no gray backdrop or halo, paper tint, ground shadow, other people, props, lettering or crop. Change only right forearm/wrist pronation to make a palm-down supporting hand.
```

## Nativní výsledek

`04_objects/daniel/foglar/daniel-tent-ink3-pose-07.png`, 1024 × 1536 RGBA. SHA-256 `c98f89ab392fa0af501ab5fda4450208ba3351a1ec96382c50aec61cb30b0319`. Přesně zachované původní vrácené PNG bajty i alpha, bez ořezu, převzorkování či čištění alpha. Jemné nativní okrajové/exteriérové vzorky zůstávají. Obě celé vlastní ruce a chodidla jsou vizuálně ověřené. Drobné generované kontury se liší; nejde o pixelově identickou opravu.

Vstupy/role/hashe: `00_draft/storyplot/daniel-tent-ink3-pose-07/inputs.json`; alpha/rozměry: `native.json`; kompletní průběh a kontrola: `creation.json` ve stejné složce. EfektivníPPI závisí na případném budoucím umístění;600PPI produkční cíl a tiskové schválení nejsou potvrzené. Žádný živý panel ani render karta se nemění.
