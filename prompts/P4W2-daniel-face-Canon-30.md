# P4W2 — face inpainting from Daniel Canon

2026-11-24. User delegates canonical reference selection and asks to regenerate the existing blank face. One primary Canon is the byte-identical named copy of the original approved avatar: `04_objects/daniel/foglar/daniel-Canon-01.png`. Head-only target/canonical crops are native, without resampling. Actual pen target: `04_objects/tent/ink/tent_ink.png`. No body regeneration.

## Exact English prompt

```text
Use case: identity-preserve, precise localized face inpainting for a black-and-white comic.

Image 1 is the EDIT TARGET: a native 165 x 185 head crop of Daniel in current P4W2. The blank WHITE FACE is an intentional face mask. Fill ONLY that blank face region (approximately crop x35–119/y60–166). Preserve the existing head angle, full hair outline and strands, ear, outer jaw boundary, neck, crop composition and registration. Do not fill the white hair highlights. Do not add a body or shoulders, zoom, recenter or add headroom.

Image 2 is the ONE PRIMARY CANONICAL IDENTITY: Daniel — Canon, a native head crop from the original approved avatar, now named daniel-Canon-01.png. Daniel is exactly 18 years old. Match this specific recognizable person: fresh smooth youthful face, soft rounder cheeks, gentle short chin/jaw, natural rounded eyes and the same fine nose, mouth and facial spacing. Adapt THAT identity to the existing three-quarter head angle toward image-left in Image 1. Do not lengthen the face/nose or add sharp mature cheekbones, wrinkles, stubble, an angular heroic jaw or generic anime features. The existing outer head/hair/ear silhouette in Image 1 stays fixed; give the face the Canon person's softer proportions within that envelope.

EXPRESSION: mildly taken aback, with eyes directed image-left and a little down. Very slightly parted lips, relaxed level mouth corners. Eyebrows LOW and relaxed near the brow ridge with only a gentle natural arch, not raised high on the forehead. No sad inner-brow pinch, smile, panic or theatrical surprise. Do not copy the Canon reference's smile or forward-facing gaze.

Image 3 supplies PEN TECHNIQUE ONLY: variable hand-drawn contours, selective black shadow shapes, large quiet white areas and sparse directional hatching. Ignore its people, identities, hairstyles, poses, scenery and paper tint. The generated face must fit the existing ink drawing in Image 1.

Return ONE head-crop PNG with the SAME composition and 165:185 aspect ratio as Image 1, at native high detail. Genuine transparent background, opaque white face/skin interiors, neutral black-and-white ink. No gray halo, colored paper, text, border, extra head, people, clothing or props. The face mask is the only drawing area to change.
```

Exact input roles/hashes and crop derivations: `00_draft/storyplot/P4W2-daniel-Canon-face-40/request.json`, `Canon-selection.json`.

## Native result and local working placement

Built-in ImageGen returned native1184×1328RGBA, copied unchanged as `04_objects/daniel/foglar/P4W2-daniel-face-Canon-30.png`, SHA256 `a2c01b659b7c3d969f5193129583bc7a0e027670d4ac1162e0824a7c9738192c`. It retains native alpha0–254 and faint halo outside face; no procedural cleanup. Actual page uses only eyebrows/eyes, nose and mouth through union of3 XML clipRegions intersected with original face-mask contour, avoiding generated head/jaw/halo context. Uniform scale0.11899939258165883, x1479.5206209047738, y117.43826762151484 (native target crop registration plus6source-px local alignment). About2521effectivePPI for this new small component; body29B current-grid351.32PPI/unknown upstream remains truthful. White mask stays active below; original body/own hands/outer jaw/hair/ear/neck/other people/furniture/lettering/frozen snapshots and all pixels outside face unchanged. Active as current user-requested local working correction, no final/new-avatar/production-print approval inferred. Primary reference remains named original `daniel-Canon-01.png`. Evidence: `00_draft/storyplot/P4W2-daniel-Canon-face-40/activation.json`.
