# P2W3 — nurse with basin and clean table, revision 04

Mode: built-in ImageGen. The author accepted the pointing proposal and requested that nurse and basin form one ordinary object called nurse. The preparation table remains independent, without a second basin. Both requests use original native-detail components and the frozen approved layout.

## nurse

Output: `04_objects/nurse/foglar/P2W3-nurse-04.png`

Actual inputs in order:
- `00_draft/storyplot/P2W3-nurse-basin-context-04.png`
- `04_objects/zdravotnice/foglar/P2W3-zdravotnice-03.png`
- `04_objects/pripravny-stolek/foglar/P2W1-pripravny-stolek.png`

```text
Use case: compositing.
Asset: ONE ordinary reusable character-and-prop object named nurse: the eighteen-year-old first-aid helper AND her washbasin drawn together, all hands and actual contacts intact. Transparent portrait canvas 1024x1536.
Input 1 is the APPROVED complete comic-window layout. Preserve exactly its nurse's pose, face, gaze up-right towards Daniel, open speaking mouth, hand-washing action, clothing, and the basin's scale and oblique ellipse. Input 2 supplies native-detail character artwork. Input 3 supplies native-detail artwork of the SAME basin (only the large bowl at the left of that table).
Combine the visible nurse and basin into one joined ink drawing. Keep her visibly exactly EIGHTEEN with smooth youthful face, dark loose bun, light two-pocket rolled-sleeve shirt, belt and skirt. Her two bare hands rub one another INSIDE the basin while she speaks looking up-right. The basin must overlap her lower arms/hips exactly as in the scene; preserve the full rim, inner surface and front wall together with both hands. No gloves.
Match input 1's relative arrangement. The basin is below and to the RIGHT of her torso; it is a normal wide washbowl, with the same size relative to her head and hands as approved. Make a tight portrait cutout: bun near the top; basin rim across the lower quarter; basin front reaches almost to the bottom, with a little clear margin. Approximate native arrangement: bun top y30, face around x350–500,y180–430; basin width about 840 pixels from x160 to1000, upper rim near y1100, front bottom near y1500; hands reach into the bowl around x600–850,y1150–1300. Maintain natural anatomy and the source perspective.
Keep ONLY the character portions visible ABOVE/BEHIND the preparation table in input 1, plus the complete basin. The lower skirt terminates where the separate table hides it; do not draw legs or a skirt hanging down in front of the table. The tabletop is NOT part of this object. No jug, towels, bottle, supply case, table wood, other people, tent or room. The bowl is the sole attached prop. All physical hand/rim contacts belong to this ONE PNG.
Preserve the existing black-and-white vintage adventure-comic ink, white opaque interiors and true transparent alpha outside the combined silhouette and gaps. No paper tint, shadow halo, letters or balloons. Do not redesign the nurse or add an alternate pose.
```

## pripravny-stolek

Output: `04_objects/pripravny-stolek/foglar/P2W3-pripravny-stolek.png`

Actual inputs in order:
- `04_objects/pripravny-stolek/foglar/P2W1-pripravny-stolek.png`
- `00_draft/storyplot/P2W3-nurse-basin-context-04.png`

```text
Use case: precise-object-edit.
Asset: independent transparent preparation-table fragment WITHOUT the washbasin, native landscape 1536x1024.
Input 1 is the existing native table/supplies PNG. Input 2 shows its fixed foreground perspective in the approved comic window, for geometry only.
Remove ONLY the large washbasin on the table's LEFT. Reconstruct continuous wooden tabletop planks naturally where that bowl was, matching the exact existing perspective and linework. Preserve the jug, two cloth rolls, folded cloth stack, small bottle, medical supply case, all table edges, fittings and their relative scale/arrangement from input 1. Do not add another bowl or any person/hand.
Reframe the ACTUAL DRAWN foreground fragment from the lower-right of input 1 as a tightly cropped reusable cutout on 1536x1024. Enlarge the group natively to occupy almost the ENTIRE 1536 pixel WIDTH with only about 8–12 pixels of clear margin; preserve its original width/height proportions and oblique camera, with transparent vertical padding as needed. Keep the SAME partial table/cropped front edge; do not invent complete table legs or make a frontal catalog view. The goal is native-detail art of this same fragment at useful scale, with a clean unobstructed surface under the removed bowl.
No washbasin anywhere, no circular white hole or cutout where it was: that area is solid wooden tabletop. No people, room, floor, letters, labels or shadows. Keep black-and-white vintage comic pen line, sparse hatching, white opaque interiors and real transparent alpha around the furniture. Do not add a warm paper tint.
```

