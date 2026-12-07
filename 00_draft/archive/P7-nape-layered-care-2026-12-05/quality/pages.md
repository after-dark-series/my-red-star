# Audit tiskového rozlišení

DPI se počítá z dekódovaných pixelů a měřítka v XML. DPI tag PNG se nepoužívá.
600 DPI je rezerva zdroje pro 2× zvětšení; výstupní stránka může zůstat 300 DPI.
Neznámý původ znamená, že historické zvětšení nelze spolehlivě vyloučit; uvedené DPI je pak jen horní mez. DPI není měření ostrosti.

## page7

Plátno [1748, 2480], fyzicky 148.00 × 209.97 mm.
Výsledek kontroly minima a XML dat: **PASS**. Chyby rozlišení/sazby: 0; chyby XML dat: 0.
Informativně: nedoložená historie 8; pod rezervou 600 DPI: 3. Tyto dvě položky samy test neshodí.

| Objekt | Zdroj px | DPI (nejhorší osa) | Zvětšení při 300 DPI | Původ vzorkování |
|---|---:|---:|---:|---|
| P7W1-shared01-background-layer | 1293 × 1216 | 511.6 | 1.71× | neověřený |
| P7W1-shared01-daniel-layer | 1293 × 1216 | 511.6 | 1.71× | neověřený |
| P7W1-shared01-petra-layer | 1151 × 1367 | 601.6 | 2.01× | neověřený |
| P7W1-shared01-nurse-layer | 1409 × 1116 | 776.8 | 2.59× | neověřený |
| P7W1-new-cot-frame | 3232 × 1490 | 600.0 | 2.00× | doložený |
| P7W2-nape-background-layer01 | 1294 × 1216 | 511.5 | 1.70× | neověřený |
| P7W2-nape-petra-layer01 | 1024 × 1536 | 853.3 | 2.84× | neověřený |
| P7W2-nape-daniel-layer01 | 1294 × 1216 | 639.5 | 2.13× | neověřený |
| P7W2-nape-nurse-layer01 | 1024 × 1536 | 800.0 | 2.67× | neověřený |
| P7W2-nape-frame | 3232 × 1490 | 600.0 | 2.00× | doložený |
| page7-paper-tone | 3496 × 4960 | 600.0 | 2.00× | doložený |

