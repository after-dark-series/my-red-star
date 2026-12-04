# P5W2 Daniel 07B — odstranění pozadí a výměna aktivní vrstvy

2026-11-22. Autor požádal: „P5W2-daniel-07B.png odstran pozadi a vymen ho na P5W2“. Jediným obrazovým vstupem je autorem dodaný soubor; jde o odstranění pozadí, ne nové kreslení nebo úpravu těl. Celá trojice Daniel, Spike a Petra včetně všech jejich rukou, košile a ručníku zůstává jedním obyčejným objektem v Danielově knihovně. Původní RGB plátno 1024 × 1024 se uchovává v `exports/sources/04_objects/daniel/foglar/P5W2-daniel-07B/P5W2-daniel-07B_original.png`.

## Přesný prompt vestavěného ImageGenu

```text
Použití: background-extraction. Odstraň POUZE bílé pozadí z prvního přiloženého obrázku P5W2-daniel-07B.png a vrať původní SPOJENOU TROJICI jako JEDEN PNG se skutečnou alpha průhledností. Daniel, Spike a Petra jsou dospělí PŘESNĚ 18 LET. Jde o nesexualizovaný okamžik pomoci po ošetření. Pouze vyjmi již existující hotovou kresbu, nevytvářej nový výjev a neupravuj těla, pózy nebo oděvy.

Zachovej CELÉ PŮVODNÍ ČTVERCOVÉ PLÁTNO 1024 × 1024 a přesné polohy, měřítko i ořez všech postav; nepřecentruj a nezvětšuj je. Nativní velikost má být 1024 × 1024. Zachovej všechny původní černé čáry, šrafy, tváře, výrazy, vlastní účesy, odřeniny a současný stav těl přesně podle vstupu. Žádná změna anatomie, oblečení ani nová zakrývající látka.

Všechny TŘI postavy patří do stejné vrstvy: Petra vlevo se všemi vlastními holými rukama a celým jedním visícím ručníkem, Spike vzadu se všemi vlastními rukama, dvěma úplnými nohami a dvěma botami, a sedící Daniel vpravo se všemi vlastními končetinami. Danielova vlastní PRAVÁ ruka stále podává ručník Petře; vlastní LEVÁ dlaň stále spočívá na jeho vlastním PRAVÉM stehně, s předloktím přes klín. Danielův studlivý výraz a pohled k Petře se nemění. Spike svými dvěma vlastními rukami drží jednu otevřenou košili kolem Danielových ramen. Ponech CELÝ ručník, CELÝ obvod košile, její cípy a prázdné rukávy, všechny prsty a úplné vzájemné úchopy. Nerozděluj trojici na jednotlivce, nic z nich neodstraň a nikomu nepřidávej končetiny.

PRŮHLEDNÉ je pouze skutečné okolí mimo společné siluety a skutečné prázdné mezery: mezi nohami a botami, mezi lokty/pažemi a těly, pod úchopy, kolem ručníku, v mezerách mezi jednotlivými postavami a v prostorách pod košilí mimo tělo. BÍLÉ VNITŘKY TĚL, VLASOVÉ ODLESKY, KOŠILE, KRAŤASY, BOTY A RUČNÍK ZŮSTÁVAJÍ NEPRŮHLEDNÉ. Nedělej průhlednou pokožku nebo bílou látku a neztrácej jemné okrajové tahy. Veškerý inkoust ponech černý, nezvyšuj kontrast a nepřeváděj styl.

Opravdová alpha průhlednost okolí; žádná bílá nebo šedá obdélníková plocha, závoj, nakreslená šachovnice, zelené klíčovací pozadí, barevný tón, text, rámeček, bubliny, podpis ani vodoznak. Nepřidávej zdravotnici, nábytek, lehátko, podlahu nebo jinou kulisu. Vrať jen tutéž spojenou kresbu na původním celém plátně s odstraněným pozadím.
```

## Skutečně použitý místní postup

Vestavěný ImageGen vrátil `moderation_blocked` v kontrole výstupu, žádnou novou kresbu nevytvořil. Autor následně výslovně zvolil „Ano, použij místní Remove Background“. Použit místní `make background` podle read-only skillu `/Users/landrisek/workspace/graphic-novel/.codex/skills/background/SKILL.md`; do referenčního repozitáře se nezapisovalo.

Pillow připravil světlé čtyřsousedné oblasti s inkoustovou bariérou jas ≤ 96. Odstraněné oblasti: vnější okolí z bodu (0,0), trojúhelníková skutečná mezera pod Spikeovou paží (535,300) a skutečná mezera mezi Petřinými pažemi (220,542). Počty 668687, 2821 a 994 pixelů. Jen pro průchod masky se v oblastech vlasů použila bariéra rozšířená 3 × 3; kresba se nefiltrovala. Dvoupixelový měkký okraj obsahuje 4331 pixelů. Zbytek byl připraven na zelený klíč a zpracován:

```sh
BACKGROUND_INPUT_IMAGE=exports/sources/04_objects/daniel/foglar/P5W2-daniel-07B/P5W2-daniel-07B_key.png \
BACKGROUND_OUTPUT_IMAGE=exports/sources/04_objects/daniel/foglar/P5W2-daniel-07B/P5W2-daniel-07B_clean.png \
make background
```

Výstup RGBA 1024 × 1024 má SHA-256 `bf704105fb685d548980fa09653f88f81e2d33f677098b92f259cda1fdf002f1`, alpha 0–255: 668171 průhledných, 376074 plně krycích a 4331 okrajových pixelů. VŠECH 376074 chráněných popředových RGB pixelů je přesně shodných s dodaným vstupem a mají alpha 255. Průhledné pixely mají RGB (0,0,0). Kontrola na tmavém podkladu i šachovnici prošla. Žádný ořez, převzorkování nebo retuš dodaného těla/kresby. Původní RGB a přesné masky zůstávají v `exports/sources/04_objects/daniel/foglar/P5W2-daniel-07B/`.

## Použití v P5W2

Čistý PNG nahradil autorem pojmenovaný soubor pod stejným stabilním názvem a je aktivní ve stejné `P5W2-extracted-daniel` vrstvě i scénové referenci. Celá trojice Daniel–Spike–Petra, košile, ručník a všechny vlastní ruce/kontakty zůstávají v jednom obyčejném Daniel objektu. Danielova vlastní levá dlaň zůstává na pravém stehně, pravá ruka vrací ručník Petře. Vlastní stav dodaného těla nebyl upravován. Původní 06 je vypnutá historie, 07 zůstává vypnutý kandidát. Současný spojený nurse/table, ostatní kulisy, okna a frozen snapshoty se nezměnily.

Registrace je výhradně uniformní XML scale/translation na plátně stránky; nativní 1024 × 1024 a alpha jsou dál beze změny. Horní odhad z aktuálního pixelového rastru je přibližně 435 efektivních PPI; dřívější zdrojové převzorkování není známé. Cíl 600 PPI a produkční tiskové schválení zůstávají otevřené. Guard, pokrytí rámu, pracovní sampling a shoda všech pixelů mimo P5W2 prošly. Podrobná evidence: `00_draft/storyplot/P5W2-daniel-07B-background-09/`. Aktivní náhled: `exports/P5W2-daniel-07B-background-09/P5W2-active-07B.png`.
