# P4W3 — návrh samostatného stanu v úsporné perokresbě

2026-11-23. Po aktivaci autorem schválených tří vrstev P4W2 pokračuje další návrh jedinou původní vrstvou prostředí P4W3 (dřívější široké P4W2). Kamera, pevný inventář a polohy nábytku zůstávají registrační předlohou. Žádná postava ani lékařský kontakt se negenerovaly nebo neupravovaly.

## Přesný prompt vestavěného ImageGenu

```text
Použití: illustration-story, style-transfer JEDNÉ SAMOSTATNÉ VRSTVY PROSTŘEDÍ. Překresli pouze původní prázdný stan s pevnými kulisami pro aktuální P4W3 do úsporné ruční perokresby skutečné první přílohy. Zachovej přesně původní širokou kameru a polohy nábytku; tento záběr není nový roh P4W2.

PŘÍLOHY V POŘADÍ:
1. Skutečný tent_ink.png je pouze výtvarná TECHNIKA PERA: živé proměnlivé ruční kontury, vybrané plné černé tvary pod hranami, klidné bílé plochy a jen řídké cílené směrové šrafy. Jeho lidé, účesy, jiné rozložení nábytku, papírový tón a rám do výsledku nepatří. Všechny referenční osoby jsou dospělé přesně 18 let; zde žádnou osobu nekresli.
2. Původní P4W2-tent-03.png je VÝHRADNÍ GEOMETRIE A REGISTRACE: dnes je to aktivní samostatná vrstva P4W3 po vložení nového okna. Obsahuje pouze stan, původní úzké lehátko s matrací/polštářem vpravo, původní lavici vlevo, truhlu se složenými dekami, jednu zavěšenou petrolejku a prkennou podlahu. Jeho husté jemné šrafování není nový styl.
3. P4W3-tent-native-on-white.png je TENTÝŽ nezměněný zdroj 2 v jeho plném nativním rozměru 1294 × 1216, pouze ukázaný projektovým rendererem přes bílou podmalbu, aby byla geometrie průhledných míst dobře vidět. Není to jiná scéna. Použij jej jako přesnou mapu poloh a ořezu.

NEMĚNNÁ GEOMETRIE:
Drž celou zdrojovou obdélníkovou plochu 1294:1216, její výřez, kameru od otevřené dlouhé bočnice směrem k původnímu vstupu vlevo vzadu, všechny úhly prken, tentové sloupky, lanka a spoje. Nepřibližuj kameru, neposouvej horizont, nezrcadli obraz ani nestěhuj žádný kus nábytku. Původní levá lavička musí mít stejný sedák, hranu, nohy a perspektivu, protože na něm v jiné vrstvě sedí Spike. Truhla i počet složených dek zůstanou na svých místech. Původní lehátko a celá matrace vpravo mají stejné rohy, výšku, šířku a polštář, stejnou podélnou hranu a nohy. Petrolejka má původní závěs, velikost a souřadnice. Podlahová rovina a volný prostor před lehátkem se nemění.
Vstupní zatažený závěs, prázdná samostatná židle, přípravný stolek, blízká přední plachta, lavor s vodou a VŠECHNY FIGURY existují v jiných nezávislých vrstvách. Do tohoto PNG je NEPŘIDÁVEJ. Vstup zachovej tak, jak je ve druhé a třetí příloze; nekresli sem další závěs, okno, nový vchod, výhled ven ani další lampu. Nezakresluj prostor, který má patřit postavám, falešnými výřezy nebo siluetami. Stan a pevný nábytek jsou souvisle celé i za budoucími postavami.

ZMĚNA POUZE PEROVÉ KRESBY:
Odstraň souvislé šedé závoje jemné šrafury a pravidelnou digitální dřevní texturu. Plátěné stěny, střecha, matrace a podlaha mají klidná bílá pole. Ruční obrys mění sílu a místy přirozeně vynechá světlo. Použij několik rozhodných černých stínů pod lavicí a matrací, v konstrukčních spojích, u závěsu petrolejky a pod dekami. Řídké krátké šrafy jen podle směru záhybu nebo v nejhlubším překrytí. Ponech stejný věcný vzhled a inventář, nic nezdob a neidealizuj. Žádné moderní materiály, barevná lazura, uhlazený vektor, šedá airbrush modelace, hustá jemná sítina nebo fotografie.

VÝSTUP:
Jeden čistý PNG téže JEDNÉ obyčejné vrstvy stan s pevným vybavením, bez textu a rámu. Zachovej plné zdrojové plátno a jeho registraci, ne automatický výřez na objekty. Po celé obrazové ploše zachovej původní stan a podlahu; nenechávej obdélníkový vnější lem. Krycí bílé vnitřky plátna, matrace a pevných předmětů, pravá alpha tam, kde je skutečná vnější mezera kresby; žádná šachovnice, barevný klíč, sépie nebo papírový odstín. Nejvyšší skutečně nativní detail, ideálně 2048 × 1926 nebo alespoň 1516 × 1426 pro 600 efektivních PPI v otvoru 758 × 713 při 300 DPI. Bez dodatečného upscalingu. Je to nový NEAKTIVNÍ návrh jedné vrstvy pro kontrolu; nepřekresluj lidi ani žádnou jinou oddělenou vrstvu.
```

## Nativní výstup a umístění

`04_objects/tent/foglar/P4W3-tent.png` — nativní 1293 × 1216 RGBA, SHA-256 `9a7e68f7989016870c9f28d366fb871f87cf2b3fe70077370b5248ba48a13c94`. Vrácené bytes a alpha0–255 jsou zachované beze změny, bez procedurální opravy kresby, filtrů, ořezu nebo interpolace. Jde o novou variantu linkové/alpha vrstvy nad původní bílou podmalbou. Původní zdroj zůstává aktivní a zachovaný.

Nová karta `P4W3-tent-ink-01` je vypnutá. Uniformní měřítko 0.5863486842105263 se nemění; x = 82.21875000000006, y = 871.0 dorovnává pouze rozdíl nativní šířky1294→1293 tak, aby střed původního plátna zůstal na místě. Výstup má asi512 efektivních PPI; cíl600 pro všechny produkční kresby a tiskové schválení zůstávají otevřené. Žádná tvrzená pixelová identita nových kontur; přepracování pera mění linky, stíny a některé drobné kreslířské detaily.

Registrace původní lavičky a lehátka je vizuálně zkontrolovaná v aktuálním složeném P4W3. Původní vstupní závěs, všechny postavy včetně společného dodaného Daniela/zdravotnice07B, lavor, židle, stolek a přední plachta zůstávají beze změny. P4W2 zůstává aktivní ve všech třech schválených vrstvách.

Přesné zdrojové hashe, plná předchozí i navržená stránka, nativní měření a kontroly: `00_draft/storyplot/P4W3-tent-ink-01/creation.json`. Náhled: `exports/P4W3-tent-ink-01/P4W3-candidate.png`; samostatná kresba na bílé: `exports/P4W3-tent-ink-01/P4W3-tent-on-white.png`.
