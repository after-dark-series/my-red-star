# P5W4 Daniel10B — přímý make background a použití

2026-11-22. Autor požádal odstranit zelené pozadí dodanému Danielovi z Fluxu a použít ho v P5W4. Upřesnění: „myslel jsem make background primo na P5W4-daniel-10B.png“. Byl spuštěn místní deterministický příkaz přímo se shodným vstupním a výstupním souborem:

```sh
BACKGROUND_INPUT_IMAGE=04_objects/daniel/foglar/P5W4-daniel-10B.png \
BACKGROUND_OUTPUT_IMAGE=04_objects/daniel/foglar/P5W4-daniel-10B.png \
make background
```

Původní RGB 1024 × 1024, sha256 `7c8e3d397feb38806291670c54fa4b44ea6cf94a65ede804ab9287d805792cb6`, zůstává beze změny v `exports/sources/04_objects/daniel/foglar/P5W4-daniel-10B/P5W4-daniel-10B_original.png`. 10B je autorem dodaný soubor z Fluxu podle jeho zadání; nejde o výstup předchozího blokovaného pokusu ImageGenu, který žádný obrázek nevrátil. V tomto kroku se nic negenerovalo a tělo, anatomie, obě vlastní ruce, celá košile, odřeniny a částečné zakrytí rukou zůstaly podle dodaného obrázku. Danielovi je přesně18 let.

Standardní měkké klíčování naměřilo zelenou RGB(26,220,25). Výsledek má stejných 1024 × 1024 a sha256 `fa66cc68181ef0c5e6c01da44a4f837e4d86921c651532fd89ddc9fb13eb3659`. Alpha 0–255: 814199 plně průhledných, 228881 plně krycích a 5496 měkkých okrajových pixelů. Všech 228484 chráněných popředových pixelů má přesně původní RGB a alpha255; RGB všech 228881 plně krycích pixelů jsou totožná se zdrojem. Bílá těla a košile zůstala neprůhledná, kresba se nefiltrovala, neřezala ani nepřevzorkovala. Kontrola na tmavém podkladu a v sestaveném okně je uložená v exports.

Čistý PNG je použitý ve stejné aktivní Danielově vrstvě `P5W4-daniel-opening-10` a živé scénové referenci. Původní schválená10 je zachována ve vypnuté `P5W4-daniel-history-10`. Jednotné XML měřítko `0.7024385011441647`, x=`105.33539044622427`, y=`1646.702974828375` zarovnává temeno a původní spodní ořez čtvercového návratu; PNG ani alpha se při umístění nemění. Původní panelový ořez a pořadí malování zůstávají. Ostatní postavy včetně zvětšené zdravotnice a stolku, kulisy, rám, ostatní okna, repliky a všechny frozen snapshoty jsou zachované.

Horní odhad z aktuálního rastru je asi427 efektivních PPI. Dřívější vzorkování dodaného souboru je neznámé, cíl600 a produkční tiskové schválení zůstávají otevřené. Přesná kontrola RGB, původní i čisté hashe, celá předchozí stránka, umístění a guarded aktivace: `00_draft/storyplot/P5W4-daniel-10B-background-12/`. Náhled: `exports/P5W4-daniel-10B-background-12/P5W4-active-10B.png`.
