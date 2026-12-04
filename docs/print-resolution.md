# Rozlišení a kontrola před commitem

Pre-commit porovnává poslední commit (`HEAD`) se soubory připravenými v Git
indexu. Pracovní kopie mimo index výsledek neovlivní. Kontrola posuzuje pouze
rozlišení nového, změněného nebo nově odkrytého viditelného obsahu.

- PNG: skutečné rozměry, doložené převzorkování a aktuální měřítko v XML.
  Ořez ani PNG DPI tag rozlišení nezvyšují.
- Text, čáry a textové náhrady scén: kontroluje se jejich raster vytvořený
  rendererem a skutečné měřítko. Při měřítku 1 mají DPI stránky. Textové náhrady
  s clipem se sázejí přímo do otvoru a nepřebírají měřítko budoucího obrázku.
  Výslovné zvětšení již rasterizovaného textu může DPI snížit stejně jako u PNG.
- Výsledný raster stránky musí mít pro změněný obsah také alespoň požadované
  DPI. Minimum je 300 nebo vyšší `printQuality@minimumPpi`.
- Změna sdíleného PNG nebo jeho sampling provenance se ověří ve všech aktivních
  použitích. Odstranění krycí vrstvy může nově odkrýt nekvalitní obrázek.

Kontrola nevyžaduje dokončené scény ani obrázky pro textová zadání. Nekontroluje
nezměněné starší nedostatky, obsahové schválení ani úplnost tiskových metadat.
Pokud XML skutečně používá PNG, musí být tento soubor v indexu dostupný; jinak
jeho DPI nelze změřit. Chybějící nebo zastaralý záznam měření sám commit
neblokuje a neuděluje obrázku vyšší DPI. Neplatné vstupy nelze tiše certifikovat.
Historický atribut `enforceOnCommit` se dále načítá kvůli kompatibilitě, ale
nerozšiřuje kontrolu nad rámec změněného obsahu.

`make print-check PRINT_PAGE=N`, `make print-audit` a `make print` jsou samostatné
audity celé stránky. Zachovávají své kontroly metadat a dokončenosti; jejich
výsledek se nepoužívá jako podmínka pro commit rozpracované práce.

Stejně se při commitu porovnává pokrytí otvorů rámů z alphy obrázků v `HEAD`
a indexu. Blokují nově nepokryté pixely, včetně nových děr vedle starší mezery
nebo jejího přesunu. Nezměněné starší mezery neblokují jiné úpravy a lze je
opravovat postupně. Odstranění podkladu nebo odebrání jeho označení `kind="panel"`
nadále odhalí chybějící výplň. Neplatný nebo otevřený rám je chyba kontroly.
`make frame-check FRAME_PAGE=N` zůstává úplným auditem všech mezer stránky.

Nově generované obrázky mají mít alespoň 600 efektivních DPI v plánovaném
umístění. To poskytuje rezervu pro zvětšení. Nejde o důvod odmítnout změněný
obsah, který splňuje tiskové minimum 300 DPI. Generované náhledy a případné
explicitně vyžádané reporty v `06_print/` nejsou verzovaná data.

Generované podmalby v `05_masks/` mají v Gitu recept a zdrojový PNG, nikoli svůj
odvozený PNG. Gate je z těchto dvou vstupů v indexu obnoví v dočasné složce;
pracovní kopii ani její ignorované PNG nepoužije. Ověří hashe zdroje i výsledku
a pak provede stejnou kontrolu alphy a DPI jako u objektů. Změna samotného receptu
nebo jeho zdroje znovu zkontroluje i nezměněnou uživatelskou stránku. Ruční masky
s `generated: false` musí být v indexu jako běžná grafika.
Operace `alpha-mask` přebírá vzorkování z doloženého
zdrojového PNG beze změny plátna. Neověřená historie zdroje zůstává neověřená.

## Výslovně schválené pracovní umístění pod minimem

Na přímý pokyn autora lze pro pracovní stránku ve stavu planned/generated předat do Python write API save_page/validate_page_change parametr working_approvals. Je to jednorázový souhlas pro konkrétní vrstvu: musí obsahovat důvod, skutečný SHA-256 PNG, přesné naměřené minimum PPI a working_placement_fingerprint svázaný se stránkou, její aperturou, DPI/politikou a kompletním renderovým transformem. Důvod a souhlas se uchovají v kanonických poznámkách a plném auditním záznamu změny. Bez tohoto parametru zůstává původní minimum beze změny.

Souhlas nepokrývá jiný zdroj, polohu, měřítko, sampling historii nebo jinou vrstvu. Výstupní stránka musí i nadále splnit300DPI, zdroj/effects/struktura a ostatní vrstvy se ověřují normálně. Výjimka nemění sampling evidence, XML minimum ani cílových600PPI. Tiskový audit a pre-commit gate se tímto parametrem neřídí a dál pravdivě vykazují podlimitní rozlišení; nejde o tiskové schválení nebo vytvoření nativního detailu.
