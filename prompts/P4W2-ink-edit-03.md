# P4W2 — oprava 03: pohled Spikea, dezinfekce a slipy

2026-11-21. Autor výslovně povolil dočasné použití P4W2-02.png v živém náhledu a určil další úpravy: Spike má mluvit s Petrou, Petra dosud nemá rukavice a má spíše připravovat dezinfekci. Také upozornil, že žádná hotová verze bez oděvu nevznikla, a připomněl slipy. Revize proto vrací původní bílé slipy. Staré soubory a jejich přesné tvorbové snapshoty se nepřepisují. Vestavěný ImageGen; nový kandidát ke kontrole, nikoli automatické schválení dalších změn.

## Přesné zadání

```text
Use case: precise-object-edit.
Vytvoř opravenou variantu existujícího P4W2. OBRAZ 1 je editovaný panel P4W2-02.png, celé plátno 1294 × 1216 px, závazná kamera, geometrie, rozmístění a kresba. OBRAZ 2 tent_ink.png je závazná předloha techniky perokresby. OBRAZ 3 P4W2-avatar-inputs-01.png je přehled identit: Daniel vlevo nahoře, Petra vpravo nahoře, Spike vlevo dole, zdravotnice vpravo dole. Nepřenášej popisky nebo rozložení přehledu. Všem čtyřem dospělým postavám je PŘESNĚ 18 LET; hladké mladé dospělé tváře, jemné rysy, běžné mladé postavy.

Uprav pouze tyto tři věci:

1. SPIKE JEDNOZNAČNĚ MLUVÍ S PETROU V PRAVÉM POPŘEDÍ. Nyní jeho příliš zdvižený pohled míří ke zdravotnici. Spike zůstává sedět přesně na původní lavici vlevo vzadu, ve stejném místě a měřítku, s oběma botami na původní podlaze. Jeho HLAVU natoč o něco VÍCE K DIVÁKOVI a sklop bradu, aby oba oči a pootočená tvář jednoznačně mířily ŠIKMO DOPRAVA DOLŮ do blízkého pravého popředí na PETRU. Nezvedá oči ke zdravotnici ani k Danielovi. Cíl jeho pohledu je Petřina tvář přibližně x=1050,y=635 v plátně 1294×1216; zdravotnice je zcela jiný cíl výše kolem x=1100,y=250. U Spikea ukaž čitelné zornice nasměrované na Petru a lehce pootevřená ústa při klidné řeči. Mírně pootoč i ramena k Petře. Jeho konverzační ruku trochu sniž a otevřenou dlaní obrať k Petře u předního stolku, ne nahoru ke zdravotnici. Druhá ruka dál u kolena. Zachovej jeho vlastní husté tmavé kudrny, výraznější obočí, štíhlou postavu, košili, kraťasy se šňůrkou a boty. Petra jeho pohled opětuje; mezi nimi má být jasná prostorová konverzační osa.

2. PETRA MÁ HOLÉ RUCE A PŘIPRAVUJE DEZINFEKCI. Zůstává ve stejném pravém popředí za původním přípravným stolkem, stejně velká, se stejnou tváří, světlým nízkým culíkem a košilí. Hlavu a oči dál obrací ke Spikeovi vlevo vzadu a klidně s ním hovoří. ODSTRAŇ Z OBOU JEJÍCH RUKOU RUKAVICE včetně těsných rukavicových lemů na zápěstí. Ruce a zápěstí jsou normální holá kůže; vyhrnuté rukávy košile zůstávají. Zdravotnici rukavice naopak ZACHOVEJ.
Petra nyní nerozkládá gázu. Její dvě holé ruce připravují dezinfekci nad skutečnou pracovní deskou: levou rukou přidržuje jednu malou mělkou bílou dezinfekční mističku, která stabilně stojí na stolku; pravou rukou naklání jednu malou odšroubovanou lahvičku a lije z ní krátký tenký proud dezinfekce DOVNITŘ mističky. Uprav přirozeně jen její předloktí, zápěstí a úchopy k této nové práci; ramena, trup a místo u stolu zachovej. Miska má rozměr zhruba dlaně a je zcela jiná než velký lavor u Danielových nohou. Jediné malé víčko leží vedle mističky na skutečné desce.
Použij jedinou původní malou lahvičku ze stolku, nyní ji má Petra v pravé ruce; původní stojící kopie lahvičky u pravého okraje stolku proto zmizí. Nevytvářej dvě lahvičky. Velký rozprostřený obdélník gázy pod jejíma rukama odstraň; původní svinuté obvazy, složené čisté látky a kufřík na stolku zůstávají. Žádná sterilní gáza v holých rukou a žádné nové rukavice Petře. Dvě úplné vlastní anatomicky správné paže, pět prstů podle viditelnosti, jasné úchopy lahvičky a mističky a krátký proud. Bez druhé fáze pohybu nebo druhé Petry.

3. DANIEL MÁ ZPĚT PŮVODNÍ BÍLÉ SLIPY. Nahraď pouze jeho současnou krátkou osušku a uzel původními neprůhlednými bílými SLIPY v pase podle Daniela vlevo nahoře v obrazu 3. Jde o slipový střih s odhalenými stehny, nikoli trenýrky, kraťasy nebo ručník. Zachovej jejich původní potrhanou anatomicky pravou boční část; přední a zadní část zůstávají neprůhledně krycí a slipy bezpečně na místě při kroku. Daniel je oblečený ve slipech. Zachovej úplně přesně jeho současnou pózu: zdravá levá bosá noha už zatížená uvnitř lavoru s vodou, pravé poraněné koleno lehce pokrčené a pravé bosé chodidlo nad okrajem při vstupu. Stejný jeden pupík, krátké rozcuchané tmavé vlasy s volnou ofinou, běžná mladá mírně měkčí postava a pravostranné povrchové odřeniny. Žádné jiné změny jeho těla, hlavy, rukou nebo nohou.

ZDRAVOTNICE a všechny její kontakty zůstávají beze změny: stojí vpravo od Daniela v obraze na jeho zdravé levé straně, jednou rukavicí jej jistí za levé nadloktí a druhou za levé předloktí u lokte, sleduje jeho krok. Dvě vlastní anatomicky správné paže. Stejný tmavý drdol, košile, dlouhá sukně a boty. Její obě rukavice zůstávají nasazené. Žádné přidané ruce.

Zachovej CELÝ PŮVODNÍ OBRAZ, jeho výřez, měřítka a souřadnice. Stan, zavřený levý závěs, petrolejka, lavice, truhla s dekami, úzké lehátko vpravo, prázdná židle uprostřed, celý přípravný stůl a přední plachta se nepohnou ani nepřestaví. Jen výše určená malá lahvička změní polohu do Petřiny ruky a velká rozložená gáza je pryč. Lavor, voda, Danielův krok, zdravotničiny oba úchopy, zorné pole a zbývající vybavení jsou zamčené. Všechny čtyři postavy zůstanou v obraze. Nerozděluj spojené postavy nebo kontaktní rekvizity do více výstupů.

Styl OBRAZU 2: živé ručně proměnlivé kontury, výběrové černé stínové tvary, velké klidné bílé plochy a řídká směrová šrafura. Zachovej současnou úspornou černobílou kresbu; nevracej hustou mikrošrafuru nebo měkkou šedou modelaci. Bílá neprůhledná kresba a podklad bez žlutého papíru, zářivých lemů nebo viněty. Teplý papír se přidává zvlášť při renderu stránky.

Výstup je jeden úplný obdélníkový panel se stejným celým plátnem a registrací. Bez bublin, slov, popisků, štítků na lahvičce, panelového rámečku, podpisu nebo dalšího pohledu. Zachovej skutečné vrácené nativní pixely; bez interpolace. Původní návrh 02 musí zůstat zachovaný jako aktivní pracovní historie, tato oprava bude samostatná varianta 03.
```

## Nativní výstup a ověření

```json
{
  "image": "03_composition/foglar/004_005/P4W2-03.png",
  "original_source_image": "/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-1dbec497-9ed3-4480-8b25-c150fcd04e51.png",
  "sha256": "73e31b79a306670835408cd772999125d0a84084ac3aadb97c9a17d68c47a5f5",
  "native_size": [
    1293,
    1216
  ],
  "mode": "RGB",
  "inputs": [
    {
      "input_order": 1,
      "image": "03_composition/foglar/004_005/P4W2-02.png",
      "sha256": "0de650632d35345f3ca6d6100f3931fe5a6c4f48d49f2106ed92f865470336f2"
    },
    {
      "input_order": 2,
      "image": "04_objects/tent/source/tent_ink.png",
      "sha256": "5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8"
    },
    {
      "input_order": 3,
      "image": "00_draft/storyplot/P4W2-avatar-inputs-01.png",
      "sha256": "24d8834424bdd3d2f3c9bd85d011b7a8beec130f99db21bca2c316716cedf067"
    }
  ],
  "sampling": "Native returned PNG copied byte-for-byte; no cropping, interpolation or retouching. Approx. 512 effective PPI at A5 placement; 600 PPI production target pending.",
  "review": "Spike now directs lowered gaze and conversational palm toward foreground Petra. Petra has bare hands, pours one disinfectant bottle into a small dish on the table, original standing bottle and gauze removed. Daniel wears original opaque white briefs; nurse support contacts and scene geometry retained. Candidate awaiting review; temporary version 02 stays active."
}
```

Upřesnění historie: žádný hotový obraz P4W2 bez oděvu nevznikl. Předchozí tvrzení označovalo neúspěšné zadání; nedokládalo existenci takové obrazové verze ani autorovo schválení. Verze 02 s osuškou je na aktuální výslovnou žádost dočasně použitá v náhledu. Tato nová varianta vrací původní bílé slipy. Staré přesné prompty a snapshoty zůstávají jako historie beze změny.
