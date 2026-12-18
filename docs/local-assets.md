# Místní obrazové varianty

Nové pokusy a obrázky bez aktivního použití patří do `_local_assets/`, který je
ignorovaný Gitem. Zrcadlí původní adresáře `03_composition`, `04_objects` a
`05_masks`. XML, katalogy i rodokmen dál používají původní logické cesty.
`render.assets.resolve(root, path)` vyhledá skutečný soubor v obou umístěních.
Knihovna, výběr variant a náhledy procházejí obě místa.

Uložení stránky automaticky přepočítá použití v celém projektu. Zapnuté vrstvy,
zapamatovaná skladba Layers, vybrané kompozice, kánony a jejich skutečné zdroje
zůstávají verzované. Vypnutá poslední instance bez jiné závislosti se přesune do
místního skladu; zapnutí ji vrátí zpátky. Základní rodiny rámů a pozadí zůstávají
dostupné i v novém klonu. Další výjimku lze uvést v `pins` v konfiguraci
`orchestrator/asset_storage.json` nebo jako `storage_pin: true` u položky katalogu.

Generování přes CLI a HTTP po dokončení odloží nepoužité výsledky automaticky.
Pro vlastní import nebo vestavěný generátor publikuj původní PNG bez změny bajtů:

```python
from orchestrator.planning import locked
from orchestrator.asset_storage import publish

with locked(root):
    logical_name = publish(root, "04_objects/nurse/foglar/new-trial.png", png_bytes)
```

Po ruční změně katalogu, schválení kánonu nebo importu staršího pracovního postupu
spusť synchronizaci:

```sh
.venv/bin/python -m orchestrator.asset_storage --dry-run
.venv/bin/python -m orchestrator.asset_storage
```

Přesuny zachovávají celé PNG, jejich hash i původ. Při chybě se přesuny vracejí.
Kolize dvou umístění a změněný hash se hlásí jako chyba; nepřepisují se potichu.
Pouhý náhled nic nepřesouvá. Schválenou úpravu existující místní varianty lze
připravit pomocí `promote` pod plánovacím zámkem a po dokončení znovu synchronizovat.
Při běžícím generování se odložení souborů odloží do dokončení úlohy.

`orchestrator/local_assets.json` je malý verzovaný seznam místních cest, hashů a
velikostí. Původní obrázky se nekopírují do tohoto souboru. Jiný klon tak pozná,
které volitelné varianty nejsou lokálně dostupné, a zachová jejich historii.
Potřebné obrázky pro aktivní stránku zůstávají v Gitu. Původní již publikované
obrázky zůstávají také ve starší historii Gitu; tato funkce historii nepřepisuje.

Přesunuté dříve verzované PNG se v běžném `git status` projeví jako odstraněné
z verzované části. Obvyklý commit všech změn zachytí tato odstranění a index;
ignorovaný místní sklad nepřidá. Zapnuté varianty se naopak nabídnou jako nové
soubory. Není potřeba používat `git add -f`, symbolické odkazy ani měnit Git index
z obsluhy editoru.

## Přesuny mezi objekty

Když se mění vlastník obrázku, jeho nová logická cesta patří složce tohoto objektu. Přesná stará cesta a zachovaný hash se zapisují do `orchestrator/asset_relocations.json`. Neměnné tvorbové snapshoty, skutečné vstupy a rodokmeny si ponechávají původní cesty; `render.assets.resolve` je při čtení přeloží na současné umístění. Nejde o nové generování, duplikování kresby ani změnu jejího schválení.

Přesměrování používá i evidence místních variant a průchod skutečných rodičů při synchronizaci. Původní umístění se znovu nezakládá. Vlastníka společné kresby určuje dominantní postava či objekt; při shodě lze vlastníka zvolit. Každý obrázek zůstává celý.
