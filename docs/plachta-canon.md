# Plachta — Foglar

Po úklidu přes `purge` (2026-12-18) zůstávají čtyři nativy:

- Schválená referenční plachta `04_objects/plachta/foglar/p8w1-plachta.png` (SHA-256 `e9c91d54cfef16a43c0c389fe13fda2a568dfefc8e4fa958ba4e0f3bcac76b42`), se skutečným původním schválením a jeho rozsahem. Žádný nový globální `default` nebo pixelové schválení.
- `p8w1-plachta-02.png` — zapamatovaná alternativa Layers v odložené `swimming-invitation/page6.xml`, také přesný komponent Tent `interior-flap`.
- `p14w2-plachta.png` — aktivní vrstva v téže odložené straně.
- `p7w5-plachta.png` — aktivní vrstva v odložené `P8-hidden-after-P7-compaction-2026-12-06/page8.xml`.

Odstraněna jedna nepoužívaná PNG `p18w2-plachta.png` (37 244 logických bajtů), její katalogová karta, 13 starých vrstev vypnutých v obou režimech, jedna quality deklarace a jeden zastaralý výstup dekompozice hlavní P14W2. Odložená používaná dekompozice a všechny tři používané vrstvy zůstaly zachované. 18 živých cest v XML je přepojeno na současné názvy se stejnými SHA, stejně jako jeden odkaz v `tent-layers.md`. Aktuální katalogové použití odpovídá odloženým stránkám; původní role a schválení zůstávají historická metadata. Skutečné MODEL/LOCAL vstupy a recepty nebyly přepsány. Jeden Danielův lineage uzel označený jako odstraněný, původní cesty, SHA, hrany a evidence přesné.

Všech sedm dotčených hlavních i odložených stran je RGBA, rozměry a DPI přesně shodných; ostatních 59 XML beze změny. Používané společné scény, chráněná okna, všechny čtyři PNG/alfy a sampling přesné. Objects API vrací přesné bajty všech čtyř nativů. Main/local `_history` neexistuje; žádné nové PNG/XML zálohy ani snapshoty. 0 MODEL / 0 lokálních obrazových operací; žádné nové schválení tisku.

Důkaz: `00_draft/archive/plachta-active-only-cleanup-2026-12-18/verification-final.json`. Smazanou variantu neobnovovat ze starých aliasů nebo dokladů.
