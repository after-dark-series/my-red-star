# Stan — průhledné podklady a samostatné vrstvy

Autor požaduje prostředí bez stromů a pozadí a oddělenou židli a stolek pro frontend Layers. Přední plachta je samostatná, aby mohla překrývat budoucí postavy. Každý výstup zachovává celé plátno 1536 × 1024 a vlastní projekci zdroje. Přípravný stolek a jeho viditelné vybavení zůstávají jednou skupinou. Nejde o nový děj ani automatické schválení tiskového výstupu.

## interior-shell

Zdroj: `04_objects/tent/corbusier/tent-interior-03.png`  
Výstup: `04_objects/tent/corbusier/P2W1-tent.png`

### Přesné zadání

Use case: background-extraction.
Asset type: registered transparent PNG render layer for an existing black-and-white comic scene.

Use the attached source image as a FIXED 1536 by 1024 LANDSCAPE coordinate system.
Return the SAME full canvas, same viewpoint, scale and exact pixel registration.
Do not crop, recenter, rotate, enlarge, redraw into a new pose or add missing off-frame
parts. These outputs will be stacked at identical transforms in the comic frontend.
Keep the source's crisp black pen contours, white opaque object interiors and fine
neutral grayscale antialiasing. No color, sepia, gray background, shadow, halo,
checkerboard or white rectangular paper. The background must be genuinely
TRANSPARENT alpha. White canvas, wood and supplies that belong to the retained
objects remain opaque white; do not make their white interiors transparent.
Exactly zero people. Do not add any object not required below.

Create the BACK ENVIRONMENT LAYER of this source.
Remove the CENTRAL WOODEN CHAIR completely and reconstruct the plank floor and
any background formerly hidden by it. Remove the entire LOWER FOREGROUND
PREPARATION TABLE together with its basin, pitcher, bottle, medical case,
bandages and folded cloth; continue the plank floor naturally behind them.
Remove the nearest draped CANVAS FLAP along the LEFT/UPPER FOREGROUND, including
its close tie, since that foreground flap is a separate overlay; reconstruct
the visible tent shell/floor behind its interior overlap without shifting the
distant doorway. Do not remove the distant front doorway curtains.

Also remove ALL trees, outside grass, sky/paper and campsite imagery visible
THROUGH THE FAR FRONT DOORWAY at image left. That outdoor aperture is transparent.
Keep the doorway frame, tied distant curtains and indoor plank threshold.
Retain exactly the original roof, distant canvas walls, supports, floor,
cot and white bedding, supply trunk with blankets, bench and hanging lamp.
Keep their shapes and locations. No remaining chair/table/flap ghosts or outlines.
Only outside/open-air regions are transparent; retained indoor walls/floor are
opaque white. This is an empty set base for the three separate overlays.

## interior-chair

Zdroj: `04_objects/tent/corbusier/tent-interior-03.png`  
Výstup: `04_objects/zidle/corbusier/P2W1-zidle.png`

### Přesné zadání

Use case: background-extraction.
Asset type: registered transparent PNG render layer for an existing black-and-white comic scene.

Use the attached source image as a FIXED 1536 by 1024 LANDSCAPE coordinate system.
Return the SAME full canvas, same viewpoint, scale and exact pixel registration.
Do not crop, recenter, rotate, enlarge, redraw into a new pose or add missing off-frame
parts. These outputs will be stacked at identical transforms in the comic frontend.
Keep the source's crisp black pen contours, white opaque object interiors and fine
neutral grayscale antialiasing. No color, sepia, gray background, shadow, halo,
checkerboard or white rectangular paper. The background must be genuinely
TRANSPARENT alpha. White canvas, wood and supplies that belong to the retained
objects remain opaque white; do not make their white interiors transparent.
Exactly zero people. Do not add any object not required below.

Extract ONLY the single LOW BACKED WOODEN CHAIR in the centre, roughly
x=600..865, y=450..810 in the source. Preserve its exact silhouette, back,
seat, four legs, braces, lines and absolute position/size on the full canvas.
Every other pixel outside this chair is transparent. Cut the real openings
between the back slats, legs and braces to alpha; white wooden surfaces remain
opaque white. No floor, cloth, tent, table, supplies, shadows, tree or other object.

## interior-table

Zdroj: `04_objects/tent/corbusier/tent-interior-03.png`  
Výstup: `04_objects/pripravny-stolek/corbusier/P2W1-pripravny-stolek.png`

### Přesné zadání

Use case: background-extraction.
Asset type: registered transparent PNG render layer for an existing black-and-white comic scene.

Use the attached source image as a FIXED 1536 by 1024 LANDSCAPE coordinate system.
Return the SAME full canvas, same viewpoint, scale and exact pixel registration.
Do not crop, recenter, rotate, enlarge, redraw into a new pose or add missing off-frame
parts. These outputs will be stacked at identical transforms in the comic frontend.
Keep the source's crisp black pen contours, white opaque object interiors and fine
neutral grayscale antialiasing. No color, sepia, gray background, shadow, halo,
checkerboard or white rectangular paper. The background must be genuinely
TRANSPARENT alpha. White canvas, wood and supplies that belong to the retained
objects remain opaque white; do not make their white interiors transparent.
Exactly zero people. Do not add any object not required below.

Extract ONLY the ENTIRE NEAR FOREGROUND PREPARATION TABLE AND ITS ATTACHED
SUPPLIES as one grouped layer, occupying the lower-right of the source and
cropped by the bottom/right frame edges. Include the visible table corner
and wood, large enamel basin, white water pitcher, capped bottle, medical
case, bandage rolls and folded cloth. Preserve all source contours, positions,
scale and the original edge crops exactly. Do not invent the table's hidden
or off-frame parts. The opaque white bowl interior is part of the bowl, not
an alpha hole. Every area outside this table/supplies group is transparent.
No chair, floor, tent, bed, wall, lantern, foreground curtain or background.

## interior-flap

Zdroj: `04_objects/tent/corbusier/tent-interior-03.png`  
Výstup: `04_objects/plachta/corbusier/P2W1-plachta.png`

### Přesné zadání

Use case: background-extraction.
Asset type: registered transparent PNG render layer for an existing black-and-white comic scene.

Use the attached source image as a FIXED 1536 by 1024 LANDSCAPE coordinate system.
Return the SAME full canvas, same viewpoint, scale and exact pixel registration.
Do not crop, recenter, rotate, enlarge, redraw into a new pose or add missing off-frame
parts. These outputs will be stacked at identical transforms in the comic frontend.
Keep the source's crisp black pen contours, white opaque object interiors and fine
neutral grayscale antialiasing. No color, sepia, gray background, shadow, halo,
checkerboard or white rectangular paper. The background must be genuinely
TRANSPARENT alpha. White canvas, wood and supplies that belong to the retained
objects remain opaque white; do not make their white interiors transparent.
Exactly zero people. Do not add any object not required below.

Extract ONLY the NEAREST DRAPED CANVAS FLAP that frames the LEFT FOREGROUND
and reaches diagonally into the TOP LEFT, including its nearby rope tie.
It is the close cloth partly blocking the observer's view, not the far front
doorway curtains and not the fixed ceiling. Keep its exact white opaque cloth,
dark contours, folds, edge crops and position on the full source canvas.
Everything behind/outside this close flap is transparent: no distant roof,
door, floor, furniture, basin, chair, lamp, trees or scenery. This layer must
be able to paint OVER later character layers as a foreground occluder.

## exterior-shell

Zdroj: `04_objects/tent/corbusier/tent-exterior-03.png`  
Výstup: `04_objects/tent/corbusier/P1W1-tent.png`

### Přesné zadání

Use case: background-extraction.
Asset type: registered transparent PNG render layer for an existing black-and-white comic scene.

Use the attached source image as a FIXED 1536 by 1024 LANDSCAPE coordinate system.
Return the SAME full canvas, same viewpoint, scale and exact pixel registration.
Do not crop, recenter, rotate, enlarge, redraw into a new pose or add missing off-frame
parts. These outputs will be stacked at identical transforms in the comic frontend.
Keep the source's crisp black pen contours, white opaque object interiors and fine
neutral grayscale antialiasing. No color, sepia, gray background, shadow, halo,
checkerboard or white rectangular paper. The background must be genuinely
TRANSPARENT alpha. White canvas, wood and supplies that belong to the retained
objects remain opaque white; do not make their white interiors transparent.
Exactly zero people. Do not add any object not required below.

Create the EXTERIOR TENT BASE LAYER of this source.
Remove ALL surroundings: every distant tree, grass, ground texture, sky,
white outside paper and cast shadow around the tent, ropes and stakes.
Those outside regions are true transparent alpha. Retain the complete tent,
its roof, opaque white canvas, gathered right side panel, poles, guy ropes,
individual pegs and timber platform at their exact positions.

Remove the visible CENTRAL LOW BACKED CHAIR through the front doorway and
the complete PREPARATION TABLE/SUPPLIES/BUCKET seen through the RIGHT SIDE
OPENING. Reconstruct the proper indoor plank floor and opaque distant canvas
wall behind those removed furniture pieces. Keep the cot, supply trunk,
blankets, bench and lamp visible inside. Do NOT turn the indoor white far wall
behind the open flaps into transparency: only true open-air outdoor regions
are alpha. No trees or residual outside grass anywhere. No chair/table ghosts.

## exterior-chair

Zdroj: `04_objects/tent/corbusier/tent-exterior-03.png`  
Výstup: `04_objects/zidle/corbusier/P1W1-zidle.png`

### Přesné zadání

Use case: background-extraction.
Asset type: registered transparent PNG render layer for an existing black-and-white comic scene.

Use the attached source image as a FIXED 1536 by 1024 LANDSCAPE coordinate system.
Return the SAME full canvas, same viewpoint, scale and exact pixel registration.
Do not crop, recenter, rotate, enlarge, redraw into a new pose or add missing off-frame
parts. These outputs will be stacked at identical transforms in the comic frontend.
Keep the source's crisp black pen contours, white opaque object interiors and fine
neutral grayscale antialiasing. No color, sepia, gray background, shadow, halo,
checkerboard or white rectangular paper. The background must be genuinely
TRANSPARENT alpha. White canvas, wood and supplies that belong to the retained
objects remain opaque white; do not make their white interiors transparent.
Exactly zero people. Do not add any object not required below.

Extract ONLY the single LOW BACKED WOODEN CHAIR visible through the MAIN
FRONT ENTRANCE near the centre of this exterior image. Preserve its actual
small perspective, exact position/size, legs, braces and any source occlusion.
Keep the full 1536x1024 canvas; do NOT enlarge it into a centred chair portrait.
All outside pixels are alpha, including real spaces between chair parts.
No tent, cot, floor, trees, bench, table, other object or contact shadow.

## exterior-table

Zdroj: `04_objects/tent/corbusier/tent-exterior-03.png`  
Výstup: `04_objects/pripravny-stolek/corbusier/P1W1-pripravny-stolek.png`

### Přesné zadání

Use case: background-extraction.
Asset type: registered transparent PNG render layer for an existing black-and-white comic scene.

Use the attached source image as a FIXED 1536 by 1024 LANDSCAPE coordinate system.
Return the SAME full canvas, same viewpoint, scale and exact pixel registration.
Do not crop, recenter, rotate, enlarge, redraw into a new pose or add missing off-frame
parts. These outputs will be stacked at identical transforms in the comic frontend.
Keep the source's crisp black pen contours, white opaque object interiors and fine
neutral grayscale antialiasing. No color, sepia, gray background, shadow, halo,
checkerboard or white rectangular paper. The background must be genuinely
TRANSPARENT alpha. White canvas, wood and supplies that belong to the retained
objects remain opaque white; do not make their white interiors transparent.
Exactly zero people. Do not add any object not required below.

Extract ONLY the small PREPARATION TABLE AND ITS SUPPLIES in the OPEN
RIGHT SIDE PANEL, at the rear/right of this exterior view. Include the
visible table and legs, basin, white jug, bandage rolls, folded cloth, small
bottle, medical case and the bucket underneath as one workstation group.
Keep the exact perspective, original small size and absolute canvas position.
Preserve existing source occlusions by canvas: do not invent hidden edges.
All other pixels are transparent. No tent wall/flap, platform, rope, peg,
chair, cot, tree, grass or background. White object interiors remain opaque.
