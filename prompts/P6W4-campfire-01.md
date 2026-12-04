# P6W4 — večerní táborák, Spike s kytarou

2026-11-24. Autor žádá poslední okno strany 6 u táboráku a ptá se, kdo má hrát na kytaru. Návrh: Spike hraje, Daniel po ošetření poslouchá vedle Petry. Nová kresba vestavěným ImageGenem, k posouzení před aktivací. Žádné nové bubliny. Časová elipsa po návštěvě stanu z P6W3 dovoluje Danielovi čisté kraťasy a vrácené vlastní boty.

## Přesný anglický prompt

```text
Use case: illustration-story.
Create ONE NEW complete wide black-and-white comic illustration, P6W4, the final panel of page 6: an unhurried summer evening around a small campfire, after the three friends have stopped at their tent. This is a new scene, not an edit of the walking pose.

INPUT REFERENCES, in order:
1. P6W3-02: the established three people and their summer camp with simple canvas tents on low timber platforms and a forest edge. Keep identities and clothing continuity; change walking into relaxed sitting around a campfire at dusk. Do not carry over the towel or shoes in Petra's hands.
2. P6W2-02: additional identity and clothing reference only. Daniel is the short dark-haired young man wearing Spike's oversized light two-pocket shirt; Spike is the taller young man with tight dark curls and bare torso; Petra has light wavy hair in a low ponytail and her own light camp shirt and shorts. Do not include the nurse or the infirmary interior.
3. Actual tent_ink: PEN TECHNIQUE ONLY. Variable hand-drawn contours, selected solid black shadow shapes, quiet white areas and sparse directional hatching. Its people, interior arrangement and paper tint do not become this scene.
4. Approved Daniel ink study: his own short tousled dark hair with a loose irregular fringe, soft youthful facial identity and simple pen drawing only. Do not copy its pose, underwear or background. Daniel must not acquire Spike's dense repeated tight curls.

SCENE AND COMPOSITION:
A wide landscape panel, approximately 2.22:1. Eye-level three-quarter view of three friends seated on simple low logs or rustic camp benches around one small campfire. The whole group belongs to the same ground plane and comfortable conversational distance. Spike sits on the LEFT with ONE ordinary acoustic guitar across his lap; Daniel and Petra sit beside one another on the RIGHT, looking toward Spike and listening with small relaxed smiles. Keep every head and the guitar fully inside the image, with breathing room at the edges. The little fire is lower center foreground, away from all legs and clothes; no flames overlap bodies. Modest flames, a few sparks and a narrow ribbon of smoke. Behind them, the familiar plain canvas camp tents on low timber platforms and a quiet forest edge establish the same camp. Dusk and firelight are suggested through selected ink shadow masses and white illuminated faces, without drowning the illustration in dense hatching. A peaceful ending after a difficult afternoon. No mockery, no medical activity. Exactly these three identifiable foreground characters; other campers are outside the frame.

SPIKE:
Exactly 18 years old, fresh smooth face, soft youthful features and an ordinary slim young build, slightly taller than Daniel. His own dense tight dark curls. He is still shirtless, wearing his familiar pale drawstring shorts and both canvas shoes, because Daniel has his borrowed shirt. Natural seated posture. One complete acoustic guitar with a clearly readable body, sound hole, neck and tuning head. Spike has exactly TWO own arms and TWO own hands: his LEFT hand loosely forms a chord on the fretboard, his RIGHT hand naturally strums over the sound hole. The guitar rests convincingly on his thighs. He looks between his friends with a gentle easy smile; this is casual camp music, not a stage performance.

DANIEL:
Exactly 18 years old, fresh smooth youthful face, short tousled dark hair with a loose fringe, distinct from Spike's tight curls. He sits comfortably and a little carefully beside Petra, supported by the simple bench, with his own hands resting low and no guitar-playing movement of the recently abraded right arm. He now wears CLEAN INTACT OPAQUE DARK SHORTS obtained at their tent, plus the SAME oversized borrowed light two-pocket shirt from P6W3, fully buttoned from chest to lower hem. Both own arms are inside its overlong sleeves; the excess fabric remains softly gathered and cuffs reach the bases of his fingers. Both own canvas shoes have been returned to his feet. His pelvis and upper thighs are fully clothed. Small existing dry superficial non-bleeding abrasions may remain on his exposed RIGHT knee and lower leg only; do not paint wounds on the shirt, invent new injuries or add bandages. A small quiet smile, relaxed shoulders, listening to Spike: he belongs with his friends again. No towel, no nudity, no medical props.

PETRA:
Exactly 18 years old, fresh smooth face and soft youthful features. Her own light wavy hair in the established low ponytail. Same intact light two-pocket camp shirt with rolled sleeves, belt, rolled shorts and her own canvas shoes. Sits beside Daniel and listens to Spike with a small friendly smile. Her two OWN bare hands rest naturally on her own lap or knees; no gloves, towel, carried shoes or medical equipment. Do not merge her limbs with Daniel's. Keep all figure and prop contacts anatomically readable.

STYLE AND OUTPUT:
Complete opaque neutral BLACK-AND-WHITE pen-and-ink artwork on white paper areas. Hand-varied contours, restrained directional hatching, selected black tree/shadow masses, quiet white shapes. Follow the actual tent_ink pen technique; do not reproduce the denser fine engraving of the older identity pictures. No yellow/sepia paper or color: the warm paper tone is added separately in page composition. No text, letters, captions, music notes, speech balloons, empty balloons, frame, logo or watermark. One continuous final image, not multiple panels. Each person has exactly two connected legs and two own arms/hands, ordinary youthful proportions, fully readable faces.

Desired native canvas 3168 x 1426 pixels (approximately 2.22:1), for a 1584 x 713 page-pixel aperture at 600 effective PPI. Render genuine detail if this size is available; do not interpolate an old image or substitute a DPI metadata change. Preserve complete heads, feet, guitar and bench contacts within the composition.
```

## Skutečný výstup a stav

Vestavěný ImageGen vrátil nativní1870×841 RGB PNG. Kopie `03_composition/foglar/006_007/P6W4.png` je bajtově shodná s původním návratem, bez převzorkování, ořezu nebo úpravy kresby. SHA-256: `aaaf28fd57e246c6489b27d4af385a5a9b54576b6a265460c33ec6310977abf7`.

Nové P6W4 je široké okno ve třetím řádku, otvor82,1651,1666,2364. Kresba je připravená na x81.30677764565996/y1651/uniformscale0.8478002378121284, ale zůstává vypnutým návrhem k posouzení. Samostatný náhled ji ukazuje v rámečku se stejným zažloutnutím jako zbytek strany. Současná tři okna ani jejich vrstvy a frozen vstupy se nemění. Scéna je beze slov; Spike s kytarou je návrh této revize, nikoli dříve doložená postavová vlastnost.

Skutečné vzorkování je asi354efektivníchPPI,600PPI výrobní cíl a tiskové schválení zůstávají otevřené. Večer je naznačen lehce; obloha není noční černá plocha. Kontrola pokrytí rámu a minima/XML prošla i pro připravený obraz. Úplná kompozice zůstává pohromadě; žádné postavy ani kontakty nebyly extrahované.

[Vstupní hashy](../00_draft/storyplot/P6W4-campfire-01/request.json), [nativní záznam](../00_draft/storyplot/P6W4-campfire-01/native.json), [umístění a ověření](../00_draft/storyplot/P6W4-campfire-01/placement.json), [náhled](../exports/P6W4-campfire-01/P6W4-proposal.png).
