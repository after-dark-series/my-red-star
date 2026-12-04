# care-waiting-daniel-05B — odstranění bílého pozadí

2026-11-21. Autor výslovně požádal použít Python a Remove Background pro `04_objects/daniel/foglar/care-waiting-daniel-05B.png`. Použit skill `/Users/landrisek/workspace/graphic-novel/.codex/skills/background/SKILL.md` a místní `make background`, bez ImageGenu nebo placeného API. Referenční repozitář byl pouze čtený.

Původní RGB 1024 × 1024 PNG je beze změny bajtů v `exports/sources/04_objects/daniel/foglar/care-waiting-daniel-05B/care-waiting-daniel-05B_original.png`, SHA-256 `a5007310877709411f6a524ba8b72cf04944c5d27aa45b0bbde3a5e4f0dd4c94`.

Python/Pillow oddělil světlé oblasti čtyřsousedným průchodem s inkoustovou bariérou jas ≤ 96. Vnější oblast začíná v (0,0); tři skutečné mezery mají ověřené body (780,565), (661,780), (659,977). Tyto čtyři oblasti obsahují 789929, 6617, 1159 a 7678 pixelů. Bílé vnitřky těla, vlasové odlesky, ruce a slipy jsou chráněné. Pouze při rozhodování masky se v oblasti vlasů (720,80,950,280) použila bariéra rozšířená filtrem 3 × 3; kresba samotná se nefiltrovala. Hranové vyhlazení bylo připravené v pásmu dvou pixelů, celkem 10758 pixelů. Maska se převedla na přesné RGB (0,255,0) a následující příkaz odstranil zelený klíč:

```sh
BACKGROUND_INPUT_IMAGE=exports/sources/04_objects/daniel/foglar/care-waiting-daniel-05B/care-waiting-daniel-05B_key.png \
BACKGROUND_OUTPUT_IMAGE=exports/sources/04_objects/daniel/foglar/care-waiting-daniel-05B/care-waiting-daniel-05B_clean.png \
make background
```

Výstup RGBA 1024 × 1024 px, alpha 0–255: 803303 plně průhledných, 240217 plně krycích a 5056 okrajových pixelů. Průhledné pixely mají RGB (0,0,0). Kontrola chráněných vnitřků proti původnímu vstupu potvrdila přesně stejné RGB a alpha 255. Náhled na šachovnici a tmavé šedé prošel vizuální kontrolou. Žádný ořez ani změna měřítka; dřívější historie vzorkování dodaného vstupu není známá.

Inspektovaný výsledek nahrazuje pouze autorem pojmenovaný PNG. Nemá při odstranění pozadí živé stránkové použití; žádná vrstva stránky, umístění, schválení identity nebo tisku se nepřenáší. Přesné hashe, průhlednost a kontrolní záznam jsou v `00_draft/storyplot/care-waiting-daniel-05B-background-01/cleanup.json`. Příprava, masky a náhled zůstávají v uvedené složce `exports/sources/`.
