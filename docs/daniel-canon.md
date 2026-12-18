# Daniel: current Foglar canon and PNG API

The author approved the exact shown proposal20 on 2026-12-18. Its current native
file is `04_objects/daniel/foglar/canon-daniel-shirtless.png`, SHA256
`fedb918da82c8313b84a063f61f28cd750bd06b4675d9609e290344bf7e1a237`.
It supplies Daniel's own likeness, glasses, natural adult proportions, irregular
fine BLACK hair mainly near the sternum and both nipples, sparse broad pectoral
planes, and directional shading based on the original `tent_ink.png`.
Scene pose, clothes and injury phase still come from that scene's storyboard and
draft. This adoption does not redraw existing pages.

`GET /foglar/daniel/shirtless` returns those exact PNG bytes, with
`Content-Disposition: inline; filename="canon-daniel-shirtless.png"`.

The author requested three named wardrobe canons:

| PNG in `04_objects/daniel/foglar/` | API | Wardrobe |
| --- | --- | --- |
| `canon-daniel.png` | `GET /foglar/daniel` | Light shirt with one left pocket, dark shorts, belt, canvas shoes |
| `canon-daniel-shirtless.png` | `GET /foglar/daniel/shirtless` | Exact approved20, dark shorts and canvas shoes |
| `canon-daniel-underwear.png` | `GET /foglar/daniel/underwear` | Intact opaque white briefs, bare feet |

The new clothed and underwear drawings independently use the same exact approved20
parent and full original tent_ink. They are requested working wardrobe references;
their exact new pixels are generated, not falsely recorded as author-reviewed.
The primary identity source in `creation-policy.yaml` stays the approved shirtless20.

`GET /foglar/daniel/page/1/window/2` returns Daniel's current individual layer in
that window, with the public filename `p1w2-daniel.png`. The general pattern is
`/{style}/{object_id}/page/{page}/window/{window}`; the requested example
`/foglar/daniel/page/1/window/5` will work when that window exists. At adoption,
current page1 has windows1–3. Addresses use current XML numbering after
repagination, never the older page number embedded in an old PNG name.

The API reads the live XML selection. In Composition mode it reads the remembered
Layers selection. A hidden historical alternative or a joined scene is not a
substitute for an individual character. Missing windows/individual layers return
404; multiple current candidates return409. PNGs are not resized, color-corrected,
trimmed or composed for these endpoints. ETags follow the actual returned bytes.

Scene filenames now use `p<page>w<window>-daniel.png`, following the author's
lowercase naming clarification of 2026-12-18. Shared images list all depicted
people, for example `p56w2-daniel-adela.png`; style stays in the directory.
`orchestrator/artwork.py` supplies the common filename allocator and reader.
Subsequent native generations use collision-free `-02`, `-03`, etc. filenames;
the public response filename remains `p<page>w<window>-daniel.png`. Never overwrite
a native PNG to change the current selection: update the live XML layer instead.

`orchestrator/asset_relocations.json` keeps retained native sources readable through
byte-identical aliases. Removed unused images remain unavailable; their original
paths, hashes, creation records, prompts, model ancestry and past approvals survive
only as metadata. Do not restore deleted images or redirect their historical names
to later pixels with another hash.

The current catalog `styles.foglar.shirtless` and `identity_reference`, and
`orchestrator/creation-policy.yaml` all select the same approved20 native. Earlier
identity states remain in `identity_history`. Approval and migration evidence:
`00_draft/archive/Daniel-canon20-three-wardrobe-2026-12-18/`.

## Working folder cleanup, 2026-12-18

The current active-only cleanup through `purge` leaves exactly52 Foglar PNGs in
both the physical folder and Objects API: the3 wardrobe canons above and49 actually
used scene drawings. This includes current pages, deferred pages and remembered
Layers. Joined contact groups remain whole, including P15W1 Daniel+nurse+basin
and the original P56W2 Daniel+Adéla cutout; neither is an independent person.

19 drawings previously stored in `_history` are still used in deferred scenes.
They were moved byte-exact into the working folder with short page/window/person
names and collision-free suffixes. Live image locators and their existing catalog
cards were updated; original aliases resolve to the same native SHA. This is a
relocation of existing work, not new artwork or a new identity approval.

192 unused PNGs were permanently deleted (249,137,217 logical bytes):182 historical
PNGs,9 obsolete working variants and1 unplaced proposal. Both main/local `_history`
and `_proposals` directories are absent. No replacement PNG or XML archive was
created.90 OFF-in-both-modes render nodes (including2 references to already-missing
files),248 obsolete quality declarations and269 dead catalog cards were removed;
19 existing deferred cards were brought into the current catalog. All52 retained
native hashes were exact at the cleanup transaction. The concurrent P16W1 task
subsequently replaced its current drawing with `p16w1-daniel-20.png` and removed
the superseded `p16w1-daniel-10.png`; this new active drawing is preserved. The final
read-only audit again confirms52 files, all preserved, with no deletion candidates
or missing XML asset references. Six obsolete decomposition outputs were removed,
including3 whose files were already missing. Storyboards and the protected Realistic/Art Deco sources
are unchanged.

Current identity, casting, age and clothing references use own20 and its three
current wardrobe canons. Obsolete head/body/garment image templates were retired;
their actual historical approvals remain metadata. The anatomical-right injury
direction and all retained scene drafts still determine injury and clothing phase.
Other people previously referring to the retired shared cast sheet now use their
own current identity references; the full original tent_ink supplies pen style.

All63 affected current/deferred full-page RGBA buffers, dimensions and DPI match
before and after; the other3 page XML files are byte-exact. All retained layer
attributes, order, placement, visibility and creation metadata are exact except
the19 byte-exact image relocations. The latest P16W1 LOCAL drawing and P8W2 scale
repair are preserved. No new snapshots, MODEL calls, image edits or print approval.
All3 canonical PNG endpoints and the current P16W1 Daniel endpoint return exact
native bytes; P15W1 correctly remains a joined group.

Verification: `00_draft/archive/daniel-active-only-cleanup-2026-12-18/verification-final.json`.
The earlier30-file cleanup and wardrobe adoption remain historical evidence in
`00_draft/archive/Daniel-foglar-library-cleanup-2026-12-18/` and
`00_draft/archive/Daniel-canon20-three-wardrobe-2026-12-18/`.
