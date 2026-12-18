# Ostatní brigádníci — Foglar

Po úklidu přes `purge` (2026-12-18) zůstávají dvě skutečně používané samostatné postavy v P5W1:

- Levý brigádník: `04_objects/campers/foglar/p5w1-campers.png`, SHA-256 `bd244d7fd731781d88ad239626522eb5eae7d596f195594f24eb94c647cd27da`.
- Pravý brigádník: `04_objects/campers/foglar/p5w1-campers-02.png`, SHA-256 `934a5798ea04fd9c61454187027d12800c4a9a1a925f7d69e370dc111d2b446f`.

Oba nativy mají 1850 × 850 RGBA; jejich bajty, alfa a původní pracovní status jsou přesné. Samostatné globální kánony ani `default` dosud neexistovaly; úklid nevytváří nové kanonické nebo pixelové schválení.

Odstraněno šest nepoužívaných PNG (1 260 932 logických bajtů), šest katalogových karet (tři vlastní a tři duplicitní v Backgrounds), jedna vrstva vypnutá v obou režimech a tři zastaralé quality deklarace. Dva současné vlastní identitní odkazy jsou přepojené na odpovídající používanou postavu; další dva quality odkazy na současné cesty se stejným SHA. Skutečné historické LOCAL rodiče zůstávají v provenienci s původními SHA a recepty, jen jsou označené jako nedostupné. Tři skutečné lineage uzly v Backgrounds jsou označené jako odstraněné; cesty, SHA, hrany a evidence přesné. Smazané dříve autorem stažené P6W4 extrakce se neobnovují.

Celá strana 5 je RGBA, rozměry a DPI přesně shodná; ostatních 65 XML beze změny. Používané společné scény i chráněná okna zůstávají celé. Objects API vrací přesné bajty obou postav; sampling, registry a usage beze změny. Main/local `_history` neexistuje; žádné nové PNG/XML zálohy ani snapshoty. 0 MODEL / 0 lokálních obrazových operací; žádné nové schválení tisku.

Důkaz: `00_draft/archive/campers-active-only-cleanup-2026-12-18/verification-final.json`. Smazané varianty neobnovovat ze starých aliasů nebo dokladů.
