# Adresy okna a stylů

Každé okno má jednu aktuální **Composition**. Styl v cestě automaticky otevírá
vrstvy daného stylu. Aktuální výběr kompozice určuje XML; historické varianty
a jejich původní záznamy zůstávají zachované.

| iPhone čtečka | Obsah |
| --- | --- |
| `/iphone/page/12/window/1/composition` | Jedna aktuální kompozice |
| `/iphone/page/12/window/1/foglar` | Vrstvy Foglar |
| `/iphone/page/12/window/1/storyboard` | Vrstvy storyboardu |
| `/iphone/page/12/window/1/watercolor` | Vrstvy akvarelu |

Profil `mac` používá stejnou strukturu. Předchozí/další okno i výběr okna
zachovávají zvolenou cestu stylu. Nadřazená adresa `/window/1` nabízí jednu
Composition a tři styly vrstev.

API používá stejné cesty bez profilu: například `GET /page/12/window/1/foglar`.
Pod touto cestou jsou také změny vrstev, `/image`, `/preview`, `/preview-stack`,
`/preview-stack/image` a `/visibility`. Thumbnail, náhled, řazení, viditelnost
i Marker pracují se stejným výběrem stylu. XML revize a kontrola kvality zůstávají
povinné při ukládání; změny respektují původní pozice ostatních stylů a oken.

Styl se určuje ze složky umístěného obrázku. Rámy, text, masky a společné
technické vrstvy zůstávají součástí výřezu. Chybějící styl zobrazí prázdný seznam
s vysvětlením. Otevření adresy nic negeneruje ani nemění uložené XML, kánon nebo
kresbu. Společný žlutý filtr zůstává samostatný.

Staré adresy `/layers?style=foglar` zůstávají kompatibilní. Nová navigace vytváří
cesty stylu. Parametr `style` na aktuální `/composition` nevybírá jinou aktuální
kompozici; výslovný historický výběr obrázku pro kontrolu zůstává podporovaný.
Vytvoření druhé kompozice pod jiným stylem blokuje stejná kontrola existence.

Čísla stran a oken vždy označují aktuální XML po stránkování. Původní P9W4 je
aktuální P12W1; názvy historických podkladů toto číslování nemění.

Ověření: `00_draft/archive/Style-path-workspaces-2026-12-17/verification-final.json`.
