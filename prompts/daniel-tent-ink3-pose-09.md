# Daniel — pravá paže výš, celý odřený bok viditelný

2026-11-24. Vestavěný ImageGen, editace08. Autor: „Ještě výš zvednout ruku aby byl videt odřený bok“. Pravá poraněná paže je zvednutá výš, nadloktí přibližně do úrovně ramene, loket pokrčený a předloktí vzhůru s rukou vedle horní části hlavy. Původní odřený/podlitý pravý bok je viditelný od podpaží přes žebra/pas ke kyčli, bez překryvu paží. Levá opora, boční pohled se zády a jedním prsním svalem, celá chodidla a slipy v pase zůstávají.09 je samostatný neaktivní a neumístěný kandidát;08 ani žádný panel se nemění.

## Skutečné vstupy

- `04_objects/daniel/foglar/daniel-tent-ink3-pose-08.png` — Edit target: Daniel08. Raise the same near anatomical RIGHT arm higher, elbow to shoulder height or above, so the entire injured right flank is unobstructed. Keep left support, identity, stance, briefs and injury map. SHA-256 `1314bf44153aaaa999deb1cc8576c0fd9f402123df1818a27a21ff32a37be9d8`.
- `04_objects/tent/ink/tent_ink.png` — Actual pen technique only: variable hand contours, selective black shapes, quiet white areas, sparse directional hatching. No people, scenery, pose or paper tint transfer. SHA-256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.
- `04_objects/daniel/foglar/daniel-ink-style-study-01.png` — Approved Daniel own face/hair and ordinary youthful build only. Do not transfer frontal pose or shorts. SHA-256 `0854291cc75c572b7f7d737f7a0ad7cb3c7264c04fde7c0c06a00a9cba49113e`.

## Přesný prompt

```text
Use case: identity-preserve. One targeted pose correction to input1, standalone full-body Daniel08.
Input2 is the actual pen-technique reference ONLY: variable hand contours, selective solid black shapes, quiet whites and sparse directional hatching. Input3 supplies Daniel's approved own face/hair and ordinary youthful build only.
Daniel is an adult exactly18 years old, with the same smooth youthful adult face, soft features, ordinary slim build and short tousled dark hair with a loose fringe.
Raise the SAME anatomical RIGHT arm MUCH HIGHER to completely uncover his injured right flank. Lift the right upper arm out and UP toward IMAGE RIGHT, with the right ELBOW AT OR SLIGHTLY ABOVE SHOULDER HEIGHT, no longer below the chest. Keep the elbow visibly bent approximately90degrees; the right forearm points upward, the relaxed open right hand is beside the upper head on image right, with a small clear gap from the face/hair. Entire hand, fingers and elbow remain inside the canvas. Anatomically coherent right shoulder-to-upper-arm-to-elbow-to-forearm-to-hand chain, relaxed practical pose, no fist or object.
The KEY result is a CLEAR UNOBSTRUCTED RIGHT FLANK from the armpit down along the ribs and waist to the upper hip: the existing extensive non-graphic bruise/abrasions on that side must be fully visible, with NO upper arm, elbow, forearm or hand crossing the injured side or hiding any of it. Move the existing right shoulder/upper-arm/forearm abrasions WITH the raised arm; do not add injuries or move them to the left arm.
Keep the healthy anatomical LEFT arm in the exact existing backward/downward extension to IMAGE LEFT and its open flat supporting left palm at hip height. Exactly two own arms and two own hands.
Preserve identity, body angle, head down/right in profile, side-dominant right three-quarter view showing the back and ONE near pectoral, stance, full legs and BOTH complete bare feet/toes/heels. Preserve all right flank/thigh/knee marks and the same intact opaque WHITE BRIEFS fully worn at the waist with normal full coverage; no clothing change. Keep the entire figure, raised right hand, head and feet with clear canvas margins.
Black-and-white hand-ink cutout on a genuinely transparent background. No whole-figure mirror/rotation, extra people, furniture, props, paper tint, gray backdrop/halo, ground shadow, text or watermark. Change only the height of the bent RIGHT arm to fully expose the existing injured flank.
```

## Nativní výsledek

`04_objects/daniel/foglar/daniel-tent-ink3-pose-09.png`, 1024 × 1536 RGBA. SHA-256 `a049f4ddee41649a15af040ca0d059a14e710f742ef6db7f062a3bba65ea8ed7`. Původní vrácené PNG bajty i alpha jsou zachované přesně. Bez ořezu, převzorkování, čištění alpha a DPI přeznačení. Drobné generované kontury a jemné nativní exteriérové/okrajové vzorky zůstávají; nejde o pixelově identickou opravu. Vizuálně ověřený celý odřený bok bez zakrytí paží, dvě vlastní kompletní paže/ruce, zachovaná levá opora a obě celá chodidla.

Vstupy/role/hashe: `00_draft/storyplot/daniel-tent-ink3-pose-09/inputs.json`; nativní alpha/rozměry: `native.json`; kontrola a neaktivní status: `creation.json` v téže složce. EfektivníPPI závisí na případném budoucím umístění;600PPI produkční cíl a tiskové schválení nejsou potvrzené. Žádná render karta nebo živý panel se nemění.
