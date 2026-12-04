# P5W1 — odstranění barevného zbytku vodítka

2026-11-22. Třetí oprava již míří do odřeniny, ale obsahuje 32 viditelných červených pixelů z technického vodítka. Vestavěný ImageGen odstraňuje pouze barvu a zachovává polohu nástroje. Původní výstup zůstává historií.

```text
Use case: precise-object-edit.
Edituj pouze barevné zbytky v této hotové transparentní perokresbě. Vyčisti ji do ČISTÉ ČERNOBÍLÉ ŠEDOTÓNOVÉ KRESBY: odstraň všechny červené, hnědočervené nebo oranžové zbytky technické značky, zejména jemnou červenou čáru podél malé pinzety u pravé pracovní rukavice. Stejná malá kovová pinzeta má být výhradně černá/bílá/šedá; její aktuální svisle šikmý tvar, poloha a přesné hroty zůstávají NAPROSTO STEJNÉ, už správně míří do odřeniny v jiné vrstvě. Neposouvej ji zpět doprava, neotáčej ani nezkracuj. Neodstraň pinzetu nebo její hroty spolu s barvou; nahraď zbylou červenou černou/šedou linií odpovídající kovu.

NEMĚŇ ŽÁDNOU KRESBU NEBO ANATOMII: tatáž zdravotnice, Petra a Spike, všichni dospělí PŘESNĚ 18 LET, stejné hlavy, vlasy, tváře, vlastní dvě ruce a nohy, bílé oblečení a boty, obě rukavice, ručník i všechny kontaktní souřadnice. Žádný nový člověk, další ruka nebo kus Daniela. Zachovej skutečně průhledné okolí alpha=0, krycí bílé vnitřky a celou původní registraci canvasu 1866 × 843. Žádný šedý/černý podklad, rám nebo text, žádný ořez ani centrování. Jediná změna je odstranění barevné příměsi technického vodítka, celá výsledná kresba má mít R=G=B.
```

## Native output record

```json
{
  "mode": "built-in-imagegen",
  "image": "04_objects/nurse/foglar/P5W1-nurse-04.png",
  "sha256": "0d51276fcce6ea3dd4c2521af178e4eff49afa8dbdd958d4f785704de4e3a25d",
  "native_size": [
    1866,
    843
  ],
  "original_source_image": "/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-7c05c7da-c67c-42a7-aa0d-36b66f773e9a.png",
  "transparent_background": true,
  "attached_images_in_order": [
    {
      "image": "04_objects/nurse/foglar/P5W1-nurse-03.png",
      "sha256": "41933b8f6ded5c484a6357f7bf66f3ebc7c034164c964868f94c14705d7ea90d"
    }
  ],
  "generation_prompt_sha256": "fe82ede911d1eb39879630196226aa3f29f830628fc444e823a3e2b3f4c2f710",
  "sampling": "Original returned PNG bytes and alpha preserved; no crop, pixel repair, or resampling of stored artwork. Placement is page-level only.",
  "review": "Inactive author-review candidate; no production print approval.",
  "actual_result": "Correct forceps contact retained; visible saturated red count is zero. Minor regenerated contours differ; do not claim pixel identity."
}
```
