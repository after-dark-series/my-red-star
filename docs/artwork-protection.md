# Protected

`Protected` chrání současnou kresbu celého okna v Composition i Layers. Zapíná
se tlačítkem **Zapnout Protected** vedle ovládání draftu. **Odemknout kresbu** je
samostatná výslovná akce; teprve potom lze kresbu změnit.

Chráněné okno nelze uložením vypnout, posunout, nahradit, smazat ani překrýt
novou vrstvou tohoto okna. Hlídá se pořadí vrstev, ořez, transformace, viditelnost,
vybraná kompozice, aktuální draft a rozměry stránky. Sdílené vrstvy bez přiřazení
k oknu jsou také chráněné. Ostatní okna lze dál upravovat. Globální nastavení
odstínu papíru zůstává samostatné. Autorem zvolený společný vzhled rámů je
sazební profil: smí kreslit pouze mimo původní obrazové otvory a nesmí překrýt
existující lettering. Nemění uzamčené XML, nativní PNG, měřítka ani výběr kresby.
Hranici vynucuje maska rendereru; pixelová shoda uvnitř otvorů se ověřuje při
nasazení. Viz [souvislý filmový pás](filmstrip-framing.md).

XML obsahuje `<window protected="true">` a `<protection version="1">` s položkami
`<asset image="…png" sha256="…"/>`. Jde o otisky skutečných nativních zdrojů,
nevzniká obrazová záloha ani snapshot. Otisky kontroluje společná brána
`render.edit.validate_page_change` před publikací a před rychlou cestou pro
metadata. Nahrazení nebo smazání těchto PNG se odmítne i při nezměněném XML.
Byteově přesný přesun se zaznamenaným aliasem je přípustný.

Čtení, náhledy a audit fungují dál. Běžné generování chráněného okna se odmítne
před spuštěním modelu; později doběhlý výsledek nemůže přepsat chráněnou kresbu.
Úklid zachovává chráněné podklady přes `asset_storage.required` a projektový
purge auditor. Nepoužité varianty vypnuté v obou režimech lze odstranit.

API: `GET /page/{page}/window/{window}/protection` vrací `revision`, `protected`
a `protected_assets`. `PUT` přijímá přesně aktuální `revision` a boolean
`protected`. Zastaralá revision vrací 409. Odemčení nelze spojit se změnou
kresby. Odstranění tagu běžným uložením XML ochranu neobchází.

Agenti musí respektovat tag i při přímé práci se soubory: hromadná oprava kánonu,
generační migrace ani purge nejsou oprávněním k odemčení. Chráněné okno vynechat
a uvést důvod. Změnu povoluje až výslovný autorův požadavek na odemčení tohoto
okna. Nejde o oprávnění operačního systému proti libovolnému ručnímu zápisu.
Protected neuděluje schválení nových pixelů, globálního kánonu ani tisku.

18. 12. 2026 bylo takto ochráněno P55W2: původní schválená celá kompozice13,
Adéla zezadu vstupující do vany. Její nativní PNG zůstalo byteově přesné;
předchozí oblečená varianta15 zůstala vypnutá v obou režimech.
