# P4W2 — schválené větší pracovní umístění

2026-11-23. Po předložení většího náhledu a výslovné otázce, zda zvětšit původní kresbu v pracovní verzi i pod projektovým300PPI minimem, autor odpověděl „Pouzi“. Tímto je pro tento zdroj a konkrétní umístění schválen pracovní nízkorozlišující layout. Nejde o souhlas s budoucími obrázky nebo tiskem.

Aktivní instance P4W2-daniel-from-P4W4-07B stále používá původní04_objects/daniel/foglar/P4W2-daniel-07B.png, beze změny1024×1024 PNG bajtů/alpha. Nová pozice x768/y-15/uniform scale1.3, původní clip906,89,1668,806 a pořadí. To je30% větší než předchozí scale1. Lavor je zcela pod spodním rámem, připojená podpůrná zdravotnice a obě rukavice za pravým rámem; její části se z PNG neodstraňují a objekt se nedělí. Ženy04, kulisy, zdrojové P4W4 a ostatní okna/frozen snapshoty jsou nezměněné.

Použit je původní raster, žádná Slicer sestava nebo nový ImageGen výstup. Skutečné naměřené minimum je230.8039068369647PPI po zaokrouhlení renderového rozměru, stejný viditelný obraz jako autorovi předložený větší náhled.300PPI minimum/600PPI rezerva, zdrojový sampling záznam a DPI tag nebyly přepsány. Tiskový audit dál hlásí tuto jedinou podlimitní vrstvu, což je očekávaná explicitně přijatá pracovní výjimka.

Python save/validate write guard přijímá volitelný per-transaction working_approvals parametr vázaný na skutečný source SHA, fingerprint přesné vrstvy/okna/stránky/DPI/politiky a skutečné minimumPPI, s doloženým důvodem. Bez něj platí původní guard; jiný zdroj, transform, sampling nebo vrstva není výjimkou pokrytý. Veškeré tiskové audity a commit gate zůstávají přísné. Ověřeno80 cílenými unit/gate testy včetně odmítnutí změněného zdroje/posunu/samplingu, jiné vrstvy, chybějícího důvodu a netiskové povahy schválení. Kontrola rámu a pixelová kontrola mimo P4W2 prošly; aktivní výřez je pixelově totožný se schváleným preview.

Souhlas, přesná výjimka, skutečnéPPI, hashe, plné revize před/po včetně úzké změny write API a výsledky kontrol:00_draft/storyplot/P4W2-approved-working-zoom-14/activation.json. Pravdivý tiskový report:print-audit.json vedle něj. Aktuální obraz:exports/P4W2-approved-working-zoom-14/P4W2-active.png.
