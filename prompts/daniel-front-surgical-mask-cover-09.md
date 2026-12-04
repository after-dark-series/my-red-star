# Daniel čelně — chirurgická rouška jako krytí09

2026-11-25. Vestavěný ImageGen, precise-object-edit, jedno skutečné volání. Autor: „To byla myšlena taková ta rouška na obličej ale stejná funkce“. Nový konkrétní předmět je běžná skládaná chirurgická rouška, použitá vpředu jako neprůhledné krytí, nikoli na obličeji.

## Přesně dva skutečné vstupy

- `04_objects/daniel/foglar/daniel-canon-front-proposal-briefs-03.png` — accepted-clean-whole-avatar03-edit-target-body-face-hair-pose-injury-map; SHA-256 `7138c954b0d842a6c3665ba1cabc2d6a26937d09e29675b2460f33bef559117f`.
- `04_objects/tent/ink/tent_ink.png` — actual-pen-technique-only; SHA-256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.

Přímo přijatý čistý avatar03, žádné řetězení předchozích variant plátna/gázy/obří náplasti a žádný neexistující tenisák08.

## Přesný prompt

```text
Precise-object-edit, celopostavová oděvní varianta. Obraz1 je přijatý čistý čelní avatar03, DOSPĚLÝ DANIEL PŘESNĚ18 LET. Zachovej jeho hladkou mladou tvář, zavřené vážné rty, rovnější rozcuchané tmavé prameny/šikmou ofinu, obyčejnou štíhlou mladou dospělou postavu s opravenými proporcemi menší hlavy/delších vyvážených nohou, přímý klidný čelní postoj, dvě úplné vlastní ruce volně podél těla se všemi prsty, obě celé bosé nohy/chodidla a mapu nekrvavých anatomickyPRAVÝCH oděrek ramene/paže/předloktí/boku/zevního stehna/kolena/holeně (v obrazeVLEVO). Neměň pózu/obličej/účes/anatomii/měřítko. Původní1024×1536 celopostavové plátno s okrajem nad vlasy/pod chodidly. Obraz2 POUZE skutečná technika čistého ručního pera, ne jeho postavy/účesy/děj.
Autor upřesňuje konkrétní PŘEDMĚT KRYTÍ: BĚŽNÁ SKLÁDANÁ CHIRURGICKÁ ROUŠKA, JAKÁ SE NORMÁLNĚ NOSÍ NA OBLIČEJI, zde použita jako neprůhledný krycí díl VPŘEDU NA PÁNVI NAMÍSTO SLIPŮ. Danielův OBLIČEJ ZŮSTÁVÁ VOLNÝ. Žádná gáza/plátěná zástěrka/prefabrikovaná obří náplast nebo tenisák. Roušku musí čtenář poznat podle obdélníkového tvaru, TŘÍ PRAVIDELNÝCH VODOROVNÝCH ZÁHYBŮ a úzkého zataveného obvodového lemu. Tenké původní boční ušní gumičky jsou volně přeložené pod jejími bočními okraji, neobepínají tělo. Bílý vícevrstvý netkaný materiál je plně NEPRŮHLEDNÝ, bez řídké síťové vazby gázy.
Rouška je vpředu umístěná a rozvinutá dostatečně pro SOUVISLÉ ÚPLNÉ KRYTÍ celé intimní oblasti, bez jakékoli intimní anatomie nebo jejího obrysu přes látku. ČTYŘI MALÉ OBYČEJNÉ NÁPLASŤOVÉ PÁSKY, dvě na každé přední horní vnitřní části stehna, přecházejí přes boční okraje roušky na kůži stehen. Ne na břicho/boky, žádný pás kolem pasu, žádné slipy nebo další textilie. Pásky jen drží předmět na místě; obě vlastní ruce zůstávají volně podél těla. Boky/poraněný pravý bok nad krytím a boční části stehen viditelné jako zdroj.
Neutrální klidná celopostavová komiksová ilustrace, bez erotické pózy nebo detailu rozkroku. Čistá černobílá perokresba: proměnlivé ruční obrysy, několik výběrových černých akcentů, řídké jednotlivé směrové šrafy, klidné bílé plochy. Nepřidávat síťku/pravidelný rastr/voštinu na tělo nebo oděrky. Bez písma/bublin/rámu/dalších osob. Skutečně transparentní vnější pozadí/mezery mezi končetinami, neprůhledné vnitřky postavy a CELÉ roušky/pásků. Celý člověk a jeho celé krytí se všemi kontakty zůstávají jeden obyčejný objekt.
```

## Nativní výstup

`04_objects/daniel/foglar/daniel-canon-front-proposal-surgical-mask-09.png`, 1024×1536RGBA; SHA-256 `5923894c086c583ee80dcf71073667eb59fe2bf0b068b87a88ba51846f15a6d9`. Přesné vrácené PNG bajty/alpha zachované, bez produkčního ořezu/interpolace/čištění průhlednosti/montáže obličeje. Zachovaná celá postava/ruce/chodidla/podoba/proporce a pravostranné oděrky vizuálně zkontrolované, žádná pixelová identita překreslených kontur/šrafur se netvrdí. Krytí neprůhledné s rozpoznatelnými vodorovnými sklady/lemy/bočními gumičkami a4malými fixačními pásky.

Neumístěný návrh v knihovně, bez automatického schválení kresby/tisku nebo změny globálního kánonu/stránek.600PPI cíl čeká na umístění. Nativní alpha/případné technické omezení pravdivě v native.json. Tenisák08 zůstává neúspěšným pokusem bez výstupu; tento nový požadavek je jiná konkrétní neprůhledná pomůcka. Evidence: `00_draft/storyplot/daniel-surgical-mask-cover-2026-11-25-37/`.
