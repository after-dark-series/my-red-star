# Daniel 08 — podobnost tváře ke kánonu

2026-11-23. Vestavěný ImageGen, transparentní neaktivní varianta pro autorské posouzení.

Přímé zadání: „vygeneruj verzi, kde se avatar v slipej vic podoba oblicej na kanonickeho Daniela P4W2-daniel-07.png. Priklad kanonu P4W4-daniel-05.png“.

## Přesné zadání generátoru

```text
Use case: identity-preserve. Jedna cílená lokální úprava perokresebné transparentní figurální vrstvy pro komiks.

Obraz 1 (P4W2-daniel-07.png) je EDITOVANÝ PODKLAD. Zachovej celý jeho registrovaný obraz 1293 × 1216: Daniel a celá zdravotnice tvoří jeden spojený objekt v pravé polovině plátna, levá polovina zůstává prázdná a průhledná. Obraz 2 je autorem výslovně určený KANONICKÝ DANIEL P4W4-daniel-05.png, primární předloha pouze pro podobu Danielovy tváře. Obraz 3 je přijatý Danielův ink guide pro jeho vlastní krátké rozcuchané tmavé vlasy s volnou nepravidelnou ofinou a svěží mladou identitu. Obraz 4 actual tent_ink je pouze technika pera: proměnlivé ručně kreslené kontury, výběrové černé stíny, klidné bílé plochy a řídké směrové šrafy. Nepřebírej z něj lidi, účesy, scénu ani papírový odstín.

JEDINÁ POŽADOVANÁ ZMĚNA: Danielova tvář v obrazu 1 se má zřetelně více podobat témuž člověku z obrazu 2. Převeď jeho měkčí kulatější mladou tvář, plnější tváře, jemnější zaoblenou čelist a bradu, charakteristický kratší nos, větší jemně tvarované oči a přirozené obočí do STÁVAJÍCÍHO mírně skloněného úhlu hlavy z obrazu 1. Nepřenes přímý čelní pohled ani vzpřímenou pózu z obrazu 2. Zachovej aktuální natočení hlavy, pohled dolů a klidný soustředěný výraz, velikost a polohu hlavy vůči krku. Odstraň odlišnou ostřejší protáhlou podobu varianty07. Krátké volné prameny a ofina zůstávají Danielovy, bez pravidelných drobných kudrn Spikea. Daniel i zdravotnice jsou dospělí PŘESNĚ 18 LET: hladké svěží mladé tváře, jemné rysy a běžné mladé postavy. Nezvyšuj věk, nepřidávej svaly ani dramatický výraz.

VŠECHNO MIMO DANIELOVU TVÁŘ A BEZPROSTŘEDNÍ LEM VLASŮ PONECH CO NEJPŘESNĚJI PODLE OBRAZU 1. Zejména celá zdravotnice od drdolu přes dlouhou sukni po dvě úplné boty, její tvář, oba skutečné uzavřené podpůrné úchopy Danielovy zdravé levé horní paže a předloktí, oba vlastní páry rukou a prstů, Danielův trup a přirozená pánev, původní povrchové nekrvavé odřeniny pravé strany těla, jeho poraněná pravá ruka před prádlem a stejný krok. Daniel má STEJNÉ CELÉ NEPRŮHLEDNÉ BÍLÉ SLIPY v pase jako v obrazu 1; beze změny oděvu nebo krytí. Celý původní lavor, lem, voda, jedna opěrná noha uvnitř a druhé nízko zvednuté chodidlo nad lemem zůstanou ve stejných místech a se stejnými kontakty. Neodděluj dvojici do samostatných postav, nepřekresluj jejich akci a neřež spodní tělo zdravotnice.

Výstup: jeden nativní RGBA PNG se stejným celým plátnem a pozicemi, skutečné průhledné okolí i mezery, bílé neprůhledné vnitřky kůže, prádla, rukavic, šatů, bot a lavoru s černou linkou. Žádný posun, zoom, centrování, změna měřítka nebo ořez. Žádná nová postava či rekvizita, stan, podlaha, papírový obdélník, šedá záře, šachovnice, nápis, písmo, bublina, podpis ani srovnávací koláž. Uprav pouze Danielovu obličejovou podobnost ke kánonu; zachovej celý zbytek spojeného objektu.
```

## Nativní výstup

`04_objects/daniel/foglar/P4W2-daniel-08.png`, [1294, 1216] RGBA, SHA-256 `db573a5c76c1576ef82a35084a9dc17d7fd42a9e0371649b8a9901b0ffb694f9`. Nativní PNG bajty i alpha jsou zachované byte-for-byte.

Přesné vstupy a jejich role, hash kanonické05 ověřený proti katalogu, původní výstup, status a známá omezení: `00_draft/storyplot/P4W2-daniel-face-canon-08/creation.json`.

Podoba je návrh; ImageGen lehce mění i okolní kontury a registraci. Není tvrzena pixelová identita mimo obličej, tiskové schválení ani splnění600PPI. Žádná stránka, živá vrstva, reference ani starší zdroj se touto generací nepřepínají. Společná dvojice, vlastní ruce a úchopy, bílé slipy, celý lavor/voda/chodidla i úplná sukně a obě boty zdravotnice zůstávají součástí jednoho Daniel objektu.
