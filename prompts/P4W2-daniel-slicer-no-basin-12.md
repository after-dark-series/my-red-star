# P4W2 — větší Daniel a lavor mimo záběr; nedokončený detailní upscale

2026-11-23. Autor zadal „Uspacale a posun tak aby byl lavor mimo záběr“. Větší pracovní rozložení: původní souřadnice x768/y-15/scale1.3; celý lavor leží pod aperturou a doprovodná zdravotnice s rukavicemi za pravým rámem. Původní1024×1024 PNG by při tomto zvětšení poskytoval230.769PPI; skutečný `render.edit.validate_page_change` odmítl uložení proti minimálním300PPI. Nebyla měněna politika, evidence rozlišení ani DPI tag.

Použit skill [Slicer](/Users/landrisek/.codex/skills/slicer/SKILL.md) a vestavěný ImageGen pro skutečné doplnění detailu. Pro cílových600PPI při s1.3 vychází ceil(600*1.3/300)=3. Připraveno2×3 překrývajících se dílů podle obsazeného alpha bbox původního celého spojeného Daniela/nurse/lavoru. Každý nativní návrat je1254×1254 RGBA, bez překódování uložený jako raw. Pilot silhouette IoU0.948; všech šest dílů prošlo nativní velikostí a floor0.83. Skutečné IoU0.899–0.967, fit a hard-ownership stehy jsou v assembled.json. Celá sestava má3072×3072, není to jeden nativní API návrat a nejde o obyčejné interpolované zvětšení. Původní PNG a alpha nebyly změněny.

Vizuální kontrola při skutečné velikosti odhalila přerušené obrysy na horních a spodních horizontálních spojích. Připraveny dva neprotínající se opravné výřezy1440×960 s band140. Horní opravu ImageGen odmítl na výstupu, sexual, requestIDc9eb6bba-375c-4647-a5f9-2d3e40c003e5; stejný požadavek nebyl opakován. Dolní nativní1536×1024 odpověď je zachovaná nevyužitá. Žádná oprava nebyla aplikována, protože úplná sestava stále nemá vyřešený horní spoj. Slicer výslovně vyžaduje „Do not publish an object with unresolved seams.“ Rozpracovaná sestava proto nebyla instalována do04_objects ani aktivována, nevzniklo nové kanonické highres artwork.

Dokončená část zadání: původní07B zůstává aktivní na x976/scale1 a byl posunut na y118. Celý lavor je pod dolním rámem, doprovodná nurse/rukavice stále za pravým rámem. Zdrojové P4W4, ostatní vrstvy a frozen snapshoty jsou nezměněné, původní PNG bytes/alpha jsou přesné. Zvětšení zůstává výslovně neaktivní. Guard, pokrytí rámu a pixelové kontroly mimo P4W2 pro tento čistý posun prošly. Výsledek není nový print-approved upscale.

## Přesné prompty — všech osm skutečných požadavků

### r1c1

```text
Use case: precise-object-edit, registrovaný detailní upscale existujícího ink objektu po překrývajících se dílech.
PŘÍLOHA1 je JEDINÝ EDITOVANÝ VÝŘEZ r1c1 velikosti260x259px z originálu1024x1024. Vrať PŘESNĚ TENTO VÝŘEZ na stejném poměru a ve stejné normalizované registraci, ale se skutečnou novou nativní jemností hran alespoň780x777px, ideálně1024x1024. Žádné následné umělé zvětšení; potřebujeme nativní obrazové detaily pro složení šesti částí.
Výřez obsahuje přesně18letého dospělého Daniela: jeho celou původní mladou hlavu, krátké tmavé vlasy, ramena, horní trup s povrchovými odřeninami a přiloženou rukavici u pravého okraje. Zachovej celou hlavu a její přesný sklon/pohled dolů, původní rysy a místa všech kontur. Na spodním a pravém okraji obraz dál pokračuje; nic tam neukončuj ani nezaobluj.
Zachovej PŘESNOU původní geometrii celého výřezu: siluety, obrysy, pózu, perspektivu, proporce, umístění všech tvarů, oděrky, černé a bílé plochy, prázdné okraje a všechny průchody čar přes hrany. Nezoomuj, nerecentruj, nezvětšuj postavu uvnitř obrázku, nevkládej celé původní figury a neprodlužuj výřez. Okolní dvanáctipixelový původní přesah je důležitý pro navazující sousední části. Nezaměň tile za celý panel. Výřez se později vrátí na své přesné původní místo; žádné nové okolí, změněný děj, nové pózy nebo rekvizity.
PŘÍLOHA2 skutečné tent_ink.png je POUZE TECHNIKA PERA: proměnlivá ruční kontura, vybrané černé akcenty, velké klidné bílé plochy a řídká nosná směrová šrafura. Z něj nepřebírej žádné postavy, účesy, nábytek, kompozici, papír ani povrchové artefakty. Zachovej konkrétní původní kresbu v příloze1; vyšší rozlišení slouží čistším původním čarám a oděrům, nepřidávej hustou šrafuru, svaly, podrobnosti kůže, nové stíny nebo anatomické detaily. Stejná jednoduchá klidná perokresba a původní běžná mladá postava, žádná fotorealistická pleť, starší tvář, šedé modelování nebo airbrush.
Výstup transparentní RGBA: skutečné alpha0 vně původní siluety a v mezerách, neprůhledná BÍLÁ uvnitř původního těla/oděvu/lavoru a černá kresba. Nemaž bílé vnitřky ani nezanechávej plovoucí černé tahy. Zachovej skutečné původní průhledné okraje, žádný šedý závoj, papírový obdélník, šachovnice, podlahový stín nebo halo. Žádný text, bublina, rámeček, číselná mřížka či vodotisk. Jen tento přesný díl, stejně oříznutý, na stejném poměru, při nové nativní jemnosti kresby.
```

Vstupy v přesném pořadí:

- `/Users/landrisek/workspace/my-red-star/exports/sources/P4W2-daniel07B-slicer-12/r1c1-reference.png`
- `/Users/landrisek/workspace/my-red-star/04_objects/tent/ink/tent_ink.png`

### r1c2

```text
Use case: precise-object-edit, registrovaný detailní upscale existujícího ink objektu po překrývajících se dílech.
PŘÍLOHA1 je JEDINÝ EDITOVANÝ VÝŘEZ r1c2 velikosti261x259px z originálu1024x1024. Vrať PŘESNĚ TENTO VÝŘEZ na stejném poměru a ve stejné normalizované registraci, ale se skutečnou novou nativní jemností hran alespoň783x777px, ideálně1024x1024. Žádné následné umělé zvětšení; potřebujeme nativní obrazové detaily pro složení šesti částí.
Výřez obsahuje přesně18letou dospělou zdravotnici: původní drdol, mladou tvář, košili a části vlastních rukavic u levého/spodního okraje. Zachovej úplně stejné natočení hlavy, všechny rysy a přesná místa vlastních prstů/rukávů. Levá a spodní hrana jsou pokračování původní kresby, nevytvářej tam nové konce.
Zachovej PŘESNOU původní geometrii celého výřezu: siluety, obrysy, pózu, perspektivu, proporce, umístění všech tvarů, oděrky, černé a bílé plochy, prázdné okraje a všechny průchody čar přes hrany. Nezoomuj, nerecentruj, nezvětšuj postavu uvnitř obrázku, nevkládej celé původní figury a neprodlužuj výřez. Okolní dvanáctipixelový původní přesah je důležitý pro navazující sousední části. Nezaměň tile za celý panel. Výřez se později vrátí na své přesné původní místo; žádné nové okolí, změněný děj, nové pózy nebo rekvizity.
PŘÍLOHA2 skutečné tent_ink.png je POUZE TECHNIKA PERA: proměnlivá ruční kontura, vybrané černé akcenty, velké klidné bílé plochy a řídká nosná směrová šrafura. Z něj nepřebírej žádné postavy, účesy, nábytek, kompozici, papír ani povrchové artefakty. Zachovej konkrétní původní kresbu v příloze1; vyšší rozlišení slouží čistším původním čarám a oděrům, nepřidávej hustou šrafuru, svaly, podrobnosti kůže, nové stíny nebo anatomické detaily. Stejná jednoduchá klidná perokresba a původní běžná mladá postava, žádná fotorealistická pleť, starší tvář, šedé modelování nebo airbrush.
Výstup transparentní RGBA: skutečné alpha0 vně původní siluety a v mezerách, neprůhledná BÍLÁ uvnitř původního těla/oděvu/lavoru a černá kresba. Nemaž bílé vnitřky ani nezanechávej plovoucí černé tahy. Zachovej skutečné původní průhledné okraje, žádný šedý závoj, papírový obdélník, šachovnice, podlahový stín nebo halo. Žádný text, bublina, rámeček, číselná mřížka či vodotisk. Jen tento přesný díl, stejně oříznutý, na stejném poměru, při nové nativní jemnosti kresby.
```

Vstupy v přesném pořadí:

- `/Users/landrisek/workspace/my-red-star/exports/sources/P4W2-daniel07B-slicer-12/r1c2-reference.png`
- `/Users/landrisek/workspace/my-red-star/04_objects/tent/ink/tent_ink.png`

### r2c1

```text
Use case: precise-object-edit, registrovaný detailní upscale existujícího ink objektu po překrývajících se dílech.
PŘÍLOHA1 je JEDINÝ EDITOVANÝ VÝŘEZ r2c1 velikosti260x259px z originálu1024x1024. Vrať PŘESNĚ TENTO VÝŘEZ na stejném poměru a ve stejné normalizované registraci, ale se skutečnou novou nativní jemností hran alespoň780x777px, ideálně1024x1024. Žádné následné umělé zvětšení; potřebujeme nativní obrazové detaily pro složení šesti částí.
Výřez je část stejného přesně18letého dospělého Daniela od spodního trupu přes jeho vlastní pravou paži a vlastní ruku nízko před tělem k pravému stehnům/kolenu. Původní vlastní prsty, přirozené krytí těla, povrchové odřeniny, tvar a měřítko pánve a nohou musí zůstat přesně jako v referenci. Žádná změna oděvu, anatomie, postoje nebo zakrytí, nic nového neodhaluj ani nevytvářej. Jde o věcnou existující perokresbu ošetřovatelské scény. Všechny čáry u okrajů pokračují dál přesně ve stejných bodech.
Zachovej PŘESNOU původní geometrii celého výřezu: siluety, obrysy, pózu, perspektivu, proporce, umístění všech tvarů, oděrky, černé a bílé plochy, prázdné okraje a všechny průchody čar přes hrany. Nezoomuj, nerecentruj, nezvětšuj postavu uvnitř obrázku, nevkládej celé původní figury a neprodlužuj výřez. Okolní dvanáctipixelový původní přesah je důležitý pro navazující sousední části. Nezaměň tile za celý panel. Výřez se později vrátí na své přesné původní místo; žádné nové okolí, změněný děj, nové pózy nebo rekvizity.
PŘÍLOHA2 skutečné tent_ink.png je POUZE TECHNIKA PERA: proměnlivá ruční kontura, vybrané černé akcenty, velké klidné bílé plochy a řídká nosná směrová šrafura. Z něj nepřebírej žádné postavy, účesy, nábytek, kompozici, papír ani povrchové artefakty. Zachovej konkrétní původní kresbu v příloze1; vyšší rozlišení slouží čistším původním čarám a oděrům, nepřidávej hustou šrafuru, svaly, podrobnosti kůže, nové stíny nebo anatomické detaily. Stejná jednoduchá klidná perokresba a původní běžná mladá postava, žádná fotorealistická pleť, starší tvář, šedé modelování nebo airbrush.
Výstup transparentní RGBA: skutečné alpha0 vně původní siluety a v mezerách, neprůhledná BÍLÁ uvnitř původního těla/oděvu/lavoru a černá kresba. Nemaž bílé vnitřky ani nezanechávej plovoucí černé tahy. Zachovej skutečné původní průhledné okraje, žádný šedý závoj, papírový obdélník, šachovnice, podlahový stín nebo halo. Žádný text, bublina, rámeček, číselná mřížka či vodotisk. Jen tento přesný díl, stejně oříznutý, na stejném poměru, při nové nativní jemnosti kresby.
```

Vstupy v přesném pořadí:

- `/Users/landrisek/workspace/my-red-star/exports/sources/P4W2-daniel07B-slicer-12/r2c1-reference.png`
- `/Users/landrisek/workspace/my-red-star/04_objects/tent/ink/tent_ink.png`

### r2c2

```text
Use case: precise-object-edit, registrovaný detailní upscale existujícího ink objektu po překrývajících se dílech.
PŘÍLOHA1 je JEDINÝ EDITOVANÝ VÝŘEZ r2c2 velikosti261x259px z originálu1024x1024. Vrať PŘESNĚ TENTO VÝŘEZ na stejném poměru a ve stejné normalizované registraci, ale se skutečnou novou nativní jemností hran alespoň783x777px, ideálně1024x1024. Žádné následné umělé zvětšení; potřebujeme nativní obrazové detaily pro složení šesti částí.
Výřez obsahuje část stejné přesně18leté dospělé zdravotnice: spodní část rukavic/rukávů, opasek a horní sukni; při levé hraně také část pacientovy vlastní paže. Právě tyto původní kontakty a jejich vzájemné překrytí zachovej beze změny. Nevytvářej další ruku, prsty, oděv nebo postavu. Horní/levý/spodní okraj jsou pokračováním zdrojové kresby.
Zachovej PŘESNOU původní geometrii celého výřezu: siluety, obrysy, pózu, perspektivu, proporce, umístění všech tvarů, oděrky, černé a bílé plochy, prázdné okraje a všechny průchody čar přes hrany. Nezoomuj, nerecentruj, nezvětšuj postavu uvnitř obrázku, nevkládej celé původní figury a neprodlužuj výřez. Okolní dvanáctipixelový původní přesah je důležitý pro navazující sousední části. Nezaměň tile za celý panel. Výřez se později vrátí na své přesné původní místo; žádné nové okolí, změněný děj, nové pózy nebo rekvizity.
PŘÍLOHA2 skutečné tent_ink.png je POUZE TECHNIKA PERA: proměnlivá ruční kontura, vybrané černé akcenty, velké klidné bílé plochy a řídká nosná směrová šrafura. Z něj nepřebírej žádné postavy, účesy, nábytek, kompozici, papír ani povrchové artefakty. Zachovej konkrétní původní kresbu v příloze1; vyšší rozlišení slouží čistším původním čarám a oděrům, nepřidávej hustou šrafuru, svaly, podrobnosti kůže, nové stíny nebo anatomické detaily. Stejná jednoduchá klidná perokresba a původní běžná mladá postava, žádná fotorealistická pleť, starší tvář, šedé modelování nebo airbrush.
Výstup transparentní RGBA: skutečné alpha0 vně původní siluety a v mezerách, neprůhledná BÍLÁ uvnitř původního těla/oděvu/lavoru a černá kresba. Nemaž bílé vnitřky ani nezanechávej plovoucí černé tahy. Zachovej skutečné původní průhledné okraje, žádný šedý závoj, papírový obdélník, šachovnice, podlahový stín nebo halo. Žádný text, bublina, rámeček, číselná mřížka či vodotisk. Jen tento přesný díl, stejně oříznutý, na stejném poměru, při nové nativní jemnosti kresby.
```

Vstupy v přesném pořadí:

- `/Users/landrisek/workspace/my-red-star/exports/sources/P4W2-daniel07B-slicer-12/r2c2-reference.png`
- `/Users/landrisek/workspace/my-red-star/04_objects/tent/ink/tent_ink.png`

### r3c1

```text
Use case: precise-object-edit, registrovaný detailní upscale existujícího ink objektu po překrývajících se dílech.
PŘÍLOHA1 je JEDINÝ EDITOVANÝ VÝŘEZ r3c1 velikosti260x260px z originálu1024x1024. Vrať PŘESNĚ TENTO VÝŘEZ na stejném poměru a ve stejné normalizované registraci, ale se skutečnou novou nativní jemností hran alespoň780x780px, ideálně1024x1024. Žádné následné umělé zvětšení; potřebujeme nativní obrazové detaily pro složení šesti částí.
Výřez obsahuje dolní nohy a bosá chodidla stejného přesně18letého dospělého Daniela a původní lavor s vodou. Zachovej nášlap obou vlastních nohou, původní vodní kruhy, okraj a dno lavoru, původní odřeniny a všechna křížení hran. Vpravo a nahoře kresba pokračuje dále, žádné nové konce.
Zachovej PŘESNOU původní geometrii celého výřezu: siluety, obrysy, pózu, perspektivu, proporce, umístění všech tvarů, oděrky, černé a bílé plochy, prázdné okraje a všechny průchody čar přes hrany. Nezoomuj, nerecentruj, nezvětšuj postavu uvnitř obrázku, nevkládej celé původní figury a neprodlužuj výřez. Okolní dvanáctipixelový původní přesah je důležitý pro navazující sousední části. Nezaměň tile za celý panel. Výřez se později vrátí na své přesné původní místo; žádné nové okolí, změněný děj, nové pózy nebo rekvizity.
PŘÍLOHA2 skutečné tent_ink.png je POUZE TECHNIKA PERA: proměnlivá ruční kontura, vybrané černé akcenty, velké klidné bílé plochy a řídká nosná směrová šrafura. Z něj nepřebírej žádné postavy, účesy, nábytek, kompozici, papír ani povrchové artefakty. Zachovej konkrétní původní kresbu v příloze1; vyšší rozlišení slouží čistším původním čarám a oděrům, nepřidávej hustou šrafuru, svaly, podrobnosti kůže, nové stíny nebo anatomické detaily. Stejná jednoduchá klidná perokresba a původní běžná mladá postava, žádná fotorealistická pleť, starší tvář, šedé modelování nebo airbrush.
Výstup transparentní RGBA: skutečné alpha0 vně původní siluety a v mezerách, neprůhledná BÍLÁ uvnitř původního těla/oděvu/lavoru a černá kresba. Nemaž bílé vnitřky ani nezanechávej plovoucí černé tahy. Zachovej skutečné původní průhledné okraje, žádný šedý závoj, papírový obdélník, šachovnice, podlahový stín nebo halo. Žádný text, bublina, rámeček, číselná mřížka či vodotisk. Jen tento přesný díl, stejně oříznutý, na stejném poměru, při nové nativní jemnosti kresby.
```

Vstupy v přesném pořadí:

- `/Users/landrisek/workspace/my-red-star/exports/sources/P4W2-daniel07B-slicer-12/r3c1-reference.png`
- `/Users/landrisek/workspace/my-red-star/04_objects/tent/ink/tent_ink.png`

### r3c2

```text
Use case: precise-object-edit, registrovaný detailní upscale existujícího ink objektu po překrývajících se dílech.
PŘÍLOHA1 je JEDINÝ EDITOVANÝ VÝŘEZ r3c2 velikosti261x260px z originálu1024x1024. Vrať PŘESNĚ TENTO VÝŘEZ na stejném poměru a ve stejné normalizované registraci, ale se skutečnou novou nativní jemností hran alespoň783x780px, ideálně1024x1024. Žádné následné umělé zvětšení; potřebujeme nativní obrazové detaily pro složení šesti částí.
Výřez obsahuje dolní část sukně, dvě kotníky/boty stejné přesně18leté dospělé zdravotnice a malou pravou část původního lavoru. Zachovej přesně obě původní boty, sukni, všechny záhyby a původní obrys lavoru. Vlevo a nahoře kresba pokračuje dále, žádné nové konce.
Zachovej PŘESNOU původní geometrii celého výřezu: siluety, obrysy, pózu, perspektivu, proporce, umístění všech tvarů, oděrky, černé a bílé plochy, prázdné okraje a všechny průchody čar přes hrany. Nezoomuj, nerecentruj, nezvětšuj postavu uvnitř obrázku, nevkládej celé původní figury a neprodlužuj výřez. Okolní dvanáctipixelový původní přesah je důležitý pro navazující sousední části. Nezaměň tile za celý panel. Výřez se později vrátí na své přesné původní místo; žádné nové okolí, změněný děj, nové pózy nebo rekvizity.
PŘÍLOHA2 skutečné tent_ink.png je POUZE TECHNIKA PERA: proměnlivá ruční kontura, vybrané černé akcenty, velké klidné bílé plochy a řídká nosná směrová šrafura. Z něj nepřebírej žádné postavy, účesy, nábytek, kompozici, papír ani povrchové artefakty. Zachovej konkrétní původní kresbu v příloze1; vyšší rozlišení slouží čistším původním čarám a oděrům, nepřidávej hustou šrafuru, svaly, podrobnosti kůže, nové stíny nebo anatomické detaily. Stejná jednoduchá klidná perokresba a původní běžná mladá postava, žádná fotorealistická pleť, starší tvář, šedé modelování nebo airbrush.
Výstup transparentní RGBA: skutečné alpha0 vně původní siluety a v mezerách, neprůhledná BÍLÁ uvnitř původního těla/oděvu/lavoru a černá kresba. Nemaž bílé vnitřky ani nezanechávej plovoucí černé tahy. Zachovej skutečné původní průhledné okraje, žádný šedý závoj, papírový obdélník, šachovnice, podlahový stín nebo halo. Žádný text, bublina, rámeček, číselná mřížka či vodotisk. Jen tento přesný díl, stejně oříznutý, na stejném poměru, při nové nativní jemnosti kresby.
```

Vstupy v přesném pořadí:

- `/Users/landrisek/workspace/my-red-star/exports/sources/P4W2-daniel07B-slicer-12/r3c2-reference.png`
- `/Users/landrisek/workspace/my-red-star/04_objects/tent/ink/tent_ink.png`

### repair-upper

```text
Use case: precise-object-edit, lokální oprava spojů Sliceru.
PŘÍLOHA1 je PŘESNÝ OPRAVOVANÝ VÝŘEZ složené perokresby, rozměry1440x960 a poměr3:2. Zachovej celé plátno, jeho poměr i PŘESNOU REGISTRACI a vrať nativní PNG nejméně1440x960, ideálně1536x1024. Nezoomuj, necentruj a nepřidávej okolí. Oprav pouze jasně rozpojené tahy na švech tak, aby stávající postavy měly souvislé přirozené obrysy. Žádný redesign nebo nová kresba celé pózy. Vnější souvislý okraj kontextu alespoň140px a všechny průchody čar přes hrany zachovej přesně; oprava se bude spojovat uvnitř těchto ochranných pásů.
Oprav především přerušené obrysy pravé hrudi/ramene, obou boků trupu/paží a připojení rukavic/košile přes vodorovný šev přibližně v místním y500..560 a případná navazování u místního x680. Správně propoj stávající tahy přes viditelné bílé mezery, hladké souvislé ručně kreslené obrysy. Celé hlavy a polohy těl jsou již určené; obličej Danielův při horní levé hraně a zdravotnice nahoře vpravo nijak neměň. Všechny vlastní paže a rukavice patří původním postavám ve stejném úchopu.
Daniel i zdravotnice jsou dospělí přesně18 let, stejné mladé hladké tváře, běžné mladé postavy. Jde o PŮVODNÍ věcnou komiksovou ošetřovatelskou scénu. Zachovej všechny původní části těl, vlastní ruce, přirozené zakrytí, oděvy, stávající povrchové odřeniny a obsah bez přidání anatomických detailů nebo nové změny oblečení. Žádné vlastní prsty nebo anatomii nepřekresluj kvůli jinému ději. Černá původní perokresba a neprůhledné bílé vnitřní plochy mají zůstat stejným stylem.
PŘÍLOHA2 actual tent_ink.png je pouze technika spojovaných linek: živá proměnlivá ruční čára, řídká nosná šrafura, klidné bílé plochy a vybrané černé stíny. Z druhé přílohy nekopíruj žádné lidi, účesy, nábytek, příběh ani barvu papíru. Stávající tváře, proporce a pózy první přílohy jsou uzamčené; měň jen chybné spojení sousedních tahů.
Skutečný transparentní RGBA výstup, alpha0 vně původních siluet a v mezerách; neprůhledné bílé tělo, oděvy a lavor. Neudělej bílé vnitřky průhledné. Bez halo, šachovnice, pozadí, papíru, podlahy, jiných lidí či předmětů, textu, bublin a rámečku. Zachovej přesnou pozici/tvar vnějšího okraje opravy. Pouze plynulá kontinuita několika přerušených obrysů na existujících švech, vše ostatní beze změny.
```

Vstupy v přesném pořadí:

- `/Users/landrisek/workspace/my-red-star/exports/sources/P4W2-daniel07B-slicer-12/repair-upper-reference.png`
- `/Users/landrisek/workspace/my-red-star/04_objects/tent/ink/tent_ink.png`

### repair-lower

```text
Use case: precise-object-edit, lokální oprava spojů Sliceru.
PŘÍLOHA1 je PŘESNÝ OPRAVOVANÝ VÝŘEZ složené perokresby, rozměry1440x960 a poměr3:2. Zachovej celé plátno, jeho poměr i PŘESNOU REGISTRACI a vrať nativní PNG nejméně1440x960, ideálně1536x1024. Nezoomuj, necentruj a nepřidávej okolí. Oprav pouze jasně rozpojené tahy na švech tak, aby stávající postavy měly souvislé přirozené obrysy. Žádný redesign nebo nová kresba celé pózy. Vnější souvislý okraj kontextu alespoň140px a všechny průchody čar přes hrany zachovej přesně; oprava se bude spojovat uvnitř těchto ochranných pásů.
Oprav přerušené vnější obrysy kolem obou kolen/nohou a po obou stranách sukně přibližně v místním y180..290; souvisle spoj existující křivky bez schůdků a mezer. Případné spojení pravé části okraje původního lavoru kolem místního x680 také hladce naváže, jeden původní lavor a stejná voda. Zbytek původních kolen, lýtek, povrchových odřenin, kotníků, bosých chodidel a dvě původní boty zdravotnice ponech přesně. Žádné jiné konce, boty, nohy nebo záhyby.
Daniel i zdravotnice jsou dospělí přesně18 let, stejné mladé hladké tváře, běžné mladé postavy. Jde o PŮVODNÍ věcnou komiksovou ošetřovatelskou scénu. Zachovej všechny původní části těl, vlastní ruce, přirozené zakrytí, oděvy, stávající povrchové odřeniny a obsah bez přidání anatomických detailů nebo nové změny oblečení. Žádné vlastní prsty nebo anatomii nepřekresluj kvůli jinému ději. Černá původní perokresba a neprůhledné bílé vnitřní plochy mají zůstat stejným stylem.
PŘÍLOHA2 actual tent_ink.png je pouze technika spojovaných linek: živá proměnlivá ruční čára, řídká nosná šrafura, klidné bílé plochy a vybrané černé stíny. Z druhé přílohy nekopíruj žádné lidi, účesy, nábytek, příběh ani barvu papíru. Stávající tváře, proporce a pózy první přílohy jsou uzamčené; měň jen chybné spojení sousedních tahů.
Skutečný transparentní RGBA výstup, alpha0 vně původních siluet a v mezerách; neprůhledné bílé tělo, oděvy a lavor. Neudělej bílé vnitřky průhledné. Bez halo, šachovnice, pozadí, papíru, podlahy, jiných lidí či předmětů, textu, bublin a rámečku. Zachovej přesnou pozici/tvar vnějšího okraje opravy. Pouze plynulá kontinuita několika přerušených obrysů na existujících švech, vše ostatní beze změny.
```

Vstupy v přesném pořadí:

- `/Users/landrisek/workspace/my-red-star/exports/sources/P4W2-daniel07B-slicer-12/repair-lower-reference.png`
- `/Users/landrisek/workspace/my-red-star/04_objects/tent/ink/tent_ink.png`

## Evidence a náhledy

- Stav pokusu a skutečné odmítnutí: `00_draft/storyplot/P4W2-daniel-closer-no-basin-12/upscale-status.json`.
- Celé kanonické revize před/po a aktivní posun: `00_draft/storyplot/P4W2-daniel-closer-no-basin-12/position.json`.
- Plan, sestavení, šest native recordů a přesné requestJSON jsou zachované vedle těchto záznamů. Scratch raw PNG a neusazená sestava zůstávají pouze v `exports/sources/P4W2-daniel07B-slicer-12/`.
- Náhled požadované geometrie bez schváleného rozlišení: `exports/P4W2-daniel-closer-no-basin-12/P4W2-layout-130.png`.
- Skutečný aktivní posun bez zvětšení: `exports/P4W2-daniel-closer-no-basin-12/P4W2-active-no-basin.png`.
