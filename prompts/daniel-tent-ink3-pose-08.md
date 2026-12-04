# Daniel — návrat k04, pravá paže zvednutá s pokrčeným loktem

2026-11-24. Vestavěný ImageGen, editace. Autor: „Vratme se k tomu předchozu a tu ruku podél těla nech zvednout s pokrčeným loktem“. Výchozí je původní04 před prohozením paží: levá ruka zůstává v původní opoře vlevo v obrazu. Pravá poraněná paže, původně podél těla, je zvednutá s pokrčeným loktem a uvolněnou rukou přibližně u ramene. Boční pohled se zády a jedním prsním svalem, celá chodidla, slipy i pravostranné podlitiny/odřeniny zachované. Kandidát08 není umístěný ani aktivovaný.

## Skutečné vstupy

- `04_objects/daniel/foglar/daniel-tent-ink3-pose-04.png` — Edit target: original04 before arm swap. Keep left supporting palm image-left; raise only the hanging near anatomical right arm with bent elbow. Preserve body angle, identity, clothing and injuries. SHA-256 `b79f9a63368a3f6cf68b660e2a47baeda6622959a557f161922d14f374a82d3d`.
- `04_objects/tent/ink/tent_ink.png` — Actual pen technique only: variable hand contours, selective black shadow shapes, quiet white areas, sparse directional hatching. No scene, people, pose or paper tint transfer. SHA-256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.
- `04_objects/daniel/foglar/daniel-ink-style-study-01.png` — Approved Daniel identity, own hair and ordinary youthful build only. Do not transfer frontal pose or shorts. SHA-256 `0854291cc75c572b7f7d737f7a0ad7cb3c7264c04fde7c0c06a00a9cba49113e`.

## Přesný prompt

```text
Use case: identity-preserve. A single targeted pose edit of input1, original standalone Daniel04 BEFORE the previous arm-role swap.
Input2 is the actual hand-ink technique reference ONLY: variable hand-drawn contours, selective solid black shadow shapes, quiet white areas and sparse directional hatching. Input3 supplies only Daniel's approved own identity/hair and ordinary youthful build.
Daniel is an adult exactly18 years old, with the same smooth youthful adult face, soft features, ordinary slim build and short tousled dark hair with a loose fringe, not repeated tight curls.
CHANGE ONLY THE ARM THAT CURRENTLY HANGS DOWN: his NEAR anatomical RIGHT arm, the arm with shoulder/upper-arm/forearm abrasions, must now be raised with a clearly BENT ELBOW. Lift this right upper arm slightly forward and away from the right flank; place its elbow in front of the lower chest, naturally bent roughly90degrees, with the right forearm angled UPWARD and the relaxed open right hand near upper-chest/shoulder height on IMAGE RIGHT. This is a gentle practical arm raise, not a flexing/bodybuilding pose. Show one coherent right shoulder, upper arm, elbow, forearm and whole right hand with relaxed fingers, no fist or object. Keep the abrasions on this SAME right arm as it moves. Keep a small clear gap from the face and preserve a readable chest contour. No old duplicate hanging right hand.
The OTHER, healthy anatomical LEFT arm MUST KEEP its original backward/downward extension toward IMAGE LEFT, with the same open flat supporting left palm at hip height. Do not swap the supporting arm. Exactly two own arms and two own hands.
Preserve the exact original04 body orientation and stance: side-dominant right three-quarter view facing image right, visible back contour/small shoulder-blade plane plus ONE near pectoral, far pectoral hidden, head down/right in profile. Keep the extensive irregular non-graphic bruise on the anatomical RIGHT flank from lower ribs toward hip and the right thigh/knee abrasions. Keep the same whole body and BOTH complete bare feet/toes/heels inside the portrait canvas with small margins. Preserve the same one intact pair of opaque WHITE BRIEFS fully worn at the waist with complete normal coverage. Clothing stays in place.
Black-and-white hand-ink cutout on a genuinely transparent background. No mirroring or whole-body rotation, no other people, furniture, props, paper tint, gray backdrop, halo, ground shadow, lettering, captions or watermark. Keep identity, full-body framing, clothing, left support and injury laterality; only raise the hanging RIGHT arm with the bent elbow.
```

## Nativní výsledek

`04_objects/daniel/foglar/daniel-tent-ink3-pose-08.png`, 1024 × 1536 RGBA. SHA-256 `1314bf44153aaaa999deb1cc8576c0fd9f402123df1818a27a21ff32a37be9d8`. Původní vrácené PNG bajty i alpha jsou přesně zachované; bez ořezu, převzorkování, čištění alpha a DPI přeznačení. Drobné generované kontury a jemné nativní exteriérové/okrajové vzorky zůstávají; nejde o pixelově shodnou opravu. Vizuálně ověřeny dvě vlastní paže s navazujícími lokty/ruce, zachovaná levá opora, pravá paže zvednutá s pokrčeným loktem a obě celá chodidla.

Přesné role/hashe vstupů: `00_draft/storyplot/daniel-tent-ink3-pose-08/inputs.json`; alpha/rozměry: `native.json`; úplná vizuální kontrola a neaktivní status: `creation.json` v téže složce. Žádný panel, render karta ani starší PNG se nemění. EfektivníPPI závisí na případném budoucím umístění;600PPI produkční cíl a tiskové schválení nejsou potvrzené.
