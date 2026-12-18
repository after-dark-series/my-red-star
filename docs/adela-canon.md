# Adéla – kánon a kreslený storyboard

Jediná autorita pro vlastní podobu Adély je [Foglar canon-adela.png](../04_objects/adela/foglar/canon-adela.png).

- Cesta: `04_objects/adela/foglar/canon-adela.png`.
- Nativní rozměry: 285 × 869 RGBA.
- SHA-256: `66cfbeb4518d633a799eaecde0ec379dc2cd2ef74e80806bd450e715bcdc7b3f`.
- API: `GET /foglar/adela`, doslovný název PNG `canon-adela.png`.
- Volba: autor 18. 12. 2026 požaduje krátký název a Pythonem vyříznutou jedinou celou postavu.

Obrázek obsahuje jednu celou vlastní postavu včetně její původní hlavy, obou rukou, nohou a chodidel. Má tmavé vlasy s nízkým culíkem, vlastní oválnou tvář, obyčejnou plnější tělesnost a tenký náramek na vlastním levém kotníku. Autorské stáří je přesně 18 let.

Jde o přesný obdélníkový řez `[20, 65, 305, 934]` z dosavadního vlastního listu. Všechny výsledné pixely včetně alfy odpovídají 1:1 jak tomuto řezu, tak vlastní postavě ve schváleném společném originálu. Bez změny měřítka, barev, retuše nebo nové kresby. Samostatný panel hlavy ani titulek nejsou součástí aktuálního obrázku; další hlavový soubor se k nové tvorbě nepřikládá.

Tato jediná vlastní postava určuje vzhled Adély pro storyboard. Původní `04_objects/tent/ink/tent_ink.png` určuje techniku pera. Pózu, výraz, pohled, oblečení, obutí a zakrytí určuje konkrétní scéna. Starší avatar11 a dodatečný chmelový vzor12 byly na pokyn autora odstraněny; jejich skutečný původ a někdejší schválení zůstávají pouze jako metadata.

Aktuální identita, tvář, vlasy a tělesnost v `04_objects/adela/adela.yaml` i avatar v `orchestrator/creation-policy.yaml` ukazují na tentýž vlastní Foglar kánon. Hotové kresby scén se nepřepnuly.

Skutečný zjednodušený kreslený storyboard je [storyboard/canon-adela.png](../04_objects/adela/storyboard/canon-adela.png), dostupný přes `GET /storyboard/adela`. Má 725 × 2170 RGB, SHA-256 `f82120ad1b4bbb345cae3f46f6b89e724b2c45ee3a44f92271eba55091bd3fab`. Obsahuje jedinou celou stojící Adélu včetně obou prázdných rukou a bosých chodidel, vlastní tmavý culík a levý náramek; zapnutou dvoukapsovou košili, šátek, pásek a krátkou černou sukni. Úsporné obrysy, čisté bílé plochy a minimum šrafování nahrazují těžší Foglar detaily.

Storyboard vznikl jedním skutečným voláním vestavěného `image_gen` ze dvou přímých příloh: vlastní aktuální Foglar kánon a celý původní `tent_ink.png` pro techniku pera. Žádná jiná postava ani její storyboard nebyly modelovou přílohou. Nativní výstup je zachovaný bez retuše, ořezu, změny měřítka nebo normalizace barev. Je to autorem vyžádaná pracovní reference; nové přesné pixely nejsou vydávané za autorem schválené. Foglar identita zůstává beze změny. Globální `storyboard_reference`, `storyboard_canon` a `styles.storyboard.default` nyní ukazují na tuto skutečnou kresbu.

Na výslovný pokyn autora byla celá Adélina složka `_history` včetně původního listu a samostatné hlavy trvale odstraněna. Staré pracovní odkazy v XML míří na současný Foglar kánon; redundantní hlavové reference zmizely. Původní cesty, hashe a skutečný původ zůstávají pouze jako metadata, smazané PNG se neobnovují. Vzhled stránek, vrstvy, jejich pořadí a geometrie i výběr kompozice zůstaly stejné; úplné buffery stran 2, 35 a 56 se shodují před a po. Nová historie snapshotů nevznikla.

Aktuální zadání a ověření: `prompts/adela-storyboard-cleanup-2026-12-18/storyboard.txt` a `00_draft/archive/adela-storyboard-cleanup-2026-12-18/verification-final.json`.

Původ a ověření: `00_draft/archive/Adela-single-figure-canon-2026-12-18/creation.json` a `verification-final.json`. Nula volání modelu, jeden lokální řez; původní schválení zůstávají zachována.

Pracovní `04_objects/adela/foglar/` nyní obsahuje přesně 15 PNG: `canon-adela.png` a 14 skutečně používaných kreseb, včetně použití v odložených scénách. Názvy jsou malými písmeny a scény mají tvar `p<strana>w<okno>-adela.png`. Aktivní společná kresba Daniela a Adély zůstává celá v `04_objects/daniel/foglar/p56w2-daniel-adela.png`. Samostatný kreslený storyboard zůstává ve své složce.

Autor výslovně nařídil smazat `p1w2-adela-03.png` a `p1w3-adela-03.png`, přepojit starý avatar na aktuální kánon a ponechat jen používané kresby. Celkem bylo trvale smazáno 26 nepoužívaných PNG (24 603 106 logických bajtů), odstraněno 15 vypnutých renderovacích uzlů a uklizeny osiřelé katalogové karty. Žádné PNG ani XML kopie nebyly odloženy do nové historie. Aktuální tělová, oděvní a pracovní XML reference používají `canon-adela.png`; starý dodatečný vizuální vzor `hop_field` byl vyřazen. Oblečení a zadání existujících scén se neměnily. Úplné RGBA obrazy všech 17 dotčených aktuálních i odložených stránek se shodují před a po; nativní Foglar kánon a storyboard mají stejné hashe jako výše. Ověření: `00_draft/archive/adela-active-only-cleanup-2026-12-18/verification-final.json`.

Tři nepoužívaná schémata postcard, starý společný referenční list a nepoužívaný detail náramku byly odstraněny při předchozím úklidu. Složka `source/` se nevrací. Malý editovatelný SVG zápis hvězdy zůstává pouze jako technická metadata v `state_references.star_mark_geometry.editable_svg`; nepoužívané samostatné PNG hvězdy bylo nyní smazáno. Obě viditelné verze scény s hvězdou jsou zachovány. Ověření předchozího úklidu: `00_draft/archive/Adela-foglar-clean-library-2026-12-18/verification-final.json`.

Historická kontrola komiksu před pozdějším přeskládáním stránek: [přehled 77 relevantních oken](../exports/reviews/Adela-cleanup-consistency-2026-12-17/index.html). Tehdejší P7W1, P15W2 a P29W3 měly odlišnější stylizaci tváře k posouzení. Rozdíly bílého/krémového papíru ve 12 oknech patřily ke společnému filtru po skládání. Z auditu nevznikly žádné překreslené postavy. Obě ponechané verze hvězdy zůstávají chráněné.

Upřesnění autora ke storyboardu: jde o rozpoznatelnou zjednodušenou obrysovou kresbu blízkou Foglaru, s omezeným stínováním a případně prázdnou tváří, nikoli o geometrickou figuru. Nový stojící list ukazuje tuto kreslicí úroveň; není automaticky storyboardem každé konkrétní scény a pózy.

## Původ první tmavé plavkové varianty

Na přímý pokyn autora vznikla samostatná [plavková varianta](../04_objects/adela/foglar/canon-adela-swimwear.png): celá stojící dospělá Adéla v jednoduchých tmavých neprůhledných dvoudílných plavkách, bosá, s vlastním nízkým culíkem a náramkem na levém kotníku. Katalogová varianta `styles.foglar.swimwear`, API `GET /foglar/adela/swimwear`.

Jde o autorem vyžádaný pracovní oděvní kánon. Nové přesné pixely zatím nejsou autorem schválené; jediná vlastní identita v `canon-adela.png`, původní storyboard i všechny stránky zůstávají beze změny. Jedno skutečné volání vestavěného ImageGenu použilo tři nativní přílohy: vlastní aktuální kánon jako identitu, vlastní skutečný kreslený storyboard pro čelní postoj a celý původní tent_ink pro techniku pera. Žádné cizí postavy ani hotové společné scény nebyly vstupem.

Nativní výstup má 724 × 2172 RGB, SHA-256 `fdca443b8bb3ea2c8aa4018077e03478eddc1a2ee967805b517f946237d10bbb`. Bajty jsou převzaty beze změny; bez retuše, ořezu, změny měřítka nebo normalizace. Požadováno bylo 1536 × 3072 px a cíl 600 PPI; skutečný menší a užší návrat je evidován samostatně a neznamená schválení tisku v 600 PPI.

Podklady: `prompts/adela-swimwear-canon-2026-12-18/generate.txt`; původ a ověření: `00_draft/archive/adela-swimwear-canon-2026-12-18/{creation,lineage,verification-final}.json`.

## Aktuální plavková varianta: bílá

Autor výslovně zvolil bílé plavky. Aktuální `styles.foglar.swimwear` a `GET /foglar/adela/swimwear` nyní vracejí [canon-adela-swimwear-white.png](../04_objects/adela/foglar/canon-adela-swimwear-white.png). Jde o obyčejné neprůhledné bílé dvoudílné plavky stejného střihu; oba celé prázdné dlaně, bosá chodidla a vlastní levý náramek zůstávají v záběru. Původní tmavá varianta je zachovaná beze změny pod `swimwear-dark`, její skutečný původ nebyl přepsán.

Jedno nové volání vestavěného ImageGenu použilo pouze skutečný tmavý vlastní plavkový obrázek jako rodiče pro změnu barvy. Daniel nebyl modelovým vstupem: společný náhled zobrazuje jeho existující `canon-daniel-underwear.png` vedle nového bílého Adélina PNG pouze technickým rozložením a jednotným přepočtem celých předloh pro displej. Nové zdrojové PNG není lokálně retušované, oříznuté ani přepočítané. Volba bílé barvy není dodatečně vydávána za schválení nových přesných pixelů; vlastní hlavní identita, storyboard, stránky a tiskové schválení se nemění.

Původ a ověření: `00_draft/archive/adela-white-swimwear-comparison-2026-12-18/{creation,lineage,verification-final}.json`. Náhled: `exports/reviews/adela-white-swimwear-comparison-2026-12-18/daniel-adela-white-side-by-side.png`.
