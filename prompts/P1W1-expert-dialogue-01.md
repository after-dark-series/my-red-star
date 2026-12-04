# P1W1 — „Ty se nekoukneš?“ / „Nechávám to na odborníkovi.“

2026-11-24. Přímé autorské zadání: „ty se nekouknes? / nechavam to na odbornikovi“.
První replika patří Danielovi vlevo dole, druhá Spikeovi vpravo nahoře.
Běžná diakritika, velká počáteční písmena a koncová interpunkce.

Přesné znění:

- Daniel: „Ty se nekoukneš?“
- Spike: „Nechávám to na odborníkovi.“

Obě repliky jsou samostatný editovatelný XML text s bundlovaným
LiberationSans-Regular.ttf, fontSize56 při scale0.5, tedy28pagepx,
lineSpacing8 nativních pixelů, zarovnání na střed. Otázka je v jednom řádku,
odpověď ve dvou: „Nechávám to“ / „na odborníkovi.“.

Samostatné PNG obsahují pouze nativní geometrické elipsy s úzkými zakřivenými
ocásky, bez písma. Tělo Danielovy bubliny (430,105,320,80), hrot (345,550);
tělo Spikeovy (820,105,490,80), hrot (1393,242), vše v pixelech stránky.
Eliptická kontura360 kroků, dvě kubické Bézierovy části po64 krocích,
přímá rasterizace ve dvojnásobném rozlišení pro600PPI, obrys5 nativních
pixelů. Přesné úhly, mezery, řídicí body, nativní rozměry, hashe a transformy
jsou v `00_draft/storyplot/P1W1-expert-dialogue-01/layout.json`.

Nové letteringové vrstvy předcházejí poslednímu page1-paper-tone, viditelná
bílá výplň je proto stejný teplý papír RGB244/232/210. Původní popisek
„Letní tábor. Podvečer.“ i všechny jeho vrstvy zůstávají beze změny.

Schválená kresba `03_composition/foglar/001/P1W1-04.png`, její původní PNG
bajty, umístění a ořez, všechny dosavadní vrstvy, ostatní okna a frozen
creation snapshoty zůstávají zachované. Nedochází k nové generaci,
retuši, rozdělování figur ani písmenům v kompozici. ImageGen nebyl použit.

Kontroly: publikace přes validate_page_change, rámy, všechny znaky uvnitř
bílých těl bublin, původní popisek, neměnné zvolené obličejové oblasti,
papír na konci, žádný duplicitní SVG lettering, stejné pixely mimo P1W1
a nezměněné nálezy tiskového/metadatového auditu. Nativní panel vizuálně ověřen.
Aktivní náhled: `exports/P1W1-expert-dialogue-01/P1W1-active.png`.
