# P4W2-03 — devět samostatných vrstev

Autor výslovně zvolil každou ze čtyř postav ve vlastní vrstvě, nábytek a stan také zvlášť. Tento nový rozsah dělení nahrazuje dřívější spojený objekt pouze pro P4W2. Zdroj je existující vybraná kompozice `03_composition/foglar/004_005/P4W2-03.png`, SHA-256 `73e31b79a306670835408cd772999125d0a84084ac3aadb97c9a17d68c47a5f5`, nativně 1293 × 1216 px. Původní hashově vázaný snapshot zůstává nezměněný; `source-inventory.json` zachycuje jeho inventář před dělením. Extrakce vestavěným ImageGenem, jeden stejný úplný obrazový vstup u každé vrstvy, bez nového stylového převodu. Žádné projektové placené API volání.

## tent — Stan s pevným vybavením

Cíl: `04_objects/tent/foglar/P4W2-tent-03.png`.

```text
Use case: background-extraction. Extract exactly the specified ONE layer from the supplied approved P4W2-03 comic composition. This is separation of existing artwork, NOT a new illustration or style conversion. The supplied composition is the only authority for pixels, contours, identities, facial expressions, poses, gaze, clothing, objects, camera and placement. All four people in this image are adults EXACTLY 18 YEARS OLD. Preserve their existing smooth youthful faces and ordinary young builds if present.

CRITICAL REGISTRATION: retain the FULL ORIGINAL 1293 x 1216 canvas, with the retained content at exactly the same pixel positions, scale and orientation. Retain empty transparent space everywhere else. Never center, enlarge, crop, rearrange or re-pose the object. Do not create a portrait or a tight object crop. Output exactly ONE same-canvas PNG, no sheet, panels, labels or coordinates. Genuine alpha transparency outside the specified content and in empty gaps; retain opaque white interiors of the subject and black ink. No gray halo, checkerboard pixels, green key, paper tint, rectangular white backdrop, text or watermark. Preserve the exact existing clean pen technique, all fine contours and marks. Do not simplify scratches or re-style hair. Do not erase faces.

Keep the original visible occlusion boundaries. Only minimally complete a short hidden contour when necessary behind a separate foreground layer, without exposing invented new anatomy or restaging anything. Remove every non-owned person and prop completely. No isolated hands or fragments of another layer.

RETAIN ONLY the tent's architectural shell and FIXED furnishings: the original ceiling, beams, poles, white walls, plank floor, overhead kerosene lantern with its suspension, the left rear bench, central chest and folded blankets, and the right cot with mattress and pillow. Keep the exact source perspective, furniture locations, sizes, perspective lines and ink drawing.
REMOVE all four people, their basin/water, all clothing and held props, the EMPTY FREESTANDING CHAIR near lower center, the entire large foreground preparation table and its supplies, the pleated ENTRANCE CURTAIN at rear left, and the near LEFT EDGE DRAPED CANVAS (both the upper-left hanging flap and small lower-left foreground canvas wedge). Those items will each have separate layers.
Conservatively restore only the architectural surfaces and existing bench/chest/cot portions hidden by removed figures/objects, using the same existing plank/cloth continuation; do not add new furniture. In the entrance opening behind the separately drawn curtain, use only a quiet continuation of the existing background, no new scene.
This architectural background naturally fills the complete panel: its real white wall/roof/floor surfaces must remain OPAQUE WHITE, including behind removed objects. Do not turn the white architectural interiors into transparent holes. Transparency only outside actual architecture if any. It must support the separate registered overlays without gaps.
```

## tent-curtain — Vstupní závěs

Cíl: `04_objects/tent/foglar/P4W2-tent-04.png`.

```text
Use case: background-extraction. Extract exactly the specified ONE layer from the supplied approved P4W2-03 comic composition. This is separation of existing artwork, NOT a new illustration or style conversion. The supplied composition is the only authority for pixels, contours, identities, facial expressions, poses, gaze, clothing, objects, camera and placement. All four people in this image are adults EXACTLY 18 YEARS OLD. Preserve their existing smooth youthful faces and ordinary young builds if present.

CRITICAL REGISTRATION: retain the FULL ORIGINAL 1293 x 1216 canvas, with the retained content at exactly the same pixel positions, scale and orientation. Retain empty transparent space everywhere else. Never center, enlarge, crop, rearrange or re-pose the object. Do not create a portrait or a tight object crop. Output exactly ONE same-canvas PNG, no sheet, panels, labels or coordinates. Genuine alpha transparency outside the specified content and in empty gaps; retain opaque white interiors of the subject and black ink. No gray halo, checkerboard pixels, green key, paper tint, rectangular white backdrop, text or watermark. Preserve the exact existing clean pen technique, all fine contours and marks. Do not simplify scratches or re-style hair. Do not erase faces.

Keep the original visible occlusion boundaries. Only minimally complete a short hidden contour when necessary behind a separate foreground layer, without exposing invented new anatomy or restaging anything. Remove every non-owned person and prop completely. No isolated hands or fragments of another layer.

RETAIN ONLY the pleated CLOSED ENTRANCE CURTAIN at the rear LEFT, behind the seated curly-haired Spike. Include its own slim header/rail, hanging cloth with all existing vertical folds and lower edge. Its approximate source extent is x20–340, y265–640; the original source image determines the exact outline and registration. Remove Spike completely, including his head, hands, legs, shoes and all shadows belonging to him. Minimally continue only the curtain's existing folds where he had occluded it, with no new objects.
Remove the bench, floor, tent walls, roof and main structural beams; remove all other figures, the chair, chest, cot, foreground table and near edge canvas. No white rectangular background outside the curtain silhouette. All curtain cloth interiors remain opaque white; outer surroundings truly transparent. Do not extract the large near-camera canvas at upper left by mistake.
```

## zidle — Židle

Cíl: `04_objects/zidle/foglar/P4W2-zidle-02.png`.

```text
Use case: background-extraction. Extract exactly the specified ONE layer from the supplied approved P4W2-03 comic composition. This is separation of existing artwork, NOT a new illustration or style conversion. The supplied composition is the only authority for pixels, contours, identities, facial expressions, poses, gaze, clothing, objects, camera and placement. All four people in this image are adults EXACTLY 18 YEARS OLD. Preserve their existing smooth youthful faces and ordinary young builds if present.

CRITICAL REGISTRATION: retain the FULL ORIGINAL 1293 x 1216 canvas, with the retained content at exactly the same pixel positions, scale and orientation. Retain empty transparent space everywhere else. Never center, enlarge, crop, rearrange or re-pose the object. Do not create a portrait or a tight object crop. Output exactly ONE same-canvas PNG, no sheet, panels, labels or coordinates. Genuine alpha transparency outside the specified content and in empty gaps; retain opaque white interiors of the subject and black ink. No gray halo, checkerboard pixels, green key, paper tint, rectangular white backdrop, text or watermark. Preserve the exact existing clean pen technique, all fine contours and marks. Do not simplify scratches or re-style hair. Do not erase faces.

Keep the original visible occlusion boundaries. Only minimally complete a short hidden contour when necessary behind a separate foreground layer, without exposing invented new anatomy or restaging anything. Remove every non-owned person and prop completely. No isolated hands or fragments of another layer.

RETAIN ONLY the EMPTY FREESTANDING WOODEN CHAIR in the lower center-left, approximately x345–660, y545–955. Preserve its exact backrest, rails, seat, legs, foot contacts, perspective, shape, bolts, shadows that belong on the timber, and original full-canvas location. Preserve all holes between its rails and legs as TRUE TRANSPARENCY.
Remove ALL people, bench, floorboards, tent, chest, cot, basin, table, cloths and background shadows. No extra chair, no person or hand, no piece of the floor or an opaque rectangle behind the legs. Existing white timber interiors stay opaque. Do not shift or enlarge the chair.
```

## pripravny-stolek — Přípravný stolek

Cíl: `04_objects/pripravny-stolek/foglar/P4W2-pripravny-stolek-02.png`.

```text
Use case: background-extraction. Extract exactly the specified ONE layer from the supplied approved P4W2-03 comic composition. This is separation of existing artwork, NOT a new illustration or style conversion. The supplied composition is the only authority for pixels, contours, identities, facial expressions, poses, gaze, clothing, objects, camera and placement. All four people in this image are adults EXACTLY 18 YEARS OLD. Preserve their existing smooth youthful faces and ordinary young builds if present.

CRITICAL REGISTRATION: retain the FULL ORIGINAL 1293 x 1216 canvas, with the retained content at exactly the same pixel positions, scale and orientation. Retain empty transparent space everywhere else. Never center, enlarge, crop, rearrange or re-pose the object. Do not create a portrait or a tight object crop. Output exactly ONE same-canvas PNG, no sheet, panels, labels or coordinates. Genuine alpha transparency outside the specified content and in empty gaps; retain opaque white interiors of the subject and black ink. No gray halo, checkerboard pixels, green key, paper tint, rectangular white backdrop, text or watermark. Preserve the exact existing clean pen technique, all fine contours and marks. Do not simplify scratches or re-style hair. Do not erase faces.

Keep the original visible occlusion boundaries. Only minimally complete a short hidden contour when necessary behind a separate foreground layer, without exposing invented new anatomy or restaging anything. Remove every non-owned person and prop completely. No isolated hands or fragments of another layer.

RETAIN ONLY the large FOREGROUND PREPARATION TABLE as actually cropped in the source, including the whole visible tabletop, near edge, corner hardware and wood texture, and the stationary rolled bandages and folded cloth supplies at the FAR LOWER RIGHT. Preserve the exact source crop where the table continues through the lower and right canvas edges.
REMOVE foreground Petra completely: her entire head/hair, shirt, torso, both bare forearms, hands and fingers. Also REMOVE the tilted bottle in her right hand, the pouring stream, the small shallow disinfectant dish under her left hand and its separate cap near the dish: those contact props belong to Petra's separate layer. Conservatively continue only the existing wood grain under the removed hands/dish/cap, without adding supplies.
Remove all other figures, basin, empty chair, cot, tent, floor and near-left canvas. No basin or jug on this table, no duplicate standing bottle, no large newly spread gauze. Keep ONLY the supplies actually visible at right. White table/cloth interiors stay opaque; all space outside the table/supplies silhouette transparent.
```

## plachta — Přední plachta

Cíl: `04_objects/plachta/foglar/P4W2-plachta-02.png`.

```text
Use case: background-extraction. Extract exactly the specified ONE layer from the supplied approved P4W2-03 comic composition. This is separation of existing artwork, NOT a new illustration or style conversion. The supplied composition is the only authority for pixels, contours, identities, facial expressions, poses, gaze, clothing, objects, camera and placement. All four people in this image are adults EXACTLY 18 YEARS OLD. Preserve their existing smooth youthful faces and ordinary young builds if present.

CRITICAL REGISTRATION: retain the FULL ORIGINAL 1293 x 1216 canvas, with the retained content at exactly the same pixel positions, scale and orientation. Retain empty transparent space everywhere else. Never center, enlarge, crop, rearrange or re-pose the object. Do not create a portrait or a tight object crop. Output exactly ONE same-canvas PNG, no sheet, panels, labels or coordinates. Genuine alpha transparency outside the specified content and in empty gaps; retain opaque white interiors of the subject and black ink. No gray halo, checkerboard pixels, green key, paper tint, rectangular white backdrop, text or watermark. Preserve the exact existing clean pen technique, all fine contours and marks. Do not simplify scratches or re-style hair. Do not erase faces.

Keep the original visible occlusion boundaries. Only minimally complete a short hidden contour when necessary behind a separate foreground layer, without exposing invented new anatomy or restaging anything. Remove every non-owned person and prop completely. No isolated hands or fragments of another layer.

RETAIN ONLY the near-camera WHITE DRAPED CANVAS at the LEFT EDGE of the composition: the hanging/rolled-back flap at the UPPER LEFT corner and its lower foreground canvas wedge at the LOWER LEFT edge. These are the two visible cropped portions of the same foreground canvas object. Preserve their exact corner cuts, contour curves, fold ink and source registration. The broad upper-left flap must not acquire the tent's roof beams or roof panels beyond its edge. Keep the small lower-left wedge distinct from the plank floor.
Remove the entire architectural tent shell, ceiling, poles, lamp, closed pleated REAR ENTRANCE CURTAIN, all furniture, four people, basin and table. No floorboards on this layer. No canvas invented elsewhere, no recentering of the two separated visible portions. Both canvas portions have opaque white interiors; all other canvas space truly transparent.
```

## spike — Spike

Cíl: `04_objects/spike/foglar/P4W2-spike.png`.

```text
Use case: background-extraction. Extract exactly the specified ONE layer from the supplied approved P4W2-03 comic composition. This is separation of existing artwork, NOT a new illustration or style conversion. The supplied composition is the only authority for pixels, contours, identities, facial expressions, poses, gaze, clothing, objects, camera and placement. All four people in this image are adults EXACTLY 18 YEARS OLD. Preserve their existing smooth youthful faces and ordinary young builds if present.

CRITICAL REGISTRATION: retain the FULL ORIGINAL 1293 x 1216 canvas, with the retained content at exactly the same pixel positions, scale and orientation. Retain empty transparent space everywhere else. Never center, enlarge, crop, rearrange or re-pose the object. Do not create a portrait or a tight object crop. Output exactly ONE same-canvas PNG, no sheet, panels, labels or coordinates. Genuine alpha transparency outside the specified content and in empty gaps; retain opaque white interiors of the subject and black ink. No gray halo, checkerboard pixels, green key, paper tint, rectangular white backdrop, text or watermark. Preserve the exact existing clean pen technique, all fine contours and marks. Do not simplify scratches or re-style hair. Do not erase faces.

Keep the original visible occlusion boundaries. Only minimally complete a short hidden contour when necessary behind a separate foreground layer, without exposing invented new anatomy or restaging anything. Remove every non-owned person and prop completely. No isolated hands or fragments of another layer.

RETAIN ONLY SPIKE, the exactly 18-year-old seated curly-haired adult at the far LEFT rear, approximately x0–340, y330–900. Preserve his complete currently visible head/face, curly hair, speaking expression, gaze toward foreground Petra, rolled-sleeve shirt, shorts, BOTH OWN ARMS/HANDS, the low open conversational palm pointing toward Petra, legs, socks if visible and both canvas shoes. Preserve his seated pose and exact size; do not stand him up.
Remove the entire bench underneath him and all of its legs/timber, the rear pleated curtain behind him, floor, architecture, chair, chest, other people and props. Preserve his own contour and opaque white clothing/body; minimally complete only tiny contours obscured by bench edges, without changing the seated position. Do not include any piece of the bench in his cutout. No bottle, dish, gloves or basin belongs to Spike.
```

## daniel — Daniel s lavorem

Cíl: `04_objects/daniel/foglar/P4W2-daniel-02.png`.

```text
Use case: background-extraction. Extract exactly the specified ONE layer from the supplied approved P4W2-03 comic composition. This is separation of existing artwork, NOT a new illustration or style conversion. The supplied composition is the only authority for pixels, contours, identities, facial expressions, poses, gaze, clothing, objects, camera and placement. All four people in this image are adults EXACTLY 18 YEARS OLD. Preserve their existing smooth youthful faces and ordinary young builds if present.

CRITICAL REGISTRATION: retain the FULL ORIGINAL 1293 x 1216 canvas, with the retained content at exactly the same pixel positions, scale and orientation. Retain empty transparent space everywhere else. Never center, enlarge, crop, rearrange or re-pose the object. Do not create a portrait or a tight object crop. Output exactly ONE same-canvas PNG, no sheet, panels, labels or coordinates. Genuine alpha transparency outside the specified content and in empty gaps; retain opaque white interiors of the subject and black ink. No gray halo, checkerboard pixels, green key, paper tint, rectangular white backdrop, text or watermark. Preserve the exact existing clean pen technique, all fine contours and marks. Do not simplify scratches or re-style hair. Do not erase faces.

Keep the original visible occlusion boundaries. Only minimally complete a short hidden contour when necessary behind a separate foreground layer, without exposing invented new anatomy or restaging anything. Remove every non-owned person and prop completely. No isolated hands or fragments of another layer.

RETAIN ONLY DANIEL and his contact BASIN/WATER. Daniel is the exactly 18-year-old bare-chested adult near center-right, wearing his original OPAQUE WHITE BRIEFS with torn anatomical right side, stepping into the original single shallow basin on the floor. Preserve the actual source pose: one bare foot planted in the water, the other raised over the rim, both own arms and complete hands, downward face, short tousled dark hair, and ALL abrasions across his anatomical right shoulder, arm, side and leg. Keep the complete original visible basin rim, white bowl, water ripples and feet as ONE registered object with him, including the source occlusion where foreground Petra hides part of it.
REMOVE THE NURSE COMPLETELY, including both of HER gloved hands touching his healthy left upper arm and forearm. In those tiny covered locations only, minimally restore Daniel's own skin/contour so her separately drawn full gloves can overlay him at the exact contacts. No glove, cuff or fragment of her body belongs to this layer.
Remove Petra and Spike entirely, including their arms, props and hair. Remove cot, chair, tent, chest, floorboards, table, rear curtain and front canvas. Preserve the original source silhouette and existing visible occlusions; do not extend hidden basin parts across Petra or table. No extra limb, towel, shoe, standing pose, anatomy change or lowering of his briefs.
```

## nurse — Zdravotnice

Cíl: `04_objects/nurse/foglar/P4W2-nurse.png`.

```text
Use case: background-extraction. Extract exactly the specified ONE layer from the supplied approved P4W2-03 comic composition. This is separation of existing artwork, NOT a new illustration or style conversion. The supplied composition is the only authority for pixels, contours, identities, facial expressions, poses, gaze, clothing, objects, camera and placement. All four people in this image are adults EXACTLY 18 YEARS OLD. Preserve their existing smooth youthful faces and ordinary young builds if present.

CRITICAL REGISTRATION: retain the FULL ORIGINAL 1293 x 1216 canvas, with the retained content at exactly the same pixel positions, scale and orientation. Retain empty transparent space everywhere else. Never center, enlarge, crop, rearrange or re-pose the object. Do not create a portrait or a tight object crop. Output exactly ONE same-canvas PNG, no sheet, panels, labels or coordinates. Genuine alpha transparency outside the specified content and in empty gaps; retain opaque white interiors of the subject and black ink. No gray halo, checkerboard pixels, green key, paper tint, rectangular white backdrop, text or watermark. Preserve the exact existing clean pen technique, all fine contours and marks. Do not simplify scratches or re-style hair. Do not erase faces.

Keep the original visible occlusion boundaries. Only minimally complete a short hidden contour when necessary behind a separate foreground layer, without exposing invented new anatomy or restaging anything. Remove every non-owned person and prop completely. No isolated hands or fragments of another layer.

RETAIN ONLY THE NURSE, the exactly 18-year-old adult STANDING immediately to Daniel's RIGHT in the image (supporting his healthy left arm). Preserve her smooth youthful face, dark updo, gaze at his step, rolled-sleeve shirt, belt and long skirt exactly as visible. Include BOTH of HER COMPLETE OWN ARMS from their shoulders, BOTH COMPLETE LIGHT GLOVES with all fingers, cuffs and the exact curved grips: one glove around Daniel's upper arm and the other around his forearm. Preserve their original pixel contact positions, including the glove at about x970,y370 and the other near x1005,y425. Do not turn her into a seated figure.
REMOVE DANIEL COMPLETELY: his hair, face, skin, arms, hands, white briefs, legs, basin and water. No fragment of his arm should be glued into or between her fingers. Keep only her own glove shapes; gaps outside her own gloves are transparent. Remove Petra's foreground head/hair and ALL of Petra's body/hands, and Spike, plus all scenery and furniture. Preserve the original visible lower silhouette where Petra occludes her skirt; do not invent feet, a whole new skirt or hidden anatomy beyond the existing occlusion. No washcloth or new prop. The separate nurse layer will paint over Daniel's layer so both original support contacts stay intact.
```

## petra — Petra s dezinfekcí

Cíl: `04_objects/petra/foglar/P4W2-petra.png`.

```text
Use case: background-extraction. Extract exactly the specified ONE layer from the supplied approved P4W2-03 comic composition. This is separation of existing artwork, NOT a new illustration or style conversion. The supplied composition is the only authority for pixels, contours, identities, facial expressions, poses, gaze, clothing, objects, camera and placement. All four people in this image are adults EXACTLY 18 YEARS OLD. Preserve their existing smooth youthful faces and ordinary young builds if present.

CRITICAL REGISTRATION: retain the FULL ORIGINAL 1293 x 1216 canvas, with the retained content at exactly the same pixel positions, scale and orientation. Retain empty transparent space everywhere else. Never center, enlarge, crop, rearrange or re-pose the object. Do not create a portrait or a tight object crop. Output exactly ONE same-canvas PNG, no sheet, panels, labels or coordinates. Genuine alpha transparency outside the specified content and in empty gaps; retain opaque white interiors of the subject and black ink. No gray halo, checkerboard pixels, green key, paper tint, rectangular white backdrop, text or watermark. Preserve the exact existing clean pen technique, all fine contours and marks. Do not simplify scratches or re-style hair. Do not erase faces.

Keep the original visible occlusion boundaries. Only minimally complete a short hidden contour when necessary behind a separate foreground layer, without exposing invented new anatomy or restaging anything. Remove every non-owned person and prop completely. No isolated hands or fragments of another layer.

RETAIN ONLY PETRA and her CONTACT PROPS in the large RIGHT FOREGROUND. She is exactly 18 years old, with her existing light hair in a low ponytail, turned conversational face looking back left toward Spike, rolled-sleeve shirt, belt, torso and BOTH COMPLETE BARE ARMS/HANDS. Preserve her current source crop; do not invent lower legs outside the original drawing.
Her right hand holds the single tilted small ORIGINAL BOTTLE, pouring its thin STREAM into the small shallow DISINFECTANT DISH held steady by her left bare hand. Keep the complete bottle, its neck, every finger/hand contact, thin continuous pour, dish with rim/interior, and its detached CAP on the tabletop just to the left. The cap belongs to this cutout despite being a disconnected small part. Preserve exact source coordinates, approximately bottle x870,y955; dish x905,y1040; cap x810,y1065. Retain the full white dish interiors and liquid marks. Do not add gloves, another bottle, gauze in her hands or a basin.
Remove the entire table surface and all wood around/between her fingers and props, all stationary rolls/folded cloth at far right, the nurse behind her (including every skirt/arm/glove fragment), Daniel, Spike, basin/water and all other scenery. Keep her original outer silhouette and alpha gaps. No white tabletop patch attached to the dish, cap or forearms. Keep her own white shirt and skin opaque.
```

