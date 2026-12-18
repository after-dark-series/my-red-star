# Bílý základ a společný žlutý filtr

Aktuální kresba komiksu používá neutrální černobílé PNG. Světlé plochy jsou bílé; krémový tón vytváří samostatný filtr nad celou sestavenou stránkou včetně rámů a písma.

Ve čtečce přepínač **Žlutý filtr** ovládá celý komiks, další stránky i nové exporty PDF. Nastavení se ukládá do `orchestrator/paper-filter.json`. Chybějící nastavení znamená zapnuto. API: `GET /paper-filter`, `PATCH /paper-filter` s aktuální `revision` a boolean `enabled`. Starší již vyexportované soubory se samy nepřepisují.

Filtr je jediná poslední aktivní stránková vrstva se zdrojem `04_objects/backgrounds/foglar/paper-warm.png`, režimem multiply a plným rozsahem stránky. Jeho barva RGB244,232,210 je stejná pro celý komiks. Historické dílčí filtry zůstávají vypnuté. Do nového PNG, LOCAL kontextu nebo samostatné postavy se papír nezapéká. Novou kresbu a rámy vkládej pod společný filtr.

Barevné sjednocení z 17.12.2026 vytvořilo 248 LOCAL variant podle existujícího `docs/ink-white-base-profile.json`; 148 již neutrálních zdrojů zůstalo beze změny. Operace mění RGB při zachování celé nativní mřížky, rozměrů a přesné alfa. Nejde o nové MODEL generování ani překreslení postav. Původní PNG a frozen snapshoty jsou zachované. Historické vypnuté varianty nebyly plošně převedeny; prohlížení historie může ukázat jejich původní barevnost.

Kontrola všech 29 současných stran / 118 oken ověřila nulový počet barevných pixelů ve finálním renderu bez filtru a přesnou shodu zapnutého renderu s jediným multiply filtrem. Původní geometrie, pořadí ostatních vrstev, příběh, scény, sazba i globální kánony zůstaly zachované.

Evidence: `00_draft/archive/Neutral-white-sources-shared-paper-filter-2026-12-17/verification-final.json`.
Porovnání: `exports/Neutral-white-sources-shared-paper-filter-2026-12-17/index.html`.
