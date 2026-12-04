# P1W3 — Petra zahlédne Daniela

Vestavěný ImageGen. Autor schválil dějové rozdělení pěti oken a žádá nyní třetí. Nový návrh navazuje na schválenou vysokou kameru umývárek P1W2: bližší Petra bere vlastní košili a podrážděně zvedá hlavu k Danielovi. Přesně18 let, platná vlastní identita. „Danieli!“ se sází odděleně skutečným písmem.

## Prohlédnuté vstupy v pořadí

- `03_composition/foglar/001/P1W2-03.png` — BINDING scene continuation: same elevated tree viewpoint, Petra/wardrobe, washstand/privacy screen/shelf shirt; move camera framing closer to Petra and change her action/expression; SHA256 `34097b99ac0aed445d342c757f902f677d48f63e3286080a36d2636900ea6d2f`.
- `04_objects/petra/foglar/petra-avatar-01.png` — APPROVED Petra face/hair/proportions identity and actual pale camp shirt to pick up, not its standing pose or worn-shirt state; SHA256 `9776a3b12808e654eecdced5b183a035cb1341b8a7e90a5904d9103ac8bc21dd`.
- `04_objects/tent/ink/tent_ink.png` — ACTUAL pen TECHNIQUE ONLY, no imported people/scenery/paper tint; SHA256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.

## Přesný prompt

```text
Use case: illustration-story / continuity-preserving next panel. Generate ONE NEW COMPLETE COMIC PANEL P1W3, near-square aspect758:713 (about1.06:1), black ink on opaque pure WHITE. This is the NEXT MOMENT after reference1, not a replacement or unrelated portrait. PETRA notices Daniel in the tree and calls up to him.

CAMERA AND CONTINUITY: keep the SAME clearly HIGH TREE VANTAGE looking steeply DOWN at the temporary outdoor camp washstand, as in image1, but move to a CLOSER SHOT OF PETRA. Reader shares Daniel's elevated direction of view. Petra remains at the LEFT end of the SAME diagonal galvanized trough/wood stand, her original folded pale shirt on the little LEFT shelf within own-hand reach, same soap/towel/canvas screens. The background is top planes of rim/trough/shelf and foreshortened ground/canvas, no horizon or eye-level view. A small near twig/leaf corner can continue the tree cue without hiding face. ADÉLA naturally remains OUTSIDE THE TIGHTER RIGHT CROP; do not insert a cut-off Adéla arm, duplicate helper or new person. No boy/Daniel/body part in the picture.

PETRA IS EXACTLY18 YEARS OLD. Preserve OWN approved youthful face from image2, same light/blonde wavy hair in LOW PONYTAIL, slim ordinary young build, soft features and smooth face. Do not recast as Adéla, age her up or invent a glamorous model. Her same plain opaque light cotton BRA and intact pale high-waisted belted cuffed SHORTS remain on. Natural modest coverage, recognizable two shoulder straps and rear band, no nudity/bandages/transparency, no lingerie posing or body emphasis. Her camp shirt is NOT yet worn: this panel prepares putting it on before the later confrontation.

ACTION: Petra has just noticed a movement in the leaves ABOVE/BEHIND her. Her BODY starts to TURN PARTLY toward the camera/tree while remaining broadly a THREE-QUARTER REAR/SIDE stance at the washstand. She lifts and turns her HEAD UP toward Daniel/high camera with natural neck/shoulder alignment, so her OWN recognizable FACE and angry/surprised eyes are READABLE FROM ABOVE. No anatomically extreme backward head twist: let shoulders/torso turn a little with the head. Her two EYES fix the same elevated target, brows drawn together and slightly raised, mouth OPEN naturally in a short sharp call. The expression is startled recognition becoming irritation: she has caught him watching, NOT a smile/flirt or delighted greeting. No grotesque scream or rage caricature.

Her OWN LEFT HAND has PICKED UP her own folded pale buttoned CAMP SHIRT from the small left shelf and holds the WHOLE soft shirt by its upper collar/shoulder area near her own waist/front. It is real loose folded clothing in her hand, not another arm or an outfit suddenly on her body. Her OWN RIGHT HAND rests on the adjacent trough/wood rim for balance as she turns; both complete own hands and true arm connections visible. Keep all contacts believable, no extra fingers/arms or hand gripping breast/underwear. Short natural held-shirt folds, collar/sleeve cues from image2; the shirt no longer remains duplicated on the shelf. Do not give her Adéla's removed T-shirt or dark scarf. Shelf may keep Adéla's scarf if that small part is still in crop.

FRAMING: closer head/shoulders/waist to upper or mid thighs, including BOTH own hands, full held shirt and enough rim/shelf to read the action. Her face is in LEFT/MIDDLE region, larger than in image1, full hair/ponytail inside frame. High camera remains unmistakable through top of head/shoulders and trough planes. Reserve a clean QUIET UPPER-RIGHT patch of pale canvas/ground, roughly quarter of width and top15–20% height, for later separate speech balloon “Danieli!”. NO head/hand or important contact in that patch. Do NOT draw any bubble or lettering yourself.

Image1 locks scene/position/wardrobe/height direction, but Petra's new turn/picked-up shirt/irritated call are the only action advance. Image2 locks her OWN face/hair/ordinary build and the shirt design ONLY; do not copy its eye-level model stance or put the shirt on her. Image3 actual tent_ink sets PEN TECHNIQUE ONLY: variable hand-drawn contours, selective solid black shadow shapes, quiet WHITE interiors and sparse directional hatching. One coherent hand across face/hair/cotton/wood/metal/canvas; avoid dense engraved crosshatching, smooth gray modeling or paper tint, do not import tent people/props. One whole natural comic scene, NO text, drawn bubbles, captions, border, watermark, split panels, new people or injury. Complete opaque white background, native output, no fake upscaling.
```

Vstupy zmrazené před generováním: `00_draft/storyplot/P1W3-petra-discovers-daniel-59/frozen-inputs.json`. Celý kontaktní objekt Petra zahrnuje vlastní ruce, drženou košili a kontaktní umývárku/rekvizity, prostředí samostatně. Žádná dekompozice ani automatická aktivace nyní.

## Výsledek a kontrola

Nativní `03_composition/foglar/001/P1W3.png`,1293×1217RGB, SHA256 `e6d4a7205b1a4dc997a4d290706cd5a00bde956d8a23a7ebb5bea56a759efc56`. Přesná kopie vrácených bajtů/alpha bez převzorkování nebo retuše. Stránkový rovnoměrný overscan2,5% schovává generovaný obrys pod skutečný rám; asi499,3effectivePPI,600PPI výrobní cíl/tiskové schválení čekají. Výstup drží košili vlastní pravou rukou a opírá se vlastní levou, opačně než nezávazné doporučení promptu; vlastní kontakty jsou úplné a přirozené.

Návrh obsahuje samostatný procedurální600PPI tvar bez textu a editovatelný TTF text „Danieli!“28pagepx. Obličej, obě ruce i držená košile jsou viditelné. Žádná duplicitní SVG bublina v návrhu, kontrola rámů a minimum300PPI prošly. Do živé stránky přibyl jen creation snapshot a vypnutá kandidátní kresba; celá hlavní stránka zůstala pixelově přesně stejná, oba schválené obrázky a budoucí dějový plán beze změny.

Čitelný náhled: `exports/P1W3-petra-discovers-daniel-59/P1W3-proposal.png`. Doklady, nativní hashe, skutečné fonty/rozměry a plná revize: `00_draft/storyplot/P1W3-petra-discovers-daniel-59/verification.json`.

## Schválení a aktivace — 2026-11-24

Autor „pouzi a podme na dalsi“ schvaluje poslední kresbu a „Danieli!“ v přesném zobrazeném umístění. P1W3 je nyní aktivní, nativní PNG/alpha beze změny, samostatná600PPI bublina a skutečné TTF písmo také aktivní. Celá aktivní stránka odpovídá poslednímu náhledu. P1W1/P1W2, další plány i všech8 frozen snapshotů se nemění. Doklady `00_draft/storyplot/P1W3-discovery-activation-60/activation.json`.
