# P7W1 — společné měřítko a samostatné vrstvy

Vestavěný ImageGen: jedna původní společná kompozice (5 přímých obrázkových vstupů) a čtyři odvozené extrakce (každá má pouze přijatou společnou kresbu jako jediný vstup). Celkem5skutečných callů/9přímých vstupů, nepočítáno víckrát podle katalogů.

Schválený celek: [nativní kresba](../03_composition/foglar/006_007/P7W1-Daniel15-Nurse14-Petra03-shared-care-scale-whole-native-01.png), [přesný původní prompt](P7W1-Daniel15-Nurse14-Petra03-joined-care-consistent-scale-whole01.md). Zůstává samostatně volitelnou schválenou variantou.

- Daniel: [samostatná vrstva](../04_objects/daniel/foglar/P7W1-shared01-daniel-upper-and-lower-hems-erased-PythonLOCAL03.png), [zadání extrakce](P7W1-shared01-extract-daniel-registered-layer01.md).
- Zdravotnice s pinzetou a miskou: [samostatná vrstva](../04_objects/nurse/foglar/P7W1-shared01-nurse-registered-extraction01.png), [zadání extrakce](P7W1-shared01-extract-nurse-registered-layer01.md).
- Petra s dezinfekcí: [samostatná vrstva](../04_objects/petra/foglar/P7W1-shared01-petra-registered-extraction01.png), [zadání extrakce](P7W1-shared01-extract-petra-registered-layer01.md).
- Prázdný stan s lehátkem: [kulisa](../04_objects/tent/foglar/P7W1-shared01-background-registered-extraction01.png), [zadání](P7W1-shared01-extract-background-registered-layer01.md).

Lokální výsledná kompozice je skutečný render čtyř umístěných nativních vrstev, nikoli další modelový call. Layers a Composition mají shodné výsledné pixely.

Extrakce jsou odvozené kresby ImageGenu, nikoli pixelově totožné výřezy. Nativní PNG/alpha zůstávají beze změny. N/P vrátily odlišná plátna; polohy/měřítka jsou pravdivě srovnané celkovým jednotným XML posunem a měřítkem, bez natahování částí těla. Podrobnosti v `00_draft/archive/P7W1-shared-scene-decomposition-2026-12-05/verification-final.json` a `uniform-registration01.json`. Globální kánony se nemění.

2026-12-05 — Autor přijal poslední čtyřvrstvou kompozici a výslovně požádal Pythonem odmazat horní lem Danielových slipů. Aktivní Danielova vrstva výše je lokální PythonLOCAL02 z původní nativní extrakce; odstraněné jsou dvě úzké linky pasového lemu. Celá alpha a všechny RGB pixely mimo masku zůstaly přesné. Původní extrakce a přijatá LOCALkompozice01 jsou zachované jako historie. Žádné nové modelové volání. Recept a ověření: `00_draft/archive/P7W1-Daniel-upper-hem-Python-2026-12-05/`.

2026-12-05 — Na další přímý pokyn je v aktivním Danielově PythonLOCAL03 odstraněná také tenká linka spodního oděvního lemu vedle stehna. Silný anatomický obrys nohy, celá alpha a všechny RGB pixely mimo novou úzkou masku zůstaly přesné; předchozí odstranění horního lemu je zachované. Bez nového modelového volání. Recept a ověření: `00_draft/archive/P7W1-Daniel-lower-hem-Python-2026-12-05/`.
