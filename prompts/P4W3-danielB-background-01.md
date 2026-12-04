# P4W3-danielB — bílé RGB a odstranění pozadí

2026-11-21. Autor výslovně požádal použít Python pro přípravu RGB pozadí v `04_objects/daniel/foglar/P4W3-danielB.png` a workflow Remove Background z graphic-novel. Bez ImageGenu a bez placeného API.

Použitý skill: `/Users/landrisek/workspace/graphic-novel/.codex/skills/background/SKILL.md`. Zdejší `scripts/background.py` a `scripts/background.sh` jsou bajtově shodné s referenčním repozitářem; referenční repozitář zůstal pouze čtený.

## Vstup a příprava

Původní RGB PNG měl 1024 × 1024 px, SHA-256 `ebdf827c472cd308968bad9ec892dee21749e9f7607668780a91bb70b614be05`. Beze změny bajtů je zálohovaný v `exports/sources/04_objects/daniel/foglar/P4W3-danielB/P4W3-danielB_original.png`.

Python/Pillow složil vstup na bílé RGB plátno a oddělil vnější bílé pozadí průchodem čtyřsousedně propojených světlých pixelů (jas ≥ 96) od rohu. Uzavřenou mezeru mezi nohama označil dodatečný ověřený bod (635, 780). Bílé odlesky vlasů chrání uzavření inkoustové bariéry filtrem 3 × 3 pouze v oblasti (600, 5, 795, 170); samotná kresba se nefiltrovala. Uvnitř postavy a lavoru zůstalo bílé krytí. RGB mezisoubor má příponu `_rgb.png`.

Označené vnější pozadí následně vyplnil přesnou klíčovou RGB (0, 255, 0). Jen okrajové vyhlazené pixely v dosahu dvou pixelů se převedly z bílého podkladu na zelený pro soft matting. Výsledek je `P4W3-danielB_key.png` ve stejné pracovní složce. Žádný ořez ani změna rozlišení.

## Skutečný příkaz skillu

```sh
BACKGROUND_INPUT_IMAGE=exports/sources/04_objects/daniel/foglar/P4W3-danielB/P4W3-danielB_key.png \
BACKGROUND_OUTPUT_IMAGE=exports/sources/04_objects/daniel/foglar/P4W3-danielB/P4W3-danielB_clean.png \
make background
```

## Ověření a výsledek

RGBA 1024 × 1024 px, alpha 0–255. Počet plně průhledných pixelů 839299, plně krycích 205709, okrajových s částečnou alphou 3568. RGB průhledných pixelů je přesně (0, 0, 0). Původní pixely celé chráněné postavy a lavoru zůstaly beze změny a plně krycí; kontrola porovnáním pixelů prošla. Kontrolní náhled na světlém i tmavém podkladu je uložen jako `P4W3-danielB-preview.png`.

Inspektovaný čistý výstup nahrazuje pouze autorem pojmenovaný PNG `04_objects/daniel/foglar/P4W3-danielB.png`. Tento soubor v okamžiku úpravy neměl živé XML použití; nepřisuzuje se mu automatické schválení, stránkové umístění nebo původně nativní generování. Zaznamenané rozlišení je skutečná současná mřížka, historie případného dřívějšího převzorkování není známá.
