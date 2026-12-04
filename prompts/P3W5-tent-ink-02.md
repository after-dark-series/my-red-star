# P3W5 — samostatná kulisa, ink převod 02

Built-in ImageGen; inactive candidate pending author review. Only environment changes; approved figure02 and separate chair stay fixed.

Exact submitted prompt:

```text
Use case: style-transfer, illustration-story.
Asset: P3W5 independent TENT ENVIRONMENT + FIXED COT layer, no people. Redraw only the environment in Image 2, with the pen technique of Image 1. This is a precise registered layer replacement for an existing comic scene, not a new composition.

INPUT ROLES:
Image 1 = actual tent_ink drawing target, PEN TECHNIQUE ONLY. Study its variable hand-drawn black contours, economical isolated black shadow shapes, quiet white areas, sparse directional hatching. Do not copy its people, furniture inventory/layout, camera, sepia tint or border.
Image 2 = EDIT TARGET and binding geometry, a 1294 x 1216 full-canvas close view of the tent with its narrow field cot and pillow corner. Preserve this camera, perspective, full-canvas framing, object positions, proportions and crops exactly. Only the line treatment changes.

LOCKED GEOMETRY: Preserve the horizontal upper pole rising gently to image right, the central vertical pole at about x=720, the far-right vertical pole, their existing wrappings/lashings, wall seams and all junctions. Preserve the same shallow perspective and high wall-to-cot ratio. Keep the narrow field cot in the lower quarter with the same mattress top surface, near-left rounded fabric corner, near wooden long rail and partial cropped legs/diagonal brace. Keep the pillow at the same far-right edge and height. The cot's upper-right support surface must remain in exactly its current position because an unchanged figure layer rests a palm on it. Keep all cot edges/pillow silhouettes registered; do not enlarge the bed, raise/lower the mattress or invent new furnishing.

DRAWING CHANGE: Replace the continuous fine gray engraving which blankets the walls, mattress and wood with a much calmer bold black-ink hand drawing. Walls and mattress should be predominantly clean white paper with just a few directional hatch groups at tension folds and corners. Irregular living contours with varied line pressure, simple cloth folds, selected strong black shadow wedges beneath the cot rail, at wood joints and pole bindings. Economical wood grain marks, no uniform micro-hatching, no smooth rendered gradients, no gray wash. Match Image1's restraint and distinct black/white shapes while retaining all geometry of Image2. No mechanically uniform vector lines.

OUTPUT: exactly this environment by itself on an opaque neutral white canvas to every edge, black/white ink; no transparency, no sepia, no vignette, no borders, text or speech balloons. No people, hands, clothing, chair, table, basin, jug, bench, medical supplies or added objects. The chair and all characters are independent existing layers and must not be generated here. Do not zoom out or show a new floor area. Maintain source full-canvas aspect ratio 1294:1216. Return genuine native detail at least 1664 x 1566 if supported, without interpolation; do not satisfy this with an upscaled file. Preserve coherent hand-drawn architecture and the fixed support contact surface.
```

Returned native record (no resizing):

```json
{
  "raw_native_path": "/Users/landrisek/.codex/generated_images/01a20287-1cd0-7c92-86c2-31b1d4cb0c1a/exec-aa88d2f8-ac5f-458f-baeb-5cd155503f8a.png",
  "image": "04_objects/tent/foglar/P3W5-tent-02.png",
  "sha256": "ac1ac6928434cff9e8361140f549636cf6bca306e54c4875b42bf66d5b92e609",
  "native_size": [
    1293,
    1216
  ],
  "mode": "RGB",
  "alpha_bounds": [
    0,
    0,
    1293,
    1216
  ],
  "alpha_extrema": [
    255,
    255
  ],
  "bytes_and_alpha_unchanged": true,
  "placement": {
    "key": "P3W5-tent-ink-02",
    "id": "P3W5-tent-ink-02",
    "window": "P3W5",
    "image": "04_objects/tent/foglar/P3W5-tent-02.png",
    "x": "905.7989309210527",
    "y": "1649.0",
    "scale": "0.5896381578947368",
    "anchor": "top_left",
    "kind": "panel",
    "disabled": "false",
    "layersDisabled": "false",
    "label": "P3W5 návrh kulisy02 — úsporné pero podle tent_ink"
  },
  "effective_ppi": 508.78661087866107
}
```

Production target600PPI and print approval remain pending. Small generated contours differ; no pixel-identity claim. Candidate is inactive until author approval.
