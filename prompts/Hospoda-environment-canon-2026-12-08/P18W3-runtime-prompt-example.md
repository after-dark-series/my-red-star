<!-- Deterministic read-only prompt build example. NOT another MODEL call. -->
Cílový styl je Foglar. Následující požadavky na médium mají přednost před médiem referencí, starším Appearance a označením storyboard ve starších pokynech; identita, geometrie a stav obličeje zůstávají závazné.
Compose one complete classic adventure-comic BLACK-AND-WHITE pen-and-ink drawing. Use the XML scene, shared camera and contacts for placement and pose; references preserve identities and important shapes. Blank faces must remain completely blank. Use one consistent ink hand across architecture AND figures. Hair, ears, hands and clothing need the same lively, slightly broken ink strokes and selective irregular hatching as the room. Avoid polished vector-like contours, uniform surface rendering and soft graphite modelling. Warm aged paper is a separate page layer; keep this raster neutral with opaque white interiors. Background comes from the XML scene; never replace the complete scene with a chroma-key cutout.

# STYL — FOGLAR

Projektový styl `foglar`: klasická dobrodružná komiksová perokresba s jemně
zažloutlým papírem v hotové stránce. Hlavní obrazovou předlohou je
`04_objects/tent/unclassified/generated-image-1795163667633.png`.
Přesný soubor a jeho hash ověřuje `prompts/foglar.yaml`.

## RUKOPIS A OBRAZOVÁ PŘEDLOHA

Použij živou, místy přerušenou či lehce zdvojenou perovou linku, přirozeně
proměnlivou tloušťku a volné směrové šrafování. Ponech otevřené světlé plochy
a několik účelných černých akcentů. Zjednodušuj tváře, vlasy, anatomii, záhyby
i nábytek výběrem potřebných tahů. Oči mají přirozenou velikost a výraz odpovídá
činnosti; nezvýrazňuj je kosmeticky. Vlasy nejsou lesklý povrch.

Stan je měkká plátěná konstrukce naznačená několika švy, záhyby a tyčemi.
Omez pravidelné vykreslování prken, křížové šrafovací sítě, tečkování a textury
na každém povrchu. Nevytvářej uhlazené vektorové kontury, technický nákres,
měkké grafitové modelování ani digitální přechody. Vyšší rozlišení není důvod
přidávat detail. Rukopis prostorů a postav musí být společný.

## IDENTITA A OBSAH

Daniel, Petra, Spike i zdravotnice mají všichni přesně 18 let a mají tak i vypadat.
Kresli mladé hladké tváře, měkčí líce, jemné rysy a běžné mladé postavy s úsporným
modelováním tváře. Dřívější avatar drží účes, oblečení a rozpoznávací znaky;
případný starší dojem jeho tváře není věkovým zadáním. Dobový rukopis znamená
stáří kreslířské tradice, nikoli lidí.

Vlastní schválený avatar drží totožnost, účes a charakteristické proporce postavy.
Hlavní stylová předloha drží rukopis; uhlazenější kresba avatara jej nepřebíjí.
Aktuální scéna drží výraz, gesto a stav oblečení. Nevkládej jinou postavu,
nahotu, oděv, vybavení, kameru nebo rozestavení jen proto, že jsou ve stylové
předloze. Případné hlavy výslovně bez rysů musí zůstat bez rysů.

## PAPÍR A SAMOSTATNÉ VRSTVY

Hotová stránka má lehký teplý krémový tón staršího papíru, nikoli sytě hnědou
sépii. V projektu jej vytváří samostatná stránková vrstva papíru `#F4E8D2`
s prolnutím multiply. Proto samotnou kresbu dodávej neutrálně černou s krycími
bílými vnitřními plochami; nepřidávej do každé postavy další barevný filtr.
Nevkládej do PNG papírové obdélníky, skvrny ani zažloutlé halo.

Samostatný objekt zachovává skutečnou průhlednost okolí a otvorů mezi končetinami.
Celá kompozice zachovává kompletní scénu a její světlé plochy. Papír je společný
podklad a tón hotové stránky, nikoli další barva oblečení či pleti.

## MĚŘÍTKO A ROLE PŘÍLOH

Vazby a pořadí příloh určuje konkrétní zadání: obsahová předloha, styl,
identita a případný kontext okna. Kontext drží měřítko a kontakty, nepřidává
do samostatného objektu okolní postavy nebo zařízení. Nová kresba potřebuje
600 efektivních PPI v plánovaném umístění; interpolace ani DPI tag detail nepřidá.
Vygeneruj jednu úplnou scénu podle Description.

Výstup: jeden PNG panel P18W3, 1516 × 1426 px, rezerva 600 PPI.
Zachovej poměr stran 758:713, bez rámečku a přidaných okrajů.
WindowSize a VisibleArea jsou technické rozměry a výsledný viditelný otvor v pixelech okna.
Důležité části scény umísti dovnitř tohoto otvoru; okolí polygonu bude oříznuté.
Description je JEDINÝ obsahový popis okna: určuje scénu, kameru, pózy, pohledy, kontakty i vztahy.
Objects obsahuje pouze identifikaci členů a přiřazení jejich obrazových podkladů. Není dalším zadáním póz.
Nevytvářej nápisy, bubliny, titulky, zvukové efekty ani watermarky.

ZÁVAZNOST PŘEDLOH
Všechny přiložené podklady jsou závazné ve své přidělené roli a uvedeném přiřazení. Source přiřazuje konkrétní objekt k příloze. Doplňkové reference upřesňují totožnost, vzhled a prostředí. Alternativní kresby téhož objektu nezakládají další postavy ani další scény.
POSTAVY: Zachovej totožnost, anatomické proporce, tělesnou stavbu, účes, oblečení a stav obličeje. Póza, ruce, nohy, natočení a pohled se řídí Description. Prázdnému obličeji nepřidávej rysy.
PEVNÉ PŘEDMĚTY A PROSTŘEDÍ: Zachovej skutečnou fyzickou geometrii, proporce, objemy, konstrukci, počet a uspořádání částí i charakteristické hrany, plochy a pukliny. Jiný úhel, perspektiva, měřítko nebo výřez může změnit promítnutý obrys, nikoli samotný objekt. Nízký skalní plácek se nesmí změnit ve vysokou stěnu. Stylizace neopravňuje k nahrazení předlohy jiným podobným objektem.
Původní rozměry samostatných příloh neurčují vzájemné měřítko postav. Sestav soudržný obraz, nikoli koláž.

PŘÍLOHY
- Attachment 1: Source pro objekt petra (petra-avatar-pioneer-short-skirt-03.png)
- Attachment 2: Source pro objekt adela (adela-avatar-fuller-leg-contours-hatching-11.png)
- Attachment 3: Source pro objekt mistni-a (mistni-a-young-adult-canon-proposal-white-LOCAL06.png)
- Attachment 4: Source pro objekt mistni-b (mistni-b-distinct-head-proposal-white-LOCAL08.png)
- Attachment 5: Source pro objekt mistni-c (mistni-c-young-adult-canon-proposal-white-LOCAL06.png)
- Attachment 6: Source pro objekt hospoda (hospoda-room-canon-reference-LOCAL05.png)
- Attachment 7: povinný doplňkový podklad podklad-1 (SAME-Petra-current-native-head.png)
- Attachment 8: povinný doplňkový podklad podklad-2 (SAME-Adela-current-native-head.png)
- Attachment 9: povinný doplňkový podklad podklad-3 (actual-NONCHARACTER-pen-LEFT-native.png)
- Attachment 10: STYLOVÁ PŘEDLOHA (generated-image-1795163667633.png). style-primary: Hlavní rukopis perokresby: živá nepravidelná linka, úsporné přirozené tváře, volné šrafování a několik černých akcentů. Pouze technika kresby, nikdy postavy, nahota, oděv, děj, vybavení ani kompozice z tohoto obrazu. Hotová stránka má jemně zažloutlý papír; samostatné kresby zůstávají neutrální s průhledným okolím, protože společný tón přidává stránková vrstva. Obsah obrázku nevkládej do scény.

ZADÁNÍ OKNA
```yaml
WindowSize:
  Width: 758
  Height: 713
VisibleArea:
  Clip:
  - 0.0
  - 0.0
  - 758.0
  - 713.0
Objects:
- Name: petra
  Type: character
  Source:
    Attachment: 1
    File: petra-avatar-pioneer-short-skirt-03.png
- Name: adela
  Type: character
  Source:
    Attachment: 2
    File: adela-avatar-fuller-leg-contours-hatching-11.png
- Name: mistni-a
  Type: character
  Source:
    Attachment: 3
    File: mistni-a-young-adult-canon-proposal-white-LOCAL06.png
- Name: mistni-b
  Type: character
  Source:
    Attachment: 4
    File: mistni-b-distinct-head-proposal-white-LOCAL08.png
- Name: mistni-c
  Type: character
  Source:
    Attachment: 5
    File: mistni-c-young-adult-canon-proposal-white-LOCAL06.png
- Name: hospoda
  Type: background
  Source:
    Attachment: 6
    File: hospoda-room-canon-reference-LOCAL05.png
Description: 'Stejné pořadí dívek na stejné lavici podél okna: světlovlasá Petra03 VLEVO, tmavovlasá Adéla11 VPRAVO u otevřeného
  konce. Petra se napůl zvedá, opírá vlastní normálně napojenou dlaň o lavici; žádná zlomená paže. Adéla má kabelku u sebe
  a říká „My už půjdeme.“ Přilehlý B31 ji jednou přirozeně pokrčenou paží a dlaní na vnějším rameni vrací do JEJÍHO pravého
  místa, nesahá přes ni na Petru. A28 sedí na přisunuté židli u krátkého konce, židle a jeho tělo skutečně uzavírají průchod.
  C25 zůstává vpravo vzadu u svého stolu. Jeden rovný obdélníkový stůl, stejná okna, lavice a výčep, všichni plně oblečení
  podle vlastních kánonů. Zřetelné omezení odchodu, bez úderu. Černá perokresba na bílém podkladu.


  KÁNON HOSPODY v01 — závazný prostorový podklad:

  Objekt hospoda má jako Source jedinou společnou obrazovou tabuli hospoda-room-canon-reference-LOCAL05.png: prázdnou hospodu,
  přesný půdorys/pohledy stěn a skutečný NONCHARACTER vzorek pera. Je to stále JEDNA místnost, diagramy ani jejich popisky
  nekresli do okna. Půdorys určuje stěny a rozmístění, prázdná kresba jejich vzhled; při rozporu má přednost půdorys. Vzorek
  pera je pouze technika kresby, není předmětem scény.

  Místnost je obdélník6.8×6.0m, výška2.8m; rozměry jsou zvolený výtvarný kánon. Severní zadní stěna je JEDINÁ rovná plocha
  y=6.0. Dveře na WC jsou v této ploše, x1.15–2.05, vlevo od výčepu při pohledu k zadní stěně. WC a police za výčepem leží
  v TÉŽE rovině: žádná nika, ústup, dodatečný roh, šikmá stěna ani zakřivené ostění. Samostatný nízký výčep stojí před zadní
  stěnou, x2.7–5.7/y4.65–5.3. Vstupní dveře jsou V JINÉ, pravé/východní stěně, poblíž zadního rohu y4.15–5.15. Od zadního
  pravého rohu směrem ke kameře je nejprve VSTUP, pak OKNO; neprohazovat.

  Právě DVA volné jídelní stoly, oba jediný rovný obdélník se čtyřmi nohami. T-GIRLS je u západní/levé okenní stěny (x.95–2.0/y1.55–3.3),
  s jednou pevnou lavicí pod dvěma okny. T-LOCALS stojí v pravé/východní polovině (x3.65–5.3/y2.25–3.2), se třemi židlemi.
  Výčep není třetí stůl; žádný další stůl ani jeho roh v popředí. Mezi stoly zůstává stejná ulička navazující k WC a vchodu.
  Stoly, okna a dveře se nehýbou; přisunutí židle A k dívkám je jediný dějový pohyb nábytku podle scény.

  Výchozí místa na dívčí lavici jsou fyzicky pevná: Petra03 na jižním/uzavřeném konci, Adéla11 severně od ní u otevřeného
  konce do uličky. Z jihovýchodního pohledu je Petra vlevo, Adéla vpravo. Jiná kamera může změnit jejich projekci, nikdy je
  bez dějového důvodu nepřesadí. Pózy a případné vstávání/odchod určuje právě toto okno. Postavy čerpej pouze z jejich vlastních
  dosavadních kánonů; environmentální tabule neobsahuje jejich nové podoby.

  Měň kameru a výřez, nikoli geometrii hospody. V exteriéru tento podklad určuje pouze návaznost vstupu; fasáda není touto
  interiérovou studií kompletně definovaná. U detailu ruky nebo tváře nevynucuj celý interiér. Čistě bílá černá perokresba,
  papírový tón až společným filtrem.'
```
Dodrž cílové médium z úvodu tohoto zadání pro celý panel, včetně postav, vlasů a uší. Odlišné médium reference nebo starší Appearance či označení storyboard jej nepřebíjí. Identita, tvar, oblečení a stav obličeje podle referencí zůstávají závazné.
