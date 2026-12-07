# Audit tiskového rozlišení

DPI se počítá z dekódovaných pixelů a měřítka v XML. DPI tag PNG se nepoužívá.
600 DPI je rezerva zdroje pro 2× zvětšení; výstupní stránka může zůstat 300 DPI.
Neznámý původ znamená, že historické zvětšení nelze spolehlivě vyloučit; uvedené DPI je pak jen horní mez. DPI není měření ostrosti.

## page18

Plátno [1748, 2480], fyzicky 148.00 × 209.97 mm.
Výsledek kontroly minima a XML dat: **PASS**. Chyby rozlišení/sazby: 0; chyby XML dat: 0.
Informativně: nedoložená historie 3; pod rezervou 600 DPI: 4. Tyto dvě položky samy test neshodí.

| Objekt | Zdroj px | DPI (nejhorší osa) | Zvětšení při 300 DPI | Původ vzorkování |
|---|---:|---:|---:|---|
| P18W1-tub-discovery-white02 | 1536 × 1024 | 300.0 | 1.00× | neověřený |
| P18W1-tub-discovery-frame | 3232 × 1490 | 417.8 | 1.39× | doložený |
| P18W2-tub-turn-white02 | 1292 × 1217 | 511.3 | 1.70× | neověřený |
| P18W2-tub-turn-frame | 3232 × 1490 | 600.0 | 2.00× | doložený |
| P18W3-tub-push-white02 | 1295 × 1215 | 511.2 | 1.70× | neověřený |
| P18W3-tub-push-frame | 3232 × 1490 | 600.0 | 2.00× | doložený |
| page18-tub-preparation-paper-tone | 3496 × 4960 | 600.0 | 2.00× | doložený |

