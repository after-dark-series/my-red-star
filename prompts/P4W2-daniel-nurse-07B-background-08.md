# P4W2 — dodaná společná07B, odstranění zeleného pozadí a použití

2026-11-22. Autor výslovně požádal: „P4W2-daniel-07B.png odstran zelene pozadi a pouzi v P4W2 jako spolecnou vrstvu Daniela a nurse, misto obou puvodnich vrstev.“ Zpracovaný je jeho hotový RGB PNG. Daniel a zdravotnice, oba přesně18, zůstávají jedním obyčejným objektem v Danielově knihovně. Její obě rukavice skutečně obepínají jeho zdravou levou paži; celá sukně, obě nohy a boty jsou v PNG zachované, zakrývá je až následná Petra/stolek. Žádná nová generace, přemalování těla, změna pózy nebo úprava oděvu.

Použit místní skill [Background](/Users/landrisek/workspace/graphic-novel/.codex/skills/background/SKILL.md), referenční projekt pouze čten. Původní zelený RGB soubor je uložený beze změny v `exports/sources/04_objects/daniel/foglar/P4W2-daniel-07B/P4W2-daniel-07B_original.png`.

```sh
BACKGROUND_INPUT_IMAGE=exports/sources/04_objects/daniel/foglar/P4W2-daniel-07B/P4W2-daniel-07B_key.png \
BACKGROUND_OUTPUT_IMAGE=exports/sources/04_objects/daniel/foglar/P4W2-daniel-07B/P4W2-daniel-07B_clean.png \
make background
```

Skutečný zelený klíč zjištěný skriptem je RGB(29,224,21). Soft-matting vyjmul vnější okolí i skutečné zelené mezery a odstranil zelený přeliv na antialiasovaných hranách. Tři zbylé body s alpha26–27, nejméně tři pixely uvnitř silně zelených mezer, byly nastavené na úplnou průhlednost: (712,459), (712,460), (631,524). Nejde o pixely kresby; jejich původní i matované hodnoty jsou v cleanup.json. Původní výsledek make zůstává pod `_make-clean.png` v exports/sources.

Původní SHA-256: `5c4f36d899d8203d454c94e4d2a3d8e0bb352cb8e0d05e784adcc7adeece325b`. Čistý SHA-256: `90db38989fac3e643596da69bece6b2e3ea5e9cbf923f72fea1d693c0510e78b`.

Výstup RGBA1024×1024, alpha0–255: 854753 průhledných, 186646 krycích a 7177 okrajových pixelů. Všech 186172 chráněných RGB pixelů kresby zůstalo přesně shodných a krycích. Průhledné pixely mají RGB(0,0,0). Kontrola na světlém, tmavém podkladu a šachovnici zachovává vlasy, prsty, oba úchopy, celé obě postavy i lavor. Plátno se neořezávalo ani nepřevzorkovalo.

Čistý PNG nahrazuje dodaný soubor pod týmž stabilním názvem. V P4W2 je aktivní společná `P4W2-daniel-nurse-07B`, původní `P4W2-extracted-daniel` a `P4W2-extracted-nurse` jsou vypnuté. Live scene obsahuje jednu Danielovu referenci pro celou dvojici a žádnou druhou zdravotnici. Petra, Spike, pevné kulisy, původní fyzické kontakty, ostatní okna i všechny frozen snapshoty se nemění. Souběžná změna umístění Daniela v P4W5 je zachovaná. Původní03B, nurse a kandidáty05/06/07 se nemažou.

Registrace pouze na stránce: x=1001.8346016665821, y=99.27490050935054, uniform scale=0.6373173496673034. Obnovuje horní Danielův bod a spodní obrys lavoru z dříve předvedené07; celá dvojice se pohybuje společně. Horní odhad z aktuální mřížky je přibližně 471 efektivních PPI. Historie externího vzorkování není známá; cíl600PPI a produkční tiskové schválení jsou otevřené.

Úplná předchozí XML revize, přesné maskování, původní katalogy, souřadnice registrace, stav aktivace a kontroly: `00_draft/storyplot/P4W2-daniel-nurse-07B-background-08/`. Náhled aktivního okna: `exports/P4W2-daniel-nurse-07B-background-08/P4W2-active-07B.png`.

Závěrečné ověření: `make render RENDER_PAGE=page4`, `make print-check PRINT_PAGE=4` a `make frame-check FRAME_PAGE=4` prošly. Tiskový preflight má0 chyb rozlišení/layoutu,0 chyb XML metadat a9 ponechaných historických upozornění. Skutečně vykreslené P4W2 je pixelově shodné s posouzeným aktivním náhledem. Schválení výroby tím nevzniká.
