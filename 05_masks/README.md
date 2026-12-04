# Object masks and underpaints

Use `05_masks/<subject>/<style>/PnWn-<subject>-mask.png` for object underpaints,
partially mirroring `04_objects`. A mask layer retains its source canvas and
registration; page placement stays in XML.

`make masks MASK_PAGE=N` materializes existing silhouette-fill layers and records
deterministic recipes with source/output hashes in
`05_masks/<subject>/<subject>.yaml`. Missing registered PNGs can also be restored
by the renderer from these recipes. Hand-authored masks remain versioned.

`05_masks/.gitignore` lists reproducible generated PNGs individually; recipes and
source assets stay in Git. Manual face mask `daniel/foglar/P4W2-daniel-29B-face-mask.png` is registered
with `generated: false`. It keeps Daniel29B’s source canvas and is available
as an active overlay in P4W2; its traced contour is recorded in
`00_draft/storyplot/P4W2-daniel-face-mask-38/contour.json`.
