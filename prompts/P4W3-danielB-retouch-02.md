# P4W3-danielB-02 — samostatná Python retuš

2026-11-21. Autor výslovně požádal o samostatnou, zatím nepoužitou verzi s penisem odmazaným Pythonem. Nevzniklo nové generativní zadání ani obraz z API.

Pillow provedl pouze lokální RGB retuš měkkou polygonální maskou. Výplň tvoří tiché krycí kožní pixely z původního obrazu, vybrané bez tmavých linek a přenesené v poměru 1:1. Vnější obrys, ostatní kresba, rozměry a kompletní původní alpha zůstávají beze změny. Zdroj B je nadále nedotčený a používaný v P4W3; nová varianta nemá žádný živý odkaz ze stránky.

## Skutečné parametry a kontrola

```json
{
  "source": "04_objects/daniel/foglar/P4W3-danielB.png",
  "source_sha256": "b65f4213e90cd3ed3f47f7a10416ea934d3a15d29d05bd14348149bbd653d39c",
  "mask_polygon": [
    [
      655,
      466
    ],
    [
      672,
      464
    ],
    [
      684,
      469
    ],
    [
      689,
      488
    ],
    [
      696,
      500
    ],
    [
      699,
      516
    ],
    [
      692,
      530
    ],
    [
      676,
      537
    ],
    [
      664,
      531
    ],
    [
      662,
      515
    ],
    [
      651,
      486
    ]
  ],
  "feather_radius": 0.7,
  "skin_sample_box": [
    640,
    355,
    660,
    375
  ],
  "operation": "Local opaque skin retouch of penis and its immediate shadow; no canvas/alpha change; trial only, no active page use.",
  "skin_sample_minimum_luminance": 250,
  "image": "04_objects/daniel/foglar/P4W3-danielB-02.png",
  "sha256": "93fda78f96e2977a1f897ddd02f8e5c5b19eac8c4aefb458b9ca67b02227c32b",
  "native_size": [
    1024,
    1024
  ],
  "alpha_bounds": [
    374,
    20,
    911,
    1018
  ],
  "alpha_extrema": [
    0,
    255
  ],
  "changed_pixels": 2676,
  "changed_bounds": [
    649,
    462,
    700,
    538
  ],
  "alpha_unchanged": true,
  "outside_mask_unchanged": true,
  "page_use": "none; requested trial only"
}
```

Maska má GaussianBlur 0.7 px pouze pro prolnutí lokální retuše. Celý obraz se nepřevzorkoval. Kontrola potvrdila totožnou alpha a přesnou shodu všech pixelů mimo masku. Použitý vzorek kůže (640,355)–(660,375) má jas 250–254; původní kožní textura zůstává z téhož obrazu. Změnilo se 2676 RGB pixelů v obdélníku (649,462)–(700,538). Tato zkušební operace není schválení identity, anatomické interpretace, použití na stránce nebo tisku.
