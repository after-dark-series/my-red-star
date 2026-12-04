# Drawing and generation presets

This directory contains the shared conversion and pigment presets ported from
`graphic-novel`. They are available tools; this book's final style and character
identities remain author decisions. No character-specific avatar or scene prompt
from the other book has been installed.

The active project style is **Foglar**, stored under `foglar/` and shown as
Foglar in the workspace. Its [drawing brief](foglar.md) and
[hash-bound manifest](foglar.yaml) use
[`generated-image-1795163667633.png`](../04_objects/tent/unclassified/generated-image-1795163667633.png)
as the primary drawing reference. A gentle warm paper tone is applied as a
separate page layer; character and room PNGs keep their original transparency.
Old `style=corbusier` links resolve to Foglar. The older inherited graphite
presets below are retained as dormant references, not the active drawing inputs.
Original hash-bound creation prompts retain the exact historical paths and text.

- `corbusier.md` and `corbusier-characters.md`: graphite drawing directions.
- `corbusier.yaml`: hash-bound manifest for two neutral graphite swatches under
  `references/corbusier/v2/`. Imported source approvals do not approve this book.
- `watercolor.md` and the corresponding faceless/conversion presets: optional
  grayscale watercolor workflows, preserving the selected input's identity.
- `lazura-ai.md`, `lazura-splattered.md`, `lazura-python-plan.md`: independent
  pigment generation and optional procedural planning.
- `references/lazura/splattered.png`: pigment sample, with no page assignment.
- `background.md` and `cleanup.md`: object background/cleanup directions.


Scene content comes from the page XML window's single `description`.
`render/composition.py` assembles the selected scene medium, while text planning
uses `orchestrator/prompts/`. References establish only their explicit role;
neutral drawing/pigment samples never add characters, props or composition.

The [nurse avatar prompt](zdravotnice-vintage-ink.md) uses the seated dark-haired
woman in two `tent` scenes for identity and clothing. Petra is a separate drawing
reference only. The approved full-body nurse has a dark bun, rolled-sleeve shirt
and longer skirt, following the existing page 1 scene description. Her new
reference is stored in `04_objects/zdravotnice`; the author has approved her
appearance and drawing. The creation prompt remains unchanged.

The first [tent environment prompt](tent-environments-vintage-ink.md) defines one shared
canvas shell and furnishing arrangement, followed by separate exterior and
interior requests. The exterior was generated first; its saved PNG is a binding
shell reference for the interior. The original `tent/1.png` supplies construction
and furniture clues, while the approved nurse supplies only the ink technique.
Both environment images are unoccupied proposals in `04_objects/tent/corbusier`,
with separate prompt hashes and source provenance in the tent catalog.

The [second infirmary furnishing revision](tent-infirmary-furnishing-02.md)
replaces the counter and paired stools with a patient cot, one low backed chair,
a short preparation table for water, clean cloth and bandages, and a separate
clothes bench. The plot and original standing-treatment scenes were reviewed
for their functions; the cot is the author's newly requested addition. The
interior is edited first, then the exterior's view through the doorway is made
consistent with it. These `-02` references retain the existing shell and drawing;
the earlier exact creation prompts and native PNGs are preserved.

The [side-camera revision](tent-camera-03.md) adds a tied, operable canvas
panel to the rear half of the right side wall. The new exterior binds that
construction; the interior camera is beside the opened panel, looking toward
the front entry in the left background. Close draped canvas and a cropped basin
frame the middle working area, with the cot and supply trunk farther away.
The reviewed `tent_blackandwhite.png` supplies composition only, including the
foreground overlap and entry behind the action. Its actual photographic origin
is unverified. No source people, identities, bodies or photographic surface are
copied; the `-03` references remain unoccupied black-and-white ink proposals.

The current [tent layer extraction](tent-layers-04.md) uses that cinematic pair
with the built-in ImageGen. Seven native transparent PNGs retain the full source
canvas: interior space, chair, table/supplies, foreground canvas, and exterior
space, chair and table/supplies. Outdoor trees/scenery are removed; room surfaces
under removed objects are restored. Exact prompts, input/output paths and hashes
are retained. These are manual reference-derived assets, not a fabricated
composition-generation snapshot or a paid project API job. Their real
[frontend instances](../docs/tent-layers.md) live in canonical page XML.

The earlier [P2W1 character prompts](P2W1-characters-01.md) created three independent
transparent character layers using each approved avatar for identity and the
empty layered tent for the camera. Daniel is still dressed at the start of care;
Petra stands near the entry, while the nurse is seated without a baked-in chair.
Native PNGs remain unchanged; canonical XML positions them over the room and
chair, below the foreground table and canvas. Their new poses are working
proposals, while avatar identity approvals remain attached to their original hashes.

The earlier [P2W1 arrival revision](P2W1-arrival-02.md) replaced those poses:
Petra and Daniel's friend support the clothed Daniel while entering the tent,
with no nurse in the first window. A shared three-person contact study is
followed by three registered visible-parts extractions with the built-in
ImageGen. Each person, including their own overlapping hands, remains a separate
PNG and frontend layer. The earlier prompts and PNGs retain their creation history.

The [joined Daniel object](P2W1-joined-04.md) draws Daniel, Petra and
the taller Spike together in a single native transparent PNG in Daniel's library.
All contacts stay in that one object, following the reference book's convention
for attached figures. No decomposition into separate people is planned. The
previous separate pose layers are inactive; the tent and furniture remain
independent objects. The earlier [first joined request](P2W1-joined-03.md) was
rejected by the generator before producing an image; the current request uses
only clothed character references and the empty tent camera reference.

The current [abrasion edit](P2W1-abrasions-05.md) uses only that joined PNG as
its edit target, retaining Petra, the taller Spike and all their contacts.
Daniel's anatomically right side, toward Petra in this view, now has torn and
scuffed clothes, an exposed abraded flank from the ribs to the hip, and surface
abrasions on the right thigh, knee and shin. It remains one transparent object
in Daniel's library. Previous native PNGs and creation prompts stay unchanged.

The [standalone injured character avatar](injured-character-avatar-01.md) creates
a complete new standing reference pose from the injured central man of that
joined drawing, without either helper. It preserves the same face, damaged
clothes and anatomical right-side injury map. The original joined object remains
intact. The avatar is cataloged as an injury-state reference and attached as a
supplemental input to all six page 2 windows, whose descriptions determine the
current pose, clothing and treatment stage.

The [P2W2 four-person object](P2W2-characters-01.md) uses the injured Daniel
reference, Petra, Spike and the nurse, plus one empty-set camera guide made by
the shared renderer. Daniel supports himself against the cot; Petra and Spike
face him, with the nurse entering behind them. This original transparent PNG
remains in Daniel's library as the source for the author's requested
[four independent extractions](P2W2-decomposition-02.md). Each built-in ImageGen
request uses only that source, retains its full canvas and isolates one character.
The page now renders four independent Layers cards. Both the creation and
extraction prompts remain exact records; no project API job was fabricated.

The [P2W3 character requests](P2W3-characters-01.md) generate three independent
objects with built-in ImageGen: Daniel and Spike together while loosening the
damaged right sleeve, the nurse washing bare hands, and Petra walking away.
The five inputs for the joined men include Daniel's approved identity, injury
map, Spike's approved avatar, the empty-set context and Daniel's previous
cot-support pose. Each woman's request uses her own approved avatar and a
shared-renderer empty-window guide. The guides are generation references only.

The [second P2W3 request set](P2W3-characters-02.md) sets exactly eighteen for
every cast member, with visibly youthful faces. It also gives Petra a short
departing step through the doorway and the nurse a more upright washing pose.
Current XML places Petra within the doorway and fits the nurse to the basin;
the nurse remains one PNG and one layer with page-owned occlusion clipping.
Earlier creation prompts remain unchanged.

The [third P2W3 nurse request](P2W3-nurse-03.md) uses a close head-to-hips
character cutout to match normal hand proportions to the fixed washbasin. She
keeps washing while turning her head up-right towards Daniel and speaking.
Inputs are the prior eighteen-year-old nurse cutout, a frozen current-panel
guide and the empty set; no other figures or furniture are drawn into her PNG.
The instruction “Danieli, povol rameno.” is a separate XML speech bubble.

The [Daniel pointing proposal](P2W3-daniel-pointing-03.md) explores the author's
suggestion that he indicate Petra with his healthy left hand. Both men remain
one joined object; support shifts to his healthy hip at the cot. A targeted
second request extends the indication beyond his injured shoulder. The author
has now accepted it, and Daniel `-03` is active. Its original request still
records that it was created as a proposal; activation and acceptance are separate
catalog records.

The [fourth P2W3 request set](P2W3-nurse-basin-04.md) makes the nurse and her
complete washbasin one ordinary object named `nurse`, and separately redraws the
preparation table without a basin. Actual native character/furniture inputs and
the frozen accepted layout are recorded in the prompts and catalogs. The subject
library is now `04_objects/nurse`; historical exact prompts retain their original
`zdravotnice` input paths, with current aliases recorded in provenance.
