# P4W2 — Danielův pohled stejným směrem jako zdravotnice

2026-11-23. Přímý pokyn autora mění pouze pohled stávající oblečené postavy12. Vestavěný ImageGen. Předchozí neúspěšný pokus13 není výstup ani vstup této úpravy; bílé neprůhledné slipy zůstávají oblečené.

## Přesné zadání

```text
Use case: precise-object-edit. Jedna lokální oprava směru očí a nepatrného náklonu hlavy v samostatné transparentní komiksové vrstvě.

Obraz1 je EDITOVANÝ Daniel12. Zachovej přesně tuto konkrétní tvář, vlastní krátké rozcuchané tmavé vlasy s volnou ofinou, uvolněné zavřené rty a celou stejnou postavu. Daniel je dospělý PŘESNĚ18 LET, svěží hladká mladá tvář, jemné rysy a obyčejná mladá dospělá postava.

JEDINÁ ZMĚNA: Daniel se dívá STEJNÝM SMĚREM JAKO SEDÍCÍ ZDRAVOTNICE Z OBRAZU2. Jde o zdravotnici s tmavým drdolem, která je v přiložené dvojici NÍŽE A VPRAVO, ne o stojící světlovlasou Petru. Její hlava a oči směřují DOLEVA, téměř vodorovně až nepatrně vzhůru, k cíli mimo levý okraj scény. Daniel má nyní sklopené oči doleva dolů. Posuň směr OBOU jeho duhovek a zornic DOLEVA A LEHCE NAHORU, aby hleděl téměř vodorovně ven z levého okraje obrazu, rovnoběžně se směrem zdravotnice. Lehce zvedni jeho bradu a pohled; zachovej mírné tříčtvrteční natočení tváře doleva. Krk musí přirozeně navazovat na původní trup, velikost a poloha hlavy zůstávají stejné. Klidný pozorný výraz, žádný nový úsměv nebo pootevření úst. Směr očí má být čitelný, obě oči anatomicky souhlasné. Necílí pohledem na podlahu, vlastní ruce nebo tělo, ani do kamery.

CELÝ ZBYTEK OBRAZU1 ZACHOVEJ CO NEJPŘESNĚJI. Bílé NEPRŮHLEDNÉ SLIPY ZŮSTÁVAJÍ PLNĚ OBLEČENÉ V PASE, ve stejném původním tvaru a s úplným krytím. Nic neodstraňuj z oděvu. Obě celé vlastní ruce zůstávají v přesné dosavadní poloze: jedna uvolněně šikmo před oděvem, druhá odděleně níže před horním stehnem. Zachovej původní paže, dlaně, všechny prsty, ramena, trup, pas, pánev, nohy, stejné povrchové nekrvavé pravostranné odřeniny, postoj a dolní ořez. Tato úprava se týká pouze pohledu; žádná změna oblečení, těla, proporcí nebo gesta.

Obraz2 poskytuje pouze směr pohledu zdravotnice. Nevytvářej žádnou ženu, její účes nebo obličej v Danielově kresbě, žádné další postavy, ruce, oblečení ani rekvizity. Obraz3 actual tent_ink poskytuje pouze techniku pera: proměnlivé ruční kontury, výběrové černé stíny, klidné bílé plochy a řídké směrové šrafy; bez převzetí osob, architektury nebo papírového tónu.

Výstup jeden nativní RGBA PNG, stejné celé plátno1133×1388pixelů a stejné polohy. Průhledný vnějšek i skutečné mezery, plně neprůhledné bílé vnitřky těla a slipů s původní černou linkou. Žádný zoom, posun, centrování, změna měřítka nebo ořez. Bez pozadí, podlahy, stínové záře, šachovnice, textu, bublin, rámu a podpisu.
```

## Nativní výstup a kontrola

`04_objects/daniel/foglar/P4W2-daniel-14.png`, [1077, 1460] RGBA, SHA-256 `18ce6784e1133c8b497ee0519479ac3f5fc10547c8c0cc2e3041fabc84618c33`. Nativní PNG bajty a alpha zůstávají přesně zachované. Model změnil vrácené plátno a drobně i kontury mimo oči; nejde o pixelovou identitu těla. Póza, obě vlastní celé ruce a plné krytí slipy jsou vizuálně zachované.

Registrace návrhu: uniform scale0.434/x1310.29/y174.6, původní clip906,89,1668,806 a pořadí před společnou vrstvou žen. Vyrovnává polohu hlavy/očí a pravý okraj siluety; původní dolní ořez vrácené kresby zůstává pod rámem. Asi691 efektivníchPPI pro nový obrázek, produkční tiskové schválení se neodvozuje.

Přesné vstupy, role a hashe: `00_draft/storyplot/P4W2-daniel-gaze-14/inputs.json`. Výstup: `native.json` v téže složce; úplné revize a kontroly: `activation.json`. Náhled: `exports/P4W2-daniel-gaze-14/P4W2-active.png`.
