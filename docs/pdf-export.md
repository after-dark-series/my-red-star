# Export komiksu do PDF

V `/export`, `/mac/export` nebo `/iphone/export` je předvolený **PDF — komiks**.
Vyber rozsah celých stránek a použij **Vytvořit aktuální PDF**. Příprava běží
v samostatném procesu na serveru. Po dokončení panel **Aktuální PDF** nabídne
**Stáhnout aktuální PDF**. Zobrazuje jen poslední přípravu. Když se zdroje změní,
starý odkaz zmizí a nové PDF vytvoříš stejným hlavním tlačítkem.

Aktuálnost se ověřuje proti uloženým SHA-256 zdrojových XML, kreseb a fontů i
verzím nástrojů. U celé knihy kontrola zahrnuje také nově přidané nebo odstraněné
stránky. Zastaralé a neověřené PDF nelze stáhnout ani dříve získaným odkazem.
Tlačítko **Zkontrolovat průběh přípravy** pouze načítá stav běžící přípravy.

Můžeš odejít na jinou stránku, zavřít prohlížeč nebo se připojit z jiného zařízení;
po návratu se stav načte ze serveru. Stažení aktuálního PDF už nic nevykresluje.
Obě hranice rozsahu jsou zahrnuté; stejné číslo vybere jednu stránku. Tlačítko
**Vybrat celou knihu** vybere všechny aktuální stránky v číselném pořadí.
TXT scénář a výběr oken zůstávají dostupné po přepnutí formátu.

Soubory a manifesty příprav jsou v lokální `cache/pdf-jobs/<id>/`.
Restart HTTP serveru samostatný proces nepřeruší; po ukončení samotného workeru
se zobrazí chyba a přípravu lze spustit znovu. Selhání nenabízí starší soubor.

API pro pozadí:

- `POST /export/pdf/jobs` s JSON `{}` nebo `{"page_from": 2, "page_to": 5}`
  ihned vrací `202` a stav úlohy. Stejný rozsah během přípravy vrací stejnou
  úlohu; jiný rozsah vrací `409`. Najednou běží jedna příprava PDF.
- `GET /export/pdf/jobs` vrací posledních deset příprav, nejnovější první; u hotových příprav `current` označuje shodu se zdroji (`true` / `false` / neověřené `null`). UI nabízí pouze poslední aktuální výsledek.
- `GET /export/pdf/jobs/<id>` vrací průběh nebo chybu i při zamčené knize.
- `GET /export/pdf/jobs/<id>/download` stáhne pouze úspěšně dokončený soubor,
  s ověřením jeho SHA-256 a aktuálnosti zdrojů (jinak `409`). PDF i manifest se publikují před stavem `ready`.

Původní synchronní API zůstává dostupné: `POST /export/pdf/download` s JSON `{}` nebo například
`{"page_from": 2, "page_to": 5}`. Server vrací přílohu `application/pdf`,
počet stránek a SHA-256 souboru i vstupů. Platný PDF soubor vzniká celý před
odesláním odpovědi; chyba nikdy nenabídne dřívější soubor jako nový výsledek.

Příkaz `make pdf` vytvoří `exports/my-red-star.pdf` a sousední JSON manifest.
Volitelné proměnné: `PDF_FROM`, `PDF_TO`, `PDF_OUTPUT`. Výstup musí ležet
v `exports/`. Soubor se vymění až po úspěšném sestavení.

## Co PDF obsahuje

- Aktuální viditelné vrstvy z kanonických `02_pages/pageN.xml`, se stejným
  rendererem jako náhledy, včetně písma, tónu papíru a rozpracovaných míst.
- Jednu PDF stranu pro každý vybraný dokument stránky. Fyzické rozměry jsou
  `šířka_px × 72 / DPI` a `výška_px × 72 / DPI` v PDF bodech; neroztahují se
  na jiný formát a nepřidávají se okraje.
- Bezztrátově vložené RGB obrazy v nativních rozměrech. Písmo zůstává součástí
  obrazu stránky; tento výstup neposkytuje samostatnou textovou/search vrstvu.
- Záložky v pořadí knihy. Manifest zaznamenává hashe XML, podkladů a fontů,
  verze rendereru/exportéru a knihoven i identitu hotového PDF.

Export nenačítá zastaralé PNG z `06_print`, nevolá AI a nemění XML, kresby,
schválení nebo tiskové podklady. Chybějící odvozené masky obnovuje stejným
postupem jako běžný renderer. Úpravy během sestavení jsou chráněné společným
zámkem; ruční změna vstupů mimo zámek vede k odmítnutí výsledku a novému pokusu.

Jde o pracovní PDF pro čtení. Není to CMYK/tiskový release a nevydává nové
schválení rozlišení. Dosavadní přísné kontroly `make print`/`make print-check`
zůstávají samostatné a jejich limity se nemění.
