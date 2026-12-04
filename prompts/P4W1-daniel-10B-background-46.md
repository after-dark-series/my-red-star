# P4W1 — dodaný Daniel10B, make background a umístění

2026-11-23. Přímé zadání autora: použít make background na
`P4W1-daniel-10B.png` a napozicovat jej do aktuálního P4W1.
Žádné nové generování ani retuš postavy; autor dodal hotový externí RGB PNG.

## Zdroj a odstranění pozadí

Původní RGB1024×1024 je beze změny bajtů zálohované v
`exports/sources/04_objects/daniel/foglar/P4W1-daniel-10B/P4W1-daniel-10B_original.png`.
Původní SHA-256:
`80ac10ead2ad36fc0d170b7e5ee0547db2f38244c03319b17c6e4d4d54fffffa`.

Spuštěný příkaz:

```sh
BACKGROUND_INPUT_IMAGE=04_objects/daniel/foglar/P4W1-daniel-10B.png BACKGROUND_OUTPUT_IMAGE=04_objects/daniel/foglar/P4W1-daniel-10B.png make background
```

Soft chroma-key detekoval skutečnou zelenou RGB(12,214,29), nominální
klíč zůstává #00FF00. Výstup je RGBA1024×1024, bez ořezu a převzorkování.
Všech298272 chráněných foreground RGB pixelů je přesně zachovaných a plně
neprůhledných. Transparentních742510 pixelů, neprůhledných298941,
přechodových7125; všechny čtyři rohy alpha0, žádný zbývající neprůhledný
silně zelený pixel. Případná barva na hranách byla deterministicky odklíčovaná;
nejde o překreslování těla ani změnu dodané anatomie.
Výstupní SHA-256:
`fb474561769984fa7f4ffab874190e35f21eb3da8269d6a6664f0313cca5ec67`.

## Registrace a použití

Uniformní XML scale0.6123046875 = původní0.5 ×1254/1024, x215.5/y230.
Celé plátno a alpha se dále nemění. Umístění registruje dosavadní velikost
hlavy a horního trupu; obě vlastní ruce a celé stažené prádlo jsou čitelné.
Původní clip80,89,842,806 a pořadí po zdravotnici, před rámem a letteringem
zůstávají. Dodaný18letý Daniel má vlastníma rukama stažené bílé slipy
přibližně do poloviny stehen, pravý bok prádla je rozedřený.
Celá figura a její kontaktní prádlo zůstávají jedním obyčejným objektem.
Předchozí schválený10 zůstává nepozměněný jako vypnutá historie.

Aktivní sampling současné mřížky je asi490PPI, předchozí historie externího
rasteru není ověřená. Cíl600PPI a produkční tiskové schválení čekají.
P4W2 má svůj předchozí výslovně schválený pracovní deficit beze změny.

Živé scene/story/description, předchozí/nový stav katalogu a přímé použití
jsou synchronizované. Obě ženy, jejich vlastní rukavice/držené kraťasy,
pevný nábytek, lettering, jiná okna a frozen generation snapshoty se nemění.

Zdroj: `00_draft/storyplot/P4W1-daniel-10B-background-46/source.json`.
Maskování/hash/pixelové kontroly: `background.json` v téže složce.
Plné revize, nativní umístění a kontrola publikace: `activation.json`.
Náhled: `exports/P4W1-daniel-10B-background-46/P4W1-active.png`.
