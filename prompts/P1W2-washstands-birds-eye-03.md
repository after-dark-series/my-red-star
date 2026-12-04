# P1W2 — vyšší pohled od Daniela ze stromu

Vestavěný ImageGen. Autor přijímá navrženou scénu a žádá podstatně ptačejší perspektivu, aby bylo jasné, co Daniel vidí ze stromu. Nový návrh mění kameru, zachovává postavy/oblečení/gesta a stejné umývárky. Obě ženy přesně18 let; žádné nové globální schválení avatarů ani automatická aktivace nové kresby.

## Prohlédnuté vstupy v pořadí

- `03_composition/foglar/001/P1W2-02.png` — BINDING edit target: same two exactly18 women/identities, ordinary bras and intact shorts, actions, removed shirt, shared washstand/privacy screens; camera changes to high tree POV; SHA256 `ac7e87b2228658e32fc148ed7a90adf09724993b5d65570f4c458476674dd147`.
- `04_objects/tent/ink/tent_ink.png` — Actual pen technique ONLY, no imported people/scenery/tint; SHA256 `5e726b146f6c9ef44a35bc84c1154452dd0c50126e09221e583b4a6bd327efb8`.

## Přesný prompt

```text
Use case: precise-object-edit / continuity-preserving camera revision. Produce ONE NEW version of the FIRST attached comic panel, near-square aspect758:713 (about1.06:1). Same PETRA and ADÉLA at the same temporary outdoor camp washstand, now seen from DANIEL'S HIGH TREE VANTAGE looking steeply DOWN. Keep the scene's ordinary modest tone and the same real underwear/shorts, faces, own hands/actions and props. Both women are EXACTLY18 YEARS OLD, fresh youthful smooth faces, soft features and ordinary young builds.

THE REQUESTED CHANGE IS THE CAMERA. Move it several metres ABOVE the women, outside and above the canvas screen, looking DOWN at about60–70 degrees below horizontal. A clearly bird's-eye / strong high-angle view from the tree established in the preceding panel. This must be a substantial real perspective change, not the same eye-level drawing with a slightly tilted trough. The reader should immediately understand that this is WHAT DANIEL CAN SEE looking DOWN FROM HIS BRANCH. No boy or body part of Daniel is drawn; at most a small unfussy cluster of near leaves/one twig at the extreme upper-left edge hints at the tree vantage, never covering either woman's head.

MAKE HEIGHT UNMISTAKABLE: see TOPS of both heads and shoulders, broad TOP planes of the wooden rim/shelf, the full INSIDE of the galvanized washing trough and the tops of taps. The trough runs diagonally across the image plane. Ground/grass/rough boards beneath the women occupy the background and gaps; vertical screen posts are naturally foreshortened, seen from above, with the top edges of canvas screens below the elevated camera. There is NO horizon or sky band. Head/shoulder mass is nearer camera and bodies/legs foreshorten toward the ground. Show enough of feet/lower legs or their ground placement to read the downward depth, rather than keeping the former flat head-to-knee front elevation. Keep heads and all own hands fully inside canvas. Do not merely rotate the whole image or simulate height with a border.

LOCK THE TWO FRIENDS AND THEIR ORIENTATION: PETRA remains IMAGE LEFT nearer camera, body genuinely seen from three-quarter BACK; own light/blonde wavy LOW PONYTAIL, own pale high-waisted belted cuffed SHORTS and plain opaque cotton BRA. Her two straps and ordinary rear band/fastening remain clear from above/back. One own hand rests on left trough rim; her other own hand makes the same small relaxed conversational palm gesture. She turns head naturally RIGHT toward Adéla; only part of her profile is seen beneath the crown of her head. Do not turn her chest to viewer or raise arms theatrically.

ADÉLA remains IMAGE RIGHT, on the other side of their conversation at comparable ground depth. Her torso faces generally TOWARD the camera side, so the reader sees the FRONT of her own normal fully opaque two-cup cotton BRA, shoulder straps and underbust band FROM ABOVE, with natural foreshortening. Preserve her own darker side-parted LOW PONYTAIL, distinctive face/brows, intact darker high-waisted belted cuffed SHORTS and relaxed conversational smile. She looks toward PETRA, not upward at camera or reader. One own hand rests on trough rim and the other holds the already removed pale T-SHIRT loosely BESIDE her own hip, exactly the same action. No shirt over head, no changing shorts or bra adjustment. Keep natural full coverage; no transparency, nipples, pushed cleavage, bandages, bandeau, swimsuit, lace outfit, exaggerated arch or glamour posing. Four coherent own hands total, each connected to correct own arm/shoulder, two coherent legs per woman, no merged limbs.

Preserve the same simple galvanized trough with two taps on rough wood stand, small soap dish/shelf and removed clothes/neckerchief, plain towel, pale CANVAS privacy screens on temporary posts and ordinary camp ground. Reproject these SAME things from the high camera; do not replace with a tiled bathroom, permanent cabin, mirror, new people, extra undressing or shower. The women remain occupied in their calm everyday conversation. This revision explicitly replaces the previous eye-level viewpoint with the elevated tree POV while preserving their approved direction of conversation and modest clothing.

FIRST image is the only scene/identity/wardrobe edit target, not a pose lineup or new character design. SECOND image is actual tent_ink PEN TECHNIQUE ONLY: variable hand-drawn black contours, selective solid black shadow masses, quiet WHITE interiors and sparse directional hatching. Use same pen hand on people/wood/metal/canvas, avoid gray smooth modeling or dense engraved crosshatching. Do not import any tent characters/objects or paper color from reference2. Complete black ink on opaque pure WHITE, one whole near-square panel. NO lettering, bubbles, captions, panel border, watermark or split panels.
```

Vstupy zmrazené před generováním v `00_draft/storyplot/P1W2-washstands-birds-eye-56/frozen-inputs.json`. Celá skupina obou žen, vlastních rukou, držených oděvů a kontaktního žlabu/rekvizit je i dál jeden běžný Petra objekt; žádná dekompozice nyní.

## Výsledek a ověření

`03_composition/foglar/001/P1W2-03.png`, nativní1293×1216RGB, SHA256 `34097b99ac0aed445d342c757f902f677d48f63e3286080a36d2636900ea6d2f`. Přesná kopie vrácených bajtů bez změny alphy/rozměrů; žádný ořez nebo převzorkování. Stránkový rovnoměrný overscan2,5% schovává tenký generovaný obrys pod pravý rám, přibližně499effectivePPI. Nový vysoký úhel ukazuje temena/ramena, vnitřek žlabu a zem s chodidly; nejde o pixelově identickou úpravu mimo kameru.

Pouze vypnutá kandidátní karta a neměnný derivedFrom02 snapshot v živém XML. Všech šest původních snapshotů, aktivní P1W1, ostatní okna, jejich texty a výběry zůstaly přesně zachované. Celá živá stránka pixelově odpovídá předchozí verzi. Návrh prošel kontrolou rámů a minimem300PPI;600PPI výrobní cíl/tiskové schválení čekají. Náhled `exports/P1W2-washstands-birds-eye-56/P1W2-proposal.png`; úplné doklady `00_draft/storyplot/P1W2-washstands-birds-eye-56/verification.json`.

## Výslovné použití — 2026-11-24

Autor „pouzi“ schválil poslední vyšší pohled03. Je nyní aktivní ve druhém okně v přesném ukázaném umístění, beze změny PNG/alpha nebo nového generování. Původní02 a starší návrhy zůstávají historií; všech7 frozen snapshotů je neměnných. P1W1 se nemění, P1W3–P1W5 jsou stále volné. Konkrétní repliky zatím nejsou zadané. Aktuální scéna/story/plot odrážejí umývárky a Danielův výhled ze stromu. Doklady `00_draft/storyplot/P1W2-birds-eye-activation-57/activation.json`; aktivní náhled `exports/P1W2-birds-eye-activation-57/P1W2-active.png`.
