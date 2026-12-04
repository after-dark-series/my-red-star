# P5W1 — ležící Daniel s přeloženým ručníkem

2026-11-22. Autor požádal upravit původní samostatný `P4W5-daniel-09.png`: slipy nahradit jedním ručníkem přeloženým mezi stehny. Tento stabilní původní soubor je nyní použitý v P5W1, nikoli v nynějším sedícím P4W5. Vestavěný ImageGen vytvoří novou samostatnou variantu `04_objects/daniel/foglar/P5W1-daniel-02.png`; původní09 se nepřepisuje. Samotná žádost o variantu nepřepíná živé stránky. Daniel a celý jeho ručník zůstávají jedním obyčejným objektem.

## Přesné zadání

```text
Use case: precise-local-clothing-edit.
Edit the FIRST attached image, the isolated reclining Daniel from P4W5-daniel-09.png. Daniel is an adult man EXACTLY 18 YEARS OLD, with fresh smooth youthful adult features and an ordinary young build. This is a quiet nonsexual first-aid comic illustration.

Make ONLY this requested local clothing change: replace the existing white briefs with ONE folded opaque white cotton towel. The towel is a loose rectangular cloth folded lengthwise, laid across the front of the groin, with its folded lower portion tucked naturally BETWEEN THE UPPER THIGHS. The two thighs retain their exact existing relaxed position; they gently hold the folded cloth. The towel fully conceals the intimate area. Draw a clear doubled cloth edge and a few natural gravity-led folds so it reads as a folded towel, not underwear. There is NO elastic waistband, NO leg openings, NO tight wrapped shorts, and NO full waist wrap. Keep the outside of the injured upper/right thigh, hip and scraped flank exposed and accessible; do not cover the wounds or abdomen. Do not add an additional towel or another person holding it.

Everything else stays exactly where it is: entire reclining body anatomy and outline, pelvis, both legs and both bare feet pointing LEFT, head on the RIGHT, original calm face and eyes looking LEFT, own dark tousled hair, right arm across the torso, left support forearm and hand, all fingers and the original superficial right-side abrasions. Do not move, mirror, enlarge, recenter, crop or re-pose any body part. Do not redraw the face, change the identity, add muscle definition, smooth the linework or perform a broad style conversion.

The SECOND attachment is the actual tent_ink pen-technique target ONLY: variable handmade contours, selective black shadows, quiet opaque whites and sparse directional hatching. Its people, clothing, arrangement and paper tint must NOT enter the result. Match the first image's established linework outside the small edited cloth region.

Return ONE independent Daniel object INCLUDING the whole folded towel and all body/fabric contacts. Full original LANDSCAPE canvas 1536 x 1024, same original absolute figure placement and size. Skin and towel interiors remain opaque white with black ink. Outside the figure and through real empty gaps use genuine alpha=0, without the existing gray glow or any background rectangle. No scenery, mattress, nurse, gloves, tools, colored paper, text, frame, drop shadow, halo or checkerboard.
```

## Zpřesnění autora — horní odřený bok musí být odkrytý

Autor po prvním výsledku upřesnil: „ma mit rucnik v rozkroku, ale horni bok ma byt odhaleny, protoze je poskrabany a ten bude nurse osetrovat“. První02 příliš obepíná horní bok jako zavinutá látka; je zachovaná jako mezivarianta. Cílem opravy03 je malý ručník jen v centrálním rozkroku a mezi stehny, s plně přístupným horním pravým bokem a původními odřeninami.

```text
Use case: precise-local-cloth-placement-repair.
The first attachment is the current reclining Daniel towel variant. The second attachment is his original approved reclining figure, P4W5-daniel-09.png, for the exact body position, exposed abrasion map and identity. The third is actual tent_ink.png for pen technique only. Daniel is an adult man EXACTLY 18 YEARS OLD, in a neutral nonsexual first-aid comic.

Correct ONLY the location and extent of the SINGLE white towel. The current first image wrongly makes it wrap across the upper hip like a skirt. It must instead be a SMALL FOLDED RECTANGULAR TOWEL placed centrally over the GROIN AND BETWEEN THE UPPER THIGHS. The inner thighs gently retain the folded lower part in their unchanged resting position. The towel completely and opaquely covers the intimate area.

Crucial treatment access: the entire UPPERMOST ANATOMICAL RIGHT OUTER HIP AND SCRAPED FLANK, on the upward-facing body side, MUST BE BARE AND CLEARLY EXPOSED, with the original visible superficial abrasions unchanged, because the nurse will treat this area. Remove the towel portion crossing that upper outer hip. No cloth crosses the side waist, hip crest, lower abdomen, flank or outside of the upper thigh. The top outer silhouette of the hip continues naturally from abdomen to upper thigh as uncovered skin. The towel only occupies the central groin and inner-thigh space; a broad lateral skin area separates it from the scraped treatment site. Do not create new wounds or erase existing ones.

The cloth is one short folded piece with doubled edges and a few soft gravity folds, not a wrap around the waist or around either thigh. No waistband, elastic, leg holes, skirt, shorts, underpants or second towel. Do not move or spread the legs to achieve this. Keep both legs and feet, pelvis, torso, both own arms and hands, every finger, the left support forearm, original face/hair/expression and LEFTWARD gaze exactly as in the first image. Head remains on the RIGHT, feet on the LEFT. Preserve the original black-and-white pen drawing and registration; no general restyling or muscular remodeling.

Return only this independent Daniel AND the whole small folded towel as one connected-contact object. Exact original full landscape canvas 1536x1024, same figure position, scale, silhouette and crop. All body and towel interiors opaque white with black ink; true transparent alpha outside and in genuine empty gaps. No scenery, nurse, gloves, instruments, bed, background, glow, shadow, text or frame.
```



## Výstupy a kontrola

První02 zůstává neaktivní mezivariantou: látka příliš obepínala horní bok.
Zpřesněná03 má jeden malý přeložený ručník jen v rozkroku a mezi horními
stehny, s odkrytým horním pravým bokem a odřeninami pro ošetření. Tvář,
levý pohled a opora těla navazují na původní09; drobné generativní změny
kontur a rekonstrukce nově odkryté kůže se nezaměňují s pixelovou identitou.

Finální nový samostatný kandidát: `04_objects/daniel/foglar/P5W1-daniel-03.png`,
nativních1536×1024 RGBA, alpha0–254, PNG bytes/alpha beze změny po generaci.
Původní09 a první02 jsou zachované. Přesné hashe, reference, prompt/hash a
nativní záznam03: `00_draft/storyplot/P5W1-daniel-towel-02/creation-03.json`.
Při původním navrženém měřítku0.5 má nativní rastr600PPI; není to tiskové
schválení. Staged publikační guard, rámy a minimum vzorkování prošly.

Kanoničtí aktivní Daniel09 v P5W1 i sedící Daniel12 v P4W5 zůstávají
nezměnění. Toto je požadovaná samostatná varianta k posouzení, bez přepnutí
stránky; původní nurse objekt má svůj kontaktní ručník, jehož vlastnictví a
umístění se tímto samostatným generováním nemění. Kontextový náhled03:
`exports/P5W1-daniel-towel-02/candidate-panel-03.png`.

## Schválení a aktivace03

Autor následně výslovně požádal „Použij variantu 03 s odkrytým bokem v P5W1.“.
Právě předložená03 je aktivní ve stávající vrstvě `P5W1-daniel` a živé scéně,
se stejným PNG/alpha,1536×1024 plátnem, měřítkem0.5, posunem a ořezem.
Původní09 je nezměněná vypnutá historie, první02 zůstává mezivariantou.
Existující nurse a její původní látkový přehyb/kontakty zůstávají beze změny;
žádná nová generace, dělení kontaktního objektu nebo pohyb při aktivaci.
Ostatní vrstvy, okna, přesné dějové repliky a frozen tvorbové inventury se nemění.
Publikační guard, rámy a minimum vzorkování prošly. Aktivační záznam:
`00_draft/storyplot/P5W1-daniel-towel-02/activation-03.json`.
Aktivní náhled: `exports/P5W1-daniel-towel-02/P5W1-active-03.png`.
Schválení této varianty a umístění neznamená schválení tisku nebo dalších konverzí.
