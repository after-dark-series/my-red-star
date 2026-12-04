# P4W2 — převzetí Danielovy vrstvy z aktuálního P4W4

2026-11-23. Přímé zadání autora: „Zkopíruj tam vrstvu Daniela odsud a posuň ho aby nebyla vidět ruka zdravotnice“; zdroj `/iphone/page/4/window/4`, cíl aktuální P4W2.

Nejde o generování nebo retuš. Nová renderová instance `P4W2-daniel-from-P4W4-07B` používá tentýž neměnný PNG `04_objects/daniel/foglar/P4W2-daniel-07B.png`, SHA-256 `90db38989fac3e643596da69bece6b2e3ea5e9cbf923f72fea1d693c0510e78b`. Nativní1024×1024 RGBA pixely a alpha zůstávají zcela beze změny. Celá původní sestava Daniela, jeho vlastních rukou/chodidel, lavoru/vody a připojené zdravotnice s rukavicemi se zachovává jako jeden obyčejný objekt. Nemění se ani zdrojová instance v P4W4; nevzniká nový PNG nebo oddělení rukavic.

Původní transform zdroje: x1001.8346016665821/y879.2749005093506/scale0.6373173496673034. Cíl: x976/y15/uniform scale1, clip906,89,1668,806. Bližší měřítko odpovídá jiné kameře P4W2; při původním scale by malý Daniel s lavorem nevhodně visel nad matrací. Kontrolní návrhy se stejným scale a se dvěma blízkými posuny jsou v exports/P4W2-daniel-from-P4W4-11/. Vybraný posun vede doprovodnou zdravotnici a obě její rukavice mimo pravou aperturu; část Danielovy levé strany a spodní lavor jsou přirozeně mimo rám. Viditelná póza, vlastní pravá ruka nízko před tělem, povrchové odřeniny a pohled dolů zůstávají přesně zdrojové.

Pořadí P4W2: původní stan s lehátkem; původní židle; nová kopie07B; schválená společná zdravotnice/Petra04; původní rám. Předchozí aktivní vrstvy a jejich transformy jsou nezměněné. U této kopie se neobnovuje žádný odmítnutý generovaný návrh. Převzetí je přímo vyžádané autorem, bez nové aktivace jiných kandidátů.

Pracovní nativní vzorkování kopie300PPI; dřívější vzorkovací historie dodaného zdroje zůstává neznámá, cílových600PPI a produkční tiskové schválení jsou samostatné. Celé revize před/po, katalogové vazby, posuny, hashe, publikace/frame/pixel kontroly: `00_draft/storyplot/P4W2-daniel-from-P4W4-11/activation.json`. Aktuální náhled: `exports/P4W2-daniel-from-P4W4-11/P4W2-active.png`.
