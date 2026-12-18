2026-12-18 — Pokračování na pokyn „Další“: odstraněno dalších 191 nepoužívaných Foglar kompozic, 473 karet a 105 ověřených externích originálů (celkem přibližně 818 MiB logických dat). Všechna XML a zachované zdroje přesné; kánony, ochrany, studie a souběžná práce ponechány. [Doklad](../00_draft/archive/unused-scenes-pass2-2026-12-18/README.md).

# Jednotný úklid projektu

## Vyřazené nepoužívané scény — 18. 12. 2026

Na výslovný pokyn autora bylo trvale odstraněno 23 nepoužívaných odložených
oken a 99 jejich výhradních PNG. Osm původních odložených dokumentů už neexistuje.
Sedm oken s `Protected` zůstává pouze ve třech zmenšených dokumentech
`02_pages/protected-retained/`; nejsou součástí aktuálního komiksu a nevstupují
do kontroly ani oprav jeho kánonu. Ochrana jejich zdrojů nadále platí.

Aktuální stránky vždy načítej přes `orchestrator.workspace.pages()`:
kořenové `02_pages/page<číslo>.xml`, při tomto úklidu 57 stran / 118 oken.
Rekurzivní průchod XML slouží kontrole závislostí a ochrany, neurčuje seznam
scén ke čtení či opravě. Historické doklady neautorizují obnovu odstraněných
scén nebo obrázků. Při posuzování cest ověř i fyzickou totožnost souboru:
na Macu mohou různě velká písmena odkazovat na tentýž používaný zdroj.

Byly odstraněny také výstupy a náhledy mylné opravy tří odložených Petřiných
scén. Skutečné původní MODEL počty, cesty, SHA a ancestry zůstaly metadaty;
žádný aktuální avatar ani používaná kresba nebyly nahrazeny.
Doklad: `00_draft/archive/retire-unused-scenes-2026-12-18/verification-final.json`.

## Běžný automatický úklid

`make purge` provede celý automaticky bezpečný rozsah podle jedné politiky.
Nezastavuje po několika souborech ani podle dosažené úspory. Každý soubor dostane
stav a důvod; chráněné velké adresáře se vykazují souhrnně.

```sh
make purge-plan     # pouze inventář a přesný plán, bez mazání obrazových dat
make purge          # celý plán, ověření, provedení a závěrečný inventář
make purge-status   # výsledek posledního běhu včetně zbývající práce
```

`make purge-apply` provede už uložený plán. Pokud se změnily jeho soubory,
zachované kopie, vstupní dokumenty nebo pravidla, provedení odmítne. Nová nesouvisející
práce se do starého schváleného seznamu automaticky nepřidává.

## Pevná pravidla verze 1

Pravidla a ochranná lhůta jsou v `orchestrator/purge_policy.json`.

| Druh dat | Automatické rozhodnutí |
|---|---|
| Staré obrazové cache zobrazení | Smazat; aplikace podporuje chybějící cache a znovu ji vytvoří. |
| Přesné kopie pracovních/exportních obrázků | Smazat kopii až po ověření shodného SHA-256 zachovaného souboru. |
| Kopie PNG uloženého v zachovaném ORA/ZIP | Smazat volnou kopii po ověření původních zakódovaných bajtů členu archivu. |
| Staré pracovní kopie XML/YAML/JSON a historické zálohy | Bezeztrátově gzip; uložit původní cestu, hash a zachovaný soubor. |
| Živé i zapamatované vrstvy, kánony, skutečné zdroje, masky | Zachovat podle společného grafu závislostí a aktuálních referencí. |
| Podklady pro ověřené znovuvykreslení a kopie nahrazující smazané externí originály | Výslovně chránit. |
| Jedinečná kresba bez průkazného důvodu odstranění | Zařadit k rozhodnutí; automat ji neodmítá podle názvu nebo stáří. |
| Soubory změněné během poslední hodiny | Odložit; lhůta je nastavitelná. |
| Git historie, prostředí, nastavení, další projekty a externí soubory | Automaticky nemazat. |

Sémantické mazání variant z knihoven postav patří do samostatně vyhodnocené sady,
včetně katalogů a vypnutých XML vrstev. `make purge` nepovažuje samotnou absenci
živé vrstvy za důkaz nepotřebnosti. Rozpracované artové alternativy zůstávají.
Pixelově podobné soubory s různými původními bajty se automaticky nededuplikují.
Individuální důkazy obnovitelnosti starých náhledů zůstávají součástí doložených
historických receptů; jejich zdroje se chrání.

## Co znamená hotovo

Ve `exports/maintenance/purge/README.md` je jeden přehled pro celý projekt a
jednotlivé oblasti, včetně knihoven postav. Obsahuje počty a velikosti:

- `delete` / `compress`: celý právě způsobilý automatický rozsah;
- `keep`: chráněná a potřebná data;
- `defer`: nedávná práce;
- `review`: položky bez bezpečného automatického rozhodnutí.

Po provedení se celý inventář ověří znovu. **Automatický rozsah je dokončený,
když zbývá 0 způsobilých operací a nejsou chyby kontroly závislostí.** Počet
`review` a `defer` se nesmí vydávat za nulu nebo za dokončené rozhodnutí o kresbách.
Při nezměněných datech, pravidlech a časové způsobilosti je další běh bez práce.
Nově vytvořené cache, změněné podklady nebo uplynutí ochranné lhůty jsou nové
okolnosti a v inventáři se projeví.

## Ověření a provoz

Plán má otisk inventáře a pravidel; před zápisem se znovu přepočítá. Úklid drží
plánovací zámek, respektuje běžící generování a před odstraněním i po něm ověřuje
zachované kopie. Nezasahuje do aktuálních XML, katalogů ani originálních kreseb.
Změny se nejprve přejmenují do omezeného pracovního rollbacku. Trvalý deník umí
po přerušení vrátit rozpracovanou transakci nebo dokončit už ověřený commit.
Záznam dokončeného mazání vzniká před odstraněním rollbacku.

Poslední inventář a přehled se přepisují, nikoli kopírují do další hromady záloh.
Historický záznam přibývá jen pro běh, který skutečně změnil data. Index hashů
obsahuje pouze cesty, stat a SHA-256, žádné obrázky. Není zapnutý žádný nový cron,
služba ani automatické spouštění po generování.
Zachované kopie uvedené ve starších záznamech mazání zůstávají chráněné i při
dalších bězích, aby cesty pro obnovu nepřestaly platit.
