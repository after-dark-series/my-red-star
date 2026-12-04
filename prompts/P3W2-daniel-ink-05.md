# P3W2 — Python rozdělení a první převod samostatného Daniela

Datum: 2026-11-21. Zadání autora: „Tohle by slo jen pythonem rozpadnout do vrstev a napozicovat ? P3W2-daniel-03.png Respektive pouziva se to?“ Navazuje na požadavek postupného převodu vrstev do kresby podle `tent_ink.png`.

Původní společný PNG zůstává živý v P3W2 a referencí P4W2. Nové soubory a celé stránky v cache jsou samostatný náhled, bez aktivace a bez přeneseného schválení.

## Python rozdělení

Vstup: `04_objects/daniel/foglar/P3W2-daniel-03.png`, SHA-256 `9852e52cb1b7e3e80ab72208ec29438dece705d75d454591b844a742b8441d28`, RGBA 1294 × 1216. Přirozené souvislé skupiny při alpha > 128: Spike; Petra se zdravotnicí, džbánem, vodou, lavorovým kompletem, dezinfekční miskou a tamponem; Daniel. Ženy a jejich propojené rekvizity zůstávají jedním objektem.

Čtyřsousední rozlévání od těchto tří neprůhledných skupin přiřadilo každý původní pixel právě jedné vrstvě. Výstupy zachovávají původní RGB a alpha všech viditelných pixelů, rozměry i souřadnice. Pouze zcela průhledné RGB bylo vynulováno. Žádné překreslování, interpolace, domýšlení zakrytých částí ani změna pozice. Složený výsledek v nativním rozlišení je přesně shodný s originálem na bílém i černém podkladu. Recept, kontrolní součty a geometrie: `00_draft/storyplot/P3W2-python-split-01/split.json`.

Výstupy: `04_objects/spike/foglar/P3W2-spike.png`, `04_objects/petra/foglar/P3W2-petra.png` a `04_objects/daniel/foglar/P3W2-daniel-04.png`. V náhledu mají všechny přesně původní transformaci: x=79.50411184210526, y=884.0, scale=0.5896381578947368, anchor=top_left; clip 80,869–842,1586. Plné předchozí a rozdělené stránky jsou v `cache/P3W2-python-split-01/{before,split}/page3.xml` a procházejí `validate_page_change`.

## Přesný prompt odeslaný vestavěnému ImageGenu

```text
Use case: style-transfer.
Asset type: jediná samostatná figurální vrstva českého dobrodružného komiksu, skutečně průhledné okolí.

Uprav první obrázek: stejného Daniela na STEJNÉM CELÉM PLÁTNĚ a přesně ve stejném místě převeď do úsporné černobílé perokresby podle přiložených referencí. Daniel je přesně 18letý dospělý muž, s hladkou mladou tváří, měkkými mladými rysy a obyčejnou mladou postavou. Vlasy i tělo zbav dosavadní přehnané modelace.

Role vstupů: 1 = editovaný cíl a závazná poloha, měřítko, póza, pohled, oblečení, boty a rozsah odřenin; 2 = schválený Daniel, jeho obličej, krátké rozcuchané tmavé vlasy s volnou ofinou a úsporná kresba; 3 = POUZE vzor nepravidelných oděrek a úsporné anatomické kresby, NE jeho poloha, slipy, bosé nohy, lavor ani objem vlasů; 4 = tent_ink, POUZE technika pera, nikoli postavy, kudrnaté účesy, zařízení, papír ani kompozice.

Zachovej přesně celou siluetu a kotevní body cíle: Daniel stojí v pravé části plátna, hlavu kloní a dívá se dolů doleva k Petře mimo obrázek, zdravou anatomicky levou dlaň opírá stranou vpravo ve stejné výši o lůžko mimo tuto vrstvu; jeho pravá paže visí podél těla. Má stále ZAPNUTÉ tmavé kraťasy s roztrženou pravou nohavicí a OBĚ plátěné boty ve stejných místech. Žádná změna postoje, velikosti, ořezu, rukou, délky nohou ani prostorových kontaktů. Běžná mladá postava, žádný kulturistický six-pack. Krátké volně rozcuchané vlasy podle vstupu 2, bez pravidelných drobných kudrn a bez Spikeovy kudrnaté koruny.

Kresba: živé proměnlivě silné kontury, účelné černé stíny, klidné bílé plochy, několik směrových šraf; žádné šedé plastické stínování, jemná rytina ani souvislé tečkování. Odřeniny zachovej na anatomicky pravém rameni, paži, boku a pravé noze; kresli je nepravidelnými drobnými škrábanci a občasnými plnými tmavými skvrnkami podle vstupu 3. Žádné voštiny, bublinky, pravidelné kroužky, souvislá síť ani nové rány.

Technika: zachovej poměr celého původního plátna 1294 × 1216 a jeho velké průhledné okraje; postavu NEZVĚTŠUJ a NECENTRUJ. V původním souřadnicovém systému je hlavní silueta zhruba x=862–1173, y=178–872. Pokud umíš vyšší skutečně nativní kresbu, použij 2588 × 2432 se všemi souřadnicemi zdvojenými, bez zvětšování hotového rastru. Bílé vnitřní plochy postavy a oděvu jsou neprůhledné, okolí skutečná alpha průhlednost bez záře, papíru a bílého lemu. Žádné jiné postavy, nábytek, text, rámeček nebo vodoznak.
```

Použití: vestavěný `image_gen`, editace s `transparent_background=true`, čtyři lokální reference v uvedeném pořadí. Výsledek je nový soubor bez přepsání vstupů. Stav: kandidát čeká na schválení autora; výrobní cíl 600 efektivních PPI zůstává zachován.

## Nativní výsledek a ověření

- Výstup: `04_objects/daniel/foglar/P3W2-daniel-05.png`, SHA-256 `a67a67ab1f597e8c716a591fbaf6b18a19ee50fa3b4394e3bf8284e9ccc98ae5`, RGBA **1293 × 1216**. Požadované vyšší nativní rozlišení generátor nevrátil. PNG je přenesen byte-for-byte, bez převzorkování, úprav alpha či procedurálního překreslování.
- Původní výstup vestavěného generátoru: `/Users/landrisek/.codex/generated_images/01a1fefe-4e52-78a3-8584-2103d6f0f29a/exec-c521a5ed-5545-4fa4-9cb7-a9b9bede3808.png`.
- Přesný odeslaný prompt SHA-256: `4db06f2b20f7386b69fe11d7ced12bf096f2474eb3124bfd4061cf0e13ec4e3a`.
- Generátor zachoval pózu, ale zvětšil kresbu na plátně. V neaktivním náhledu je proto pouze transformací render vrstvy zmenšena uniformně faktorem 0.8412121212121212 a posunuta o 210.90181818181816, 30.787878787878782 původních obrazových pixelů. Sjednocení horního a dolního okraje hlavní siluety vrací velikost a polohu; šířka se liší přibližně o 1.4 nativního zdrojového pixelu. Nemění se nábytek, ostatní figury ani bitmapa kandidáta.
- Nový Daniel má kratší volný účes, obyčejnější stavbu těla, klidné bílé plochy a nepravidelné odřeniny bez voštin. Obě boty, zapnuté kraťasy, strana poškození a opěrná dlaň zůstávají; kresba je návrh k autorskému posouzení.
- `validate_page_change` prošel pro celé rozdělené i nové stylové náhledy. `audit_frames` nového náhledu nemá žádné závady. Samotný nový Daniel má v dorovnané pozici měřenou nativní vzorkovací hustotu nejméně **604.98 PPI**; nejde o schválení kvality celé stránky nebo tisku.
- Celá stránka složená ze tří původních Python vrstev má **nulový rozdíl ve všech kanálech** proti renderu původní společné sestavy, nejen proti nativnímu PNG. Převod stylu je záměrně odlišná kresba.
- Porovnání v okně: `00_draft/storyplot/P3W2-python-split-01/ink-comparison.jpg`. Metadata kandidáta a vstupů: `00_draft/storyplot/P3W2-python-split-01/candidate.json`. Živá `02_pages/page3.xml` zůstává beze změny; `P3W2-daniel-03.png` se nadále používá v P3W2 a jako reference P4W2.
