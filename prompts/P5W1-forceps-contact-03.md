# P5W1 — přesný dotyk pinzety na boku

2026-11-22. Druhá kontrola ukázala hroty na obrysu Danielova předloktí asi 40 px vpravo od existující odřeniny. Technický kontrolní podklad označuje skutečný bod kroužkem; není to autorský Marker ani změna produkční kresby. Ve výstupu značky nejsou. Vestavěný ImageGen opravuje pouze pinzetu a úchop, samotný původní Daniel se nemění.

```text
Use case: precise-object-edit.
Obraz 1 je tvoje samostatná transparentní vrstva zdravotnice, Petry a Spikea, canvas 1866 × 843. Obraz 2 je JEN TECHNICKÁ REGISTRAČNÍ UKÁZKA se stejnou postavou Daniela a ČERVENÝM KROUŽKEM v již existující odřenině jeho boku. Červená šipka ukazuje právě do tohoto kroužku. Obraz 2 nepatří do výsledku, neobkresluj z něj Daniela nebo nábytek.

Oprav pouze malou PINZETU V PRAVÉ PRACOVNÍ RUKAVICI. Její hroty stále míří příliš doprava na černý spodní obrys Danielova předloktí, MIMO KROUŽEK. Natoč nástroj tak, aby DVA JEMNÉ HROTY KONČILY PŘÍMO UVNITŘ ČERVENÉHO KROUŽKU, u černé tečky odřeniny kolem x=1487,y=350. Nesmí se dotýkat Danielova předloktí vpravo od kroužku. Odtud má být vidět čitelný krátký kovový pár hrotů k jejím prstům.

Zachovej nynější polohu pravé pracovní rukavice a předloktí. Pro dosažení kroužku nech pinzetu mířit OD JEJÍHO ÚCHOPU VZHŮRU A TROCHU DOLEVA, tedy opačně než nynější šikmý směr doprava. Přirozeně se smí nepatrně přetočit palec a ukazovák v rukavici, pouze pokud je to třeba pro opravdový úchop pinzety. Jediná malá pinzeta, právě dvě její jemné kovové špičky, žádná třetí ruka. Bod dotyku je povrchová odřenina boku pod žebry nad kyčlí, žádný vpich nebo nová rána.

Všechno ostatní v obraze 1 zůstává: celé tři dospělé postavy PŘESNĚ 18 LET, jejich tváře, těla a vlastní končetiny, spodní ručník, horní levá podpůrná rukavice, všechny souřadnice a měřítka. ŽÁDNÝ DANIEL nebo fragment jeho kůže, ruky, prádla a nohou. Žádná červená značka, šipka, pozadí, nábytek nebo text do výstupu. Zachovej původní celý průhledný canvas 1866 × 843 s alpha=0 mimo vlastní kresbu a krycí bílými vnitřky. Jen otoč tuto jednu pinzetu, aby její konce dosedly do označené staré odřeniny.
```

## Native output record

```json
{
  "mode": "built-in-imagegen",
  "image": "04_objects/nurse/foglar/P5W1-nurse-03.png",
  "sha256": "41933b8f6ded5c484a6357f7bf66f3ebc7c034164c964868f94c14705d7ea90d",
  "native_size": [
    1866,
    843
  ],
  "original_source_image": "/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-fec47778-692a-4251-981a-521ff5a59e9d.png",
  "transparent_background": true,
  "attached_images_in_order": [
    {
      "image": "04_objects/nurse/foglar/P5W1-nurse-02.png",
      "sha256": "e870494e30d9f62d18326815e8cf625edfeb1c523c36cd8c43c5657a71054076"
    },
    {
      "image": "cache/P4-split-P5-treatment/P5W1-contact-target.png",
      "sha256": "290745b1e3bc1680f437f885e93cb6c091bc61d2c748a471e987ddb0e85bd7bf"
    }
  ],
  "generation_prompt_sha256": "00d1801318e4ff665881189bcbf2ca662228ccc4b4e6688444af12c3a6992a88",
  "sampling": "Original returned PNG bytes and alpha preserved; no crop, pixel repair, or resampling of stored artwork. Placement is page-level only.",
  "review": "Inactive author-review candidate; no production print approval.",
  "actual_result": "Forceps contact corrected, but 32 visible red guide pixels remained; retained as inactive history."
}
```
