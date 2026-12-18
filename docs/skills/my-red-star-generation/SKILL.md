---
name: my-red-star-generation
description: Prepare or regenerate My Red Star comic compositions and independent character/background layers from their XML draft and illustrated storyboard, using own canonical avatars and tent_ink style.
---

Work in `/Users/landrisek/workspace/my-red-star`. Read the project's current AGENTS.md for scene continuity and protected work.

Before generating or replacing art, inspect the target window's `protected` tag.
When true, skip it even during batch canon repairs. Only an explicit author
instruction to unlock this window permits the separate protection API unlock;
never remove the tag or write its PNG/XML directly to bypass the guard.
See `docs/artwork-protection.md`. Preparing inputs and read-only review remain allowed.

Every live XML `<window>` and `<render>/<layer>` owns one `<creation version="1">` with two inputs:

- `<draft>`: concise factual description, at most 600 characters. Specify the subject/action, pose and camera, clothes/injury phase, each hand's ownership and any held object or important occlusion. Keep creation history, approval claims and technical audit out of this text.
- `<storyboard image="04_objects/...png">`: an actual simplified drawing close to Foglar/Graphic Novel storyboard art: recognizable complete contours, natural adult proportions, concrete limbs/hands/pose, hair and clothes. Use sparse interior detail/hatching and broad white planes; the face may be blank, but faceless is optional. This is not a stick figure, skeleton, joint diagram or bounding-box illustration. Geometry/entities/joints may accompany it as layout metadata, never replace the drawing. Schema: `render/creation.py`; actual-image preparation: `orchestrator/creation_inputs.py`. `state="derived"` and the earlier geometric backfill do not mean a real storyboard exists. `authored` means inputs were edited, not that any future generated pixels were approved.

Author clarification: inspect existing Graphic Novel `04_objects/*/storyboard/*.png` to understand the intended drawing level. Those other characters are examples only, never identity inputs for My Red Star. For Adéla, inspect her own original object drawings before proposing a new generation. Her existing full figure11 (`04_objects/adela/foglar/adela-avatar-fuller-leg-contours-hatching-11.png`) is a candidate for this simpler drawing level; it has not replaced the current own identity master. The current own WHOLE/SAME sheet remains identity authority. An existing image may be chosen as the actual storyboard when it matches the intended simplified drawing and subject/pose; do not silently relabel arbitrary finished scenes as storyboards.

Use the selected unit's own draft/storyboard. A composition may contain several people; a character layer contains exactly one person with their own complete visible arms/hands and held items. Background has no people. Keep layers separate rather than regenerating a joined scene to fix one face.

Prepare actual model attachments with:

```sh
.venv/bin/python -m orchestrator.creation_inputs export --page 10 --window 1 --layer EXACT_XML_KEY
```

Omit `--layer` for the whole window. The command creates a reviewable input manifest and prompt in `cache/creation-inputs`, without calling a model. The same recipe is editable via the Draft a storyboard controls in Layers/Composition.

A new drawing receives only:

1. That unit's explicitly selected illustrated storyboard PNG and concise draft. Attach its native bytes; never generate a stick-figure PNG as a substitute.
2. The full original `tent_ink.png`, for drawing style only.
3. Each depicted person's own canonical avatar, for identity and adult natural proportions only.

Reference bindings live in `orchestrator/creation-policy.yaml`; use the person's own entry. Do not substitute Daniel's avatar for Petra, Adéla or Spike. Combining already-existing whole/SAME own boards without scaling is reference packaging, not a new identity or a model call. Do not copy avatar pose/clothes into the new scene.

Do not automatically attach an old finished scene, previous generated person, historical prompt, or rendered page as a fresh model input. An explicitly selected existing simplified drawing may serve as the storyboard; otherwise old art remains comparison/history material. When an illustrated storyboard is missing, prepare or select that drawing for the requested unit before generating the final art. Do not call a geometry diagram a completed storyboard. Future fresh recipes supersede the former old-raster-as-edit-parent convention; never relabel old actual inputs or alter frozen creation records. Use the built-in image tool when generating images in chat; export the prepared file paths into its real request. Record actual inputs/calls/native bytes, retain old layers OFF and use whole-object XML placement. No paid call is implied by preparing/exporting a recipe.

Aim for sparse black pen, broad white planes, selective short hatching, realistic adult head/body proportions and ordinary natural bodies. Daniel keeps his approved likeness, glasses and black individual chest hairs where visible; softness comes from white gaps and density, not gray ink. Preserve that scene's wardrobe/injury phase. Paper tint is applied separately at assembly.

Daniel's exact author-approved own identity is native20 at `04_objects/daniel/foglar/canon-daniel-shirtless.png`, returned unchanged by `GET /foglar/daniel/shirtless`. Fine BLACK hair is concentrated near sternum and BOTH nipples, with sparse broad pectoral planes; no heavy furry wings or honeycomb. `canon-daniel.png` is the normally clothed wardrobe reference at `GET /foglar/daniel`; `canon-daniel-underwear.png` is the opaque white briefs/barefoot reference at `GET /foglar/daniel/underwear`. Those two new wardrobe variants are author-requested working drawings, not falsely exact-pixel-approved. The active identity binding in `orchestrator/creation-policy.yaml` stays the exact approved shirtless20. Use original tent_ink directional hatch groups, light fold planes and black contact shadows. Current scene names use `p<page>w<window>-<subject>.png`; allocate new immutable versions with `orchestrator.artwork.output_path` rather than overwriting. The window API follows the actual individual XML source. Old source names resolve to their ORIGINAL bytes through the relocation map; frozen creation names stay historical. See `docs/daniel-canon.md`.

Creation metadata does not paint. Preserve current art, lettering, placement and RAW historical snapshots when editing it. Use `creation_inputs.save` (optimistic revision guard) and `xml.serialize_preserving_snapshots`. Check the actual request references and painted invariants. Previously produced schematic PNGs stay historical artifacts, not valid storyboard attachments. No automatic mass regeneration or new canon selection follows from correcting this definition.

All artwork filenames are lowercase, including canonical avatars (`canon-daniel.png`, `canon-daniel-shirtless.png`, `canon-daniel-underwear.png`, `canon-adela.png`) and storyboards. Scene files use `p<page>w<window>-<subject>[-02].png`; style stays in the directory. Keep historical paths as byte-identical aliases and never overwrite a native PNG.
