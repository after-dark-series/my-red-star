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
  <creation version="1" kind="composition" subject="P1W1" state="authored">
    <draft>Záběr zepředu v celku. Eli stojí u pobřeží a dívá se doleva k vodě.</draft>
    <storyboard width="1596" height="2285" image="04_objects/eli/storyboard/P1W1-eli.png">
      <entity id="environment" kind="background" x="0" y="0" width="1596" height="2285" />
      <entity id="eli" kind="character" x="600" y="300" width="500" height="1800" pose="standing" facing="left" />
    </storyboard>
  </creation>
  <scene>
    <object id="eli" source="/my-red-star/04_objects/eli/storyboard/P1W1-eli.png" />
  </scene>
  <generation output="/my-red-star/03_composition/foglar/001/P1W1.png">
    <composition />
  </generation>
</window>
```

Čísla jsou pouze příklad. Konkrétní plán musí použít aplikační `layoutPolicy`,
skutečné rámečky z katalogu a odvodit vnitřní otvor z jejich insets. Běžná A5 má
dvě základní kolony a nejvýše tři řady. Buňky lze slučovat. Zachovat místo pro
bubliny a vypravěče. Automatický plán nesmí přidávat diagonály; výslovně autorské
diagonály lze uložit jako `clipPolygon` s body v souřadnicích stránky.

Každé živé `window` a každá `render/layer` mají vlastní **`creation`**. Ten obsahuje stručný `draft` (1–600 znaků) a obrazový `storyboard image="…png"`; nepřidává žádné malované pixely.

```xml
<creation version="1" kind="character" subject="daniel" state="authored">
  <draft>Daniel sedí v tmavých kraťasech, pravá dlaň na čistém levém stehně.</draft>
  <storyboard width="1024" height="1536" image="04_objects/daniel/storyboard/P10W1-daniel.png">
    <entity id="daniel" kind="character" x="160" y="60" width="700" height="1400" pose="seated" facing="left" />
  </storyboard>
</creation>
```

Storyboard je skutečná zjednodušená obrysová kresba blízká Foglaru: čitelné celé tělo a anatomie, ruce, konkrétní póza a oděv; omezené vnitřní detaily/stínování, tvář může být prázdná. Není to čárový panáček ani kloubové schéma. Povinný obrazový podklad pro nové generování vybírá `storyboard@image` jako existující relativní PNG. Jeho nativní bajty se přiloží beze změny. Dřívější entity/souřadnice/klouby jsou jen pomocné rozvržení; bez obrazového PNG se nové generování nespustí. Vybraná existující jednodušší kresba může být storyboardovým podkladem.

Draft popisuje jen současný viditelný děj, kameru, kostým, polohu vlastních rukou, držené věci a důležité zákryty. `derived` je zpětně odvozená přibližná osnova; `authored` označuje upravené zadání, nikoli schválení budoucí kresby. Souřadnice storyboardu jsou místní pro daný podklad. U kompozice obsahuje jednotlivé osoby a prostředí; u samostatné postavy pouze tuto postavu a její držené věci. `layout` a `lettering` jsou sazební metadata, nikoli úkol pro obrazový model.

Schéma a pomocná geometrie jsou v `render/creation.py`; skutečný obrázek vybírá a vstupy skládá `orchestrator/creation_inputs.py`. Základní podklady lze upravit přes **Draft a storyboard** v Composition i Layers. GET/PUT `/page/N/window/M/creation?key=EXACT_XML_KEY` čte/ukládá jednotku; bez `key` celé okno. Zápis vyžaduje aktuální `revision` a `creation`. POST `/creation/preview` je náhled SVG bez uložení a bez modelu. GET `/creation/inputs` ukazuje skutečný prompt a přílohy. CLI export:

```sh
.venv/bin/python -m orchestrator.creation_inputs export --page 10 --window 1 --layer EXACT_XML_KEY
```

Nová kresba dostává výhradně storyboard, draft, původní plnou stylovou předlohu a vlastní kanonické avatary z `orchestrator/creation-policy.yaml`. Hotová stará scéna ani předchozí osoba se do nového požadavku nepřipojuje. Chybějící vlastní avatar se hlásí před placeným voláním; jiná osoba jej nenahrazuje. Přesné role i hashe vstupů zůstávají v auditu.

Sestavený prompt obsahuje také technický blok `PIXELY A TISK`: konkrétní požadovanou šířku × výšku výsledného PNG v nativních pixelech, požadované PPI v plánované tiskové velikosti, poměr stran a zákaz nahrazovat nativní detail zvětšením malého rastru. Rozměry storyboardu jsou popsané odděleně jako jeho souřadnice. U kompozice vychází rozpočet z geometrie okna; u exportu jednotlivé vrstvy z jejího celého plátna a skutečného XML měřítka. Stručný `draft` drží děj; technické rozměry doplňuje aplikace do úplného promptu. Skutečné vrácené rozměry se ověřují nezávisle na textovém požadavku a DPI značce souboru.

Dekompoziční generování používá samostatné drafty/storyboardy aktuálních jednotek, jeden člověk na výstup a prázdné prostředí zvlášť. Hotový obraz slouží pouze k následnému srovnání. API ukládá nové návrhy odděleně, bez automatického přepnutí nebo přepsání starých PNG. Výstupy potřebují vizuální kontrolu.

Od 2026-12-18 se podle výslovného zadání autora historie `composition/snapshot` odstraňuje z XML i fyzických pracovních kopií. `retain_composition_snapshots: false` v `orchestrator/creation-policy.yaml` vypíná další zápis; publikační kontrola odmítne její opětovné vložení. Stránka drží současnou kresbu a aktuální `creation`. Změna Foglaru začíná úpravou skutečné kresby ve složce `storyboard`, úpravou stručného draftu a přiložením aktuálního vlastního kánonu a plného `tent_ink`. Starý Foglar ani řetěz předchozích variant nejsou obrazovou přílohou. Kde obrazový storyboard chybí, je nutné jej nejdřív vytvořit; program jej nenahrazuje hotovým Foglarem. Průběžný audit volání a účtování zůstává oddělený od XML a není zdrojem další kresby.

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
