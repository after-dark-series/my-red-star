# Shared object library

## Vlastník každého obrázku

Každý objekt má jednu vlastní složku. Celá spojená kresba, referenční list nebo podklad patří dominantní postavě či předmětu. Připojené rekvizity a vedlejší postavy zůstávají součástí tohoto obrázku. Při shodném zastoupení zvol jednoho vlastníka; není třeba vytvářet kopii pro každou postavu.

`workday-refs` byla 17. 12. 2026 zrušena a všech 83 nativních PNG přemístěno beze změny bajtů. Vlastní referenční listy jsou u jednotlivých postav; společný čtyřčlenný kánon má zvoleného vlastníka Daniela. Technika původního pera patří stanu, vlak a batohy mají vlastní objekty. Tato organizace nemění schválení, identitu ani požadované samostatné vrstvy postav.

Staré cesty v neměnných záznamech tvorby překládá `render.assets.resolve` podle `orchestrator/asset_relocations.json`. Přesný přesun a hash každého souboru je v `00_draft/archive/Workday-references-object-ownership-2026-12-17/relocations.json`. Nové zápisy používají současnou cestu vlastníka.

On 2026-12-01 the author authorized deleting all disposable exports and the
955 reviewed duplicate outputs, while retaining original and used artwork.
Original RGB/native/pose source files from `exports/sources` and specifically
catalogued sources were moved byte-for-byte into
`../00_draft/storyplot/disk-cleanup-2026-12-01-01/retained-originals/`.
The exact old paths, new paths and SHA-256 values are in
`../00_draft/storyplot/disk-cleanup-2026-12-01-01/source-relocations.json`.
Use that map to resolve historical creation paths; frozen snapshots and actual
input history keep their original paths. Backup-location fields in the current
catalogs point to the retained files. Historical review previews in `exports`
were deleted with the author's approval; their absence does not delete or
revoke the source artwork or its approval.

Each subject has a lowercase folder and a version 2 YAML catalog:
`<subject>/<subject>.yaml`. PNGs are grouped by style. The current collections are
`adela`, `daniel`, `spike`, `ewa`, `max`, `petra`, `tent`, `nurse`,
`zidle`, `pripravny-stolek`, `plachta` and `backgrounds`.
The additional `frames` catalog provides
eight reusable panel borders for page planning.

Existing filenames, original canvases and image bytes are preserved. `realistic`,
`artdeco` and `watercolor` retain their existing folder assignments. Images that
previously had no style folder are under `unclassified`; this is a holding label
for an unknown medium, not a generation style. The original location, SHA-256
and native pixel dimensions are recorded in the subject catalog.

New artwork with an established window uses
`<subject>/<style>/P<page>W<window>-<subject>[-02].png`. Keep that original asset ID
when reusing it in another window. General references without an assigned window
keep their filenames. Retain alternatives using the next free numeric suffix.


The [standalone injured avatar](daniel/foglar/daniel-injured-avatar-01.png) is a
separate state reference after the bicycle fall. It derives the injured central
man's face, torn clothes and anatomical right-side abrasions from the joined
`P2W1-daniel-05.png`, in a clear standing pose with the helpers removed.
`daniel.yaml` records it as `injury_reference` and
`state_references.after_bicycle_fall`, alongside the unchanged approved identity
master. Page 2 attaches it as a supplemental reference in all six windows;
each window's description still determines pose, current clothing and treatment.
This new reference is generated artwork awaiting review, without print approval.

The [nurse catalog](nurse/nurse.yaml) contains an author-approved avatar
derived from the seated dark-haired nurse in `tent`, using Petra only for drawing
technique. Her dark bun, rolled-sleeve shirt and longer skirt follow those sources
and the existing `nurse` scene identity. Her character appearance and drawing
are approved.
The imported `artdeco` and `realistic` collections are retained.

The `tent` library also contains paired proposed
[exterior](tent/foglar/tent-exterior-03.png) and
[side-camera interior](tent/foglar/tent-interior-03.png) references of one
unoccupied camp infirmary. The right long wall has an operable canvas field in
its rear half. The narrative camera looks through that opening toward the
ordinary front entry at image left behind the action area. Nearby canvas and
a cropped preparation table/basin form the foreground; the cot and supply trunk
remain at the opposite wall. This is a viewpoint through an actual opening,
with roof and supports intact. The earlier furnishing/camera pairs are preserved
as superseded proposals.
Their shared geometry and furniture arrangement are recorded as a proposed
`setting_design` in [tent/tent.yaml](tent/tent.yaml); page placement remains in XML.
The twelve original `unclassified` entries and their image bytes are preserved.

The current [layered tent set](../docs/tent-layers.md) derives from the `-03`
camera pair. Native transparent PNGs separate the room, chair and grouped
preparation table/supplies in both views, plus the near interior canvas flap.
All layers retain the full 1536 × 1024 source canvas for registration. Outdoor
scenery is transparent, including the view through the entry. The room is
restored beneath removed objects. The cot, trunk, bench and lamp remain in the
room layer. Page 2 renders six editable interior stacks; page 1 has prepared
exterior stacks in windows 1, 4 and 6. XML owns each instance's placement,
clipping, paint order and visibility. Catalogs record image identity and use.
The neutral white paper PNG is a procedural constant fill for the page's text
space, separate from the transparent artwork. New layers remain working assets
pending author review; no print approval is implied.

P2W1 now uses one ordinary object, `daniel/foglar/P2W1-daniel-05.png`.
The joined drawing belongs to Daniel's library and includes Petra, the taller
Spike, and every hand and physical contact. The latest edit makes Daniel's anatomically right
flank, shoulder, shorts and leg visibly scuffed and torn after the bicycle fall;
the right flank is exposed through the damaged shirt, with superficial abrasions.
The previous joined `-04` version retains its historical catalog record. The room and furniture stay
separate. The approved avatars remain identity authorities; this new panel pose
has its own hash, exact prompt and native-source provenance without inheriting
their approval. Earlier separate pose PNGs remain in the library without active
P2W1 use. Keep attached figures together in future conversions or edits. See the
[character-layer manifest](../docs/tent-layers.md#postavy-v-prvním-okně-druhé-stránky).

Daniel's available artwork is listed under `styles`. Seven already removed
casting/costume variants and earlier P2W1 poses retain their complete records,
hashes, approvals and provenance under `archived_styles`.

P2W2 uses four independently extracted objects: `daniel/foglar/P2W2-daniel-02.png`,
`petra/foglar/P2W2-petra.png`, `spike/foglar/P2W2-spike.png` and
`nurse/foglar/P2W2-nurse.png`. Each keeps the original 1536 × 1024
canvas and its own scene reference and render layer. The unchanged joined
`daniel/foglar/P2W2-daniel.png` remains the extraction source. Native outputs,
parent hash and exact extraction prompts are recorded in each catalog. The
[P2W2 manifest](../docs/tent-layers.md#postavy-ve-druhém-okně-druhé-stránky)
records their placement and the separate empty chair.

P2W3 now uses the author-accepted `daniel/foglar/P2W3-daniel-03.png`: Daniel points
towards Petra with his healthy left hand while Spike removes the right sleeve.
Both men and all contacts remain one joined ordinary Daniel object.
`nurse/foglar/P2W3-nurse-04.png` contains the eighteen-year-old nurse AND her
complete washbasin, including both hands and all rim contacts, in one ordinary
character object. The independent `pripravny-stolek/foglar/P2W3-pripravny-stolek.png`
contains continuous table wood, jug, cloths, bottle and supply case, with no basin.
`petra/foglar/P2W3-petra-02.png` remains the separate departing figure.

The nurse subject library was renamed from `zdravotnice` to `nurse`; all six
existing PNGs moved byte-for-byte, with approvals and original creation paths
preserved. Current references use the new names. All four characters are exactly
eighteen. Earlier P2W3 PNGs remain historical variants. Daniel's accepted gesture
does not approve production printing; the new nurse/basin and table artwork
has status `generated`. [Placement and references](../docs/tent-layers.md#postavy-ve-třetím-okně-druhé-stránky)
remain page-owned, and speech is authored in XML rather than painted into PNGs.

The `max` collection and the image named `ewa.png` in Daniel's collection retain
their previous ownership. Review their content before assigning them to the
current plot's characters; filenames alone do not determine identity.

The working drawing folders are now named `foglar`. This is a byte-preserving
path migration, recorded in each asset’s provenance and path history; identity
approvals remain bound to the same hashes. `backgrounds/foglar/paper-warm.png`
is the separate page-level multiply tone. Archived generation prompts retain
the actual old input paths; active catalog and XML paths use `foglar`.
