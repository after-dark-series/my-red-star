# Audit tiskového rozlišení

DPI se počítá z dekódovaných pixelů a měřítka v XML. DPI tag PNG se nepoužívá.
600 DPI je rezerva zdroje pro 2× zvětšení; výstupní stránka může zůstat 300 DPI.
Neznámý původ znamená, že historické zvětšení nelze spolehlivě vyloučit; uvedené DPI je pak jen horní mez. DPI není měření ostrosti.

## page19

Plátno [1748, 2480], fyzicky 148.00 × 209.97 mm.
Výsledek kontroly minima a XML dat: **PASS**. Chyby rozlišení/sazby: 0; chyby XML dat: 0.
Informativně: nedoložená historie 2; pod rezervou 600 DPI: 5. Tyto dvě položky samy test neshodí.

| Objekt | Zdroj px | DPI (nejhorší osa) | Zvětšení při 300 DPI | Původ vzorkování |
|---|---:|---:|---:|---|
| P18W1-vana-white-plane | 1580 × 1490 | 300.0 | 1.00× | doložený |
| P18W1-vana-fuller-white05-active | 1536 × 1024 | 300.0 | 1.00× | doložený |
| P17W1-return93-frame | 3232 × 1490 | 391.4 | 1.30× | doložený |
| P17W1-time93-box | 820 × 96 | 600.0 | 2.00× | neověřený |
| P18W2-fresh-side-mug-white09 | 1536 × 1024 | 300.0 | 1.00× | neověřený |
| P18W2-frame | 3232 × 1490 | 417.8 | 1.39× | doložený |
| page17-paper-tone-reflow93 | 3496 × 4960 | 600.0 | 2.00× | doložený |

