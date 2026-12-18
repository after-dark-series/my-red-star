# Kánony, obrazové knihovny a kompozice

Použij pro cílený úklid postavy nebo objektu a pro obrazové části celkového
purge. Jednotlivé knihovny posuzuj odděleně podle skutečného zadání. Výsledkem
je čistá pracovní knihovna se zachovaným obrazem komiksu, nikoli nová kresba.

## Zadání, rozsah a kánon

„Vyčisti nurse/foglar, nech canon-nurse.png a používané kresby, staré odkazy přepoj
a history smaž“ pověřuje provedením tohoto úklidu. Nevyžaduj znovu výběr již
zadané sady. Pouhý audit nebo návrh názvů není povolením k mazání. Smazání
`_history` nepředpokládej, pokud není součástí zadání.

Čti aktuální projektové instrukce, subjektový YAML katalog a dokumentaci.
Novější výslovný pokyn autora má přednost před staršími poznámkami o uchovávání
nepoužívaných variant. Při souběžné práci načítej aktuální stav znovu; starý návrh
nesmí přepsat nové obrázky, metadata nebo výběr kompozice. Dostupné specializované
nástroje pro identitu a render používej, pokud v daném projektu existují.

- Použij přesný autorem určený kánon a jeho nativní bajty. Ověř výchozí stylovou
  položku a vlastní identity/face/body/hair reference. Další aktuálně požadované
  oděvní či věkové kánony a výslovné výjimky zahrň do zachované sady. Staré
  `canonical: true` samo neurčuje dnešní autorovu volbu.
- Rozsah jedné knihovny nerozšiřuj na ostatní postavy, jiné styly, exporty nebo
  globální cache. Používané kresby, funkční přepínatelné alternativy, celé Face
  i Faceless mezistavy a výslovně odloženou práci zachovej.
- Storyboardy a podklady pro artovou verzi knihy, včetně akvarelu a realistických
  předloh, zachovej i bez současného renderu, pokud autor nepožaduje jejich úklid.
  Potřebný kanonický zdroj nesmí skončit pouze v ignorovaném archivu `exports`.
- Společnou používanou kresbu ponech celou, i když má několik postav, vodu nebo
  rekvizity. Nerozděluj ji kvůli vlastnictví složky. Nízké rozlišení, malý kontrast
  nebo jiný styl samy o sobě neznamenají nepotřebnost; purge není tisková oprava.
- Přejmenovávej jen v zadaném rozsahu. Respektuj autorův přesný název a velikost
  písmen. Scénické názvy odpovídají současnému stránkování, nikoli starému číslu
  v původním promptu; styl patří do adresáře. Nepřiřazuj kánonu smyšlené okno.

## Audit skutečného použití

Inventarizuj fyzické soubory i katalogové položky, včetně místního skladu, pokud
jej projekt používá. Normalizuj zaznamenané přesuny a původní logické názvy.
Prověř všechny aktuální **i odložené** stránky v `02_pages`:

- Viditelné renderovací uzly a zapamatované Layers: `disabled != "true"` **nebo**
  `layersDisabled == "false"`. Kontroluj `image` i `compositionSource`; samotné
  `disabled="true"` není důvod ke smazání.
- Vybrané Composition zdroje a skutečné obrazové vazby storyboardu. Samotný
  název souboru, katalogové `referenced_in`, stáří nebo nejvyšší číslo verze nejsou
  důkazem použití či nepotřebnosti.
- Okna s `protected="true"` a všechny jejich `protection/asset` podklady zachovej.
  Tag nikdy neodstraňuj kvůli úklidu ani hromadné opravě. Chráněnou kresbu nelze
  vypnout nebo nahradit; odemčení vyžaduje samostatný výslovný pokyn autora.
  Projektový auditor tyto podklady označuje `protected-artwork-native`.
- Vazby ostatních katalogů a profilů, sdílené kompozice, kontextové reference,
  Face/Faceless alternativy a potřebné zdroje deterministických úprav tónu.
- Recepty v `05_masks`, jejich zdroje a skutečné použití, živou runtime konfiguraci
  a další pracovní vstupy. Chráněná závislá kresba může vyžadovat zdánlivě
  nepoužitý zdroj. Někdejší MODEL rodič v provenienci není sám o sobě živou závislostí.

Rozlišuj pracovní reference a historii skutečného vzniku. Původní cesty, SHA,
vzorkování a skutečnou modelovou ancestry nefalšuj. Respektuj aktuální pravidla
pro historii a snapshoty; výslovně smazanou historii neobnovuj. Již chybějící
soubory a osiřelé katalogové karty vykazuj odděleně od nově odstraněných PNG.
Nejasný soubor ponech a pojmenuj chybějící důkaz.

Pokud se v `_history` skutečně používá kresba, kterou autor chce zachovat,
přesuň ji byteově přesně do pracovní knihovny a přepoj její skutečné použití.
Stojící kánon nesmí nahradit umístěnou scénickou kresbu a změnit obraz stránky.

### Auditní pomocník pro My Red Star

Použij projektový Python a [../scripts/audit_library.py](../scripts/audit_library.py).
Skript čte oba fyzické sklady, zaznamenané přesuny, current/deferred XML, katalogy
a recepty masek. Připravuje inventář, hashe a vazby; nic nemaže.
`candidate_unused` je návrh k posouzení vazeb, nikoli automatická fronta ke smazání.
V jiném projektu nejprve ověř kompatibilitu jeho schématu a `render.assets`.

```sh
.venv/bin/python /cesta/purge/scripts/audit_library.py \
  --root /cesta/k/my-red-star --subject nurse --style foglar \
  --canon 04_objects/nurse/foglar/canon-nurse.png --include-history \
  --output cache/codex/nurse-cleanup/audit.json
```

`--include-history` zahrnuje celou subjektovou `_history`; použij jej při zadaném
úklidu historie. Další chráněný soubor přidej pomocí opakovatelného `--keep`.
Bez `--canon` skript načte výchozí kánon daného stylu z katalogu. Neexistující
kánon je chyba, nikoli důvod nahradit jej jinou postavou. Výstup ukládej do
pracovní cache. Ověř také vlastní reference v `orchestrator/creation-policy.yaml`;
staré statusy nebo metadata nemají převážit aktuální autorovu volbu.

## Návrh a přepojení

U každého odstraňovaného nativu měj cestu, SHA-256, velikost, důvod a potřebné
vazby. U zachovaných kreseb dolož konkrétní použití nebo autorovu výjimku.
Prohlédni skutečné kandidáty a používané protějšky, případně na kontaktních
přehledech; při návrhu výběru je ukaž jako čitelné PNG přímo v konverzaci.
Pracovní přehled patří do projektové cache, trvale objednaná review do
`exports/reviews`. Než máš pověření ke změně, ponech kanonické soubory beze změny
a připrav jen návrh. Pokud již pověření máš, pokračuj bez nové schvalovací brány.

Připrav související metadata společně:

- Staré vlastní **identitní** `scene/object@source` a pracovní reference přepoj
  na současný vlastní kánon. U více postav ověř, komu reference patří. Redundantní
  hlavové či společné referenční tabule odstraň, pokud jejich roli pokrývají
  aktuální vlastní kánony. Nemaž popis scény nebo skutečný storyboard.
- Přepoj současné katalogové směry pro tělo, oděv, věk či vlasy, pokud ještě
  odkazují na odstraněný avatar. Vyřaď zadané nepoužívané návrhy a jejich aktuální
  pracovní reference. Původní přesné schválení nevydávej za nové schválení jiných
  pixelů.
- Odstraň jen nepotřebné uzly vypnuté v obou režimech. Zachovej všechny atributy,
  creation metadata, relativní pořadí, geometrii, klipy a viditelnost ponechaných
  renderovacích uzlů; výběr Composition zůstává stejný. Zastaralé dekompoziční
  výstupy a quality deklarace posuď zvlášť, nejsou důkazem aktivního použití.
- Uklid všechny katalogy odkazující na smazaný nativ, včetně duplicitních karet
  v Backgrounds nebo jiných subjektech a relevantních `archived_styles`.
  Vyřaď osiřelé recepty masek a příslušné záznamy místního skladu; v My Red Star
  jde o `orchestrator/local_assets.json`.
- V lineage označ odstraněné obrazové uzly jako nedostupné (`removed="true"`,
  `scope="archive"`). Skutečné původní cesty, SHA, hrany, evidence a MODEL vstupy
  zachovej jako metadata. Nepřesměruj historický alias na nový kánon s jiným SHA.
  Je-li nutné oddělit současnou referenci od někdejší přílohy, historický údaj
  jednoznačně pojmenuj a zachovej jeho původní hodnoty.

## Transakce a ověření

Znovu načti zdroje a vazby těsně před publikací a použij projektový zámek,
v My Red Star `orchestrator.planning.locked`. U vícesouborové transakce zajisti
omezený rollback. Využij ověřený Git baseline, paměť nebo jiný autorem dovolený
dočasný návrat; samotné smazání nesmí vytvářet další rasterový archiv.

Kanonické XML ukládej přes `render.edit.save_page`, nebo před publikováním celé
transakce zavolej `validate_page_change(..., before=...)`. V My Red Star samotné
odstranění OFF uzlů mění render signature; `save_page(sync_assets=False)` takovou
změnu odmítá. Ověřenou transakci lze publikovat atomicky bez plošné synchronizace
úložiště, která by zasáhla jiné knihovny.

Při pokynu „bez history“ nevytvářej nový rasterový archiv ani úplné before/proposed
XML kopie. Respektuj aktuální `retain_composition_snapshots`; dříve smazanou
historii neobnovuj. Metadata skutečného původu mohou zůstat bez smazaných obrázků.

- Před a po transakci porovnej celé pixelové buffery, rozměry, DPI a efektivní
  vzorkování všech dotčených renderovatelných stránek. V My Red Star použij
  `orchestrator.proof_cache.page_proof(root, path, raw_xml_bytes)` a přesné RGBA.
  Očekávej shodu; nečekanou změnu oprav nebo vrať. Plánovanou nevyrenderovanou
  stránku nevydávej za pixelově ověřenou.
- Ověř původní hashe zachovaných nativů, shodu ponechaných renderovacích uzlů,
  nepostižených stránek a chráněných politik. Pokud se nemění žádné používané
  XML ani raster, dolož nepřítomnost vazeb a shodu zachovaných souborů místo
  zbytečného renderování. Čistý úklid má 0 MODEL volání a 0 nových obrazových operací;
  nemění usage, raster provenance, kánonické pixely ani tiskové schválení.
- Zkontroluj oba sklady a skutečné chování knihovny. V My Red Star ověř
  `object_library.browse(root, '<subject>/<style>')` a `artwork.default`; veřejné
  API musí vracet přesné bajty a název kánonu. Při změně starých výstupů ověř
  i odpovídající současné `artwork.scene`.
- Zapiš malý důkaz ověření: odstraněné cesty/hashe/bajty, zachovaná použití,
  přepojení, počty PNG/karet/uzlů, výsledky porovnání a stav historie. V My Red Star
  patří do `00_draft/archive/<task>/verification-final.json`; aktualizuj dokumentaci
  postavy. Dočasné kontaktní přehledy a vlastní pomocníky ukliď.

Na závěr stručně řekni, který kánon a kolik používaných kreseb zůstalo, kolik
souborů/vrstev zmizelo a zda jsou dotčené stránky shodné. Pokud není co bezpečně
odstranit, nevytvářej kandidáty jen kvůli pokračování úklidu. Další postavu prověř
na autorovo zadání; commit a push nejsou automatickou součástí úklidu.
