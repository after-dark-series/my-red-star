# P4W6 — obnovení pravé mapy odřenin

2026-11-22. Vestavěný ImageGen; nový pracovní kandidát bez automatické aktivace nebo schválení tisku. Původní nativní soubory a zdroje se zachovávají.

```text
Use case: precise-object-edit.
Obraz 1 je hotová čtvercová kompozice P4W6, kde zdravotnice pokládá malý bílý ručník a Daniel zvedá horní pravé stehno. Obraz 2 je jeho vlastní samostatná figura pro MAPU PORANĚNÍ. Oprav JEN JEDNO OPOMENUTÍ: na ZVEDNUTÉM HORNÍM ANATOMICKY PRAVÉM STEHNĚ A KOLENI chybí stejné POVRCHOVÉ NEKRVAVÉ ODŘENINY. Daniel i zdravotnice jsou dospělí PŘESNĚ 18 LET.

Ponech současnou úplně stejnou pózu, jednu pánev, správně zvednuté horní stehno s pokrčeným pravým kolenem, spodní levou nohu, dvě vlastní chodidla, dvě vlastní paže, celé bílé neprůhledné slipy a ručník kryjící rozkrok. Na viditelné VNĚJŠÍ PLOŠE zvednutého pravého stehna, přibližně vpravo pod kolenem na horní části obrazu kolem x=745–815,y=390–490 v nativním 1254 × 1254, doplň stejné malé rozptýlené černé tečky a nepravidelné odřené skvrnky jako na jeho pravém rameni a na pravém stehně referenční figury. Zachovej odpovídající drobnou odřeninu na čitelné vnější straně pravého kolena. Žádné krvácení, otevřená rána, nové zranění ani plocha na vnitřní straně rozkroku. Spodní zdravá levá noha zůstává bez nových odřenin. Mapu na rameni, paži a pravém boku ponech přesně.

Naprosté zachování všech ostatních pixelových vztahů: stejná zdravotnice, její dvě rukavice u kolena a u látky, celý malý ručník i jeho poloha přes spodní stehno a rozkrok, Danielova tvář a pohled doleva, původní lehátko, polštář, podlaha, stan, lavor a stolek s miskou a obvazy. Žádné posunutí nábytku, překreslení celého těla nebo nové nástroje. Bez pinzety, textu, bubliny nebo rámu. Celé původní čtvercové plátno 1254 × 1254, bílý krycí podklad a tatáž živá černá perokresba. Jen navrácení chybějícího již dříve přítomného poranění na jeho horní pravé noze.
```

## Native output record

```json
{
  "mode": "built-in-imagegen",
  "image": "03_composition/foglar/004_005/P4W6-02.png",
  "sha256": "a2c5b14823b21496c288ae44bf6139254f84915771714ae952e9e804a3274c03",
  "native_size": [
    1254,
    1254
  ],
  "original_source_image": "/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-c305160a-26e3-494f-aa69-4d5b985cb23e.png",
  "transparent_background": false,
  "attached_images_in_order": [
    {
      "image": "03_composition/foglar/004_005/P4W6.png",
      "sha256": "1a9ce3b27b126e945fe084127ec4f4536017b2f38b6a407add1013f49379a9f4"
    },
    {
      "image": "04_objects/daniel/foglar/P4W5-daniel-09.png",
      "sha256": "07990e931d9725904c1f90c87415514224d3f0cc983393eeeb73b5a06966aef2"
    }
  ],
  "generation_prompt_sha256": "eebeedb110e6ed654df185755b74f978fb747905e09bf644bcd3866d1a3fd7ca",
  "sampling": "Original returned PNG bytes and alpha preserved; no crop, pixel repair, or resampling of stored artwork. Placement is page-level only.",
  "review": "Inactive author-review candidate; no production print approval."
}
```
