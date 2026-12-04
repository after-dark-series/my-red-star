# P4W2 — pouze roztržený pravý bok slipů

2026-11-23. Autor žádá přesně zachovat poslední společnou vrstvu03, ale slipy mají být roztržené na pravém boku. Pravý bok je anatomicky pravá strana nositele, v předním pohledu na prázdný oděv vlevo v obraze. Dvě holé ruce Petry a dvě rukavice zdravotnice i všechny úchopy zůstávají.

## Přesný prompt — vestavěný ImageGen

```text
Use case: precise-object-edit.
Edituj PŘÍLOHU1 P4W2-nurse-03.png. Autor výslovně žádá PŘESNĚ ZACHOVAT CELÝ TENTO OBRÁZEK, změnit pouze pravý boční díl držených bílých slipů. Nejde o novou kompozici nebo nové figury.
JEDINÁ ZMĚNA: bílé PRÁZDNÉ SLIPY podávané zdravotnicí Petře musí mít zřetelně ROZTRŽENÝ ANATOMICKY PRAVÝ BOK nositele. Slipy jsou předním dílem k divákovi, takže pravý bok nositele je LEVÝ OKRAJ TĚCHTO SLIPŮ V OBRAZE, pod Petřinou přijímající pravou holou rukou. Nezaměň pravý bok oděvu za opačnou stranu obrázku.
V malém místě přibližně x115..175/y750..830 na plátně1293x1216 přeruš pravý boční spoj látky mezi bočním pasem a pravým otvorem pro nohu: zřetelná krátká otevřená trhlina na boku, dva nepravidelné oddělené ROZTŘEPENÉ okraje a drobné uvolněné nitě. Z boku je kus látky utržený/rozpojený, nikoli jen kresba černé šmouhy, šrafovaná skvrna nebo drobný kulatý otvor uprostřed. Trhlinu ukaž jako skutečné poškození bočního švu. Zachovej stále JEDNY CELISTVÉ PRÁZDNÉ SLIPY s předním dílem, pasem a dvěma otvory pro nohy, jen jeden pravý boční spoj je roztržený. Neproměň je v hadr nebo ručník, neroztrhej střed ani celý pas a nepřidej další prádlo. Nech obě stávající vlastní ruce na PŘESNĚ TÝCHŽ úchopech pasu; malá trhlina leží pod úchopem, prsty ani zápěstí se kvůli ní nepřesouvají.
UZAMKNI VŠECHNO OSTATNÍ Z PŘÍLOHY1: tváře, výrazy, natočení hlav, vlasy, culík Petry, drdol zdravotnice, celá těla, oděvy na ženách, sed, všechny kontury a kresbu mimo tuto malou oblast slipů, dva celé kusy drženého prádla, jejich velikosti/polohy a všechny kontakty. Petřina LEVÁ HOLÁ ruka dál drží TMAVÉ POTRHANÉ KRAŤASY u jejího pasu; její PRAVÁ HOLÁ ruka dál přebírá BÍLÉ SLIPY. Petra NIKAM NEUKAZUJE a má právě dvě vlastní souvislé paže/ruce. Zdravotnice vlastní PRAVOU RUKAVICÍ dál podává stejné slipy; druhá LEVÁ RUKAVICE zůstává na jejím klíně. Přesně ČTYŘI VLASTNÍ RUCE CELKEM, žádné přidané ukazování, prsty nebo ruka.
Obě plně oblečené ženy jsou dospělé PŘESNĚ18 LET, stejné hladké mladé tváře, jemné rysy a obyčejné mladé postavy. Jejich vzhled se nemění. PŘÍLOHA2 skutečné tent_ink.png je pouze technika pera pro malé nové roztřepené okraje: živá proměnlivá čára, vybrané černé akcenty, klidné bílé a řídká šrafura. NEPROVÁDĚJ další překreslení/stylovou konverzi a nepřebírej z druhé přílohy lidi ani okolí.
Vrať JEDEN transparentní RGBA PNG na PŘESNĚ STEJNÉM PLNÉM1293x1216 plátně a ve stejné pixelové registraci jako příloha1. Žádné zoomování, posunutí, ořez, zvětšení nebo nové usazení. Obě ženy, všechny čtyři jejich vlastní ruce, celé bílé slipy i celé tmavé kraťasy a všechny fyzické kontakty zůstávají JEDEN OBYČEJNÝ SPOJENÝ OBJEKT. Skutečné alpha0 okolí a mezery, neprůhledná bílá kůže/oděvy a černá perokresba. Pravá třetina plátna nadále prázdná průhledná. Bez Daniela, další osoby, nábytku, kulisy, podlahy, stínu, papíru, šedého závoje, šachovnice, písma, bubliny, rámečku či vodotisku. Oprav jen roztržený pravý bok prádla a vše ostatní přesně zachovej.
```

Vstupy v pořadí:

- `04_objects/nurse/foglar/P4W2-nurse-03.png`
- `04_objects/tent/ink/tent_ink.png`

Předchozí nativní PNG03, přesné prompty a tvorbové snapshoty zůstávají zachované. Nový vrácený PNG se kopíruje beze změny bajtů/alpha a bez resamplingu, s původními jednotnými XML transformy.

## Nativní výsledek a omezení přesnosti

`04_objects/nurse/foglar/P4W2-nurse-04.png` — nativní1294×1216 RGBA, SHA-256 `044038b4f23cbbeefd6212cd4ecec6d2523b4ecfd8c41fdfd4a8b03e4043482c`. Bajty a alpha jsou beze změny z nativního návratu. Výstup má proti rodiči03 jeden pixel navíc na šířku; žádné následné převzorkování neproběhlo. Původní jednotné XML měřítko, posun, clip a pořadí se zachovávají.

Pravý bok nositele, v předním pohledu vlevo v obraze pod Petřinou přijímající rukou, je nyní rozevřený s nepravidelnými roztřepenými okraji. Pózy, čtyři vlastní ruce a jejich úchopy, hlavy, postavy, dva kusy prádla a jeden společný objekt jsou vizuálně zachované. ImageGen přesto mírně změnil další kontury, vlasové akcenty a šrafy; nelze tvrdit pixelovou totožnost mimo editovaný bok. Tento limit byl autorovi výslovně sdělen.

Nová04 je vypnutý kandidát,03 zůstává zachovaný autorem vybraný základ před lokální opravou. Aktivní prázdné P4W2, všechny jiné výřezy i frozen tvorbové snapshoty jsou obrazově/strukturálně nezměněné. Nativní vzorkování při původním měřítku asi509 efektivníchPPI; cílových600PPI a produkční tiskové schválení zůstávají nedokončené.

Přesný request, vstupní hashe, nativní záznam, celé soubory před/po a guard/frame/pixel kontroly: `00_draft/storyplot/P4W2-briefs-right-tear-10/creation.json`. Náhled: `exports/P4W2-briefs-right-tear-10/P4W2-women-04.png`.

## Aktivace 2026-11-23

Autor schválil předloženou04 a zadal „Zapni jeho“.04 je nyní aktivní v P4W2 s původním stanem/lehátkem a původní samostatnou židlí. Původní PNG04 bajty/alpha i posuny, měřítka, clip a pořadí zůstávají přesně jako v posouzeném náhledu. Celé aktivní P4W2 je pixelově totožné s tímto náhledem; všechny pixely mimo okno, ostatní vrstvy a frozen generation subtree zůstávají nezměněné. Staré02/03 jsou vypnutá historie. Samostatný Daniel zatím nemá nový PNG a tato aktivace jej nevytváří. Produkční tiskové schválení zůstává oddělené.

Úplné revize před/po, souhlasy, nativní hashe a výsledky publikace/frame/pixel kontrol: `00_draft/storyplot/P4W2-briefs-right-tear-10/activation/activation.json`. Aktuální náhled: `exports/P4W2-briefs-right-tear-10/P4W2-active.png`.
