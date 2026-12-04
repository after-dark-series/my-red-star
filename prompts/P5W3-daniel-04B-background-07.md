# P5W3 Daniel 04B — místní odstranění zeleného pozadí a aktivace

2026-11-22. Autor požádal: „P5W3-daniel-04B.png odstraň pozadí přes make background a použij ho v P5W3.“ Použit byl místní deterministický `make background`, bez obrazové generace a bez úpravy těla, oděvu nebo kresby. 04B je autorem dodaný soubor; jeho generátor a dřívější vzorkování se neodvozují z názvu ani předchozího odmítnutého pokusu ImageGenu.

Původní RGB PNG 1024 × 1024, SHA-256 `e138abc953f3b409a89318c01afb0513b5a6cc87d2df3b1c2eede693a552e5f5`, je beze změny v `exports/sources/04_objects/daniel/foglar/P5W3-daniel-04B/P5W3-daniel-04B_original.png`. Pracovní zelený vstup a výsledky zůstávají v téže složce.

```sh
BACKGROUND_INPUT_IMAGE=exports/sources/04_objects/daniel/foglar/P5W3-daniel-04B/P5W3-daniel-04B_key.png \
BACKGROUND_OUTPUT_IMAGE=exports/sources/04_objects/daniel/foglar/P5W3-daniel-04B/P5W3-daniel-04B_clean.png \
make background
```

Dodaná zelená nebyla přesně jednolitá; nástroj naměřil klíč RGB `(15,217,23)` a odstranil jej standardním měkkým klíčováním. Po prvním průchodu zůstalo 10 izolovaných slabých alpha pixelů v prokazatelně zeleném okolí nejméně dva pixely od všech nezelených pixelů. Jen těchto deset bodů pracovního RGB klíče bylo sjednoceno na nominální `(0,255,0)` a `make background` spuštěn znovu. Souřadnice a přesné pravidlo jsou v `00_draft/storyplot/P5W3-daniel-04B-background-07/key-preparation.json`. Původní RGB a první výstup zůstávají zachované. Kresba se nefiltrovala, neořezávala ani nepřevzorkovala.

Výsledný RGBA má stejné plátno 1024 × 1024, SHA-256 `78b004fd6ae5ae081eca775362c96868f66cd56ef5700bb02e502a9e4b0ae2d5`, alpha 0–255: 771548 plně průhledných, 272466 plně krycích a 4562 okrajových pixelů. Všech 272112 ověřených chráněných popředových pixelů má přesně stejné RGB jako dodaná kresba a alpha 255. Průhledné pixely mají RGB `(0,0,0)`, vzdálené zelené okolí nemá žádné alpha zbytky. Kontrola na tmavém podkladu a v sestaveném P5W3 prošla.

Čistý PNG nahrazuje autorem pojmenovaný `04_objects/daniel/foglar/P5W3-daniel-04B.png` pod stejným stabilním ID. Je aktivní ve stejné `P5W3-extracted-daniel` vrstvě a živé scénové referenci. Původní 04 zůstává vypnutá historie. Obě vlastní ruce, celá košile s úchopem u hrudi a stávající zakrytí intimní oblasti zůstávají podle dodaného obrázku; nic se nepřekreslovalo. Ostatní postavy, spojená zdravotnice se stolkem, kulisy, jejich transformy, repliky a zmrazené historické snapshoty se nemění.

Odlišné čtvercové plátno je registrované pouze uniformním XML scale/translation, zarovnáním horní a spodní meze viditelné postavy a středu jejího obrysu. Zdrojový PNG ani jeho alpha se při umístění nemění. Technický ořez a pořadí vrstvy zůstávají. Horní odhad z aktuálního rastru je přibližně 417 efektivních PPI; dřívější zdrojové převzorkování je neznámé. Cíl 600 PPI a produkční tiskové schválení zůstávají otevřené.

Přesné vstupy, hashe, kontroly, registrace, celá předchozí revize stránky a guarded aktivace: `00_draft/storyplot/P5W3-daniel-04B-background-07/`. Aktivní náhled: `exports/P5W3-daniel-04B-background-07/P5W3-active-04B.png`.
