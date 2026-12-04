# P4W2 Daniel 03B — odstranění pozadí a použití

2026-11-22. Autor požádal odstranit pozadí z `04_objects/daniel/foglar/P4W2-daniel-03B.png` a pak variantu použít pro P4W2. Použit Python/Pillow a místní `make background` podle skillu `/Users/landrisek/workspace/graphic-novel/.codex/skills/background/SKILL.md`; referenční repozitář byl pouze čtený. Žádná obrazová generace ani placené API.

Původní RGB 1024 × 1024 PNG, SHA-256 `1dc33b543764af1f4c03c3d8707f69a8408c884a20e320afeceb67331c77a3ff`, zůstává beze změny v `exports/sources/04_objects/daniel/foglar/P4W2-daniel-03B/P4W2-daniel-03B_original.png`.

Čtyřsousedný průchod světlými oblastmi s inkoustovou bariérou jas ≤ 96 odstranil vnější pozadí z bodu (0,0) a skutečnou uzavřenou mezeru mezi nohama z bodu (637,600). Oblasti mají 960972 a 6496 pixelů. Maskovací bariéra ve vlasech (625,110,735,240) byla rozšířena 3 × 3 pouze pro ochranu bílých odlesků; kresba se nefiltrovala. Pás dvou pixelů při hraně připravil 9880 pixelů pro měkké klíčování.

```sh
BACKGROUND_INPUT_IMAGE=exports/sources/04_objects/daniel/foglar/P4W2-daniel-03B/P4W2-daniel-03B_key.png \
BACKGROUND_OUTPUT_IMAGE=exports/sources/04_objects/daniel/foglar/P4W2-daniel-03B/P4W2-daniel-03B_clean.png \
make background
```

Inspektovaný RGBA PNG zachovává původní plátno 1024 × 1024 a všechny chráněné RGB pixely přesně, s alpha 255. Má 965437 plně průhledných, 78452 krycích a 4687 okrajových pixelů; průhledné pixely mají RGB (0,0,0). Bílé plochy postavy, odlesky, vlastní ruce a lavor s vodou zůstávají krycí. Vizuální kontrola na světlém i tmavém podkladu prošla. Žádný ořez, převzorkování, nová kresba nebo úprava dodané anatomie.

Přesné hashe a kontrolní body jsou v `00_draft/storyplot/P4W2-daniel-03B-background-01/cleanup.json`; navazující registrace a aktivace používá pouze stránkové transformy a transakci s `render.edit.save_page`. Původní vzorkování dodaného vstupu není známé a tiskový cíl 600 efektivních PPI se tímto nepotvrzuje.
