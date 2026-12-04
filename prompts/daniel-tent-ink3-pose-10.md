# Daniel — přirozený plochý hrudník s malou bradavkou

2026-11-24. Vestavěný ImageGen, editace09. Autor: „Ten prsni sval pryč jen normalni bradavku“. Lokální oprava odstranila vystouplou kulatou modelaci hrudníku pod zvednutou pravou paží. Nový obrys je přirozeně téměř plochý, s jednou malou bradavkou na ploše hrudníku. Vysoko zvednutá pravá paže, levá opora, celý viditelný pravý odřený bok, poranění, identita, slipy i úplná chodidla zůstávají.10 je neaktivní a neumístěný samostatný kandidát;09 ani žádný panel se nemění.

## Skutečné vstupy

- `04_objects/daniel/foglar/daniel-tent-ink3-pose-09.png` — Edit target: Daniel09. Local correction only to the protruding chest bulge beneath the raised right arm: ordinary nearly flat male chest contour with one small normal nipple. All other anatomy/poses/injuries/clothing/framing stay. SHA-256 `a049f4ddee41649a15af040ca0d059a14e710f742ef6db7f062a3bba65ea8ed7`.
- `04_objects/tent/ink/tent_ink.png` — Actual pen technique only: variable contours, selective black shapes, quiet whites and sparse directional hatching. No people, scene, pose or paper tint transfer. SHA-256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.
- `04_objects/daniel/foglar/daniel-ink-style-study-01.png` — Approved Daniel own face/hair/youthful identity only. Do not transfer frontal pose, chest modeling or shorts. SHA-256 `0854291cc75c572b7f7d737f7a0ad7cb3c7264c04fde7c0c06a00a9cba49113e`.

## Přesný prompt

```text
Use case: precise-object-edit. Make one small LOCAL ANATOMY CORRECTION to input1, existing full-body Daniel09.
Input2 supplies actual hand-ink technique only: variable hand contours, selective black shadows, quiet whites, sparse directional hatching. Input3 is Daniel's own face/hair identity guide only; do not transfer its pose or chest modeling.
Daniel is an adult exactly18 years old, with the same youthful adult face, ordinary slim male build and short tousled dark fringe.
Correct ONLY the unnatural rounded/protruding chest mound visible just UNDER THE RAISED RIGHT ARM at the IMAGE-RIGHT FRONT EDGE OF THE UPPER TORSO. Remove that bulging pectoral/breast-like projection and its curved underside. Replace it with an ordinary, almost flat/slightly curved MALE CHEST WALL joining smoothly from underarm into the rib cage and abdomen in this same side-dominant view. Place ONE SMALL NORMAL MALE NIPPLE on that nearly flat chest plane, rendered as a tiny restrained ink mark. No rounded mound, cone, large nipple ring, dangling volume or exaggerated pectoral contour. The nipple should sit naturally on the torso surface. Preserve the existing torso orientation and ordinary build; do not turn the chest toward the viewer.
Keep everything else from input1: same head/face/gaze/hair, back silhouette, entire raised anatomical RIGHT arm and bent elbow/whole hand, healthy LEFT arm's backward supporting palm, extensive visible right flank bruise/abrasions and all right shoulder/arm/thigh/knee marks, full legs and both complete bare feet. The raised right arm stays high and the whole injured flank stays unobstructed. Keep the same intact opaque WHITE BRIEFS fully worn at the waist with normal full coverage. Do not mirror, rotate, change arm gestures or clothing.
Same black-and-white hand-ink full-body cutout, entire head/raised hand/toes inside canvas with margins, genuine transparent background. No other people, props, furniture, paper tint, gray backdrop/halo, ground shadow, text or watermark. Change only the local chest contour and small nipple as specified.
```

## Nativní výsledek

`04_objects/daniel/foglar/daniel-tent-ink3-pose-10.png`, 1024 × 1536 RGBA. SHA-256 `873435f75f28d737e7c472648739acad08ea9da5a6e6e9933f693d888636e9f2`. Původní vrácené PNG bajty i alpha jsou zachované přesně. Bez ořezu, převzorkování, čištění alpha a DPI přeznačení. Drobné generované kontury a jemné nativní okrajové/exteriérové vzorky zůstávají; nejde o pixelově identickou opravu. Vizuálně ověřený plochý mužský obrys hrudníku s malou bradavkou, původní zvednutá paže a nezakrytý odřený bok, levá opora a obě celá chodidla.

Vstupy/role/hashe: `00_draft/storyplot/daniel-tent-ink3-pose-10/inputs.json`; nativní alpha/rozměry: `native.json`; kontrola a neaktivní status: `creation.json` v téže složce. EfektivníPPI závisí na případném budoucím umístění;600PPI produkční cíl a tiskové schválení nejsou potvrzené. Žádná render karta ani živý panel se nemění.
