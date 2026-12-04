# Kanonický formát stránky

Autoritativní parser a validátor je `render/xml.py`. Každá stránka žije v jednom
`02_pages/pageN.xml`, verze 2. PNG zůstávají externí. Příběh je Markdown uvnitř
`story`; žádný druhý soubor s prózou ani samostatné XML okna se nevytváří.

```xml
<page id="page1" version="2" width="1748" height="2480" dpi="300">
  <story format="markdown">Přesný text stránky.</story>
  <windows />
  <render />
</page>
```

`throughPage` označuje poslední stránku společného dokumentu dvojstrany. `page0`
je obálka. Číslování stran i oken je globální: `page12`, `P12W1`. Stav
`planned|generated|approved|not-needed` je metadata, nikoli přepínač viditelnosti.

## Plán oken

Textové API pro plánování vrací pouze `<plan><windows>…</windows><render>…</render></plan>`.
Nevrací příběh, stav, printQuality ani novou obálku `page`. Každé okno má `version="1"`:

```xml
<window id="P1W1" version="1">
  <geometry type="rectangle" anchor="top_left">
    <position x="76" y="85" />
    <size width="1596" height="2285" />
    <clip x0="76" y0="85" x1="1672" y1="2370" />
  </geometry>
  <description>Záběr zepředu v celku. Eli stojí u pobřeží a dívá se k vodě; hlavu i trup má lehce otočené doleva. Zachovat prostor pro text.</description>
  <scene>
    <object id="eli" source="/my-red-star/04_objects/eli/storyboard/P1W1-eli.png" />
  </scene>
  <generation output="/my-red-star/03_composition/storyboard/001/P1W1.png">
    <composition />
  </generation>
</window>
```

Čísla jsou pouze příklad. Konkrétní plán musí použít aplikační `layoutPolicy`,
skutečné rámečky z katalogu a odvodit vnitřní otvor z jejich insets. Běžná A5 má
dvě základní kolony a nejvýše tři řady. Buňky lze slučovat. Zachovat místo pro
bubliny a vypravěče. Automatický plán nesmí přidávat diagonály; výslovně autorské
diagonály lze uložit jako `clipPolygon` s body v souřadnicích stránky.

Každé nově psané zadání má **jediný `window/description`**. Obsahuje scénu,
kameru, vzhled, pózy, pohledy, fyzické kontakty a prostorové vztahy. `scene/object`
uchovává pouze technické ID, případný typ, vypnutí a obrazový `source`. Geometrie
okna je technický otvor v sazbě; neurčuje druhé zadání pózy. Generátor nepřipojuje
oddělené kamerové ani objektové pokyny. Editor textového návrhu upravuje tento
jeden popis. Obrazové podklady zůstávají externí a závazné ve svých rolích.

Starší `camera`, objektové `box/description/appearance/crop/orientation/gaze/contacts`
a `composition/instruction` zůstávají čitelné pro historické stránky a snapshoty.
Uložení textového návrhu nebo nové generování z referencí převede pouze vybrané
okno na jeden popis; živé staré pokyny a poznámky odstraní. Ostatní okna ani
snapshoty vstupů hotových PNG nepřepisuje. Starý hlavní text je při převodu
výchozím popisem. Je-li třeba zachovat některý detail ze staré kamery či pózy,
patří výslovně do tohoto textu. K novému popisu se stará omezení nepřidávají.

Aplikace po vzniku PNG zaznamená technické členství objektů a samostatné cíle
extrakce do jeho snapshotu. Všechny extrakce sdílejí celé plátno kompozice bez
automatických ořezů. Samostatný živý textový dekompoziční plán není potřeba.

V prohlížeči Composition jsou obrázkové reference výhradně odkazy
`windows/window/scene/object@source`. Stejný PNG může sloužit několika objektům;
v seznamu příloh se zobrazí jednou. Odebrání reference odstraní její `source`
odkazy v tomto okně, nikoli objekty, jejich popisy, PNG nebo renderové vrstvy.
Hotová kompozice je jeden uložený obrázek a změnou referencí se nepřekresluje.
Režim Layers samostatně upravuje vykreslení stránky.

## Vykreslení

`page/render/layer` je jediný uspořádaný seznam kreslení celé stránky. Pozdější
vrstva překryje dřívější. Každá má unikátní `key`, instance `id` a volitelné
`window="PnWn"`. Pozice, clip a clipPolygon jsou v pixelech stránky, x doprava,
y dolů. Pozice geometrie okna se k vrstvě automaticky nepřičítá.

PNG cesty v renderu jsou relativní k repozitáři, např. `04_objects/frames/storyboard/rectangle.png`.
Jedna vrstva může mít `clipRegions` se dvěma či více obdélníky `clip`: jejich sjednocení
je společná maska jednoho PNG a jednoho transformu (např. pozadí za oknem a dveřmi).
Nejde o skupinu opakovaných průchodů; v překryvu otvorů se alpha nezvyšuje.
Samostatné podmalby jsou v `05_masks/<objekt>/<styl>/PnWn-<objekt>-mask.png`;
vrstva `-underpaint` je běžná PNG vrstva se stejným plátnem a transformem jako kresba.
Recepty a zdrojové hashe jsou v katalozích `05_masks/<objekt>/<objekt>.yaml`.
`make masks MASK_PAGE=N` je vytvoří či obnoví lokálně bez OpenAI. Výsledné stránky
se renderují do Git-ignorovaného `06_print/pageN.png`.
Generované maskové PNG jsou také ignorované; recepty a zdrojové PNG zůstávají
verzované. Chybějící masku obnoví render, náhled i kontrola commitu. Kontrola
commitu používá výhradně recept a zdroj z Git indexu, nikoli pracovní kopii.
Cesty referencí a výstupů ve scéně/generation začínají `/my-red-star/`.
Scény používají `03_composition/<style>/<spread>/PnWn.png`; spread je `001`,
pak `002_003`, `004_005` atd. Objekty jsou `04_objects/<subject>/<style>/<asset>.png`.

Textový plán vrací jen jednotlivé rámečky. Pro obdélníky lze použít `nineSlice`
s šesti atributy width/height/left/top/right/bottom, odvozenými z katalogu.
Pipeline sama vloží vrstvy `description="true"` pro popisy oken. Tyto vrstvy
respektují svůj clip, nedávají bílé pozadí přes již vykreslené rámy a nemění pořadí.
`disabled="true"` uchová vrstvu bez kreslení. Mezery mezi rámy jsou čistá stránka.

Celoplošný obsah pokračuje pod nepravidelný tah rámu. Jeho `clipPolygon` může
kopírovat otvor skutečného vykresleného rámu s přesahem; pouhé zvětšení PNG se
starým menším ořezem mezeru neopraví. Podklad rozložené scény označuje
`kind="panel"`, vnější papírovou masku `kind="gutter"`. Celé kompozice jsou
podklady automaticky. `make frame-check FRAME_PAGE=12` měří skutečné pokrytí
otvoru z alphy vrstev a rámů společným rendererem. Kontrola nepotřebuje AI
ani barevné vyhodnocování bílého papíru. Pre-commit ji spouští nad dotčenými
stránkami a jejich PNG v Git indexu společně s dosavadním DPI gate.

`generation/composition/selected` může uchovávat samostatně vybranou verzi každého
stylu jako `style="storyboard" source="/my-red-star/03_composition/storyboard/012_013/P12W3-04.png"`.
Je to výběr v prohlížeči kompozic, nikoli další generovaný objekt nebo přepínač renderu.
Použití kompozice aktualizuje její `selected`, `generation@output` a aktivní renderovou
vrstvu společně. Pouhé prohlížení stylů ani uložení nového vypnutého návrhu XML výběr nemění.

Při vytvoření každé kompozice ukládá aplikace také
`generation/composition/snapshot source="…PNG" sha256="…"`. Uvnitř je kopie tehdejší
geometrie, kamery, aktivních objektů s popisy a zdroji a generačního zadání. Vlastní
`generation/decomposition` snapshotu vyhrazuje jeden výstup pro každý původní objekt
do jeho knihovny `04_objects/<subject>/<style>/…png`. Neobsahuje anonymní společný
foreground. Tento záznam popisuje vstupy skutečného generačního požadavku; pozdější
úprava živé scény ho nemění. Každá verze PNG má svůj záznam a hash. Převod již hotové
kompozice do jiného média dědí její původní členství, nikoli dnešní scénu.

`GET /page/N/window/M/decomposition` vrací ID objektů daného PNG a jejich výstupy.
`POST` přijímá `objects: ["eli", "mehmet"]` pro výběr původních objektů, volitelné
`image` pro konkrétní variantu a `dry_run`. Bez `objects` vyjme všechny původní objekty.
Živý plán rozkladu ani aktuální viditelnost objektů tento historický seznam nemění.
Staré PNG bez záznamu nelze bezpečně rozložit automaticky; API vrací 422 před voláním.
Při převodu starého PNG bez záznamu se výslovně uloží `unknown="true"` a `derivedFrom`,
bez odhadu objektů. Ruční přepis bitmapy za stejnou cestou zneplatní záznam svým hashem.

Kliknutí na okno otevře nadřazený výběr **Composition / Layers**. Volba uloží
vybraný zdroj přes lokální PATCH `render-source`, bez OpenAI. Poslední úspěšná volba zapisuje
`window@renderMode="composition|layers"` a příslušné aktivní `render/layer`.
Samotné GET a otevření výběru nic nemění. U starších XML bez renderMode se volba
odvodí z aktivních vrstev. Proklik ze stránky i listování okny vede nejdřív na výběr;
ten označí poslední uložený režim. Z pracovního pohledu se k němu vrací odkaz
Composition nebo Layers ve spodní liště. Neuložené změny vrstev tento návrat blokují.
Prázdný zdroj lze otevřít a doplnit z Objects; žádná složka se automaticky neaktivuje.

Náhled Composition vykresluje aktivní vrstvy z XML stejně jako celá stránka,
včetně jejich polohy, pořadí a ořezu. Styl nemá automatickou přednost a nový
soubor ve složce výběr nezmění. Samostatný checkbox kresby tu není. Při návratu
z Layers se použije kompozice uložená v `generation@output`; chybějící soubor
se nenahrazuje jiným stylem. Změna vybrané kompozice je výslovný zápis do XML.

Na konci karuzelu Composition lze přidat další podklad z Objects jako
`generation/composition/reference source="/my-red-star/04_objects/...png"`.
Je to reference pro generování, nikoli nový fyzický objekt scény ani renderová
vrstva. Sdílená logika ji přiloží spolu s vybranými referencemi scény. Odebrání
reference nemění PNG. V Layers přidání vloží samostatnou `render/layer`; smazání
odebere pouze tuto instanci z XML a zachová PNG, katalog i reference scény.

Při přechodu z Layers si aplikace uchová aktuální viditelnost obrázkových a
description vrstev v `layer@layersDisabled`; návrat obnoví přesně tuto sadu,
včetně vypnutých alternativ. Pomocnou rule či textovou vrstvu lze do této sady
výslovně zařadit atributem `layersDisabled` (např. bílou výplň pod objektem).
Transformy, pořadí a neoznačené společné rámečky, texty a rules zůstávají zachované.
Změna kompozice paměť Layers nepřepíše. U starých oken,
která už používají samotnou kompozici a nemají uloženou skladbu, aplikace nehádá,
které vypnuté varianty zapnout. Prázdné Layers lze doplnit z Objects tlačítkem Přidat vrstvu. Checkboxy viditelnosti automaticky ukládají `disabled` a paměť Layers, bez ukládání rozpracovaného umístění. Náhled nikdy nezapisuje
XML ani `06_print`; zápis kontroluje revizi celé stránky a efektivní DPI.

Podporované objektové karty ze složky `storyboard` mají v Layers **Storyboard do Foglaru**.
Objekty ze složek `watercolor`, `realistic` a `foglar` tuto akci nenabízejí.
Převod používá pouze PNG této instance a uloží novou katalogovou variantu;
hotový návrh se použije výslovným **Použít ve vrstvě** po porovnání s předlohou.
Zápis zachová pořadí, pozici, ořez a vlastnosti instance a přepočítá její uniformní
měřítko i nativní kotvu pro nové plátno. Původní PNG ani ostatní instance se
nepřepisují. Neuložené změny vrstev blokují převod a použití návrhu.

Tlačítko **Světlost vrstvy** v **Nástrojích** otevře posuvník s průběžným náhledem. Výběr vrstvy
v tomto panelu zahrnuje i lazury, rámy, texty a vypnuté instance daného okna.
Hodnota −100 až +100 odpovídá XML `brightness="-1…1"`, nula původní kresbě.
**Původní světlost** vrátí vybranou vrstvu na nulu; **Zrušit změny** zahodí
celý rozepsaný návrh. **Uložit do XML** uloží všechny změny vrstev společně.

## Zápis a tisk

Panel Composition má dvě tlačítka pro kresbu: **Foglar (z referencí)** sestaví
novou scénu z XML a referencí karuzelu. **Storyboard do Foglaru** přímo převede
jediný obrázek kompozice vybrané v XML, včetně již existujícího Foglaru.
Předloha určuje geometrii; sdílený český prompt mění výtvarný rukopis. Obě cesty
ukládají nový vypnutý návrh bez přepnutí stránky. Přímý převod bez uloženého PNG
není dostupný a chybějící zdroj se nenahrazuje referencemi či jiným souborem.
Samostatné **Vytvořit lazuru** na serveru postupně vytvoří obě lazury jedním
placeným obrazovým voláním a navazujícím místním filtrem.
AI lazura uloží samostatný pigmentový obraz. Python jemně vyhladí jeho průhlednost
bez dalšího AI volání, bez změny rozměrů nebo kresby a bez rozšíření do čistého papíru.
Starší geometrické XML recepty a jejich varianty zůstávají dostupné přes kompatibilní API.
Jejich původní samostatné pigmentové vrstvy mají v Layers vlastní přepínače,
případně sdílenou rozbalitelnou kartu podle `layer@group`, nezávisle na volbě
Jemná/Rozprskaná. Aktivní stará lazura nesmí zůstat neovladatelným pevným průchodem.
Každá lazura má jednu aktuální verzi a vlastní přepínač ukládané viditelnosti.
Umělecký typ je samostatný rozměr: `lazuraType="soft|splattered"`, bez atributu
platí `soft`. Jemná zachovává dosavadní pigment; rozprskaná přidává velmi světlé
neúplné mapy a řídké kapky jen u několika vybraných záhybů a kontaktů.
Většina siluety zůstává bílá; čitelný tvar a detaily doplňuje kresba. Každý typ má
vlastní aktuální OpenAI i Python vrstvu. Vytvoření rozprskané nenahradí jemnou.
Volba typu v UI pouze vybírá karty a cíl generování; nepřepíná jejich viditelnost.
Přepínače objektů v Layers a lazur v obou režimech automaticky ukládají viditelnost do XML,
nevyžadují Save a nepřidávají ani neodebírají vrstvy. Hotové lazury přidá serverový worker automaticky do XML;
Smazat odstraní pouze zvolenou XML vrstvu. Reload obnoví uloženou skladbu.
Pracovní pohled zobrazuje výslednou složenou kompozici; samostatný select náhledu není.
Starší PNG a vypnuté vrstvy zůstávají archivované, v panelu se nenabízejí jako
další aktuální verze. Nová lazura je nejdřív vypnutá, další generace zachová její
viditelnost. Výměna kresby vyřadí nekompatibilní lazury. Výslovné zapnutí starší lazury
zaznamená použití nad současným podkladem v `lazuraAcceptedSourceHash`, bez změny původního otisku.
Další změna podkladu vyžaduje nové výslovné zapnutí nebo novou lazuru.

Role a vazby jsou atributy `compositionRole`, `compositionJob`, `compositionSource`
a `compositionSourceHash` na běžných `render/layer`. Nové lazury mají také
`lazuraSourceMode="composition|layers"` a `lazuraSourceHash`. Composition lazury
leží pod původní kresbou s multiply; nová Python varianta se ukládá jako jeden
společný PNG přímo do `03_composition/lazura/<spread>/`. Stav úloh a parametry
zůstávají v `orchestrator/lazura_jobs.xml`; pracovní cache se po dokončení uklidí.
Pracovní mapy staršího geometrického postupu zůstávají v jeho archivu.
Zapnutí či vypnutí jedné složky nemění druhé. Autor může výslovně zapnout obě
lazury pro porovnání skládání. Ostatní stránky se automaticky nemigrují.

V Layers tlačítko **Vytvořit lazuru** exportuje uložené zapnuté objekty jako
jeden tiskový render bez pozadí, rámů, textů a všech existujících lazur.
Pozadí z `04_objects/backgrounds/` a jejich masky z `05_masks/backgrounds/`
se vynechají i při zapnuté viditelnosti. Zapnuté podmalby ostatních objektů zůstávají
součástí vstupu. Změna pozadí nemění otisk vstupu lazury. Rozprskaný typ nadále
přikládá samostatný pevný vzor pigmentu, který není součástí geometrie scény.
Výsledek je jedna zpečená
vrstva nad objekty s multiply a pod rámy. Ukládá se do `03_composition/lazura/<spread>/`
s koncovkou `-layers.png`; lazura pro kompozici má `-composition.png`. XML výslovně
rozlišuje oba zdroje. Renderer použije pouze lazuru odpovídající režimu okna a
aktuálnímu otisku podkladů. Uložená změna objektu, pořadí, polohy nebo viditelnosti vyžaduje
novou lazuru. Náhledové checkboxy tento otisk nemění. Přepínání režimu zachovává oba soubory i jejich zapnutí v XML.
Také Layers mají samostatné přepínače obou variant; generují se jedním tlačítkem.
Výstup `PnWn-python-layers.png` vychází ze stejné právě vygenerované AI lazury.
Vyhlazení zachovává změřené vzorkování AI podkladu; nevytváří nové nativní detaily.

Kanonické změny publikovat přes `render.edit.save_page` nebo ověřenou transakci
`validate_page_change`; zachovat souběžné úpravy a původní text. Nová grafika musí
mít 600 efektivních PPI v plánovaném otvoru. Samotný DPI tag nic nedokazuje.
`printQuality` a hashovou evidenci vzniku rasterů spravuje aplikace, nikoli model.
Pracovní náhled není schválení pro tisk. Přehled atributů je v `xml-attributes.md`.
