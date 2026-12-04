# P4W5 — samostatné usazení, zdravotnice jen ukazuje

2026-11-22. Autor upřesnil označení P4W5 a požádal aktivaci všech tří nových scén i tuto konkrétní opravu. Vestavěný ImageGen, editace původního čtverce bez dělení postav.

```text
Use case: precise-object-edit.
Asset type: hotová čtvercová komiksová kompozice P4W5, canvas 1254 × 1254.
Input images: Obraz 1 je EDITOVANÉ P4W5-08.png a určuje přesnou identitu obou lidí, původní kulisy, výřez a měřítko. Obraz 2 je tent_ink.png POUZE pro techniku pera, nikoli pro osoby, jejich účesy nebo polohy nábytku.

Změň pouze jednání a paže těchto dvou postav. Daniel i zdravotnice jsou dospělí PŘESNĚ 18 LET, hladké mladé dospělé tváře a obyčejné mladé postavy. DANIEL SI NA LEHÁTKO SEDÁ SÁM, ZDRAVOTNICE MU FYZICKY NEPOMÁHÁ. Danielova pánev už spočívá na stejném bližším okraji matrace a obě vlastní bosá chodidla zůstávají na podlaze. Zdravou LEVOU vlastní DLAŇ polož na matraci vedle jeho levé kyčle (vpravo v obraze), aby byla čitelná jeho vlastní opora při dosedání. Pravá vlastní ruka může uvolněně spočívat na jeho stehně. Nech ho přirozeně samostatně dosedat, s jedním souvislým trupem, pánví a dvěma normálně navazujícími stehny. Stejná hlava otočená doleva ke zdravotnici, stejný obličej a krátké rozcuchané tmavé vlasy. Celé bílé neprůhledné nepoškozené slipy a existující pravostranné povrchové nekrvavé odřeniny zachovat.

Zdravotnice stojí stále vlevo u lehátka, ale už Daniela NEDRŽÍ. ODSTRAŇ OBA JEJÍ PŮVODNÍ PODPŮRNÉ DOTYKY: rukavice za Danielovými zády a na jeho rameni vpravo musí úplně zmizet z jeho těla; přední rukavice se už nesmí dotýkat jeho předloktí. Odstraň i všechny zbytky původních prstů a předloktí v těchto místech, přirozeně dokonči jeho vlastní obrys a volnou kulisu. Zdravotnice má celkem právě DVĚ vlastní úplné PAŽE: jednu ruku v rukavici nyní směřuje jasným otevřeným ukazovacím gestem šikmo dolů k VOLNÉ BÍLÉ MATRACI mezi ní a Danielem, aby mu ukázala, KAM SI MÁ LEHNOUT. Mezi touto rukavicí a Danielem je zřetelná mezera. Druhou ruku v rukavici má u svého vlastního pasu nebo volně při vlastním těle. Žádná její ruka není schovaná za Danielem a žádná se ho nedotýká. Stejná mladá tvář, pohled na lehátko/Daniela, drdol, košile, opasek, sukně a dvě boty.

Zachovej jinak původní P4W5-08: stejnou kameru, celou velikost plátna, místo a měřítko hlav i těla, kotvení lehátka, polštář vpravo, truhlu vlevo, lavor na podlaze, stolek s miskou a obvazy v pravém popředí, stanové plachty a tyče. Nic nepřestavuj. Žádná Petra ani Spike do tohoto bližšího výřezu, žádná pinzeta ani nový ručník. Perokresba podle skutečného tent_ink: živé proměnlivé kontury, vybrané černé stíny, klidná bílá a řídké směrové šrafy; zachovat kresbu obličeje a odřenin z obrazu 1. Bílý neprůhledný podklad, žádný papírový barevný tón, rám nebo text. Jedinou dějovou změnou je jeho samostatné dosedání a její pouhé ukazování bez dotyku.
```

## Native output record

```json
{
  "image": "03_composition/foglar/004_005/P4W5-09.png",
  "sha256": "19ba2af240697fa8226ab5286bf1489239ba83fc0aae06d0583c5fa63439092f",
  "native_size": [
    1254,
    1254
  ],
  "mode": "RGB",
  "original_source_image": "/Users/landrisek/.codex/generated_images/01a1fdb9-eca0-7f23-b536-f62655a788be/exec-dbbc018a-7fd3-43d4-a47d-f17a4aee3891.png",
  "generation_mode": "built-in-imagegen",
  "references": [
    {
      "image": "03_composition/foglar/004_005/P4W5-08.png",
      "sha256": "dab4f7cf84b279f3ebc1b906d8b477250ef5c18c5d7f106879ccc40aa96412cd"
    },
    {
      "image": "04_objects/tent/ink/tent_ink.png",
      "sha256": "5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8"
    }
  ],
  "prompt": "prompts/P4W5-self-seat-09.md",
  "generation_prompt_sha256": "fbdf8bb4eba7910e4f532186e5d24d7de24f7ccb5a11e7e127b9afa421557933",
  "actual_result": "Daniel sits independently with own left palm on mattress, right hand on own thigh; nurse points to empty mattress with one glove, other arm down; no nurse-patient contact.",
  "sampling": "Native PNG bytes unchanged; page transform only; approximately 494 effective PPI. Production target 600 and print approval pending."
}
```
