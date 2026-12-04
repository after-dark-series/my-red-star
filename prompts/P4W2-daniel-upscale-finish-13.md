# P4W2 — druhý požadavek na upscale; skutečné výsledky

2026-11-23. Autor znovu požádal „Jeste upscale“. Zdroj07B, živá vrstva x976/y118/scale1 a všechny aktivní kanonické podklady zůstaly beze změny. Žádná nehotová sestava nebyla publikována.

Navázáno na šest hotových native tile odpovědí z pokusu12. Dolní oprava je skutečně průhledná (šedé RGB v okolí má alpha0), ale neshoda siluety0.879 je pod defaultním repair floor0.93. Byla reverzibilně vyzkoušena výslovná scratch tolerance0.87 pro vizuální kontrolu. Kolena se zlepšila, ale nová mezera vznikla na levém okraji lavoru; trial je odmítnutý a není v knihovně ani v kanonické stránce. Nejde o přijaté snížení kvality.

Nový opravný výřez omezený na hlavy, horní trup a paže neobsahoval intimní oblast. Úspěšný native1536×1024 PNG byl zachovaný byte-for-byte; použít se měl pouze native pruh1536×320 v boxu1500,850,2940,1150, aby tváře a dolní tělo zůstaly nezměněné. Přesná neshoda siluety0.8435 opět neprošla0.93; oprava nebyla aplikována. Prompty nevyžadovaly změnu pózy, oděvu nebo zakrytí.

Poté připraven alternativní JEDNODÍLNÝ upscale celého spojeného objektu v jednom portrétním výřezu, factor2, bez spojů. Vracený native cíl994×1460 by umožnil pracovní měřítko1.3 nad minimem300PPI, s600PPI rezervou stále pending. ImageGen ale výstup odmítl jako sexual, requestID6c1725b6-1f00-4b3c-9e79-c94d086fb1a3. Žádný PNG z tohoto požadavku nevznikl a stejný požadavek se neopakoval.

Aktuálně položená otázka pro autora: zda chce hlavně větší původní kresbu v pracovní kompozici i za230.8PPI pod projektovým limitem300PPI, nebo zachovat limit. Zvětšený náhled geometrie je hotový, ale změna kanonické stránky ani kvality se bez této volby neprovedla. Tisková evidence,300/600PPI nastavení, source bytes/alpha a guard nebyly obejity nebo přepsány.

## Přesné skutečné požadavky — vestavěný ImageGen

### chest-request.json

```text
Use case: precise-object-edit, continuous ink outlines.
PŘÍLOHA1 je PŘESNÝ VÝŘEZ horní části existující komiksové kresby. Oba dospělí, Daniel a zdravotnice, jsou přesně18 let, mladé hladké tváře a běžné mladé postavy. Zachovej celý výřez3:2 a přesnou normalizovanou registraci, vrať nativní PNG nejméně1440x960, ideálně1536x1024. Žádné zoomování, přesunutí, změna pózy, přidání částí těl nebo nového děje.
ÚKOL: oprav několik PŘERUŠENÝCH ČERNÝCH OBRYSŮ ve spodní třetině reference. V místech přibližně y780..860 navazují dvě části kresby; bílé mezery ve vnějších čarách Danielovy pravé paže vlevo, jeho boku a paže pod rukavicí musí být propojeny do plynulých původních křivek. Kolem x650..720/y600..850 navážou také původní čáry rukavic a rukávů přes druhý spoj. Doplň chybějící krátké úseky spojitých čar a odstraň bílé zářezy/ostré schůdky; zachovej konkrétní původní anatomii, každé rameno, loket, dvě vlastní pacientovy paže a dvě vlastní rukavice zdravotnice se stejnými prsty a kontakty. Žádný nový tvar svalů, oděvu nebo držení rukou.
UZAMKNI vše mimo tyto malé zlomy: obě hlavy a výrazy, původní krátké vlasy Daniela a drdol zdravotnice, natočení tváří, přesné polohy figur, trup, suché povrchové odřeniny a košili zdravotnice, všechny černé/bílé plochy a původní řídké šrafy. Vnější80px kontext a průchody tahů přes vnější okraje jsou přesně stejné. Použije se pouze spodní úzký pruh kolem spojů, ostatní původní obraz nebude touto odpovědí nahrazen.
PŘÍLOHA2 actual tent_ink.png je jen TECHNIKA PERA: proměnlivá ruční kontura, selektivní černé akcenty, klidná bílá a krátké řídké směrové šrafy. Nepřenášej z ní lidi, účesy, vybavení, kompozici ani tón papíru; nedělej stylovou konverzi. Zachovej přesnou konkrétní kresbu přílohy1.
Výstup transparentní RGBA: skutečné alpha0 okolí a mezery, neprůhledné bílé vnitřky kůže, rukavic a košile, původní černá perokresba. Bez pozadí, šedého závoje, papíru, šachovnice, přidaných postav, pokračování těla mimo tento původní ořez, podlahy, stínu, písma, bublin, rámečků nebo vodotisku. Pouze hladká kontinuita několika přerušených linek ve stávajícím výřezu.
```

Vstupy v pořadí:

- `/Users/landrisek/workspace/my-red-star/exports/sources/P4W2-daniel07B-slicer-12/repair-chest-13-reference.png`
- `/Users/landrisek/workspace/my-red-star/04_objects/tent/ink/tent_ink.png`

### single-upscale-request.json

```text
Use case: precise-object-edit, zvýšení nativní jemnosti existujícího ink objektu.
PŘÍLOHA1 je CELÝ PŮVODNÍ SPOJENÝ OBJEKT Daniela, zdravotnice a lavoru, ve výřezu497x730 s průhlednými okraji. Vrať tentýž celý výřez na stejném portrétním poměru497:730, se skutečnými novými nativními detaily ALESPOŇ994x1460px, ideálně1024x1536. Nejde o jinou pózu ani novou scénu. Celá sestava se později vrátí do původního registrovaného plátna.
Zachovej VŠECHNY PŮVODNÍ NORMALIZOVANÉ SOUŘADNICE A PROPORCE: celou hlavu a sklon pohledu Daniela, jeho krátké tmavé vlasy a mladou tvář, celý trup, obě jeho vlastní paže a ruce, přesné původní zakrytí vlastní rukou, postoje obou vlastních nohou, obě bosá chodidla a celý původní lavor s vodou. Nepřidávej žádné anatomické detaily nebo další odhalení, neměň oděv či existující zakrytí. Původní suché povrchové odřeniny pravého ramene/paže, boku a pravé nohy zůstávají stejnými skvrnami na stejných místech, žádné nové rány. Daniel a zdravotnice jsou dospělí PŘESNĚ18 LET, stejné mladé hladké tváře a běžné mladé postavy.
Zachovej PŘESNĚ celou oblečenou zdravotnici vpravo: její vlastní drdol, tvář, sklopený pozorný pohled, dvoukapsovou košili s ohrnutými rukávy, opasek, celou dlouhou sukni, obě vlastní nohy a dvě boty. Obě její celé vlastní rukavice dál drží Danielovu zdravou levou paži na STEJNÝCH dvou kontaktech, horní u nadloktí a dolní u předloktí; každý prst, zápěstí a vlastní paže souvisle navazuje do jejího vlastního rukávu a ramene. Právě dvě vlastní ruce každé postavy a dva fyzické kontakty, žádné další ruce nebo prsty.
Celý jeden původní lavor zůstává dole, pravé chodidlo mírně nad jeho okrajem, levé ve vodě, stejné polohy kotníků a původní vlnky vody. Nevypouštěj žádnou část postav, bot, rukavic nebo lavoru, neodděluj je do různých obrázků, nerozšiřuj scénu. Stejná perspektiva, přesné proporce a původní průhledné vnější okraje. Žádné recenterování, zoom nebo jiné uspořádání, žádné rozbití do mřížky/švů.
PŘÍLOHA2 actual tent_ink.png je POUZE technika pera: proměnlivá ruční kontura, vybrané černé akcenty, klidné bílé plochy a řídká směrová šrafura. Tato technika má zvýšit jemnost původních existujících linií; nepřebírej lidi, účesy, vybavení, papír ani kompozici druhé přílohy a neprováděj nový stylový redesign. Nezahusťuj šrafování, nepřidávej svalovou modelaci, fotorealistickou pleť nebo šedý airbrush. Zachovej konkrétní první kresbu a všechny kontakty, jen jemnější nativní obrysy.
Výstup JEDEN skutečně transparentní RGBA PNG celého spojeného objektu, minimálně994x1460 nativníchpixelů, stejný poměr497:730 a stejná normalizovaná registrace. Původní dvanáctipixelový přesah ve výřezu zůstane v normalizovaně stejném místě. Alpha0 všude v původním okolí a mezerách; neprůhledná BÍLÁ kůže, rukavice, košile, sukně, boty a lavor, černá perokresba. Bílé vnitřky nesmí být průhledné. Bez pozadí, šedého závoje, halo, šachovnice, jiné scény, podlahy, stínu na zemi, přidaných lidí/předmětů, textu, bublin, rámečků, značek a vodotisku. Nic nového neskládej, zachovej původní objekt jako jeden souvislý nativní výstup.
```

Vstupy v pořadí:

- `/Users/landrisek/workspace/my-red-star/exports/sources/P4W2-daniel07B-single-upscale-13/r1c1-reference.png`
- `/Users/landrisek/workspace/my-red-star/04_objects/tent/ink/tent_ink.png`


Podrobný status, raw hashe, skutečné guard výsledky a původní aktivní transform: `00_draft/storyplot/P4W2-daniel-upscale-finish-13/status.json`. Jediný akceptovatelný aktivní PNG je nadále původní07B; scratch opravy a sestavy se nesmějí automaticky přebírat do04_objects.
