# P4W2 — Petra má dvě ruce a nikam neukazuje

2026-11-23. Přímá autorská oprava po společné vrstvě02: jednou vlastní rukou drží tmavé kraťasy, druhou vlastní holou rukou přebírá bílé slipy. Ukazování se ruší. Obě ženy a všechny kontakty zůstávají jeden obyčejný objekt v knihovně nurse. Daniel není součást této opravy.

## Přesný prompt — vestavěný ImageGen

```text
Use case: precise-object-edit.
Edituj PŘÍLOHU1 P4W2-nurse-02.png jako jednu společnou průhlednou vrstvu zdravotnice a Petry. Oprav POUZE Petřiny paže/ruce a jejich úchopy prádla; zachovej dvě celé oblečené ženy, tváře, vlasy, oděvy, velikosti, souřadnice hlav a těl, sed zdravotnice, celý1294x1216 canvas a spodní ořez. Obě ženy jsou dospělé PŘESNĚ18 LET, hladké mladé tváře, jemné mladé rysy, běžné mladé postavy.
AUTORSKÁ OPRAVA: PETRA NIKAM NEUKAZUJE. Odstraň celou starou ukazující pózu na levé straně obrazu, včetně nataženého ukazováku a původního zvednutého předloktí. Nezachovávej ji jako třetí paži. Místo ní veď JEDNU vlastní anatomicky PRAVOU paži z Petřina pravého ramene vlevo v obraze přirozeně dolů: vlastní ohrnutý rukáv, právě jeden loket, souvislé předloktí a jedna HOLÁ pravá ruka přebírající pas bílých slipů od zdravotnice. Přibližně loket kolem x90/y520 a přijímající holá ruka kolem x180/y650; konkrétní prsty a úchop uprav přirozeně pro jasné předání. Žádný prst neukazuje do prostoru a žádná ruka není zvednutá k levému okraji.
Petřina druhá a JEDINÁ DALŠÍ paže je anatomicky LEVÁ z jejího vlastního levého ramene vpravo v obraze: její dosavadní levá holá ruka u vlastního pasu kolem x280/y610 drží VÝHRADNĚ pas jedněch celých prázdných ROZTRHANÝCH TMAVÝCH DANIELOVÝCH KRAŤASŮ. Obě tmavé prázdné potrhané nohavice visí vlastní vahou pod touto levou rukou. Tato levá ruka nesvírá bílé slipy. Žádná třetí Petřina ruka ani paže. Levá drží tmavé kraťasy, pravá přebírá bílé slipy: dvě oddělené čitelné činnosti dvou vlastních HOLÝCH rukou.
Zdravotnice dál vlastní PRAVOU RUKAVICÍ podává JEDNY CELÉ PRÁZDNÉ BÍLÉ SLIPY. Její podávající pravou rukavici a úchop pasu smíš lokálně přizpůsobit, aby byly vedle nové přijímající holé pravé ruky Petry zřetelně dvě různé celé ruce na témže pasu. Prsty a zápěstí musejí souvisle vést do správného vlastního rukávu: žádná cizí plovoucí ruka, žádný přidaný loket. Zdravotnice má stále přesně DVĚ vlastní paže a ruce, obě v rukavicích. Její druhá LEVÁ rukavice zůstává zcela stejná na jejím klíně vpravo dole. Pravá podává, levá leží. Přesně ČTYŘI RUCE CELKEM v celém výstupu: dvě holé Petřiny a dvě rukavice zdravotnice.
Zachovej jedny bílé slipy se dvěma otvory pro nohy a jejich poškozeným pravým bokem a jedny tmavé potrhané kraťasy: dva celistvé rozdílné prázdné kusy prádla. Žádné tělo uvnitř, žádný ručník nebo další kus. Ruce ani oděvy neslévej do nerozlišitelné změti.
Zachovej rozpoznatelné tváře, vlastní culík Petry a drdol zdravotnice, Petřinu neporušenou světlou košili/šortky na jejím těle, dlouhou sukni a pásky, dosavadní natočení hlav, ostatní kontury a původní místa celých figur. Není potřeba měnit výraz ani přidávat děj. Žádné rozdělení postav: obě ženy se všemi čtyřmi vlastními rukama a oběma částmi drženého prádla zůstávají JEDEN OBYČEJNÝ SPOJENÝ OBJEKT.
PŘÍLOHA2 skutečné tent_ink.png je POUZE technika pera: proměnlivé ruční kontury, vybrané černé stíny, klidné neprůhledné bílé oděvy a krátká řídká směrová šrafura. Současnou techniku dál zachovej, žádné celkové překreslení/stylová konverze a žádné kopírování postav/nábytku/papíru předlohy.
Výstup JEDEN RGBA PNG na TÉMŽ PLNÉM1294x1216 plátně a ve stejné registraci; nativní bajty se po návratu nebudou převzorkovávat. Levé dvě třetiny obsahují ženy a pravá třetina je průhledná pro samostatnou budoucí figuru. Skutečné alpha0 okolí a mezery, neprůhledná bílá uvnitř žen/prádla. Bez další osoby, Daniela, nábytku, židle, pozadí, podlahy, stínu na zemi, papíru, šedé záře, šachovnice, písma, bubliny, rámečku či vodotisku. Nezoomuj, nepřesouvej hlavy/trupy a neměň kompozici; oprav jen příčinu přebytečných rukou a zruš ukazování.
```

Vstupy v pořadí:

- `04_objects/nurse/foglar/P4W2-nurse-02.png`
- `04_objects/tent/ink/tent_ink.png`

Původní prompt02 i jeho nativní PNG zůstávají v historii. Nová oprava se uloží samostatně; beze změny vrácených bajtů/alpha, s jednotnými XML transformy a kontrolou výsledných čtyř vlastních rukou.

## Nativní výsledek a kontrola

`04_objects/nurse/foglar/P4W2-nurse-03.png` — nativní1293×1216 RGBA, SHA-256 `a329a51c8b4249f1cce1c741c88855a98214bc898a625cfbfabbefc797786892`. Zkopírováno byte-for-byte z vráceného souboru včetně alpha; žádné procedurální opravy kresby, alpha ani převzorkování. Proti rodiči02 má vrácené plátno o jeden pixel menší šířku; jednotné XML měřítko a původní umístění zůstávají zachované.

Vizuálně ověřeno: Petřina levá holá ruka drží pas tmavých kraťasů, její pravá holá ruka přebírá pas bílých slipů od pravé rukavice zdravotnice. Levá rukavice zdravotnice leží na jejím vlastním klíně. Celkem čtyři vlastní ruce, žádné ukazování. Obě ženy a oba kusy drženého prádla se všemi kontakty zůstávají jeden společný obyčejný objekt. Ostatní kontury mají drobné generované rozdíly; nejde o pixelovou totožnost rodiče.

Nová03 je vypnutý kandidát ve společné návrhové skupině P4W2, odmítnutá02 je oddělená vypnutá historie. Živý plán a katalog uvádějí správné dvě činnosti dvou Petřiných rukou. Původní aktivní prázdné pole a všechny ostatní výřezy zůstávají obrazově stejné. Daniel není součást této lokální opravy. Při původním scale0.5896381578947368 asi509 efektivníchPPI;600PPI a produkční tiskové schválení zůstávají nedokončené.

Plné revize před/po, přesný request, vstupní hashe, nativní záznam a výsledky guard/frame/pixel kontrol: `00_draft/storyplot/P4W2-petra-two-hands-09/creation.json`. Skutečný náhled v původní kulise: `exports/P4W2-petra-two-hands-09/P4W2-women-03.png`.
