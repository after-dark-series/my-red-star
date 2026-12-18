> Židle — aktuální knihovna po purge 2026-12-18: viz [ověřený stav](zidle-canon.md). Schválená předloha a používané kresby jsou zachované; staré nepoužívané varianty byly odstraněny. Historické odkazy níže nejsou pokynem k obnově smazaných PNG.

> Přípravný stolek — aktuální knihovna po purge 2026-12-18: viz [ověřený stav](tabel-canon.md). Staré nepoužívané návrhy převodu stolku byly odstraněny; níže uvedené dřívější srovnání není aktuální čekající schvalovací sada ani pokyn k obnově smazaných PNG.

## Hospoda — návrat k původnímu peru, 2026-12-15

Autor upozornil na drift v P23W3. Pro další nové kresby a opravy hospody přikládat přímo **celý skutečný `04_objects/tent/ink/tent_ink.png`** jako hlavní autoritu techniky, včetně způsobu kresby tváří, vlasů, rukou a oděvu. Malý nefigurální výřez na boardu s novými rekvizitami tuto roli nenahrazuje. Již přešrafovaná kompozice dodává choreografii a geografii, nikoli výtvarný cíl. Současné vlastní A reference dál určují identity. Při kontrole porovnávat proměnlivou linku, výběrové černé stíny a klidné bílé plochy s originálem; pouhá menší hustota téže uhlazené kresby nestačí. Nový P23W3 native02 je zatím návrh OFF BOTH, nikoli globální změna kánonu nebo schválení dalších kreseb. Evidence: `00_draft/archive/P23W3-original-ink-correction-2026-12-15/verification-final.json`.

## Daniel — schválená hlava01, 2026-12-09

Autor vybral přesný [první portrét01](../04_objects/daniel/foglar/daniel-P8face-glasses-tent-ink-head-canon-proposal-native01.png) přiložením shodného PNG a odpovědí „tahle“. Je aktuální autoritou tváře, hlavy, vlasů a hranatých brýlí. Zachovává se právě vybraný účes01; pozdější kompaktnější02 ani celá postava03 nejsou tímto schválené. Tvář vychází z původního vlastního `P8W2-daniel-canon-05-02.png`, kresba ze skutečného `tent/ink/tent_ink.png`; původní historie je zachovaná.

BODY/proporce zůstávají schválený15 a oděv schválený oblečený15. Pro nové kresby používat hlavu01 spolu s nativním [bezhlavým tělesným podkladem15](../04_objects/daniel/foglar/Daniel-approved-head01-old15-HEADLESS-body-native01.png) a potřebným bezhlavým oděvním podkladem. Starší hlava15 již není aktuální tvářovou ani vlasovou autoritou. Přesný native01 je neměnný kánon; bílý LOCAL (`daniel-P8face-glasses-tent-ink-head01-author-approved-white-LOCAL01.png`) byl jeho jednorázový barevný pracovní derivát se stejnou mřížkou a alfou; tento nepoužívaný derivát byl na pokyn autora 2026-12-13 smazán. Původní portrét a skutečné schválení zůstávají zachované ([evidence úklidu](../00_draft/archive/Daniel-foglar-approved-cleanup-2026-12-13/verification-final.json)). Hotové stránky a jejich výběry se touto změnou nepřekreslily. [Schválení a ověření](../00_draft/archive/Daniel-head01-author-approved-2026-12-09/verification-final.json).

## Bílý pracovní základ — globální pravidlo 2026-12-05

Černobílé perokresby se generují s neutrálním inkoustem a bílými vnitřními plochami RGB255. Samostatné objekty zachovávají skutečně průhledné okolí a otvory. Papírovou barvu a texturu přidává pouze jedna společná stránková vrstva po složení; LOCAL kontexty ji nesmějí zapékat. Pokud MODEL vrátí krémový podklad, původní PNG se zachová a skill cleaning vytvoří barevnou LOCAL pracovní variantu podle [společného profilu](ink-white-base-profile.json). V celé skupině platí stejná křivka, native grid, alpha a podpora tmavého inkoustu zůstávají přesné. Stejný zdroj se stejným profilem se nepřevádí opakovaně. Bílý LOCAL je základem i pro další čištění, s výplní255,255,255. Profil je pro tuto rodinu perokreseb; nepřenáší se na fotografie či výslovně barevné obrazy. Historické prompty, MODEL soubory a schválení zůstávají zachované.

Aktuální hlavu a kratší kudrnatý účes Spikea od2026-12-03 určuje [schválený dvoupohledový04](../04_objects/spike/foglar/spike-short-hair-canon-04.png), nativní bezztrátový výřez pouze Spikeových portrétů. [Celý03](../04_objects/spike/foglar/spike-avatar-check-stubble-03.png) zůstává autoritou těla, proporcí a oděvu. Pro novou kresbu přiložit obě reference v těchto rolích; starší objem vlasů03 je nahrazen. Danielův kánon se nemění. [Schválení a rozsah](../00_draft/storyplot/Spike-short-hair-canon-2026-12-03-02/approval02.json).

# Převod kresby podle tent_ink

Aktuální hlavní tvář a BODY Daniela od2026-12-02 určuje přesný [thighs15](../04_objects/daniel/foglar/Daniel14-slightly-fuller-thighs-avatar-proposal15.png). Schválený [oblečený15](../04_objects/daniel/foglar/Daniel-current14-clothed-slightly-fuller-legs-canon-proposal15.png) je aktuální čistý kánon košile/kraťasů a oděvní varianta; pro nové scény dodává oděv bez vlastní alternativní identity. Níže zůstává skutečná historie dřívějších výběrů. [Schválení a úklid](../00_draft/storyplot/Daniel-clothed15-canon-promotion-cleanup-2026-12-02-58/approval-promotion58.json).

Autor 2026-11-21 určil [tent_ink.png](../04_objects/tent/source/tent_ink.png)
jako výtvarný cíl a požádal o postupný převod se schvalováním po vrstvách.
Současné označení `foglar` v adresářích je technický klíč. Neprokazuje shodu
kresby s touto předlohou. Dosavadní tvorbové záznamy a schválení zůstávají
historicky platné ve svém původním rozsahu.

## Co se liší

| Oblast | tent_ink | Současná kresba |
| --- | --- | --- |
| Kontura | Živá linka s proměnlivou silou a drobnou nepravidelností. | Uhlazené souvislé obrysy a velmi pravidelná vnitřní kresba. |
| Stín | Výběrové černé plochy, zejména pod bradou, v záhybech a v překryvech. | Objem často vytváří husté jemné čárky, tečky a měkké šedé přechody. |
| Světlé plochy | Velké klidné plochy kůže, oděvu a plátna. | Textura zaplňuje téměř všechny materiály; zvlášť podlahu, stěny a vlasy. |
| Detail | Několik tahů nese tvar a materiál; výrazná hierarchie. | Drobné tahy soupeří s tvářemi a gesty, kresba působí rytě a místy plasticky. |
| Papír | Teplý papír doprovází černou kresbu. | Teplý podklad sám výtvarnou neshodu neřeší. Má zůstat samostatný. |

Jde o vizuální úsudek porovnáním originálů a přehledů. Plošný filtr, zvýšení
kontrastu nebo přidání zrna nenahradí nové rozhodování o čáře a stínu.
Předloha je závazná pro techniku; nepřenáší její postavy, účesy, činnosti ani
jiné uspořádání nábytku do rozpracované scény.

## Danielova návaznost

2026-11-25 — Také P3W3 má nový [návrh Daniela06 podle skutečného původního P3W5](../04_objects/daniel/foglar/P3W3-daniel-P3W5-06.png). Jediné vestavěné ImageGen volání mělo tři vstupy: aktuální celé soufiguří nurse14 pro pózu/kontakty, původní nativní hlavu P3W5 pro Danielovu identitu a skutečné tent_ink pro pero. Celý vrácený1293×1216RGBA je nezměněný. Dvojice vypnutých XML pohledů používá nového Daniela a přesné původní pixely Petry/zdravotnice/jejich rukou a sdílené boty včetně kontaktu s kotníkem; nově generované ostatní osoby se nepoužívají. Původní společný zdroj zůstává potřebný pro zachování těchto pixelů a aktuálně aktivní do posouzení návrhu. Bubliny, TTF, kulisa, ostatní vrstvy/okna a frozen snapshoty jsou přesné. Samotné přidání návrhu a úklid nemění žádný živý pixel. Na přímé přání byla **smazána nepoužívaná stará úplná kompozice P3W3-02 a její vypnutá karta**, bez PNG archivní kopie. Dřívější samostatné Daniel01/02/05 už byly odstraněné; neobnovují se. Starší kulisa02 je jiná vrstva a zůstává beze změny. Stejná uniformní registrace má~509,45PPI,300minimum splněno;600rezerva a tisk jsou samostatné. Nové kresbě se nepřisuzuje schválení ani globální kanonická autorita. [Porovnání před/po](../exports/P3W3-Daniel-P3W5-2026-11-25-56/P3W3-before-after.png), [přesný prompt](../prompts/P3W3-Daniel-P3W5-06.md), [tvorba56](../00_draft/storyplot/P3W3-Daniel-P3W5-2026-11-25-56/review.md), [úklid](../00_draft/storyplot/P3W3-Daniel-P3W5-2026-11-25-56/cleanup.json).

2026-11-25 — Autor následně výslovně schválil a požádal vyměnit Daniela v P3W2 za zobrazený [celý Daniel07-02](../04_objects/daniel/foglar/P3W2-daniel-07-02.png). **07-02 je nyní aktivní v Layers i Composition**, původní06 zůstává vypnutá historie se zachovaným PNG a dřívějším schválením. Tvář/hlava/účes vycházejí přímo z původního P3W5;06 dodává scénovou pózu. Přesné nativní855×1839RGBA/alpha, schválená uniformní registrace na stejnou levou dlaň a podlahu (~1278,82PPI), klip a pořadí zůstávají. Vlastní pravá ruka je vidět vedle těla a pravá bota je za nezměněným lavorem. Ostatní vrstvy včetně zdravotnice14/Petry/lavoru, bubliny/TTF, ostatní okna a frozen snapshoty jsou přesné; aktivní okno je pixelově shodné s předloženým54 náhledem. Žádný nový ImageGen ani raster úprava, žádný nový globální kánon nebo tiskové schválení. Původní tvorba54 měla dva skutečné vestavěné cally/sedm vstupů; první07 s vadnou registrací zůstává pouze místní QA archiv a nebyl vstupem opraveného07-02. [Schválení a aktivace55](../00_draft/storyplot/P3W2-P3W5-07-02-activation-2026-11-25-55/activation.json), [aktivní náhled](../exports/P3W2-P3W5-07-02-activation-2026-11-25-55/P3W2-active.png), [tvorba54](../00_draft/storyplot/P3W2-daniel-P3W5-07-2026-11-25-54/review.md), [přesná historická zadání](../prompts/P3W2-daniel-P3W5-07.md).

2026-11-25 — Autor ponechal menší kožený váček10 a odstranil ostatní krycí varianty z aktuální sady. Současný referenční kánon má **čtyři podoby**: slipy08, kraťasy08, košili s kraťasy08 a [menší kožený váček10 bez šňůrek](../04_objects/daniel/foglar/daniel-P3W5-leather-pouch-10.png). Desítka je ponechanou referenční kresbou, bez aktivace na stránkách nebo schválení tisku. [Výběr a úklid48](../00_draft/storyplot/daniel-cover-cleanup-purse-2026-11-25-48/review.md).

Pět ostatních současných krycích08 (plátno, plátno s pásky, gáza, samostatná rouška a rouška překrytá gázou) už není v pracovní knihovně ani aktuálním kánonu/konstrukcích. Jejich přesné nativní PNG/alpha jsou pouze v místním archivu exports/sources/daniel-cover-cleanup-48, protože nesou skutečný generační původ10. Původní prompty, provenance i bývalá schválení zůstávají historií. Tři oděvní08 a vybraný10 zůstávají beze změny. Starší historické generace mimo tuto konkrétní rodinu úklid nemění.

[Původní Daniel vpravo v P3W5](../04_objects/daniel/foglar/P3W5-daniel-03.png) je nadále jedinou upstream autoritou tváře, hlavy a účesu. Přesně18letý dospělý. Celá spojená skupina P3W5 zůstává nedotčená, nativní výřez hlavy je pouze generační vstup. Čelní04 ani starší05/06/07 nepřebírají autoritu tváře. Aktuální odvozené reference jsou vedené samostatně od původního zdroje identity.

Autor dále požádal o tvar koženého měšce. První nový požadavek na celé postavě11 byl zablokován při výstupní moderaci generátoru400/sexual; žádný obrázek postavy11 nevznikl. Následně vznikl [samostatný návrh zavřeného měšce jako předmětu](../00_draft/storyplot/daniel-cover-cleanup-purse-2026-11-25-48/proposal/leather-purse-detail-proposal.png): nabíraný horní okraj, měkce zaoblené dno, žádné viditelné šňůrky/pásek/řemínky. Tento návrh není vložený do Danielovy kresby, není kánonem a neznamená schválení další postavy. [Přesné dva prompty a výsledek](../prompts/daniel-P3W5-leather-purse-11.md).

Nový výslovný [pokus49](../00_draft/storyplot/daniel-small-purse-apply-2026-11-25-49/failure.json) přiložil přímo vybranou postavu10, návrh měšce, původní hlavu P3W5 a actual tent_ink. Generátor znovu zablokoval výstup400/sexual, takže postava12 neexistuje. Současné čtyři reference včetně váčku10 a samostatný neaplikovaný návrh měšce zůstávají beze změny. [Přesné zadání12](../prompts/daniel-P3W5-small-leather-purse-12.md).

Autor následně požádal přegenerovat celé P3W1 podle nového kánonu a po zobrazeném návrhu výslovně schválil „ano, vymen“. [Celá kompozice02](../03_composition/foglar/002_003/P3W1-02.png) je nyní aktivní v Layers i Composition. Daniel má tvář/účes podle původníhoP3W5, zatímco rozvrh scény, původní bubliny a přesné schválené umístění zůstávají. Původní kompozice je zachovaná vypnutá historie. Native1870×841RGB/PNG bajty a všechny frozen creation snapshoty jsou přesné, bez nového ImageGenu nebo raster editace. PPI~351,88 splňuje300minimum,600rezerva a tisk jsou stále samostatné. [Schválení a aktivace53](../00_draft/storyplot/P3W1-P3W5-02-activation-2026-11-25-53/activation.json), [aktivní náhled](../exports/P3W1-P3W5-02-activation-2026-11-25-53/P3W1-active.png), [původní tvorbový záznam52](../00_draft/storyplot/P3W1-P3W5-canon-whole-2026-11-25-52/review.md), [přesné zadání](../prompts/P3W1-P3W5-canon-whole-02.md).

Před touto regenerací byl na výslovný pokyn v P3W1 odstraněn samostatný překryv tváře02 i jeho PNG. P3W1 znovu ukazuje původní obličej přímo z nezměněné celé kresby; žádný nový raster nebo ImageGen. Bývalé schválení73 je historie, nikoli pokyn tento odstraněný překryv obnovovat. [Návrat původní tváře50](../00_draft/storyplot/P3W1-original-face-return-2026-11-25-50/change.json), [porovnání](../exports/P3W1-original-face-return-2026-11-25-50/P3W1-face-before-after.png). PůvodníP3W5 zůstává upstream autoritou kánonu; aktuální čtyři reference ani jiná okna tato lokální změna nepřepisuje.

Úpravy referenční sady a pokusy o měšec nezapisují do stránek a neaktivují render vrstvy; výše uvedený návrat původní tváře mění jen P3W1. Souběžné autorské změny P4/P5 a jejich samostatná evidence se zachovávají. Veškeré nativní PNG/alpha jsou byte-exact; žádné montování, převzorkování nebo alpha cleanup. Pro jiné úhly/herectví platí původní P3W5 a konkrétní scéna. Skutečné PPI/cíl600 a tisk se posuzují při konkrétním umístění. Historická schválení46 a tvorba47 zůstávají přesnými tehdejšími záznamy; nejnovější výběr48 určuje aktuální sadu.

## Schválený referenční základ Daniela

2026-11-26 — Původní study01 byl na žádost autora odstraněn z pracovní knihovny včetně osmi zastaralých živých referencí. Následující schválení z21.11 je historické. Jedinou současnou autoritou tváře/hlavy/vlasů je původní P3W5, technika pera vychází ze skutečného tent_ink. Původní tvorbové snapshoty, hashe, ancestry a dřívější schválení zůstaly beze změny; žádný nový PNG archiv nevznikl. [Evidence odstranění](../00_draft/storyplot/daniel-style-study01-remove-2026-11-26-01/cleanup.json).


Autor následně odpověděl „ano, zacni“ (2026-11-21). První zkouška je tím
přijatá jako referenční základ pokračujícího převodu, zejména Danielova
účesu a úspornější kresby. Původní avatar dál dokládá tvář a historickou
identitu. Toto schválení nepřevádí žádnou scénovou vrstvu a nepotvrzuje
automaticky následující kandidáty ani tiskovou připravenost.

Nativní PNG má 1024 × 1536 px a vlastní alpha; je zkopírovaný beze změny
pixelů. Nemá přidělené umístění na stránce ani potvrzených 600 efektivních
PPI. Danielův referenční PNG není aktivní jako scénová vrstva.

První převod společné kulisy je připravený jako
[P2W1-tent-02.png](../04_objects/tent/foglar/P2W1-tent-02.png), podle
[samostatného zadání](../prompts/P2W1-tent-ink-style-02.md).
[Porovnání před/po](../00_draft/storyplot/ink-style-tent-02/comparison-02.jpg)
ukazuje vrstvu zvlášť a v původní sestavě P2W1.

Plátno a podlaha mají méně mikročárek, větší bílé plochy a černé stíny pod
nábytkem. Hlavní kamera a uspořádání se drží původního pohledu. Dílčí obrysy
nábytku a kresba prken se při překreslení mírně změnily. Náhled zachovává původní XML umístění i všechny
ostatní vrstvy. Kontrola rámů prošla. Vrácené nativní rozlišení je 1536 × 1024;
při původním umístění přibližně 428 efektivních PPI, pod cílem 600. Výstup
nebyl zvětšován a není schválený k tisku.

Autor potvrdil: „Ano, pouzij novy stan a pokracuj prevodem zidle do stejneho
stylu.“ (2026-11-21). Schválení zahrnuje předloženou kresbu i drobné změny
obrysů. Nový stan je nyní aktivní v P2W1–P2W4 a P3W2, připravený jako
vypnutá vrstva P4W2. Aktualizovalo se také osm živých scénových referencí
a současný katalog společné kulisy. Všechny transformy, výřezy a viditelnosti
zůstaly stejné. Původní PNG a zmrazené snapshoty jsou zachované; úplné
předchozí revize jsou v `cache/ink-style-chair-02/activation-before/`.
Samostatný blízký podklad P4W1 a celé kompozice nebyly tímto převodem měněné.

Další převod židle řídí [samostatné zadání](../prompts/P2W1-zidle-ink-style-02.md).
První nativní výstup `P2W1-zidle-02.png` má slabý závoj alpha v otvoru pod
opěradlem; zůstává neaktivní historií. Před předložením proběhla cílená oprava
průhlednosti se zachováním nové kresby, polohy a úplného plátna.

Oprava je dokončená jako
[P2W1-zidle-03.png](../04_objects/zidle/foglar/P2W1-zidle-03.png).
[Porovnání židle](../00_draft/storyplot/ink-style-chair-02/comparison-02.jpg)
ukazuje shodný diagnostický výřez obou nativních pláten na šachovnici a dole
stejnou sestavu P2W1 se schváleným stanem. V otvoru pod opěradlem mají tři
kontrolní body alpha přesně 0; otvory u příček a nohou prošly vizuální
kontrolou. Nativní plátno a XML umístění zůstávají stejné. Kandidát má řidší
šrafuru a větší černé stíny v překryvech. Vznikla vestavěným
ImageGenem, bez programové úpravy kresby nebo alpha a bez převzorkování.

Autor následně schválil použití: „Ano, použij novou židli a pokračuj převodem
přípravného stolku do stejného stylu.“ Nová židle je aktivní v P2W1–P2W4
a P3W2, připravená vypnutě v P4W2. Devět živých scénových referencí a současný
katalog vybavení mají nový zdroj. Transformy, výřezy, viditelnost, původní
PNG a zmrazené snapshoty se nezměnily. Úplné předchozí revize jsou v
`cache/ink-style-table-02/activation-before/`.

Přípravný stolek má tři používané stavy: s lavorem a džbánem v P2W1–P2W2,
bez lavoru v P2W3–P2W4 a bez lavoru i džbánu v P3W2 a připraveném P4W2.
[Přesná zadání](../prompts/pripravny-stolek-ink-style-02.md) zachovávají
každý stav zvlášť, včetně jeho vlastního plátna, velikosti a umístění. Nové
stolky nejprve projdou společným porovnáním před samostatným schválením.

Schválené varianty (aktivováno 2026-11-23):

| Stav | Nový PNG | Zkušební okno |
| --- | --- | --- |
| S lavorem a džbánem | [P2W1-pripravny-stolek-03](../04_objects/pripravny-stolek/foglar/P2W1-pripravny-stolek-03.png) | P2W1 |
| Bez lavoru | [P2W3-pripravny-stolek-02](../04_objects/pripravny-stolek/foglar/P2W3-pripravny-stolek-02.png) | P2W3 |
| Bez lavoru a džbánu | [P3W2-pripravny-stolek-04](../04_objects/pripravny-stolek/foglar/P3W2-pripravny-stolek-04.png) | P3W2 |

[Samostatné porovnání](../00_draft/storyplot/ink-style-table-02/comparison-02.jpg)
a [porovnání ve scénách](../00_draft/storyplot/ink-style-table-02/context-02.jpg)
mají původní kresbu vlevo a nový kandidát vpravo. Kompletní varianta P2W1-02
se při prvním převodu posunula a zůstává neaktivní historií; varianta 03 vrací
původní výřez včetně lavoru pokračujícího pod dolní hranu. Lavor zdravotnice
a rekvizity Petry v jejich figurálních objektech se neměnily.

Při přípravě 2026-11-21 zůstaly všechny nové stolky neaktivní. Autor následně
2026-11-23 předloženou rodinu schválil pokynem „Aktivuj“: plná varianta03 je
nyní aktivní v P2W1/P2W2, varianta02 bez lavoru v P2W3/P2W4 a varianta04 bez
obou nádob v P3W2. Původní vrstvy jsou vypnutá historie; umístění, nativní
bajty/alpha, ostatní vrstvy a snapshoty zůstaly stejné.
[Záznam aktivace](../00_draft/storyplot/ink-style-table-activation-2026-11-23/activation.json)
dokládá konkrétní schválení a kontroly; tiskové schválení zůstává samostatné. Nativně mají 1536 × 1024 px,
bez převzorkování nebo programové úpravy alpha. Úplné kandidátní kopie prošly
publikačním guardem a kontrolou rámů. Plná varianta má při původním umístění
přibližně 428 efektivních PPI, dvě těsnější přibližně 612 PPI. Tvorbová evidence
s přesnými zdroji a inventáři je v [creation.json](../00_draft/storyplot/ink-style-table-02/creation.json).

Stránka 4 se během práce souběžně změnila a dostala další revizi P4W2.
Tyto úpravy zůstaly zachované; obnovena byla jen neaktivní kopie pro náhled
stolku. Porovnání stolku používá stránky 2 a 3. Aktuální živá stránka 4 byla
znovu vykreslena a prošla kontrolou rámů i print-check; původní zpráva o
plánovacím textu je historická. Schválení tisku při cíli 600 PPI je samostatné.

Po aktivaci stanu byly vykresleny stránky 2–4. Kontrola rámů prošla u všech
tří, print-check stránek 2 a 3 také. Stránka 4 při první kontrole obsahovala
plánovací text; aktuální stav po souběžných změnách je uveden výše. Kandidátní stránka s novou
židlí prošla publikačním guardem a kontrolou rámů. Její zkoušené umístění má
přibližně 428 efektivních PPI; požadovaných 600 PPI není dosaženo.

## Pořadí postupného převodu

Na další výslovnou žádost je P4W2 rozložené z vybrané kompozice 03 na devět
samostatných objektů. Autor určil každou ze čtyř postav ve vlastní vrstvě;
zde tedy původní spojený inventář nahrazuje výslovná výjimka. Daniel má lavor
s vodou, zdravotnice obě vlastní rukavice a Petra lahvičku, víčko, misku i proud.
Dalších pět objektů tvoří stan s pevným vybavením, vstupní závěs, židle, stolek
se stálými zásobami a přední plachta. Všechny jsou aktivní v Layers; původní
kompozice i hashový snapshot zůstávají.
[Přesná zadání](../prompts/P4W2-decomposition-03.md) a
[záznam s cestami PNG](../00_draft/storyplot/P4W2-decomposition-03/creation.json)
dokládají nativní výstupy a registraci. Extrakce mají drobné rozdíly kontur
a šrafur; cíl 600 efektivních PPI a tiskové schválení zůstávají samostatné.

Autor následně 2026-11-22 požádal odstranit pozadí vlastní varianty
`P4W2-daniel-03B.png` a použít ji v P4W2. Vyčištěný Daniel 03B bez oděvu je
nyní aktivní ve stejné samostatné vrstvě, s vlastním lavorem a vodou. Python
a `make background` zachovaly chráněné RGB plochy kresby přesně; dodaná anatomie
se neupravovala. Původní plátno 1024 × 1024 se nepřevzorkovalo, registraci
zajišťuje jen uniformní měřítko a posun XML. Ostatní vrstvy a zdrojová kompozice
03 zůstávají zachované. [Záznam aktivace](../00_draft/storyplot/P4W2-daniel-03B-background-01/activation.json)
a [postup odstranění pozadí](../prompts/P4W2-daniel-03B-background-01.md) dokládají
zdroj, hash a kontroly. Asi 429 efektivních PPI s neznámou dřívější historií
vzorkování nepotvrzuje splnění tiskového cíle.

Daniel v P4W1 byl po opravě rozsahu odřenin schválený a aktivovaný jako
`04_objects/daniel/foglar/care-waiting-daniel-05.png`. Autor potvrdil
„Aktivuj á starou zahoď“ (2026-11-21). Zachovaná čekající póza a nové čistší
perokresbě nyní odpovídají odřeniny přes celou pravou paži a předloktí,
pravý bok, stehno a koleno. [Porovnání opravy](../00_draft/storyplot/ink-style-daniel-P4W1-05/comparison-05.jpg)
a [záznam aktivace](../00_draft/storyplot/ink-style-daniel-P4W1-05/activation.json)
zachovávají přesné podklady. Nahrazené projektové PNG variant 03 a 04 byly
na žádost autora odstraněny; jejich tvorbová metadata a prompty zůstávají.
Nativní PNG 1294 × 1216 px není převzorkovaný; původní umístění a celý
rozsah vrstvy zachovává XML s kompenzací jednoho pixelu v scaleX. Přibližně
509 efektivních PPI nepředstavuje schválení tisku ani splnění cíle 600 PPI.

Autor následně výslovně požádal vyměnit tuto vrstvu za vlastní vyčištěný
`care-waiting-daniel-05B.png`. V P4W1 je nyní aktivní 05B, s oběma rukama
držícíma bílé slipy u kolen. Nativní čtvercový PNG 1024 × 1024 zůstal beze
změny; XML měřítko a posun srovnávají hlavu a horní část trupu s předchozí
kresbou. Ostatní vrstvy a okna jsou zachované. Varianta 05 zůstává neaktivní
historií. [Záznam výměny](../00_draft/storyplot/care-waiting-daniel-05B-background-01/activation.json)
obsahuje přesný transform a schválený hash. Asi 427 efektivních PPI a neznámá
dřívější historie vzorkování dodaného vstupu nepotvrzují tiskovou připravenost.

Autor následně schválil samostatného `P3W2-daniel-05.png` a aktivaci tří
figurálních vrstev P3W2. Nyní se v pořadí malují samostatný Spike, spojená
Petra se zdravotnicí a všemi vodními/dezinfekčními rekvizitami a nový Daniel.
Původní pixelové výřezy skládaly přesně shodný obraz v nativním rozlišení
i ve stránkovém renderu. Nový Daniel má vlastní krátký účes, civilnější
postavu a úspornou perokresbu; uniformní transformace vrací původní velikost
a polohu. Jeho nativní PNG 1293 × 1216 se neupravoval a při tomto umístění
má asi 605 efektivních PPI. [Záznam aktivace](../00_draft/storyplot/P3W2-python-split-01/activation.json)
obsahuje schválené hashe a transformace. Původní společný `P3W2-daniel-03.png`
zůstává extrakčním zdrojem a referencí P4W2. Schválení nepovoluje další
automatické rozdělování kontaktů nebo nepotvrzuje tisk celé stránky.

1. Posoudit Daniela: jeho podoba, odlišnost od Spikea a míra přiblížení
   kresby k předloze. Schválená zkouška může později sloužit jako společný
   referenční základ; sama neaktivuje žádné scénové vrstvy.
2. Převést společný stan `P2W1-tent.png` jako jediný návrh. Zachovat kameru,
   půdorysné vztahy, lehátko, lavici, lampu, celé plátno a alpha. Porovnat
   kandidáta samostatně a v jednom existujícím okně při původním umístění.
3. Po schválení převádět židli, stolek a přední plachtu samostatně.
   Sdílený zdroj zatím nepřepisovat, aby se náhle nezměnila všechna okna.
4. Převádět postavy v pořadí čtení. V P2W2 a P2W4 zůstanou nezávislé
   objekty nezávislé. V P2W1 a P2W3 zůstanou příslušné spojené sestavy
   a všechny jejich kontakty pohromadě. P3W2 používá výslovně schválené
   tři objekty uvedené výše; Petra se zdravotnicí a rekvizitami zůstává
   jednou sestavou. P4W1 drží své výslovné oddělení Daniela, Petry a zdravotnice.
5. U P3W1, P3W3, P3W4 a P3W5 nejprve respektovat aktuální celé kompozice.
   Pokud se mají převádět po vrstvách, odvodit jejich objekty z hashově
   vázaného původního snapshotu. Neoddělovat automaticky dotýkající se
   postavy nebo ruce od rekvizit a oděvu.

Každý kandidát dostane nový soubor a vlastní tvorbové záznamy. Nejprve náhled
před/po při shodném umístění, potom výslovné autorské schválení konkrétní
verze a teprve poté řízená aktivace v XML. Schválení stylové reference není
schválení všech budoucích převodů. Po aktivaci se vykreslí dotčené stránky
a ověří rámy, kontakty a skutečné rozlišení.

## Rozsah porovnání

[Manifest](../00_draft/storyplot/ink-style-audit-2026-11-21/manifest.json)
obsahuje 30 různých obrazových zdrojů aktivních při vstupním auditu stránek 2–4,
autorem určený stylový cíl a dvě schválené identity. Duplicitní sdílené
vrstvy jsou započtené jednou s výčtem oken. Rámy, podklad papíru, neaktivní
historie a neexistující kresba P4W2 jsou vynechané.

[Strojově čitelné posouzení](../00_draft/storyplot/ink-style-audit-2026-11-21/review.json)
odlišuje kandidáty opravy od vrstev, které zatím vyžadují podrobnější
prohlídku. Každá položka drží přesnou cestu, hash, kategorii a rozsah zjištění.
Tři číslované kontaktní přehledy a pixelové metriky jsou v podadresáři
`measurements`. Metriky závisejí na námětu a zaplnění obrazu; neurčují
správnost stylu ani identity. Standardní auditovací skript byl vyzkoušen,
ale dostupná prostředí neměla současně NumPy a Pillow. Přehledy a základní
jasové histogramy proto vznikly pomocí Pillow, bez PCA a bez číselného
pořadí údajně správných či chybných obrázků.
