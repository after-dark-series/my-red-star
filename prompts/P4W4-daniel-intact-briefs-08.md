# P4W4 — Daniel v nepoškozených bílých slipech

2026-11-22. Autor požádal o verzi Daniela v nepoškozených slipech pro nynější P4W4. Opravuje se pouze roztřepené prádlo; poraněná kůže, identita, póza, lavor a chodidla zůstávají. Vestavěný ImageGen. Samostatný kandidát, bez automatické aktivace.

## Přesné zadání

```text
Use case: precise-object-edit.
Úloha: jedna lokální oprava oblečení v registrované samostatné vrstvě Daniela pro P4W4.

Obraz 1 je EDITOVANÝ transparentní PNG P4W4-daniel-04.png, celé nativní plátno 1294 × 1216 px. Obraz 2 tent_ink.png určuje jen techniku pera: proměnlivé ruční kontury, selektivní černé stíny, bílé plochy a řídké směrové šrafy.

JEDINÁ ZMĚNA: Daniel má nyní CELÉ, NEPOŠKOZENÉ, NEPRŮHLEDNÉ BÍLÉ SLIPY. Zacel všechny roztřepené trhliny a chybějící proužky látky na jeho anatomicky pravém boku, vlevo v obrázku, zhruba x=690–785,y=535–615. Na tomto místě mají být plynulé bílé boční díly téhož spodního prádla, se souvislým vnějším lemem a normálními drobnými záhyby podle tvaru těla. Žádné potrhané okraje, zubaté černé otvory, díry nebo odkrytá kůže skrze bok slipů. Ponech původní tvar obyčejných slipů, jejich pas, přední krycí díl, rozkrok a vykrojení nohavic; nevytvářej kraťasy nebo boxerky, neposouvej pas ani lem. Oprava je jen na TEXTILU.

Odřeniny na KŮŽI NEOPRAVUJ ANI NEMAŽ. Stejné povrchové nekrvavé oděrky zůstávají na pravém rameni, paži, předloktí, pravém boku nad pasem, pravém stehně a koleni a níže na noze. Nevkládej nové zranění ani obvaz.

Daniel je dospělý PŘESNĚ 18 LET. Úplně zachovej jeho nynější hladkou mladou tvář, krátké rozcuchané tmavé vlasy, hlavu zvednutou a oči dopředu, proporce, přirozeně rovný trup s navazující pánví, obě paže a ruce. Pravá ruka je prázdná, volně vedle stehna; levá podpůrná dlaň napravo v obraze zůstává ve své původní poloze pro oporu o lehátko. Daniel nemá žádný ručník. Neměň postoj, těžiště ani anatomii.

Zachovej doslova stejnou velikost a souřadnice celé postavy, velkého původního lavoru, jeho lemu, vody a obou bosých chodidel. Celé plátno 1294 × 1216 px, skutečná alpha kolem celé vlastní siluety a v mezerách. Žádné centrování, posun, změna měřítka, zoom, otočení nebo ořez. Opravuj jen malý úsek prádla. Vlastní vnitřky zůstanou plně krycí bílé s původní černou linkou, okolí alpha=0 bez halo nebo šedého závoje. Nekresli žádnou jinou osobu, ručník, zdravotnici, Petru, houbu, židli, lehátko, stan, pozadí, text, podpis nebo rám.
```


## Nativní výstup a registrace

Uloženo `04_objects/daniel/foglar/P4W4-daniel-05.png`: 1293 × 1216 px, SHA-256 `a288fefee883c82aa1f71d631f532e1d98b6e5ac211703b363043871cb7fb726`. Původní výstup `/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-0a828ea5-103f-4d1f-bb52-966cb3229e86.png`. Nativní byty, celé plátno a alpha jsou zachované; žádný ořez ani převzorkování.

Vstupy v pořadí volání:
- `04_objects/daniel/foglar/P4W4-daniel-04.png`, SHA-256 `48dac3d4325f13f41ee82823c9f029a037bf909da5e7afffc1e94c3750b8c6e8`.
- `04_objects/tent/ink/tent_ink.png`, SHA-256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.

Čtecí porovnání nepozměněných oblastí navrhlo uniformní registraci {'scale': 1.0, 'tx': 6, 'ty': -2, 'score': 47.070399833661554, 'rois': [(750, 30, 925, 240), (750, 275, 915, 480), (655, 780, 755, 970), (620, 1060, 960, 1190)]}. Umístění v XML: x=909.0419407894736, y=867.8207236842105, scale=0.5896381578947368. ImageGen lehce překresluje kontury; nejde o tvrzení pixelové identity.

Kandidát je připraven jako samostatná vypnutá karta pro P4W4. Živý Daniel 04, Petra 03 s volně visícím ručníkem, zdravotnice a kulisy se nemění. Návrh v kontextu: `exports/P4W4/P4W4-intact-briefs-05.png`. Přibližně 509 efektivních PPI; cíl 600 a tiskové schválení zůstávají otevřené.
