# Slovník XML

Platnost určuje `render/xml.py`; neznámé elementy a atributy se odmítají.
Níže jsou názvy pro authoring a textové plánování. Číselné hodnoty musí být
konečné; boolean je přesně `true` nebo `false`.

| Element | Atributy / děti |
| --- | --- |
| `page` | `id`, `version="2"`, `width`, `height`, `dpi`, volitelně `throughPage`, `status`; děti `story`, `windows`, `render`, `notes`, `printCover`, `printQuality` |
| `story` | `format="markdown"`; text. Evidenční `status`, `source`, `sourceHash`, `batch`, `part`, `parts`, `startPage` spravuje aplikace. |
| `windows` | Děti `window`; evidenční `status`, `sourceHash` spravuje aplikace. |
| `window` | `id="PnWn"`, `version="1"`, volitelné `renderMode` (`composition` nebo `layers`, lokální volba zdroje na stránce), `protected="true"` (výslovný zámek kresby); děti `geometry`, `description`, `scene`, `generation`, `creation`, `protection`; starší `camera`, `notes` jsou kompatibilní |
| `window/protection` | `version="1"`, děti `asset` s `image` a `sha256`; otisky současných nativních podkladů. Zapnutí a výslovné odemčení přes UI/API, viz [Protected](artwork-protection.md). |
| `geometry` | `type`, `part`, `anchor`, `clipFeatherPx`; děti `position`, `size`, `clip`, `clipPolygon` |
| `position` | `x`, `y` (pixely stránky) |
| `size` | `width`, `height` |
| `clip` | `x0`, `y0`, `x1`, `y1` (pixely stránky) |
| `clipPolygon` | Děti `point`, každé s `x`, `y` (pixely stránky) |
| `camera` (starší formát) | Textové `view`, `position`, `lookingToward`, `framing`, `perspective`, `horizon`; číselné `pitchDownDegrees`, `rollDegrees` |
| `scene` | Děti `object` |
| `object` | `id`, volitelné `source`, `type`, `disabled`; bez dětí v novém formátu; starší děti `box`, `description`, `appearance`, `crop`, `orientation`, `gaze`, `contacts` |
| `box` | `x`, `y`, `width`, `height` (pixely vzhledem k oknu, ne stránce) |
| `window/description` | Jediný neprázdný popis celé scény včetně kamery, póz a kontaktů; prostý text. |
| `object/description`, `appearance`, `crop`, `notes` | Starší obsahové pokyny; prostý text bez dalších atributů. Nový popis je nahrazuje. |
| `orientation` | `torso`, `head`, `shoulders`, `movement` |
| `gaze` | `target`, `targetPart`, `direction` |
| `contacts` | Děti `contact` s `part`, `target`, `targetPart`, `type` |
| `generation` | `output`; děti `composition`, `decomposition`, `bubbles`, `labels`, `sound` |
| `composition` | Volitelné `status`; děti `selected` a `reference`; starší `instruction` nahrazuje jediný `window/description`. Historické `snapshot` je v tomto projektu vypnuté. |
| `composition/reference` | `source` (jedinečný `/my-red-star/04_objects/...png`); dodatečný obrazový podklad, bez nové instance objektu scény. |
| `composition/selected` | `style` (`storyboard`, `watercolor`, `foglar`), `source` (kanonická PNG cesta stejného stylu); nejvýše jeden výběr pro styl. Pamatuje zvolenou verzi, neřídí viditelnost vrstev. |
| `composition/snapshot` | Pouze zpětně čitelný starší formát. Od 2026-12-18 se historie odstraňuje a `retain_composition_snapshots: false` brání novému ukládání. |
| `decomposition` | `canvas="composition"`, `background="#00FF00"`, volitelné `status`; děti `layer`, volitelně `comparison` |
| `decomposition/layer` | `id`, `output`, volitelné `allowEmpty`; děti `member` s `ref` a jedna `instruction` |
| `comparison` | Číselné `blurRadius`, `pixelTolerance`, `warnAboveFraction` |
| `bubbles/bubble` | `speaker`, `tail`, `placement`; dítě `text` |
| `labels/label` | `placement`; dítě `text` |
| `sound` | Děti `text` |

Všechny nově psané popisy a pokyny jsou česky; dialogy zachovávají přesné znění.
`source` používá existující referenci z dodaného katalogu. `disabled` není stav
schválení. `planned|generated|approved|not-needed` jsou povolené workflow stavy.

Nový Foglar vzniká z aktuálního `creation`: upravená obrazová kresba ve složce
`storyboard`, stručný draft, vlastní aktuální kánon postavy a původní `tent_ink`.
Samostatné postavy a prostředí mají vlastní podklady a výstupy. Historické
snapshoty ani předchozí Foglar nejsou zdrojem pro nový obrazový požadavek.

## Renderové vrstvy

`render/layer` má povinné `key`, `id`, volitelné `window`, `image`, `disabled`.
`label` je krátký zobrazovaný název instance v Layers, `group` název její skupiny.
Jde pouze o metadata UI: nemění kreslení, pořadí, transformy, ořezy ani vazbu lazur.
Sousedi se stejným `group` se v pásu zobrazí jako jedna rozbalovací karta se společnou
viditelností náhledu; jednotlivé instance zůstávají samostatně upravitelné.
`layersDisabled="true|false"` pamatuje viditelnost této instance v režimu Layers
při přepnutí na kompozici. Nenahrazuje `disabled`; samotný renderer kreslí podle
aktuálního `disabled`. U pomocné textové či rule vrstvy tento atribut výslovně
zařadí vrstvu do přepínané skladby (např. bílá výplň pod objektem). Neoznačené
rámečky, texty a rules zůstávají společné pro oba režimy.
`compositionRole="foglar|lazura-ai|lazura-python"` označuje aktuální složku
panelu Composition. Python může mít více map se stejnou rolí a společným
`compositionJob` (32 hex znaků). Archivní vrstvy roli nemají a jsou vypnuté.
`compositionSource` je relativní kanonická cesta kresby v `03_composition/foglar/`;
`compositionSourceHash` (64 hex znaků) váže lazuru ke konkrétním pixelům kresby.
Nové lazury navíc mají `lazuraSourceMode="composition|layers"` a povinný
`lazuraSourceHash` (64 hex znaků). Jejich PNG patří do
`03_composition/lazura/<spread>/PnWn[-02]-composition.png` nebo `PnWn[-02]-layers.png`;
Python varianta může mít jméno `PnWn-python-composition.png`. Přípona musí odpovídat XML.
Volitelný `lazuraAcceptedSourceHash` (64 hex znaků, pouze s `lazuraSourceMode`)
zaznamená výslovné použití starší lazury nad aktuálním podkladem přes checkbox.
Původní otisk generování se nemění. Renderer přijímá původní nebo výslovně přijatý otisk;
změna podkladu přijetí zneplatní.
`lazuraType="soft|splattered"` rozlišuje jemnou a rozprskanou lazuru; chybějící
atribut znamená dosavadní `soft`. Vyžaduje vazbu `lazuraSourceMode`. Každý typ
má vlastní aktuální AI a Python variantu a viditelnost. Rozprskané PNG mají navíc
část `-splattered`, například `PnWn-splattered-python-layers.png`.
Composition používá i `compositionSource`; Layers se váže na seřazenou skladbu
viditelných objektů, jejich pixely, transformy a geometrii okna. Rámy, texty a starší
lazury do otisku nevstupují. Viditelnost řídí `disabled` a pořadí vrstev, ale renderer
navíc vynechá lazuru s jiným zdrojem než `window@renderMode` nebo neaktuálním otiskem.
Archiv generování k vykreslení není potřeba. Starší neoznačené lazury zachovávají
původní chování; existence PNG sama nic neaktivuje.

Transformy: `x`, `y`, `anchor` nebo dvojice `anchorX`, `anchorY`; `scale` nebo
dvojice `scaleX`, `scaleY`; `rotation`, `flipX`, `flipY`. Pro artwork používat
uniformní scale, nikoli protažení. Další atributy: `opacity`, `brightness`, `blendMode`,
`clipFeather`, `blur`, `blurUnder`, `description`, `kind`, `notes`, `silhouetteFill`,
`silhouetteAlphaGain`.

`brightness` je číslo od −1 do 1, výchozí 0. Kladná hodnota míchá každý RGB
kanál směrem k bílé (`c + (255 − c) × brightness`), záporná směrem k černé
(`c × (1 + brightness)`). Alpha, geometrie a zdrojový PNG se nemění. Úprava
probíhá před transformy, opacity a prolnutím, stejně v náhledu i tisku. UI
**Světlost** používá procenta −100 až +100; zápis proběhne až při Uložit do XML.
Tato finální tónová úprava nemění vazbu již registrovaných lazur ke kresbě.

`silhouetteFill="#FFFFFF"` nahradí při vykreslení RGB zdrojového PNG konstantní
barvou, ale přesně zachová jeho alphu. Zdrojový soubor se nemění. Samostatný
průchod stejné kresby s normálním prolnutím pod jejími lazurami tvoří bílou
podmalbu: pozadí pak neprosvítá skrz postavu ani při pozdějším multiply.
Podmalba sdílí s kresbou PNG, transform a ořez; nejde o obdélníkovou bílou výplň.
Volitelné `silhouetteAlphaGain` (1–255, výchozí 1) násobí pouze alphu podmalby
a zastropuje ji na 255. Například 1.02 zneprůhlední importované vnitřky s alphou
250–254, zachová nulovou alphu okolí a ponechá vyhlazený přechod hran. Vyžaduje
`silhouetteFill`; původní kresba se nemění.

Podmalba zůstává samostatnou vrstvou `<instance>-underpaint`, aby mezi ni a kresbu
šlo vložit lazuru: pozadí → bílá podmalba → lazura → kresba s `multiply`.
`make masks MASK_PAGE=N` ji deterministicky uloží ze stejného PNG jako
`05_masks/<objekt>/<styl>/PnWn-<objekt>-mask.png` a přepojí vrstvu na tento obrázek.
Při převodu se `silhouetteFill` a `silhouetteAlphaGain` z vrstvy odstraní, protože
barva i zesílení alphy jsou již v masce. Zdroj a recept uchovává katalog masek;
žádné další AI volání není potřeba. Alpha musí pokrývat také vnitřek objektu; z pouhých čar s průhledným
vnitřkem tento postup plnou siluetu neodvodí. Kresba s již neprůhlednými vnitřky
při normálním prolnutí vlastní podmalbu nepotřebuje.

`kind="panel"` označuje souvislou podkladovou kresbu v rozložené scéně. Kontrola
pokrytí vyžaduje, aby její skutečná vykreslená alpha (nebo součet více takových
vrstev) vyplnila otvor mezi umístěnými tahy rámu. Kompozice v `03_composition`
se kontrolují automaticky; lazury a popisové náhrady pokrytí nedokládají.
`kind="gutter"` označuje vnější papírovou masku, která pokrytí v pořadí kreslení
odečítá. Bílé neprůhledné pixely samotné kresby jsou platný obsah. Samostatné
průhledné postavy na bílém papíře se za celoplošný podklad nepovažují.

Děti vrstvy: `clip`, `clipPolygon`, `nativeSize` (`width`, `height`), `nineSlice`
(`width`, `height`, `left`, `top`, `right`, `bottom`), `clipRegions`, `effects`, `text`, `rule`.
`clipRegions` obsahuje 1–64 obdélníků `clip` (`x0`, `y0`, `x1`, `y1`) v pixelech stránky.
Jejich sjednocení tvoří jednu masku jediné vrstvy; překryvy se kreslí jednou a mezery zůstanou
průhledné. S případným `clip` a `clipPolygon` se tato maska protíná. Tak lze použít jeden PNG
za oknem i dveřmi bez dvou kopií vrstvy. `clipFeather` změkčuje výslednou společnou masku.
Textové plánování vrací pouze rámečky bez rotace/efektů. `description` placeholdery
vkládá aplikace. Žádné `z`, separátní seznam pořadí ani vrstvy uvnitř okna.

`text` obsahuje text a volitelné `font`, `fontSize`, `fill`, `align`, `lineSpacing`,
`letterSpacing`, `strokeWidth`, `strokeFill`, `inkWear`, `inkSeed`. `rule` má
povinné `width` a volitelné `thickness`, `fill`. Text/rule nesdílejí vrstvu s PNG.

`group="lettering"` označuje samostatnou sazbu bublin: obrys bez písma a text
mají oddělené vrstvy. Skupina se nepřepíná s kresbou Composition/Layers a její
viditelnost se řídí vlastními checkboxy. Přesné repliky v `generation/bubbles`
a textové vrstvě musí souhlasit; zalomení řádků se může lišit. Nativně vysázená
replika už nedostává druhou orientační SVG kopii v pracovním pohledu.

`effects/property` je typovaná struktura společného rendereru; nevymýšlet vlastní
efekty v plánovacím výstupu. `printCover` a `printQuality` jsou samostatné aplikační
kontrakty v `render/cover_spec.py` a `render/quality.py`, ne výstup modelu oken.

Dodatečné podklady kompozice: `generation/composition/reference@source` je jedinečná
kanonická cesta `/my-red-star/04_objects/...png`. Rozšiřuje obrazové reference,
nepřidává `scene/object` ani renderovou vrstvu. XML adapter ji přenáší jako `References`.

## Podklady nové kresby

`window/creation` a `render/layer/creation`: `version="1"`, `kind="composition|character|background|prop|group|lettering|layout"`, `subject`, `state="derived|authored"`. Právě dva potomci: `draft` (1–600 znaků) a `storyboard width height`. Ten má 1–64 `entity` s jedinečným `id`, `kind="character|background|prop|layout"`, konečnými `x/y/width/height` uvnitř plátna, volitelnou `pose` a `facing`. Pózy: `none|standing|seated|walking|bending|kneeling|raised-arm|arms-crossed|waistband|detail`; směry: `front|left|right|rear`. Metadata se nemalují. Podrobnosti viz [xml-format.md](xml-format.md).

`storyboard@image` je relativní cesta existující obrazové kresby PNG. Skutečný storyboard má čitelné kontury, tělo, ruce, oděv a pózu s omezeným stínováním; tvář může být prázdná. Entity a klouby samy o sobě jsou jen pomocná geometrie a nejsou platnou obrazovou přílohou pro nové generování. Bez `image` se metadata zachovají a lze je upravovat, ale generování vyžaduje doplnění skutečné kresby.
