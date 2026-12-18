> Aktuální knihovna a úklid 2026-12-18: viz [Tent — current Foglar library](tent-canon.md). Následující text popisuje dřívější vývoj a původní stránkování. Dříve smazané varianty ani XML snapshoty se z těchto historických odkazů neobnovují.

# Vrstvená ošetřovna

[Otevřít interiér ve frontendu](http://my-red-star.localhost/mac/page/2/window/1/layers?style=foglar).

Filmová dvojice `tent-interior-03.png` a `tent-exterior-03.png` je zachována
jako kompoziční předloha. Vestavěný ImageGen z ní vytvořil sedm samostatných
průhledných PNG. Stromy, obloha a venkovní okolí jsou odstraněné, také ve výhledu
vstupem. Bílé plátno a povrchy předmětů zůstávají krycí. Pod oddělenou židlí,
stolkem a blízkou plachtou je doplněný prostor.

| Pohled | Vrstva | PNG |
|---|---|---|
| Interiér | Prostor stanu | [P2W1-tent-02](../04_objects/tent/foglar/P2W1-tent-02.png) |
| Interiér | Židle | [P2W1-zidle-03](../04_objects/zidle/foglar/P2W1-zidle-03.png) |
| Interiér | Stolek s vybavením | [P2W1-pripravny-stolek](../04_objects/tabel/foglar/p8w1-tabel-02.png) |
| Interiér | Plachta v popředí | [P2W1-plachta](../04_objects/plachta/foglar/p8w1-plachta-02.png) |
| Exteriér | Prostor stanu | [P1W1-tent](../04_objects/tent/foglar/P1W1-tent.png) |
| Exteriér | Židle uvnitř | [P1W1-zidle](../04_objects/zidle/foglar/P1W1-zidle.png) |
| Exteriér | Stolek s vybavením | [P1W1-pripravny-stolek](../04_objects/pripravny-stolek/foglar/P1W1-pripravny-stolek.png) |

Každý obrázek má původní celé plátno 1536 × 1024 px a vlastní alfa kanál.
Autor 2026-11-21 schválil převod společného stanu podle `tent/source/tent_ink.png`.
Nový `P2W1-tent-02.png` používají aktivní vrstvy P2W1–P2W4 a P3W2 i
připravená vypnutá vrstva P4W2, při původních transformech. Původní
`P2W1-tent.png` a všechny historické snapshoty zůstávají zachované.
Autor následně schválil také `P2W1-zidle-03.png`; sdílená židle je zapojená
ve stejných pěti aktivních oknech a v připraveném P4W2, bez změny transformů.
Původní židle a neaktivní převod 02 zůstávají historií. Následuje samostatné
posouzení tří variant přípravného stolku. Viz [evidence převodu](ink-style-transition.md).
Nejsou oříznuté na obrys předmětu: ve stejné projekci se skládají společným
posunem a měřítkem. V původní knihovně tvoří stolek, lavor, džbán, kufřík, látky
a obvazy společný objekt. P2W3 má nově samostatný stolek bez lavoru a lavor
patří k objektu `nurse`. Lehátko, truhla, lavice a lampa zůstávají v prostoru stanu.

## Zapojení

[Stránka 2](../02_pages/page2.xml) má pět pracovních oken s aktivním režimem
Layers. P2W1–P2W4 mají samostatné instance interiérových vrstev, které lze
skrýt, přesunout, otočit či přeskupit. Příběh a dialogy jsou pracovní návrh.
P2W1 má navíc jediný spojený objekt Daniel se třemi postavami a P2W2 má
čtyři samostatné postavové vrstvy. P2W3 má spojeného Daniela se Spikem a dvě
samostatné postavy, zdravotnici a Petru. P2W4 má čtyři samostatné postavy;
Spike stojí za zdravotnicí a nezasahuje do Petřiny siluety u vstupu. Lavor
zůstává součástí objektu `nurse` a stolek je bez lavoru.

Široké P2W5 slučuje původní W5 a W6 přes spodní řadu. Aktuální mírně rohový
pohled zachovává původní rozmístění vybavení: vstup vlevo, lehátko vpravo,
židli uprostřed a přípravný stolek s lavorem v dolním pravém popředí.
Podobnější měřítko vzniká rozestavením lidí do srovnatelné hloubky, nikoli
přesunutím nábytku. Zdravotnice peskuje Petru a Daniel spokojeně přihlíží;
Petra si zde ruce nemyje. Mytí následuje až po pokynu mimo tento obraz.

[Kamerová studie 03](../03_composition/foglar/002_003/P2W5-03.png) je nově vybraná
v Composition a zvětšitelná v Layers jako „Návrh kamery 03 — gesta“.
Daniel má opatrně založené ruce se zdravým předloktím pod zraněnou pravou paží;
zdravotnice při peskování Petry druhou otevřenou dlaní lehce gestikuluje i k němu.
Na výslovný pokyn autora je její vrstva zapnutá v Layers a na stránce nahrazuje
plánovací popis. Popis zůstává uložený jako vypnutá vrstva; předchozí dvě studie
jsou také vypnuté. Při celé šířce
okna má přibližně 354 efektivních PPI; pro výrobní kresbu dál platí cíl 600 PPI.
[Původní studie](../03_composition/foglar/002_003/P2W5.png),
[rohová studie 02](../03_composition/foglar/002_003/P2W5-02.png) i jejich historická
zadání zůstávají zachované. Aktuální
[prompt](../prompts/P2W5-folded-arms-03.md) mění pouze Danielovy založené ruce
a druhé gesto zdravotnice; prostor zachovává ze studie 02. Všechna PNG mají
v XML vlastní hashově vázané snapshoty původních zadání; nejde o schválení
kresby ani tisku.

[Stránka 3](../02_pages/page3.xml) má pět oken. Široké P3W1 slučuje původní
W1 a W2 přes horní řadu. Spike zatahuje hlavní vstupní závěs, Petra u původního stolku
otvírá dezinfekční lahvičku a zdravotnice jemně bere horní lem Danielových
kraťasů. Autor kresbu schválil a ponechal v použití.

[P3W1](../03_composition/foglar/002_003/P3W1.png) je aktivní schválená kompozice
se samostatnou stránkovou vrstvou teplého papíru. [Zadání a vstupy](../prompts/P3W1-merged-preparation-02.md)
jsou uložené; původní členství objektů drží hashově vázaný snapshot v XML.
Měřené vzorkování je přibližně 352 efektivních PPI, výrobní cíl zůstává 600 PPI.
Schválení kresby nezahrnuje schválení tisku. První čtvercové studie zůstávají pouze
ve vizuálním výzkumu, nikoli jako aktivní obrazy stránky.

[P3W2 v Layers](http://my-red-star.localhost/mac/page/3/window/2/layers?style=foglar)
přichází hned po širokém úvodu. Zůstává malé okno 758 × 713 px a používá
kameru P2W4; stránka 3 má dál pět oken. Uvažované rozšíření a přesun poslední
scény na stránku 4 autor následně nahradil touto volbou.
Spike sedí na původní lavici, Petra u Danielových nohou přilévá horkou vodu
do původního lavoru a zdravotnice namáčí gázový tampon do malé misky
s dezinfekcí. Daniel má stále zapnuté tmavé kraťasy a obě boty. Scéna je beze slov.
Přípravný stolek zůstal v pravém popředí, lavor a džbán jsou nyní u Petry;
kontakty postav s těmito rekvizitami patří do společného objektu Daniel.

Původní stan s lehátkem, židle a přední plachta používají přesně transformy
P2W4 posunuté o jeden sloupec doleva. Nábytek se znovu negeneroval.
[Nový závěs](../04_objects/tent/foglar/P3W2-tent-03.png) je samostatný průhledný
překryv; [varianta stolku](../04_objects/tabel/foglar/p11w1-tabel.png)
má odebraný džbán a zůstává na původním místě. [Figurální objekt Daniel](../04_objects/daniel/foglar/P3W2-daniel-03.png)
zachovává všechny čtyři postavy a jejich kontaktní rekvizity pohromadě, bez
stanové kulisy a nábytku. Nativní plátno 1294 × 1216 px je převzaté bez
převzorkování; celý objekt je v XML dorovnaný o 15 px dolů pro dosednutí dlaně
na původní lehátko. Neoddělovat automaticky jeho jednotlivé postavy.

[Přesná zadání a vstupy návrhu 03](../prompts/P3W2-p2w4-camera-layers-03.md)
zahrnují přípravu závěsu, stolku, figurální studie, registraci a extrakci.
Registrační obraz je pouze vizuální výzkum, jeho kulisa se nepoužívá v živém
okně. Původní kompozice [01](../03_composition/foglar/002_003/P3W2.png) a
[02](../03_composition/foglar/002_003/P3W2-02.png) i oba původní hashově vázané
snapshoty zůstávají zachované a vypnuté. P3W1 nadále používá schválenou celou kresbu.
Pracovní vzorkování původní kulisy je přibližně 428 PPI, postav 509 PPI;
výrobní cíl 600 PPI a autorské schválení nových objektů zůstávají otevřené.
Následuje P3W3 s odkládáním bot a až P3W4 s kraťasy. Pozdější čištění a nabídka
opory jsou odložené návrhy v osnově. Pro další záběry stejné kamery ponechat
kulisu a nábytek jako pevné vrstvy a měnit pouze figury s kontaktními rekvizitami.

[Stránka 1](../02_pages/page1.xml) má exteriérovou variantu Layers v oknech
1, 4 a 6, kde se objevuje ošetřovna. Ve výběru režimu okna zvol Layers.
Její současné plánovací zobrazení i příběh zůstávají zachované.

Pořadí se ukládá výhradně v `page/render/layer`. Budoucí samostatná krajina
patří pod prostor stanu. Postavy lze vložit nad prostor a podle kontaktů před
nebo za židli a stolek; blízká plachta může překrývat dění jako poslední kreslená
vrstva. Katalogy evidují zdroje, rozměry, hashe a skutečná použití, nikoli umístění.

Bílý papír je samostatný podklad pro průhledné otvory kresby. Interiér nyní
vyplňuje celé okno 758 × 713 px: široký záběr je jednotně zvětšený a po stranách
oříznutý, s přesahem 2 px pod neprůhlednou linku rámu. Horní a dolní pruh pro
text byl odstraněný; případná sazba patří dovnitř kresby. Kulisa, stolek a plachta
sdílejí stejný transform s výjimkou nového stolku v P2W3; v P2W1 je židle navíc posunutá k lehátku a spojený
objekt Daniel má vlastní umístění u vstupu. Kresba nepřesahuje do mezer mezi rámy.

Zdrojové PNG zůstaly beze změny a nejsou převzorkované. Toto pracovní umístění
má u prostředí přibližně 428 efektivních PPI; splňuje minimum 300 PPI, ale
nemá dřívější rezervu 600 PPI. Pro novou produkční kresbu se nadále požaduje
600 skutečných efektivních PPI. Zvětšení v XML nepřidává nativní detail ani
tiskové schválení. Importovaný rámeček si ponechává evidovanou neznámou historii.

Přesné zadání a vstupní/výstupní cesty jsou v
[tent-layers-04.md](../prompts/tent-layers-04.md). Nativní výsledky jsou převzaty
beze změny obrazových dat. Jejich vazba na zdroj je také v předmětových katalozích
a `orchestrator/raster_provenance.xml`; nepředstírají API úlohu ani schválenou
stránkovou kompozici.

## Postavy v prvním okně druhé stránky

Celá trojice je jeden běžný objekt v Danielově knihovně, vytvořený znovu
vestavěným ImageGenem. Petra a Spike jsou připojené postavy uvnitř stejné kresby;
všechny kontakty a překryvy paží vznikly společně:

| Vrstva | PNG |
|---|---|
| Daniel, včetně Petry a Spikea | [P2W1-daniel-05](../04_objects/daniel/foglar/P2W1-daniel-05.png) |

Petra vlevo a Spike vpravo podpírají Daniela uprostřed a vstupují s ním do stanu.
Spike je přibližně o hlavu vyšší, s přirozenými proporcemi krku, trupu a nohou.
Daniel má paže přes jejich ramena a opatrně našlapuje. Košile na pravém rameni
a boku i pravá nohavice jsou viditelně odřené a roztrhané. Otvorem v košili je
patrné povrchové odření celého pravého boku od žeber k pasu a kyčli; odřené jsou
také pravé stehno, koleno a holeň. Jde o anatomicky pravou stranu, v tomto záběru
vlevo směrem k Petře. Všichni jsou dospělí a
oblečení; zdravotnice v okně není. Volná židle je posunutá k lehátku, aby
neblokovala průchod. Stolek a přední plachta se malují nad trojicí.
V Layers je pro celou trojici jedna karta **Daniel**, jeden přepínač viditelnosti
a jeden transform. Nejde o seskupení tří karet atributem `group`, rozklad ani
stránkovou Composition. Stejný spojený PNG je také obrazovou referencí jediného
objektu `scene/object id="daniel"`. Budoucí převody a úpravy musí zachovat všechny
tři postavy i jejich kontakty pohromadě.
Nativní plátno 1024 × 1536 px není oříznuté ani převzorkované; aktuální umístění
splňuje požadovaných 600 efektivních PPI. Nová kresba zůstává pracovním návrhem
bez přenesení schválení avatarů na tuto pózu či tisk.


## Postavy ve druhém okně druhé stránky

[Otevřít P2W2 v Layers](http://my-red-star.localhost/mac/page/2/window/2/layers?style=foglar).
Z původního [P2W2-daniel](../04_objects/daniel/foglar/P2W2-daniel.png) vznikly
na výslovné zadání autora čtyři samostatné průhledné objekty. Zraněný Daniel
vpravo se opírá zdravou levou dlaní o lehátko, Petra a vyšší Spike stojí
naproti vlevo a zdravotnice vchází za nimi. Danielovo oblečení a
pravostranné odřeniny navazují na samostatný zraněný avatar. Jména jsou
potvrzená: Daniel zraněný, Spike kamarád, Petra dívka.

Stan, volná židle, stolek a přední plachta zůstávají samostatné. Židle je
v P2W2 posunutá o 55 jednotek původního prostoru doprava, mezi postavy.
Kamera, rozsah interiéru a ořez pod rámem se nemění. Každý nativní PNG má
1536 × 1024 px, bez převzorkování; v aktuálním umístění přibližně 630 efektivních PPI.
Výřezy zachovávají původní plátno a polohu. Každá postava má vlastní kartu,
přepínač, transform a technický objekt v XML; nejsou seskupené.

| Vrstva | Soubor |
| --- | --- |
| Daniel | [P2W2-daniel-02](../04_objects/daniel/foglar/P2W2-daniel-02.png) |
| Petra | [P2W2-petra](../04_objects/petra/foglar/P2W2-petra.png) |
| Spike | [P2W2-spike](../04_objects/spike/foglar/P2W2-spike.png) |
| nurse | [P2W2-nurse](../04_objects/nurse/foglar/P2W2-nurse.png) |

Původní čtveřice zůstává zdrojem rozdělení a v okně se už nevykresluje.
Spikeova knihovna je `04_objects/spike`; přesun zachoval obrazová data a schválení.


## Postavy ve třetím okně druhé stránky

[Otevřít P2W3 v Layers](http://my-red-star.localhost/mac/page/2/window/3/layers?style=foglar).
Tři nové průhledné objekty zachycují tři souběžná dění ze stejné boční kamery:

| Vrstva | Soubor a dění |
| --- | --- |
| Daniel a Spike | [P2W3-daniel-03](../04_objects/daniel/foglar/P2W3-daniel-03.png): Spike uvolňuje pravý rukáv a Daniel zdravou levou rukou ukazuje na Petru. |
| nurse | [P2W3-nurse-04](../04_objects/nurse/foglar/P2W3-nurse-04.png): zdravotnice i celý lavor v jediném PNG; myje si ruce a dává Danielovi pokyn. |
| Petra | [P2W3-petra-02](../04_objects/petra/foglar/P2W3-petra-02.png): v zadním plánu prochází přímo otvorem vstupu, zády a bokem ke kameře. |
| Stolek s vybavením | [P2W3-pripravny-stolek](../04_objects/pripravny-stolek/foglar/P2W3-pripravny-stolek.png): souvislá deska, džbán, látky, lahvička a kufřík; bez lavoru. |

Oba muži a jejich skutečné kontakty s košilí tvoří jeden objekt v Danielově
knihovně. `nurse` a Petra mají vlastní transformy a přepínače. `nurse` je jeden
obyčejný objekt, nikoli skupina několika karet: obě ruce, okraj i přední stěna
lavoru jsou součástí stejného PNG. Není potřeba dřívější polygon pro samostatné
ruce. Vypnutí `nurse` skryje postavu i lavor; samostatný čistý stolek zůstane.
Stan, židle a blízká plachta jsou původní vrstvy. Petra má měřítko 0,15 a obě
nohy u prahu. Daniel stále má kraťasy a boty, opírá se zdravým bokem a ukazuje
na Petru. Zdravotnice při mytí míří pohledem k němu a říká „Danieli, povol rameno.“


Předchozí samostatná zdravotnice má [zadání `-03`](../prompts/P2W3-nurse-03.md) pro
měřítko rukou a mluvící pózu směrem k Danielovi. Jeho vstupem je také
[zmrazený kontext původního okna](../00_draft/storyplot/P2W3-nurse-context-03.png).
Bublina s pokynem je samostatný text v XML; nativní PNG zůstává bez písmen.

Aktivní spojení zdravotnice s lavorem a čistý stolek používají
[zadání `-04`](../prompts/P2W3-nurse-basin-04.md). Knihovna zdravotnice se jmenuje
`04_objects/nurse`; původní PNG byly přejmenované beze změny dat a historie
schválení zůstala zachovaná.

## Foglar a zažloutlý papír

Pracovní knihovny kresby nyní používají složku `foglar/` a frontend název Foglar.
Původní PNG jsou přesunuté beze změny dat. Historické cesty zůstávají v provenienci
a přesných zadáních jejich vzniku. Staré odkazy `style=corbusier` fungují jako alias.

Na konci renderu každé stránky je společná vrstva `pageN-paper-tone`: jemný
krémový tón `#F4E8D2` s multiply, nativně 3496 × 4960 px při měřítku 0,5.
Tónuje papír i světlé plochy kresby souvisle, černé tahy zachovává. PNG postav
a stanu si ponechávají původní alphu. Hlavní předloha a pravidla jsou v
[promptu Foglar](../prompts/foglar.md) a [manifestu](../prompts/foglar.yaml).
