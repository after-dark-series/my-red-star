# P2W1 — společná přední plachta, ink převod 02

Built-in ImageGen. Only registered flap and its whole rope; inactive review candidate for five existing placements. Figures/furniture/new approved tables stay fixed.

Exact submitted prompt:

```text
Use case: style-transfer, illustration-story.
Asset: ONE independent foreground TENT FLAP, tied back at the left side, as a registered transparent PNG layer for existing comic scenes P2W1-P2W4 and P3W2.

IMAGE1 actual tent_ink.png is the PRIMARY PEN TECHNIQUE reference ONLY: variable living black contours, irregular line pressure, selected solid black shadow wedges inside folds/overlaps, quiet white fabric planes, sparse directional hatch groups. Its figures, architecture, furniture, composition, paper tint and border are not content sources.
IMAGE2 P2W1-plachta.png is the EDIT TARGET and binding source geometry: full1536 x1024 canvas, transparent surroundings, tied-back fabric at the extreme LEFT, large EMPTY TRANSPARENT center/right. Preserve the exact full-canvas crop, scale, positions, cloth silhouette, folds and the entire wrapped rope tie. Upper fabric enters cropped from top/left, curves diagonally toward the left-side waist/tie; lower hanging fold flares toward the bottom-left edge. Tie and wrapped rope remain at their same position around the left-middle height. Preserve every source canvas-edge crop and the inner silhouette that frames the existing scene.

Change ONLY the pen rendering: replace dense fine engraving and pervasive gray hatching with broad quiet opaque WHITE cloth planes; varied hand-drawn contours, a few directional hatch groups following tension folds and rope twist, and deliberate solid BLACK shapes deep inside overlapping folds and where the rope presses the fabric. The rope must stay readable as the same wrapped tie with the same loops. Keep folds structurally coherent, without adding a new flap, rope bow, knot, tie, seam or prop. Do not use a simple threshold, uniform vector tracing, gradients, grain, gray wash or airbrush volume.

TRUE TRANSPARENCY: Only the fabric and its whole rope are the object. Every exterior point, including the large center/right open scene, must be genuinely transparent alpha0. The source's faint exterior gray veil/halo is not cloth and MUST NOT be carried into the output. Keep solid white fabric/rope interiors opaque; do not remove them or convert cloth to a thin wire outline. No painted checkerboard, paper rectangle, background shadow, glow or stray floating marks.

Return just this ONE complete registered FLAP plus its attached rope, same source1536:1024 full-canvas aspect and position. Do not center, enlarge to fill frame, zoom, tighten the crop, extend cloth across the open scene, or mirror it. No people, hands, clothes, poles, tent walls/roof, floor, chair, bed, table, medical props, scenery, text, frame, signature or watermark. Pure neutral black/white ink on a genuine transparent background, no sepia paper. Prefer at least2304 x1536 genuine native detail if supported, without interpolation. All current character, furniture and table layers remain unchanged.
```

Returned native record (no raster/alpha edits, crop or resampling):

```json
{
  "raw_native_path": "/Users/landrisek/.codex/generated_images/01a20287-1cd0-7c92-86c2-31b1d4cb0c1a/exec-f6e44280-cf4c-40f9-8139-6e1a23aad68f.png",
  "image": "04_objects/plachta/foglar/P2W1-plachta-02.png",
  "sha256": "e9c91d54cfef16a43c0c389fe13fda2a568dfefc8e4fa958ba4e0f3bcac76b42",
  "native_size": [
    1536,
    1024
  ],
  "mode": "RGBA",
  "alpha_bounds": [
    0,
    0,
    946,
    1024
  ],
  "alpha_extrema": [
    0,
    254
  ],
  "native_bytes_alpha_unchanged": true,
  "exterior_alpha_samples": [
    {
      "point": [
        300,
        400
      ],
      "rgba": [
        25,
        25,
        25,
        0
      ]
    },
    {
      "point": [
        500,
        100
      ],
      "rgba": [
        67,
        67,
        67,
        0
      ]
    },
    {
      "point": [
        500,
        800
      ],
      "rgba": [
        1,
        0,
        0,
        0
      ]
    },
    {
      "point": [
        700,
        500
      ],
      "rgba": [
        0,
        0,
        0,
        0
      ]
    },
    {
      "point": [
        1400,
        900
      ],
      "rgba": [
        0,
        0,
        0,
        0
      ]
    },
    {
      "point": [
        800,
        150
      ],
      "rgba": [
        1,
        0,
        0,
        0
      ]
    },
    {
      "point": [
        200,
        550
      ],
      "rgba": [
        53,
        53,
        53,
        0
      ]
    }
  ],
  "alpha_note": "Displayed exterior gray RGB values have alpha0 and do not paint a veil. Original also has alpha0 at these sample points; no background repair is claimed.",
  "effective_ppi": 428.45188284518827
}
```

Native alpha0-254 retained; exterior gray stored RGB at alpha0 does not paint a background. Original sampled exterior is also alpha0; this is a pen conversion, not a claimed veil repair. Small generated contour changes remain; no pixel-identity claim. Production600PPI target and print approval pending.
