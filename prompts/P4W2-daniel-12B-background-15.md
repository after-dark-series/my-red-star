# P4W2 — dodaný Daniel12B: make background a použití

2026-11-24. Přímý pokyn autora: „P4W2-daniel-12B.png odstraň zelené pozadí přes make background a použij ho v P4W2.“ Žádné nové generování ani retuš dodané postavy.

Původní RGB1024×1024 je byte-for-byte zálohovaný v `exports/sources/04_objects/daniel/foglar/P4W2-daniel-12B/P4W2-daniel-12B_original.png`, SHA-256 `91a4f44ef24672a51cd57e7151b95d9658106e2c9104f0a82bdb2f00f248cf80`.

Spuštěný příkaz:

```sh
BACKGROUND_INPUT_IMAGE=04_objects/daniel/foglar/P4W2-daniel-12B.png BACKGROUND_OUTPUT_IMAGE=04_objects/daniel/foglar/P4W2-daniel-12B.png make background
```

Soft chroma-key detekoval skutečnou zelenou RGB(11,210,18), nominální klíč zůstává #00FF00. Výstupní RGBA1024×1024 má SHA-256 `643a9407e47fa8298a1afe0604502c54b4952b9dc77b29b77aee0c9370a33d23`. Plátno není oříznuté ani převzorkované. Všech239604 chráněných foreground RGB pixelů zůstává přesně zachovaných a neprůhledných. Transparentních802627 pixelů, neprůhledných240144 a přechodových5805; všechny rohy mají alpha0 a nezůstává žádný viditelný silně zelený pixel. Změny RGB na měkkých hranách jsou pouze deterministické odklíčování zelené.

Nová aktivní vrstva `P4W2-daniel-supplied-12B` používá celé čisté PNG beze změny. Jednotné XML scale0.611253701875617, x1240.240597235933, y173.2762092793682 zarovnává temeno, výšku a vodorovný střed viditelné siluety s původním schváleným postojem12. Původní clip(906,89,1668,806) a pořadí před společnou vrstvou žen zůstávají. Dodaný Daniel bez prádla zachovává vlastní pravou ruku přes klín, druhou ruku, dodaný pohled a původní odřeniny. Předchozí14 i12 zůstávají vypnutá historie; jejich PNG se nemažou. Ženy, úplné předání obou oděvů, jejich vlastní ruce a rukavice, nábytek, lettering, ostatní okna a frozen tvorbové snapshoty se nemění.

Současná rastrová mřížka dává asi491efektivníchPPI jako horní odhad. Dřívější resampling externího souboru není ověřený; cíl600PPI a produkční tiskové schválení čekají. Tato operace netvrdí nový nativní AI návrat ani zvýšení detailu.

Zdroj, hash a původní rozměry: `00_draft/storyplot/P4W2-daniel-12B-background-15/source.json`. Pixelové a alpha kontroly: `background.json` v téže složce. Plné revize, usazení, chráněné vrstvy a aktivace: `activation.json`. Aktuální náhled: `exports/P4W2-daniel-12B-background-15/P4W2-active.png`.
