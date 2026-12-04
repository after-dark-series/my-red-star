# Přenosná stránka {{PAGE}}

Čti `AGENTS.md` a `.sandbox/manifest.json`. Upravuj pouze zvolenou stránku a její
vlastní assety `PnWn-…`. Sdílené reference a runtime jsou pro návrat jen ke čtení.
Kanonický zdroj je `02_pages/pageN.xml`; nevytvářej paralelní prózu ani kód stránky.

Objekty jsou v `04_objects`, podmalby v `05_masks/<objekt>/<styl>/PnWn-<objekt>-mask.png`.
Zachovej canvas a registraci. Při nové masce doplň katalog příslušného objektu
v `05_masks`. `make render RENDER_PAGE=pageN` vytvoří pracovní `06_print/pageN.png`.
Tiskové náhledy se při návratu neimportují jako kanonická grafika.

Neměň manifest. Vrať ZIP příkazem `make sandbox`; import neprovádí vrácený kód
a zkontroluje rozsah, lokální změny i tiskové rozlišení.
