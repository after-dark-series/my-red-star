# Zdravotnice – jedna celá postava

Jediná aktuální obrazová předloha pro novou tvorbu je [canon-nurse.png](../04_objects/nurse/foglar/canon-nurse.png).

- Cesta: `04_objects/nurse/foglar/canon-nurse.png`.
- Nativní rozměry: 1024 × 1536 RGB.
- SHA-256: `d79b0a01049d16750dea5e335bd7403619fe710e64bcbaa694cec5721661dc68`.
- API: `GET /foglar/nurse`, doslovný název PNG `canon-nurse.png`.
- Volba: autor 18. 12. 2026 požaduje tento krátký název, malá písmena a jen celou vlastní postavu bez samostatného hlavového panelu.

Původní schválený obrázek15 už obsahoval jedinou kompletní postavu s vlastní hlavou, oběma rukama, nohama, ponožkami a plátěnými botami. Byl proto pouze byteově přesně přejmenován z `nurse-current-shared-ink-new-canon-proposal-native15.png`. Tvář přesně odpovídá dřívějšímu vlastnímu hlavovému výřezu `[390, 24, 638, 284]`. Žádný nový řez, překreslení, změna měřítka, barev nebo alfy; nula nových modelových i lokálních obrazových operací. Původní modelové vytvoření15 a jeho schválení zůstávají původní historií, nepřičítají se znovu.

Katalog `04_objects/nurse/nurse.yaml` používá tentýž soubor pro identitu, tvář, vlasy, tělesnost, výchozí uniformu i storyboardovou referenci. `orchestrator/creation-policy.yaml` přikládá pro zdravotnici právě tuto jedinou vlastní předlohu. Výřez není automaticky storyboardem konkrétní nové pózy. Pózu, výraz, pohled, rukavice a oblečení pro scénu určuje její vlastní storyboard a draft; techniku pera určuje celý původní `04_objects/tent/ink/tent_ink.png`.

Na výslovný pokyn autora bylo patnáct starých avatarů, návrhů, hlavových výřezů, společných podkladů a referenční list trvale smazáno spolu s celou složkou `_history`. Staré pracovní XML reference i stylová, věková a schvalovací reference nyní používají doslovnou cestu `canon-nurse.png`. Odmítnutý návrh16 byl vyřazen z pracovních návrhů; nenahradil schválenou15. Původní cesty, hashe, skutečné vstupy, schválení15 a kritika16 zůstávají pouze jako metadata. Smazané obrázky se ze starých záznamů neobnovují. Jedno geometrické schéma bylo odstraněno už při předchozím úklidu.

Pracovní `foglar/` i Objects API nyní obsahují přesně 24 PNG: `canon-nurse.png` a 23 skutečně používaných kreseb, včetně použití v odložených scénách a zapamatovaných Layers. Žádné další Foglar PNG zdravotnice nezůstávají v místním úložišti. Názvy jsou malými písmeny: `canon-nurse.png` a `p<strana>w<okno>-nurse[-02].png`; společné kresby uvádějí všechny vyobrazené osoby a zůstávají celé. Používaná společná kresba Daniela se zdravotnicí a umyvadlem v P15W1 je zachována ve své původní knihovně.

Úklid přes `purge` trvale odstranil 63 nepoužívaných PNG (78 415 481 logických bajtů), včetně všech 15 souborů z `_history`, 27 vypnutých renderovacích uzlů a 75 osiřelých katalogových karet. Starý výstup dekompozice zdravotnice v P13W2 byl vyřazen; současná samostatná kresba a její creation metadata zůstaly stejné. Nevznikla nová PNG ani XML historie. Úplné RGBA obrazy všech 19 dotčených aktuálních i odložených stránek se shodují před a po, ostatních 47 XML je byteově shodných. Zachované obrázky včetně kánonu mají původní hashe; geometrie, pořadí, viditelnost a creation metadata všech ponechaných vrstev jsou beze změny. API vrací původní `canon-nurse.png` a současnou zdravotnici v P13W2. Žádné nové generování, úprava kresby nebo tiskové schválení. Ověření: `00_draft/archive/nurse-active-only-cleanup-2026-12-18/verification-final.json`.

Původ a ověření samotného přejmenování kánonu: `00_draft/archive/nurse-single-figure-cleanup-2026-12-18/verification-final.json`. Dřívější globální odstranění snapshotů zůstává v platnosti.
