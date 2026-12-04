# STYL — FOGLAR

Projektový styl `foglar`: klasická dobrodružná komiksová perokresba s jemně
zažloutlým papírem v hotové stránce. Hlavní obrazovou předlohou je
`04_objects/tent/unclassified/generated-image-1795163667633.png`.
Přesný soubor a jeho hash ověřuje `prompts/foglar.yaml`.

**První obrázek je závaznou obsahovou předlohou.** Při převodu zachovej jeho
perspektivu, proporce, pózu, výřez, oblečení, kontakty a připojené části scény.
Při nové kompozici určuje tyto vztahy jediný popis okna v XML.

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

## ZELENÉ POZADÍ PRO CHROMA KEY

Pouze pokud to vyžaduje výstupní kontrakt, zachovej vně objektu ploché RGB
(0, 255, 0), HEX #00FF00. Bílé vnitřní plochy zůstanou krycí, tmavé části tmavé.
U celého panelu nevyřezávej jeho světlé vnitřní plochy. Bez rámů, podpisů,
popisků a dalšího obsahu.
