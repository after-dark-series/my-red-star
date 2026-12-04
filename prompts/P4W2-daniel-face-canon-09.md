# Daniel 09 — podobnost tváře ke kánonu

2026-11-23. Vestavěný ImageGen, transparentní neaktivní varianta pro autorské posouzení.

Přímé zadání: „vygeneruj verzi, kde se avatar v slipej vic podoba oblicej na kanonickeho Daniela P4W2-daniel-07.png. Priklad kanonu P4W4-daniel-05.png“.

## Přesné zadání generátoru

```text
Use case: identity-preserve. Lokální oprava obličejové identity v transparentním komiksovém PNG.

Obraz 1 je editovaná společná vrstva Daniel a zdravotnice; její celá póza, obyčejné neprůhledné bílé slipy v pase, trup, ruce, nohy, oba podpůrné úchopy rukavic, úplná zdravotnice se sukní a dvěma botami, lavor, voda a chodidla zůstanou podle obrazu 1. Plátno 1294 × 1216, dvojice v pravé polovině, volná levá polovina; žádná změna velikosti ani polohy objektu. Obraz 2 je JEDINÝ HLAVNÍ KÁNON PRO TVÁŘ DANIELA: P4W4-daniel-05. Obraz 3 doplňuje Danielovy vlastní krátké rozcuchané vlasy s volnou ofinou. Obraz 4 určuje pouze techniku pera, ne lidi ani scénu.

Oprav Danielovu tvář tak, aby jeho konkrétní obličejové rysy z obrazu 2 byly dobře rozpoznatelné také v této skloněné tříčtvrteční hlavě. Zachovej sklon hlavy a směr pohledu mírně dolů, ale UKAŽ JEHO OTEVŘENÉ OČI: zřetelně viditelné duhovky hledící dolů pod víčky, větší přirozený mandlový tvar očí z kanonické tváře a stejné jemné obočí. Kánon má měkčí plnější líce, širší zaoblenou dolní čelist, krátkou zaoblenou bradu, jemný kratší nos s měkce zakončenou špičkou a plnější přirozené rty. Přenes tyto konkrétní proporce do úhlu stávající hlavy. Tvář má být jasně podobná stejnému Danielovi z obrazu 2. Klidný soustředěný výraz a uzavřené uvolněné rty. Oba lidé jsou dospělí PŘESNĚ 18 LET, svěží hladké mladé tváře, jemné rysy, běžné mladé postavy. Daniel má vlastní krátké nepravidelné prameny, bez hustých pravidelných Spikeových kudrn.

Oblast zásahu je pouze Danielova hlava: jeho obličej, ucho, bezprostřední lem vlasů a nutné napojení ke stávajícímu krku. Zbytek dvojice a rekvizit zachovej co nejpřesněji. Zdravotnici ani její tvář neupravuj. Zachovej veškeré povrchové nekrvavé odřeniny, stejné oblečení i plné krytí, všechny čtyři vlastní ruce, skutečné dva uzavřené úchopy zdravé levé paže a přirozené tělesné proporce. Nevytvářej nové zranění ani rekvizitu. Celý spojený objekt ponech pohromadě.

Černobílé proměnlivé ruční kontury, výběrové černé stíny, klidné bílé plochy, střídmé směrové šrafy. Průhledné okolí a mezery, plně neprůhledné bílé vnitřky postav, slipů a lavoru. Jeden nativní RGBA PNG. Žádný zoom, posun, nové pozadí, šedá záře, šachovnice, podlaha, stan, jiné osoby, text, bubliny, podpis nebo rámeček.
```

## Nativní výstup

`04_objects/daniel/foglar/P4W2-daniel-09.png`, [1293, 1216] RGBA, SHA-256 `f286e182943fdce127faaf39808848444a350f60dfbbec08363a8800b60a9e9b`. Nativní PNG bajty i alpha jsou zachované byte-for-byte.

Přesné vstupy a jejich role, hash kanonické05 ověřený proti katalogu, původní výstup, status a známá omezení: `00_draft/storyplot/P4W2-daniel-face-canon-09/creation.json`.

Podoba je návrh; ImageGen lehce mění i okolní kontury a registraci. Není tvrzena pixelová identita mimo obličej, tiskové schválení ani splnění600PPI. Žádná stránka, živá vrstva, reference ani starší zdroj se touto generací nepřepínají. Společná dvojice, vlastní ruce a úchopy, bílé slipy, celý lavor/voda/chodidla i úplná sukně a obě boty zdravotnice zůstávají součástí jednoho Daniel objektu.
