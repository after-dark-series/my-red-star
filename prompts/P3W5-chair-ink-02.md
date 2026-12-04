# P3W5 — samostatná židle, ink převod 02

Built-in ImageGen. Inactive candidate pending author review. Approved environment02 and joined figure02 stay fixed.

Exact submitted prompt:

```text
Use case: style-transfer / illustration-story.
Redraw ONLY this ONE INDEPENDENT WOODEN CHAIR as a registered transparent layer for P3W5. Preserve the existing chair's geometry, perspective, lower-left placement, full source canvas and partial bottom crop. Change only the pen technique to match Image1.

IMAGE 1 actual tent_ink.png is PRIMARY PEN TECHNIQUE ONLY: variable living hand-drawn contours, irregular edges, quiet opaque white surfaces, economical directional hatch groups and selected solid black shadow accents in overlaps and beneath wood. Its people, furniture arrangement, camera, other furnishings, paper tint, border and scenery are NOT content sources. Do not copy its scene.
IMAGE 2 current P3W5-zidle.png is the BINDING CHAIR SOURCE, full1294 x1216 near-square transparent canvas. Preserve the same ordinary wooden design, all visible outlines, two backrest posts, broad horizontal backrest slat and its joints/nails, leg/rail shapes and seat plane. Source chair is at LOWER LEFT, roughly x35-675 and y825-1216. Backrest top stays at y825, broad seat is at y1100-1216, partial rail/legs are intentionally cropped along the original bottom edge. Large empty transparent area above/right is essential; do not enlarge the chair to fill the canvas, center it, tightly crop it or add hidden parts below the source crop. Ignore tiny isolated non-chair alpha flecks in the otherwise empty canvas; generate only the real chair silhouette.

The approved seated nurse will overlay this chair in another layer. Its seat height, position, backrest and existing perspective are FIXED by that seated figure; do not raise/lower/widen/shift the seat, rotate the chair or invent another design. Preserve the exact source screen envelope and full-canvas camera. Keep all wood interiors opaque and every outside/gap transparent. No added arms, upholstery, cushion, leg or rail. Do not draw a person, skirt, body, hands or clothing onto the chair.

Change PEN RENDERING ONLY: replace dense uniform fine engraved grain and smooth gray volume with large calm opaque WHITE wood planes, sparse varied grain marks, changing hand-drawn contour weight, a few irregular hatch groups following the wood planes, and stronger selected black accents beneath seat/rail and at overlap joints. Preserve the source fittings/nail locations using a few clear useful marks. Match Image1's economical handmade black/white ink and the newly approved P3W5 background's restraint. No smooth pencil/airbrush gradients, pervasive microhatching, shiny wood, mechanical vector tracing or simple threshold filter.

TRUE TRANSPARENCY: alpha0 throughout the empty backrest opening, between legs/rails, outside the silhouette and in every existing open gap. No pale gray/white veil across holes, paper rectangle/background, floor shadow, halo, fake checkerboard or isolated floating marks. White WOOD remains opaque; do not punch holes through solid wood planes. Black contour/hatch marks belong to the object.

Return ONLY ONE complete registered CHAIR PNG on a genuine TRANSPARENT background, original1294:1216 full-canvas aspect and unchanged source crop/placement. No people, clothes, hands, tent, cot, mattress, floor, basin, table, other furniture, text, signature, frame, border, paper tint or watermark. Ideally at least1664 x1566 genuine native detail without interpolation. The independent environment02 and joined figure02 PNGs stay unchanged.
```

Returned native record (no crop/resampling/alpha edits):

```json
{
  "raw_native_path": "/Users/landrisek/.codex/generated_images/01a20287-1cd0-7c92-86c2-31b1d4cb0c1a/exec-e109b225-74fa-4311-9e09-a345e1a9c8ff.png",
  "image": "04_objects/zidle/foglar/P3W5-zidle-02.png",
  "sha256": "2692e581af953e24fb98c5f46f3636c01bf888ad7c24975bdb19def026397efe",
  "native_size": [
    1293,
    1216
  ],
  "mode": "RGBA",
  "alpha_bounds": [
    34,
    119,
    1224,
    1216
  ],
  "alpha_extrema": [
    0,
    255
  ],
  "bytes_and_alpha_unchanged": true,
  "placement": {
    "key": "P3W5-chair-ink-02",
    "id": "P3W5-chair-ink-02",
    "window": "P3W5",
    "image": "04_objects/zidle/foglar/P3W5-zidle-02.png",
    "x": "905.7989309210527",
    "y": "1649.0",
    "scale": "0.5896381578947368",
    "anchor": "top_left",
    "kind": "object",
    "disabled": "false",
    "layersDisabled": "false",
    "label": "P3W5 návrh samostatné židle02 — úsporné pero podle tent_ink"
  },
  "effective_ppi": 508.78661087866107,
  "alpha_samples": [
    {
      "source_relative_point": [
        175,
        1000
      ],
      "native_point": [
        175,
        1000
      ],
      "alpha": 0
    },
    {
      "source_relative_point": [
        250,
        1050
      ],
      "native_point": [
        250,
        1050
      ],
      "alpha": 0
    },
    {
      "source_relative_point": [
        300,
        1100
      ],
      "native_point": [
        300,
        1100
      ],
      "alpha": 0
    },
    {
      "source_relative_point": [
        50,
        100
      ],
      "native_point": [
        50,
        100
      ],
      "alpha": 0
    },
    {
      "source_relative_point": [
        1100,
        1000
      ],
      "native_point": [
        1099,
        1000
      ],
      "alpha": 0
    }
  ]
}
```

Production target600PPI and print approval remain pending. Small generated contours differ; no pixel-identity claim. Candidate remains inactive until separate author approval.
