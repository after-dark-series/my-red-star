# p5background — přesné zadání

2026-11-22. Autorská revize: P4W5 a P4W6 jsou dva čtverce, P5W1 je navazující široké ošetření na nové straně 5. Upřesněno P5W1, nikoli P1W5, a horní stehno má zvednout. Vestavěný ImageGen; nový kandidát bez automatického schválení kresby nebo tisku.

```text
Use case: background-extraction.
Obraz 1 je editovaná úplná široká P4W5-06.png, 1867 × 842. Obraz 2 je původní prázdný stan s lehátkem jako podklad k DOPLNĚNÍ míst zakrytých lidmi; NEPŘEBÍREJ jeho jinou kameru a nepřestavuj podle něj nábytek. Obraz 3 skutečný tent_ink určuje jen původní techniku pera.
Vytvoř PRÁZDNÝ PŮVODNÍ INTERIÉR pro P5W1: odstraň VŠECHNY ČTYŘI POSTAVY dospělých přesně 18 let, včetně celého Daniela a jeho slipů, obou žen, Spikea, jejich vlasů, všech rukou, nohou a pinzety v rukavici. Odstraň i jejich stíny a jakýkoli fragment kůže nebo oblečení. Není to generování nových lidí.
ABSOLUTNĚ zachovej pohled a polohy VŠECH kusů nábytku z obrazu 1: původní stan, zataženou vstupní látku, lampu, lavici vlevo, truhlu a deky, prázdnou židli, celé původní lehátko vpravo s týmž polštářem a matrací, lavor s vodou na podlaze, přípravný stolek a jeho malou mělkou dezinfekční misku a rolované obvazy. Pod odstraněnými lidmi pouze přirozeně dokonči dosavadní tkaninu matrace, dřevo, podlahová prkna a stěnu podle jejich sousedních linií. Nerýsuj nové lehátko, žádné rozšíření ani zvednutí matrace, nehýbej nohama postele. Uvolněná celá plocha matrace a lavice musí být obyčejně prázdná. Žádná pinzeta na stole a žádný nový předmět.
Celý široký nativní landscape canvas stejného poměru 1867 × 842. Bez ořezu, zoomu, změny kamery nebo bočního posunu. Zachovej již zavedenou živou perokresbu s proměnlivou linkou, selektivními černými stíny a střídmou šrafurou. Plně bílý krycí podklad. Žádný teplý papír, text, bubliny, rámeček, šedý závoj nebo transparentní mezery. JEN PŮVODNÍ PRÁZDNÁ SCÉNA.
```

## Native output record

```json
{
  "mode": "built-in-imagegen",
  "image": "04_objects/tent/foglar/P5W1-tent.png",
  "sha256": "a1b91a5be3bcbb3ba8e241d67f51bac49e4c04ec707629fddde15e142b1bb41f",
  "native_size": [
    1866,
    843
  ],
  "original_source_image": "/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-64b05bed-54e5-44c4-857c-8b466cae27ba.png",
  "transparent_background": false,
  "attached_images_in_order": [
    {
      "image": "03_composition/foglar/004_005/P4W5-06.png",
      "sha256": "4b249a33d0db4f78f8d008f775e992cb38b3dc95a24cd29697115fd1c0f3e005"
    },
    {
      "image": "04_objects/tent/foglar/P2W1-tent-02.png",
      "sha256": "80d26fec906d54017b0b0f545d6fe73db0bec876aeb68839c96f23e38c95a3e8"
    },
    {
      "image": "04_objects/tent/ink/tent_ink.png",
      "sha256": "5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8"
    }
  ],
  "generation_prompt_sha256": "1290e276e6b46f44b60a4f1f9cf378a2819f00fc2d50f14f073f5dbd41b5f6f4",
  "sampling": "Original returned PNG bytes and alpha preserved; no crop, pixel repair, or resampling of stored artwork. Placement is page-level only.",
  "review": "Inactive author-review candidate; no production print approval."
}
```
