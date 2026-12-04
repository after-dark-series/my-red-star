# P4W5 — samostatný Daniel hledí doleva

2026-11-22. Autor po zobrazení nové samostatné postavy upřesnil: „Ano ale nechal bych ho dívat se do leva“. Tělo a ležící póza zůstanou, mění se jen směr hlavy a očí. Předchozí samostatná póza vznikla z vlastního avatara, nikoli z deformované kompozice. Vestavěný ImageGen. Nová směrová varianta bez automatické aktivace.

## Přesné zadání

```text
Use case: precise-object-edit.
Edituj přiloženou SAMOSTATNOU VRSTVU DANIELA, celé landscape plátno 1536 × 1024 px. Daniel je dospělý PŘESNĚ 18 LET.

JEDINÁ ZMĚNA podle autora: DANIEL SE DÍVÁ DOLEVA V OBRÁZKU, směrem podél těla ke svým nohám a k ostatním mimo obraz nalevo. Jeho hlava zůstává na PRAVÉM konci ležící postavy. Jemně natoč jeho mladou tvář a oči doleva v přirozeném tříčtvrtečním směru; nos i obě viditelné oči mají čitelně mířit doleva, nikoli přímo na čtenáře nebo doprava. Pohled je klidný, přibližně vodorovně do levé části scény, ne do podlahy. Krk se jen přirozeně otočí za hlavou, bez zalomení.

TĚLO, PÁNEV, VŠECHNY KONČETINY A PÓZU NECH NAPROSTO STEJNÉ. Hlava má stejnou velikost a zůstane ve stejném místě vůči ramenům. Zachovej vlastní Danielovu hladkou mladou tvář, krátké tmavé rozcuchané vlasy s volnou ofinou, bez cizí identity a bez přidání vousů. Neměň výraz na bolestivý. Nedělej zrcadlový převrat celé postavy: hlava stále vpravo, nohy stále vlevo, pravé odřeniny na stejné straně těla, levá opěrná paže a pravá paže na stejných místech. Zachovej celé bílé neprůhledné nepoškozené slipy, původní odřeniny a přesně dvě vlastní paže a ruce a dvě vlastní nohy s chodidly.

Výstup je pouze tento jediný úplný Daniel, s původními absolutními souřadnicemi a celým plátnem 1536 × 1024. Pravá paže zůstává před hrudí, levé předloktí pod ní na pomyslné matraci. Žádná další osoba, nábytek, polštář, lavor, ručník, zdravotnice, rukavice, pinzeta, stan ani stín pozadí. Zachovej černou perokresbu a krycí bílé vnitřky. Vně siluety a v mezerách je skutečná alpha=0, žádné nové pozadí ani halo; vlastní plochy maximálně krycí. Nic necentruj, neměň měřítko, neořezávej ani nezoomuj. Měň jen směr hlavy a očí.
```
## Oprava neprůhledného okolí změny pohledu

První levostranný výstup měl alpha 71–252 přes celé plátno, tedy skutečně nežádoucí podklad. Sestavení na původní lehátko ho odhalilo. Tento výstup není hotová vrstva a zůstává jen původním generačním mezivýstupem. Následná oprava zachovává levý pohled a odstraňuje pouze okolí.

```text
Use case: background-extraction.
Obraz 1 je hlavní editovaný obrázek Daniela HLEDÍCÍHO DOLEVA. Zachovej jeho přesnou kresbu, hlavu otočenou doleva, tělo, ruce, nohy, slipy, zranění, velikost a souřadnice. Obraz 2 ukazuje tutéž postavu před změnou hlavy a poskytuje POUZE vzor čistého průhledného okolí; jeho pohled NEPŘEBÍREJ.

Z OBRAZU 1 ODSTRAŇ CELÉ POZADÍ, včetně všech šedých/černých ploch, světelné záře a měkké mlhy. Výsledkem je POUZE DANIEL jako čistý cutout. Všechno, co není vlastní tělo, vlasy nebo bílé slipy, musí mít skutečnou ALPHA=0. Žádný obdélníkový poloprůhledný podklad. Ani slabá záře kolem siluety. V prostoru nad postavou, pod postavou a ve všech mezerách je úplná průhlednost, nikoli šedý obraz s průsvitností. Vlastní vnitřky těla a bílého prádla musejí být maximálně krycí bílé s černou perokresbou, běžně alpha=255. Neodstraňuj černé vlasové kontury nebo černé odřeniny spolu s pozadím. Přirozené úzké vyhlazení samotného obrysu zůstává.

JEDINÁ dospělá postava PŘESNĚ 18 LET, hlava napravo HLEDÍ DOLEVA, nohy vlevo, stejná ležící póza a oba vlastní úplné páry končetin. Žádné překreslení obličeje či anatomie, žádný lékařský personál, matrace, lehátko, polštář, žádný nový objekt, kontaktový stín nebo text. Zachovej celý landscape canvas 1536 × 1024 a absolutní pozici, nic necentruj nebo neořezávej. Odstraň jen všechno pozadí a oprav alpha masku.
```



## Uložený samostatný výsledek

Finální samostatná varianta `04_objects/daniel/foglar/P4W5-daniel-09.png`, 1536 × 1024 px, SHA-256 `07990e931d9725904c1f90c87415514224d3f0cc983393eeeb73b5a06966aef2`. Původní výstup `/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-afa29376-3c14-4763-913f-e9627109d680.png`. Základem je `04_objects/daniel/foglar/P4W5-daniel-07.png` s rodičovským hashem `3935ba8e1620d4ffc2fe9d75953879adb96972cf5272558971c6e56dd7d7a75e`. Levý pohled je nová konkrétní autorská změna.

První levý výstup s nežádoucím obdélníkem (alpha 71–252) zůstává v původním úložišti generátoru jako mezivýstup. Jeho nikdy neinstalovaná kopie `P4W5-daniel-08.png` byla odstraněna po ověření přesného vlastního hashe; žádná dříve existující uživatelská kresba nebyla smazána. Finální 09 má alpha 0–254 s plně průhledným okolím; nativní byty, velikost a alpha jsou zachované. Nejde o následnou úpravu pixelů Pythonem.

Samostatný čitelný náhled: `exports/P4W5/P4W5-daniel-alone-left.png`. Zkouška na původním prázdném lehátku: `exports/P4W5/P4W5-daniel-on-original-cot.png`, původní shell beze změny, diagnostické uniformní měřítko 0.35 a posun (920,215) v jeho nativním canvasu. Je to čtecí kompozice pro kontrolu podpory, nikoli nová schválená P4W5 kamera nebo kontakty se zdravotnicí. Postava je v této póze opřená o zdravé levé předloktí, hlava je vpravo a pohled doleva.

Nová neaktivní karta pro P4W5 používá 09 při uniformním měřítku 0.5, x=886, y=1660. Nativní sampling v tomto navrženém umístění je 600 efektivních PPI; tato hodnota sama nesvědčí o ostré kresbě ani o schválení tisku. Integrace se zdravotnicí a jejími nástroji zatím není vyřešená ani aktivovaná.
