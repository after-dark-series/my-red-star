# Complete window compositions

Keep complete scene PNGs in `<style>/<spread>/PnWn.png`, for example
`storyboard/001/P1W1.png` or `watercolor/002_003/P2W1.png`.
Page 1 uses `001`; following spreads use `002_003`, `004_005`, etc.
Use `000` for the cover.

The runtime supports `storyboard`, `watercolor` and `corbusier`. Independent
AI/Python pigment layers use `lazura/<spread>/` with source mode and sampling
recorded in XML and persistent job state.

The page XML selects the exact active image. Several styles and variants may
coexist; a newly created image does not replace an authored selection or establish
approval. A complete scene may remain in use without decomposition.

Shared object artwork lives in `04_objects`; visual research without an assigned
window remains in `00_draft/storyplot`.
