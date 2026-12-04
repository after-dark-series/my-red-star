# P1W2 — zvuk větve „PRASK“

2026-11-24. Autor potvrdil návrh umístit prasknutí větve do W2,
aby W3 ukazovalo Petřinu reakci a dosavadní „Hej!“.

Jediná nová samostatná XML render/text vrstva:

- přesné znění `PRASK`, bez vykřičníku;
- LiberationSans-Bold.ttf, fontSize112 při scale0.5, tedy56pagepx;
- černá výplň, bílý obrys6 nativních pixelů, letterSpacing4;
- x150/y910, rotation8 stupňů, anchor top_left;
- původní clip82,871,840,1584; group lettering;
- před poslední page1-paper-tone, bez bubliny a bez rastrového podkladu.

Umístění je u horního levého listí. Jde o zvuk z koruny mimo obraz,
nikoli řeč některé z dívek. Nativní písmo má421×91pixelů před stránkovým
měřítkem a rotací; je plně editovatelné. Neproběhlo žádné volání ImageGenu,
žádný nový PNG ani úprava schválené kresby.

Přesné sémantické znění je v živém generation/sound/text. Story, popis
P1W2 a osnova obsahují zvuk jako příčinu následující reakce. P1W3 ani
jeho lettering nejsou změněné. Všechny dosavadní renderové vrstvy,
umístění a zdrojové PNG zůstávají, stejně jako všechny frozen snapshoty.

Zdrojový hash, fontový hash, úplná XML stylová metadata, předchozí/navržené
revize a kontrolní výsledky: `00_draft/storyplot/P1W2-prask-sound-01/change.json`.
Kontroly: publikační guard, rámy, přesné znění, papír na konci,
nezměněné původní vrstvy/ostatní okna/snapshoty a pixely mimo P1W2.
Všechny změněné pixely leží nad postavami; nativní náhled vizuálně ověřen.
Tiskové a metadatové nálezy jsou stejné před/po.
Aktivní náhled: `exports/P1W2-prask-sound-01/P1W2-active.png`.
