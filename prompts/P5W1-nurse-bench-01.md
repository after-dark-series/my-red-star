# P5W1 — zdravotnice, Petra a Spike bez Daniela

2026-11-22. Vestavěný ImageGen; nový pracovní kandidát bez automatické aktivace nebo schválení tisku. Původní nativní soubory a zdroje se zachovávají.

```text
Use case: compositing.
Vytvoř SAMOSTATNÝ TRANSPARENTNÍ OBJEKT NURSE pro P5W1, plné široké plátno 1866 × 843 a přesně registrované souřadnice podle obrazu 1. Je to nová vrstva postav, nikoli nová celá kompozice.

Obraz 1 je PŘESNÝ REGISTRAČNÍ PODKLAD: prázdný původní stan a na něm už správně položený samostatný Daniel. Jeho tělo zůstane později beze změny v jiné vrstvě, proto z obrazu 1 nezkopíruj žádný jeho pixel, obrys, ruku, slipy nebo nohu. Stejně tak nekresli žádný nábytek ani stan. Jen podle něj umísti tři chybějící postavy a jejich vlastní kontaktní rekvizity. Obraz 2 je dřívější celá scéna: určuje identity a původní polohy Spikea a Petry na lavici vlevo a přední polohu zdravotnice, NIKOLI staré zkroucené tělo Daniela. Obraz 3 je vlastní avatar zdravotnice pro podobu a oděv. Obraz 4 skutečný tent_ink určuje jen techniku živé perokresby s řídkými směrovými šrafami, bílými plochami a výběrovou černou.

VŠICHNI VIDITELNÍ LIDÉ jsou dospělí PŘESNĚ 18 LET, hladké mladé tváře a běžné postavy.

ZDRAVOTNICE stojí u bližší dlouhé hrany lehátka PŘED Danielem, tříčtvrtečně ZÁDY KE ČTENÁŘI, tělo v pravé polovině plátna. Přibližně stejná výška a poloha jako v obraze 2: drdol kolem (1440,120), ramena kolem (1390,270), pás přibližně (1330,390), dvě vlastní obuté nohy přibližně (1230,785) a (1330,785). Zachovej její souvislou košili, opasek, dlouhou sukni, dvě nohy a dvě nízké boty; její sukně bude před matrací. Neposouvej ji za Daniela nebo lehátko.

Dvě její úplné vlastní paže, dvě rukavice, žádná cizí ruka. PRAVÁ rukavice drží jedinou malou kovovou PINZETU, jejíž dva jemné hroty se dotýkají povrchové odřeniny Danielova horního pravého boku V OBRAZE 1, přibližně kolem (1500,365), pod dolními žebry a nad kyčlí. Ruka s pinzetou je vlevo od toho místa a nástroj míří ke skutečné odřenině. LEVÁ rukavice lehce jistí zespodu přirozenou vnitřní stranu Danielovy pravé horní paže poblíž lokte, přibližně (1510,290). Zachovej stávající novou polohu jeho paže z obrazu 1: on má pravé předloktí před hrudí a zdravé levé předloktí na matraci. Obě rukavice zůstanou na kontaktních souřadnicích, ale NEKRESLI žádnou Danielovu paži nebo kůži pod nimi. Nejde o otevřenou ránu nebo vpich, jen klidné čištění drobné povrchové nečistoty.

MALÝ BÍLÝ RUČNÍK z předchozí scény je součástí této vrstvy: přirozeně spočívá přes oděvem krytý rozkrok a spodní levé horní stehno Daniela v obraze 1, přibližně x=1320–1460,y=385–510. Je to jeden drobný měkký ručník s volně klesajícím lemem, ne velká plachta. Vršek látky zakrývá samotný rozkrok a oba volné konce splývají po horní části spodního stehna a mírně přes bližší okraj matrace. Ručník se nevznáší bez opory. Pod ním už později budou samostatné celé bílé slipy Daniela; jeho prádlo, nohy ani jakýkoli jiný kus těla do této vrstvy nepatří.

SPIKE a PETRA sedí v LEVÉ části plátna přesně na původní lavičce podle obrazu 1 a stejně velcí jako v obraze 2. Jsou natočeni k sobě, dívají se na sebe a v klidu si povídají s malými přirozenými gesty. Spike vlevo má vlastní husté tmavé kudrny, světlou košili s ohrnutými rukávy, kraťasy se šňůrkou a plátěné boty. Petra vedle něj vpravo má světlý nízký culík, košili s ohrnutými rukávy, opasek, ohrnuté kraťasy a plátěné boty. Její ruce jsou holé. Sedící pánve a boty nech na původních místech vůči lavičce: hlavy kolem y=245–300, sed kolem y=520–570 a chodidla na podlaze y=730–785. Celé oba vlastní páry končetin, obě postavy se budou později pokládat přes nezměněnou skutečnou lavici. Lavice a jejich stíny na ní do PNG NEPATŘÍ.

Výstup obsahuje JEN TYTO TŘI LIDI, jejich vlastní paže/ruce/oděv/boty, malý ručník a jednu pinzetu. ŽÁDNÝ DANIEL, žádná část jeho těla nebo vlasů; žádný stan, polštář, matrace, lehátko, podlaha, lavice, židle, stolek, miska, lavor, lampa nebo stíny nábytku. Celý canvas 1866 × 843, žádné centrování, ořez, zoom nebo změna velikosti proti registraci. Opravdová alpha=0 v celém okolí a ve všech cizích místech, vlastní bílé plochy plně krycí a černá perokresba čistá, bez šedého či černého obdélníku, závoje nebo halo. Žádný text, bubliny, rám nebo tón papíru.
```

## Native output record

```json
{
  "mode": "built-in-imagegen",
  "image": "04_objects/nurse/foglar/P5W1-nurse.png",
  "sha256": "b20beea2d3367264bb956b2860ecc3472ff7283fe26020882d72ee6fe8961e1b",
  "native_size": [
    1866,
    843
  ],
  "original_source_image": "/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-8047c813-6a63-42a3-bb8e-709a28e6b7db.png",
  "transparent_background": true,
  "attached_images_in_order": [
    {
      "image": "cache/P4-split-P5-treatment/P5W1-guide.png",
      "sha256": "96f82548d6594722110b406c6149c45ebaad91e2dad4e8c264b989ec29551137"
    },
    {
      "image": "03_composition/foglar/004_005/P4W5-06.png",
      "sha256": "4b249a33d0db4f78f8d008f775e992cb38b3dc95a24cd29697115fd1c0f3e005"
    },
    {
      "image": "04_objects/nurse/foglar/nurse-avatar-01.png",
      "sha256": "aafc7b4b0e4d44d4eed0d171eaa36a6927d40aa958439072c23117c0f6d17742"
    },
    {
      "image": "04_objects/tent/ink/tent_ink.png",
      "sha256": "5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8"
    }
  ],
  "generation_prompt_sha256": "dc52ddd9da198010c490293fcb982bc1f61ff96ee63c74e69ff16209770aad37",
  "sampling": "Original returned PNG bytes and alpha preserved; no crop, pixel repair, or resampling of stored artwork. Placement is page-level only.",
  "review": "Inactive author-review candidate; no production print approval."
}
```
