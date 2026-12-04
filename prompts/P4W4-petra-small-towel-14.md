# P4W4 — menší nabízený ručník

2026-11-22. Vestavěný ImageGen; nový neaktivní návrh. Původní Petra 03 zůstává aktivní v původní poloze.

## Přesné zadání

```text
Use case: precise-object-edit.
Úloha: zmenšit pouze příliš dlouhý ručník v samostatné vrstvě Petry pro P4W4. Ponechat Petru přesně na místě, neřešit problém zmenšením celé postavy.

Obraz 1 je EDITOVANÝ PNG P4W4-petra-03.png: transparentní registrované plátno 1293 × 1216 px, Petra zády ke čtenáři vpravo a jeden celý podávaný bílý ručník. Obraz 2 P5W1-daniel-03.png je pouze reference MALÉHO RUČNÍKU a jeho hmotnosti/proporcí vůči člověku: jde o malý ručník k ošetřování, nikoli osušku. Nepřebírej Daniela, jeho pózu, odřeniny nebo části těla do výstupu. Obraz 3 skutečný tent_ink.png určuje pouze techniku pera, nikoli postavy či scénu.

JEDINÁ PODSTATNÁ ZMĚNA: ručník musí být MNOHEM KRATŠÍ, velikostí obyčejný malý ručník přibližně 30 × 50 cm, který pak může být složen jako malý krycí ručník v obrazu 2. Nynější látka padá od horní ruky přibližně y=400 až k y=1040, jako velká osuška. Zkrať volnou visící část výrazně: nový dolní lem přibližně kolem y=720–760 původního plátna, nikoli y=1000. Pod nižší rukou v y~560 zbývá jen krátká volně visící látka přibližně 160–200 px. V horní části zachovej spojení obou současných úchopů a přirozeně prověšený horní lem. Jeden celý bílý neprůhledný obdélný ručník se čitelnými krátkými záhyby a lemem. Volné rohy padají vlastní vahou dolů. Žádná vodorovně vystrčená látka bez opory, žádná další látka, žádný odtržený kus ani nová opora. Celý ručník a oba vlastní úchopy nadále patří Petře.

Petra je dospělá, PŘESNĚ 18 LET. ZACHOVEJ její původní velikost, tvar a polohu na celém plátně: zadní pohled, světlý nízký culík, hlavu, krk, ramena, košili s vyhrnutými rukávy, pásek, ohrnuté kraťasy, stehna a dosavadní ořez nohou. Žádná změna postoje nebo rotace. Obě vlastní holé ruce, paže, lokty a zápěstí zůstávají v původních polohách a velikosti: horní ruka u trupu kolem x=900,y=400; natažená nižší ruka kolem x=735,y=560. Ruce nesbližuj, neposouvej a nepřipojuj k jinému člověku; přizpůsob pouze měkkou látku mezi nimi. Petra ručník stále nabízí a nikdo jiný jej ještě nedrží.

Jen Petra a jeden zkrácený ručník, bez Daniela, cizích prstů, nábytku, stanu, misek nebo nástrojů. Celé původní plátno 1293 × 1216 px, stejné prázdné místo vlevo a registrace vpravo; necentruj, neořezávej, nezoomuj a neotáčej. Skutečně transparentní okolí a všechny mezery, neprůhledné bílé vnitřky těla, oděvu a ručníku. Bez černého/šedého pozadí, závoje, halo, podlahového stínu, papírového tónu, textu a rámu.

Technika pera dle actual tent_ink: živé proměnlivé ruční kontury, vybrané černé stíny, klidná bílá místa a řídká směrová šrafura. Uchovej Petřinu stávající identitu a kresbu; nedělej novou postavu nebo celkový stylový převod. Změň pouze rozměr a nutné záhyby látky.
```

## Nativní výstup a kontrola

Nový neaktivní kandidát `04_objects/petra/foglar/P4W4-petra-04.png`: nativně 1294 × 1216 RGBA, SHA-256 `2b83715b0dfa1262b8f5fbf50aebd550fd5db09e0fcbb92db295bcb7aa08a3ac`. Vestavěný ImageGen; původní výstup `/Users/landrisek/.codex/generated_images/01a204c6-69b3-7251-a035-78e145b562ff/exec-69a93d3b-263c-4356-9b89-a853aa10368b.png` zkopírován byte-for-byte, alpha a celé plátno nezměněné. Drobné generované kontury se mohou lišit.

Petra zůstává ve stejném měřítku a pozici; nativní registrační rozdíl +1 px v x je vyrovnán pouze stránkovým x=918.4761513157895, y=867.8207236842105, scale=0.5896381578947368. Celý ručník, obě holé ruce a kontakty patří stále jednomu Petřinu objektu.

Původní Petra03 zůstává aktivní, nová karta04 je vypnutá. Beze změny dalších oken, scén a frozen snapshotů. Celostránkové revize, vstupní hashe, nativní výstup a kontrola jsou v `00_draft/storyplot/P4W4-petra-small-towel-14/creation.json`. Scénový návrh: `exports/P4W4-petra-small-towel-14/P4W4-candidate.png`. Guard projde i ve staged náhledu; asi509 efektivních PPI, cíl600 a tiskové schválení čekají.
