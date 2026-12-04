# P3W4 — samostatný převod židle podle tent_ink

2026-11-22. Autor schválil novou kulisu02 a požádal o židli ve stejném stylu,
opět jako samostatnou vrstvu. Kulisa02 je aktivní. Tento nový kandidát židle
zachová schválenou figurální02 a kulisu beze změny. Vestavěný ImageGen.

## Přesný prompt

```text
Use case: style-transfer / illustration-story.
Redraw ONLY this ONE INDEPENDENT WOODEN CHAIR as a registered transparent layer for P3W4. Preserve the existing chair's exact geometry, perspective, lower-left placement, full source canvas and partial bottom crop.

IMAGE 1 actual tent_ink.png is PRIMARY PEN TECHNIQUE ONLY: variable living hand-drawn contours, some blunt/broken irregular edges, quiet opaque white surfaces, economical directional hatch groups and selected solid black shadow accents in overlaps and beneath wood. Its people, furniture layout, camera, other furniture, paper tint, frame and scenery are NOT content sources. No copied scene.
IMAGE 2 current P3W4-zidle.png is the BINDING CHAIR SOURCE, full1294 x1216 near-square transparent canvas. Preserve the same ordinary wooden design, every visible outline, backrest posts/slat and their joints, leg/rail shapes and the seat plane. Keep source positions/scale/perspective. The source chair is at LOWER LEFT, roughly x35–590 and y790–1216, with the bottom/legs intentionally cropped by the original canvas. It must NOT be enlarged to fill the canvas or centered. Ignore isolated non-chair alpha flecks; output the chair only. Keep all real wood interiors opaque, every outside/gap transparent.

The already approved seated nurse will overlay this chair in another layer. The chair's seat height/position and backrest position are fixed by that seated figure; do not raise, lower, widen or shift the seat, rotate/rebuild the back, or invent a different chair. Preserve the original camera and exact screen envelope. No arms, cushion, upholstery, new leg, extra rail or design change. Do not add hidden legs below the original bottom crop. Keep the same full canvas with its large transparent space above/right, not a tight new cutout crop. Do not add or draw the seated person, skirt or any person contact onto the chair.

Change only the PEN RENDERING: replace dense uniform fine engraved grain and smooth gray volume with large calm opaque WHITE wood planes, sparse varied grain marks, lively changing contour weight, a few irregular hatch groups following wood planes, and stronger chosen black accents just beneath the seat/rail and at overlapping joints. Keep original fittings/nail locations and use only a few useful marks. Match Image1's economical handmade black/white ink. No smooth pencil/airbrush gradients, pervasive microhatching, shiny wood or mechanical vector-perfect tracing. Do not apply a simple line/threshold filter.

True transparency is essential: alpha=0 throughout the empty backrest opening, between legs/rails, outside the silhouette and in every existing open gap. No pale gray/white veil spanning holes, rectangular paper/background, cast floor shadow, halo or fake painted checkerboard. White WOOD stays opaque; do not punch holes into its solid planes. Black contours and hatch marks are part of the object.

Return ONLY ONE complete registered CHAIR PNG on a genuine TRANSPARENT background, original1294:1216 full-canvas aspect and unchanged source crop/placement. No people, hands, clothes, tent, cot/mattress, floor, basin, other furniture, text, signature, frame, border, paper tint, watermark or backdrop. Ideally at least1664 x1566 genuine native detail without interpolation. The figure and environment PNGs remain unchanged.
```

Přesné vstupy, zachované vrstvy a vzorky alpha původního otvoru:
`00_draft/storyplot/P3W4-chair-ink-02/generation-inputs.json`.

## Nativní výstup a stav

`04_objects/zidle/foglar/P3W4-zidle-02.png`, 1293 × 1216 RGBA, SHA-256 `3a5ea05acba832b0a7d6fe7100c2a0f13714f465acd254a9298fb1b3a8e9b6ec`; původní výstup `/Users/landrisek/.codex/generated_images/01a20287-1cd0-7c92-86c2-31b1d4cb0c1a/exec-b66172a4-8e54-47b3-bf7a-a93aa3827718.png`. Nativní bajty/alpha zkopírovány beze změny, bez převzorkování. Kontrolní body v otvoru mají alpha0. Židle02 zůstává neaktivní kandidát, aktivní kulisa02 a figury02 zachované. Přesné zdroje, nativní záznam, registrace a kontroly: `00_draft/storyplot/P3W4-chair-ink-02/creation.json`; samostatné i kontextové porovnání: `exports/P3W4-chair-ink-02/comparison.png`. Sampling kolem509 efektivních PPI, cíl600 a tiskové schválení nedokončené. Drobné kontury se překreslením změnily; bez tvrzení o pixelové totožnosti.
