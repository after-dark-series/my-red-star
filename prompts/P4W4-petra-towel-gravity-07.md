# P4W4 — ručník volně splývá dolů

2026-11-22. Autor: „ten rucnik co drzi Petra se drzi ve vzduchu, ma jen volne klesat dolu“. Opravuje se jen látka v Petřině samostatném PNG. Daniel 04, zdravotnice i kulisy se nemění. Vestavěný ImageGen, transparentní edit. Nový kandidát k prohlédnutí; původní použitá varianta zůstává zachovaná.

## Přesné zadání

```text
Use case: precise-object-edit.
Úloha: lokální oprava fyziky bílé látky v samostatné Petřině vrstvě P4W4.

Obraz 1 je EDITOVANÝ PNG P4W4-petra-02.png, plný canvas 1294 × 1216 px s průhledným okolím. Obraz 2 je sestavené P4W4 pouze jako prostorový kontext, nepřebírej z něj ostatní lidi nebo kulisy. Obraz 3 tent_ink.png určuje jen techniku pera: proměnlivá ruční kontura, vybrané černé stíny, klidné bílé plochy a řídká směrová šrafura.

JEDINÁ ZMĚNA: oprav celý bílý ručník, aby VOLNĚ VISel DOLŮ VLASTNÍ VAHOU z Petřiných dvou skutečných úchopů. Nynější vzdálený levý konec kolem x=480–700,y=510–730 je chybně vodorovně vystrčený a nese se bez opory. Tento vodorovný volný výběžek úplně zruš. Nikdo třetí jeho okraj nedrží.

Petřiny obě holé ruce zůstanou v původní poloze: vyšší úchop u jejího trupu přibližně x=925,y=400, nižší natažená ruka x=760,y=560. Z obou úchopů jde jedna souvislá měkká látka především SVISLE DOLŮ. Mezi rukama má horní lem přirozené mělké prověšení, pod rukama se ručník skládá do volných úzkých podélných záhybů. Volné rohy i dolní lem klesají dolů, žádný roh nemíří vodorovně do prázdna ani vzhůru. Hmota ručníku je soustředěná POD rukama přibližně mezi x=725–950 a směrem k y=850–950, nikoli vlevo od nich. Konkrétní okraj přirozeně odvoď z měkké látky; nepřidávej čáry souřadnic ani diagram. Představ si běžný nepřeložený měkký ručník, který člověk drží jen za dvě místa a jeho zbytek nechá viset. Žádná tuhá plachta, nafouknutý oblouk, drát, tác, vítr, škrobená látka nebo skrytá třetí opora. Jeden ručník se dvěma čitelnými vlastními Petřinými úchopy.

Petra je dospělá PŘESNĚ 18 LET. Zachovej ji beze změny: postava zády ke čtenáři v pravém popředí, světlý nízký culík, košile s ohrnutými rukávy, pásek, ohrnuté kraťasy, obě nohy v původním ořezu, běžné mladé proporce. NEMĚŇ její tělo, polohu, měřítko, otočení, hlavu, ramena, paže, lokty, zápěstí nebo souřadnice rukou. Měň jen tvar a záhyby ručníku a drobné překrytí látky v jeho úchopech. Daniel ručník ještě nedrží; v tomto PNG nesmí být žádná jeho ruka nebo jiná jeho část.

Výstup obsahuje pouze Petru a JEDEN celý opravený bílý ručník. Žádný Daniel, zdravotnice, lavor, houba, stan, židle, lehátko, stín na podlaze nebo jiný předmět. Celé původní plátno 1294 × 1216, naprosto stejná registrace; necentruj, neořezávej, neotáčej ani nezoomuj. Skutečně transparentní okolí a všechny mezery bez šedého závoje, halo a pozadí; vlastní vnitřky Petry a látky plně krycí bílé s černou linkou. Žádná barva papíru, text nebo rám.
```


## Nativní výstup a připravené umístění

Výsledek `04_objects/petra/foglar/P4W4-petra-03.png`: skutečně 1293 × 1216 px (požadováno 1294 × 1216), SHA-256 `633c6153a2eefbb2161f556524c0d4f8f28071d139c0f579b988ffbf6add21a7`. Původní zdroj `/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-f9db7993-967a-4a63-bd67-c5b84c73b985.png`. PNG je zkopírovaný beze změny bytů, alpha, plátna nebo převzorkování.

Vstupy v pořadí volání:
- `04_objects/petra/foglar/P4W4-petra-02.png`, SHA-256 `1b1363e9101ab009991c47c40c01ca7d6903e201997bd8e02cdc0e57c49ebb1c`.
- `exports/P4W4/P4W4-active.png`, SHA-256 `01b7f97f7d936bf2321df9247fe0682119b0d79e0290b2797c52e7aaab792cf2`.
- `04_objects/tent/ink/tent_ink.png`, SHA-256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.

Závazný tent_ink byl nalezen po souběžném přesunu ve složce `04_objects/tent/ink/`; obsah má stejný schválený hash jako původní `04_objects/tent/source/tent_ink.png`. První pokus selhal při načtení neexistující staré cesty před generováním; žádný obraz tímto pokusem nevznikl.

Čtecí porovnání hlavy, zad, kraťasů a nohou našlo registrační posun kandidáta: uniformní měřítko 1.0, x +23, y -2 ve zdrojových pixelech. Následný stránkový transform má x=919.0657894736842, y=867.8207236842105, scale=0.5896381578947368. Původní PNG nebyl kvůli tomu editován. ImageGen mírně mění kontury; nejde o tvrzení pixelové identity.

Nová samostatná karta je neaktivní kandidát k autorské kontrole. Aktivní Petra 02 zůstává do výběru kandidáta. Daniel 04, zdravotnice a pevné kulisy se nemění. Návrh sestavený nad nimi: `exports/P4W4/P4W4-towel-gravity-03.png`. Nový PNG má při tomto měřítku asi 509 efektivních PPI; výrobní cíl 600 a tiskové schválení čekají.
