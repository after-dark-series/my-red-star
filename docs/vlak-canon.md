# Vlak — Foglar

Při úklidu přes `purge` (2026-12-18) nebyl v této knihovně nalezen aktuální samostatný vlakový kánon ani používaná vlastní kresba. Používané kresby vlaku zůstávají v Backgrounds a celých společných scénách na stranách 1–3.

Odstraněn jediný nepoužívaný technický výřez sedačky `p2w3-vlak.png` (256 563 logických bajtů), jeho katalogová karta a zastaralý pomocný referenční objekt v P3W2. Dva další technické výřezy střechy/spodku vozu už fyzicky chyběly; jejich čtyři osiřelé quality deklarace na stranách 1 a 2 byly odstraněny. Tyto dva soubory se nepočítají do nově smazaných PNG. `vlak/foglar` je nyní prázdná. Žádné přepojení na smyšlený kánon nebo jinou scénu.

V katalozích Adély a Daniela jsou skutečný historický vstup i recept výřezu označené jako nedostupné; všechny původní cesty, SHA, MODEL/LOCAL historie, rozměry a role zachované. Dva lineage obrazové uzly jsou označené archive/removed, jejich skutečné cesty, SHA, hrany a evidence přesné. Původní celá prázdná vlaková předloha už byla smazaná při předchozím úklidu; neobnovuje se.

Celé strany 1, 2 a 3 jsou RGBA, rozměry a DPI přesně shodné; ostatních 63 XML beze změny. Všechny renderovací uzly, jejich geometrie, pořadí, creation metadata, viditelnost a výběr kompozice přesné. Chráněná okna, jejich zdroje, ostatní aktuální kresby, politiky, piny, přesuny, místní index, registry a usage zachované. Objects API vrací prázdnou knihovnu a smazaný soubor je nedostupný. Main/local `_history` neexistuje; žádné nové PNG/XML zálohy ani snapshoty. 0 MODEL / 0 lokálních obrazových operací; žádné nové schválení tisku.

Pomocník pro prázdnou knihovnu používá původní PEN pouze jako technický ne-prázdný argument; nejde o vlakový kánon ani novou runtime vazbu.

Důkaz: `00_draft/archive/vlak-active-only-cleanup-2026-12-18/verification-final.json`. Smazané varianty neobnovovat ze starých aliasů nebo dokladů.
