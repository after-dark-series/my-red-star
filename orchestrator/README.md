# Orchestrator

Text planning and image generation share the XML readers and validation, but run
as independent commands. The model chooses story division and scene design;
selection, validation, merging, statuses and skipping are deterministic Python.
No automatic image request follows either text command.

```sh
make pages ORCHESTRATOR_CHAPTER=chapter1.md ORCHESTRATOR_START_PAGE=1
# Aliases: make chapter-to-pages, make chapters-to-pages
make windows ORCHESTRATOR_PAGE=1
# Alias: make pages-to-windows
```

Use a free global start page. This repository already has pages 1–11; those
unattributed stories are preserved, not silently regenerated. Empty XML templates
can receive story text while retaining their canvas, notes and placeholder windows. Chapter membership
is never inferred from its numeric name. A partial/custom rewrite remains an
explicit authoring task; this command partitions a whole chapter losslessly.

Configure nonsecret defaults and `OPENAI_API_KEY` in ignored `.env`.
Explicit shell or Make settings take precedence, including false/blank overrides.

| Variable | Meaning |
|---|---|
| `ORCHESTRATOR_CHAPTER` | `1`, `chapter1.md`, or `01_chapters/chapter1.md` |
| `ORCHESTRATOR_START_PAGE` | First global page number; default 1 |
| `ORCHESTRATOR_PAGE_COUNT` | Optional number of XML documents, at most 100; a spread counts as one |
| `ORCHESTRATOR_PAGE` | Selected page for windows: `1`, `page1`, or `page1.xml` |
| `ORCHESTRATOR_MODEL` | Required text model identifier for an actual API request; no image model fallback |
| `ORCHESTRATOR_MAX_OUTPUT_TOKENS` | Response limit, default 24000 |
| `ORCHESTRATOR_DRY_RUN` | `true` writes only request/audit, with no API or page mutation |
| `ORCHESTRATOR_FORCE` | `true` explicitly replans eligible text-only work; default false |

`make pages` returns XML page stories, rejects missing/duplicated/reordered/changed
words and punctuation, checks sequence/spreads/reserved page ranges, and creates
`story`, empty `windows` and empty `render`. It preserves source chapter files.
Each generated story records `status="generated"`, `source` chapter path,
`sourceHash` (SHA-256 of decoded UTF-8 chapter text), shared `batch` ID, one-based
`part`, total `parts`, and `startPage`. A repeat skips before opening an API client
only when the full consecutive batch still matches the chapter and requested range.
Changing the chapter makes that batch stale; force can replace only its own pages
without downstream windows/render layers. Unrelated pages cannot be overwritten.

`make windows` asks for `<plan><windows>…</windows><render>…</render></plan>`.
It receives the page story, neighboring stories, catalog descriptions/paths and
frame geometry, and the XML schema vocabulary. No raster attachments are sent by
this text-only command: camera and reference choices still need visual review.
Validation checks known attributes, positive canvas/geometry, camera, exact interaction
targets, existing source assets, same-canvas layer-member partition, output ownership
and collisions, independent frame paths, insets and matching apertures. New layouts
use non-overlapping frame bounding boxes; deliberate crossings remain manual edits.
The script adds fitted description placeholders then frame layers in paint order.
It writes `windows status="generated" sourceHash="…"` against the exact page story.
Composition/decomposition image stages stay `planned`; no image is generated or
approved. Render the textual layout separately with `make render`.

Completed windows skip before client construction after schema and reference
validation. Existing complete unmarked plans are recorded without an API call;
partial plans fail without overwriting. Story changes make a marked plan stale.
Force can replan only an empty/text-preview layout; placed artwork prevents it.
Changes to model, catalog or prompting rules alone do not invalidate completed work;
use explicit force for a new design. A generated status does not imply visual approval.

Requests and raw responses, results, before/proposed XML are audited under ignored
`cache/orchestrator/<stage>-<run>/`. Credentials are never copied. A lock blocks
concurrent orchestrator runs; inputs are compared again before writes so edits made
while the API is running cause a conflict. Validate all pages before installing the
batch; ordinary write failures roll back already written files. Backups remain for
recovery after a process/machine interruption; multi-file writes are not a database
transaction. No automatic API retries or repair loops: incomplete, refused or invalid
responses leave pages unchanged and never mark a stage complete.

The text client uses the documented [Responses API](https://developers.openai.com/api/docs/guides/text)
with `store=false`, requesting plain XML and validating locally. XML has no native
JSON-schema output constraint; it is checked independently of model compliance.
Prompting contracts live in `orchestrator/prompts/pages.md` and `windows.md`.
Tests use a fake Responses transport; live model quality is not established by tests.

`make server` exposes this same planning engine and the composition pipeline over
a local JSON API, with synchronous create-only operations and application-owned layout rules. See the
[API and Postman guide](../server/README.md) for requests and local Postman collections.

## Command entry points

Production Python commands follow `make <name>` → `scripts/<name>.sh` →
`orchestrator/<name>.py`: `pages`, `windows`, `composition`, `object`,
`decomposition`, `background`, `render`, `sandbox`, `unzip` and `openai`.
Shell helpers share environment loading; `planning.py`, `pipeline.py`, `images.py`,
the raster engine and sandbox/background utilities keep shared implementation.
Old Make aliases still reach the corresponding named entry point. `marker` stays
in Node; install, clean, help and test targets retain their native implementations.

After successful `make composition`, an unconfigured description slot becomes a
PNG layer at the window's page position with its clipping. If the slot is absent,
the command inserts a composition layer before that window's frame. Existing
composition image references (including disabled passes), positioned objects and
custom/disabled slots remain unchanged. Ambiguous description slots fail before
an API call. The command never covers an existing decomposed scene automatically.

The shared renderer validates the proposed page before XML publication and writes
`06_print/pageN.png`; composition integration always targets its source page,
regardless of a stale `RENDER_PAGE`. Dry runs only prepare the image audit. API
failures never change XML. Concurrent page/print edits and render failures retain
the existing XML; the generated PNG remains available for review. Before/proposed
XML, preview and result are under `cache/openai/PnWn/integration/`. Rendering is
not visual approval. Already configured artwork is re-rendered without changing
its placement or activation. `make openai` retains its historical image-only behavior.
Composition commands share the nonblocking planning lock. The HTTP composition
operation runs this pipeline in a separate process to isolate image environment
settings, forbids overwrite, and rejects existing output before API calls, including
dry runs. Create-only PNG publication also refuses files created during generation.

## Independent image commands

# Image generation

`images.py` selects embedded windows from `02_pages/pageN.xml`, validates its geometry and
references, constructs the image prompt and attachments, and writes the generated
PNG to the manifest's `Output`. It does not compose or render pages.

`make openai` invokes this generator through `scripts/openai.sh` using
`OPENAI_PAGE` and `OPENAI_WINDOW`. The `make-composition`, `make-object` and `make-decomposition` skills use the
corresponding Make pipeline commands, then integrate and verify page XML.

Use `./scripts/openai.sh --dry-run` to preflight the selected manifest. Audit
records stay under `cache/openai/`. A dry run makes no image API request;
this shell wrapper still requires configured credentials. Model and generation
settings are independent of page rendering.

This folder is a command directory, not a Python package: it intentionally has
no `__init__.py`, so `import openai` resolves the installed OpenAI SDK. Run the
local generator as `.venv/bin/python orchestrator/images.py`. For local prompt helpers,
load that file with `importlib.util.spec_from_file_location` under a distinct
module name; the `pages-to-windows` skill describes local validation helpers. Do not import the local script as `openai`, which is the SDK namespace.

Object outputs follow [stable window IDs](../04_objects/README.md), for example
`04_objects/astrid/storyboard/P7W3-astrid.png`. The authoring skills select the
name; this command follows the explicit `Output`. `Source` continues to load
and attach the actual reference image, including an image authored for another
window or an unchanged general identity reference.

Composition generation from the browser carousel uploads the selected PNGs and
retains each selected scene `Source` as an explicit object-to-attachment binding
in the prompt. Objects sharing a PNG point to the same attachment even when the
carousel order changes. Additional references remain mandatory supporting inputs;
they do not invent new scene objects. A Source fixes the specific object's identity
and physical geometry: camera, box and crop control its view, placement and framing,
not a replacement design. Every reference is binding in its assigned role. Character
poses and limb positions may follow the scene while identity and body proportions
remain fixed; rigid props, furniture, architecture and terrain retain their physical
shape, construction and arrangement of parts across different viewpoints. A style
reference controls the drawing medium, not the depicted object's identity or design.
Exact pixel reuse requires the original PNG render layer;
generation guidance alone cannot enforce pixel equality.

Browser regenerations replace the previous unaccepted local draft after successful
generation and guarded XML publication. The old draft PNG moves to `replaced/` in
the new run's cache audit; its inactive layer is removed. Used, explicitly kept and
shared compositions are retained. API/publication failures keep the old draft.
Original request retries reconnect; a fresh request with the current page revision
starts a new draft. Missing selected PNGs have a read-only description fallback,
and the next successful generation repairs those stale render links in XML.

## Composition, single object and decomposition from window XML

`make xml-to-composition` is an alias for `make composition`. Historical
`yaml-to-composition` and `yaml-to-object` aliases remain available. The source
is XML; field names such as `Objects` below refer to the internal validated
adapter. See [XML format](../docs/xml-format.md) and the
[attribute glossary](../docs/xml-attributes.md) for authoring.
Both use the OpenAI API, enabled `Objects` and the full `Composition` instructions,
writing the scene to the manifest's `Output` in `03_composition/`.

The selected output medium takes precedence over older medium labels in scene
prose and reference images, including the final prompt reminder. Foglar uses
the shared drawing-language sections of `prompts/foglar.md` for both objects
and complete scenes. Complete scenes omit the object-conversion scope and
chroma-key background sections: XML camera, poses, contacts and authored
environment remain authoritative. Hair, ears and figures use the same selective pen-and-ink
hand as the architecture; warm paper is a separate page-level tone. This is prompt guidance, not a guarantee of model
compliance; spatial contacts and the returned image still require visual review.

For a style conversion of the exact Layers result, export the window aperture
with the shared renderer and pass `OPENAI_COMPOSITION_CONTEXT_IMAGE` as an explicit
`/my-red-star/exports/...png` path to `make composition`. It must match the XML
window aspect ratio. This complete rendered scene becomes the sole image input;
its geometry takes priority over approximate boxes and older assembly prose.
The existing XML objects, camera, contacts and blank-face state remain in the
prompt, with no invented scene object or changed source references. The immutable
audit labels this attachment `scene-context`. Output resolution still follows
the normal 600 PPI generation floor. This CLI option does not switch the page's
authored Layers stack or change the browser reference list.

`make object` (alias `make xml-to-object`) generates only the exact `Objects.Name` selected by
`OPENAI_OBJECT`, directly into the explicitly selected `OPENAI_OBJECT_OUTPUT`.
It does not generate or decompose a whole scene. For example:

```sh
make composition OPENAI_PAGE=8 OPENAI_WINDOW=1
make object OPENAI_PAGE=8 OPENAI_WINDOW=1 \
  OPENAI_OBJECT='Fat Swimmer' \
  OPENAI_OBJECT_OUTPUT=04_objects/fat-swimmer/storyboard/P8W1-fat-swimmer-02.png \
  OPENAI_OBJECT_USE_SOURCE=false
```

All selections can instead live in `.env`, after which run either
Make target without arguments:

```dotenv
OPENAI_PAGE=8
OPENAI_WINDOW=1
OPENAI_OBJECT="Fat Swimmer"
OPENAI_OBJECT_OUTPUT=04_objects/fat-swimmer/storyboard/P8W1-fat-swimmer-02.png
OPENAI_OBJECT_USE_SOURCE=false
OPENAI_IMAGE_MODEL=gpt-image-2.5-sunburst
OPENAI_IMAGE_QUALITY=high
OPENAI_OVERWRITE=false
OPENAI_DRY_RUN=false
```

`OPENAI_API_KEY` is required for a live request. Model, quality, size, overwrite
and dry-run settings are shared by both commands. Explicit shell or Make values
override saved defaults, including all `OPENAI_OBJECT*` settings.
Composition ignores those object-only settings. Add `OPENAI_DRY_RUN=true` to
either target to validate and save its exact prompt without a paid request.

Object generation reads the selected member's `Appearance`, `Description`,
`Crop`, `Box`, `Orientation`, `Gaze`, `Contacts`, the shared `Camera` and window
geometry. Put essential pose and direction cues in those fields: scene-level
`Composition`, lettering and
`Decomposition` are excluded to avoid generating the other characters.
Mentions of other characters inside the description are directional context.
The full window canvas and selected Box are preserved, without recentering.

`OPENAI_OBJECT_USE_SOURCE` defaults to `true`: attach only the selected member's
`Source` through `images.edit`, or use `images.generate` if it has none. Set it
to `false` to generate afresh from text through `images.generate`. Unselected
references are never loaded; stale files belonging to other objects do not
block this command. The original window manifest is never rewritten.

For interactions or gaze direction, set `OPENAI_OBJECT_CONTEXT_IMAGE` to a
repository-relative PNG of the current panel or page (or `/my-red-star/…`).
It is attached after the selected Source with an explicit **scene-context-only**
role: use it for target position, orientation, camera and scale, while returning
only the selected isolated object. Its immutable snapshot and role are recorded
in the audit. A context attachment uses `images.edit` even if
`OPENAI_OBJECT_USE_SOURCE=false`; that flag only controls the identity Source.
The `make-object` skill supplies the selected window composition here whenever
one exists; the command itself does not auto-discover it. If no composition
exists, the skill explicitly passes an empty context setting to override stale
environment defaults. Placement in page XML and visual verification are completed
by the skill after generation.

The output must be a window-specific PNG at
`04_objects/<subject>/<style>/PnWn-<subject>.png` (or a numbered alternative).
Repository-relative paths and `/my-red-star/…` paths are accepted. There is
no implicit destination inferred from a display name or a decomposition layer.
Existing PNGs require `OPENAI_OVERWRITE=true`. The command fits the window
canvas without cropping (padding with the key color when API and window aspect
ratios differ), calls `make background`, verifies alpha and then publishes the PNG and
subject catalog together, preserving existing catalog metadata. Concurrent
changes to either destination abort publication; failures leave the existing
canon intact. Overwrites retain backups in the audit.

Audits under `cache/openai/PnWn/object/<run>/` contain the source XML and selected internal contract (`selected.yaml`), exact prompt, reference snapshots, request, raw image, green-key image,
clean RGBA and result metadata. Review the artwork before use. The object command does not change XML placement or render the
page. A replacement at an already-used path appears on the next `make render`;
a new path must be explicitly selected in the page's ordered `render/layer` list with window membership.

```sh
make composition OPENAI_PAGE=7 OPENAI_WINDOW=2
make decomposition OPENAI_PAGE=7 OPENAI_WINDOW=2
```

Both commands read `P7W2` inside `02_pages/page7.xml`. Explicit `OPENAI_*` shell or
Make settings override `.env`; that file is optional when the required
settings are supplied. `OPENAI_API_KEY` is needed only for a real generation run.
Model, quality and API-size settings are shared with the existing generator.
`make openai` remains available for its original explicit-Output workflow.

Image commands also accept `OPENAI_PAGE=0` for the cover in `02_pages/page0.xml`;
window numbers still start at 1. Decomposition reads the selected window's
`generation@output`, which must point to the exact cover composition being split.

Validate without paid requests:

```sh
make composition OPENAI_PAGE=7 OPENAI_WINDOW=2 OPENAI_DRY_RUN=true
make decomposition OPENAI_PAGE=7 OPENAI_WINDOW=2 OPENAI_DRY_RUN=true
```

Canonical XML decomposition requires the composition's stored creation snapshot
and PNG even for a dry run. Legacy import plans can still be audited before their source exists.
It creates audit prompts, but no canonical PNGs, catalogs or XML page edits.
A real run requires the composition. It does not require the original avatar
files: its sole image attachment is the existing composition, not the input poses.
Each layer uses the same immutable attachment, never the previous extracted layer.

The existing scene fields keep their meaning:

- `Objects`: input members, optional `Source` PNGs, desired boxes and descriptions.
- `Composition`: scene instructions, including relationships between members.
- `Window`: desired composition size, page placement and clipping.
- `Output`: composition destination in `03_composition/`; also decomposition input.
- `Decomposition.Layers`: ordered output layers, back to front. Each member of
  `Objects` must occur exactly once. A layer can contain several members to keep
  physical contact intact. One scene member may already include attached scenery;
  its description remains authoritative and is carried into the extraction prompt.

Example within `generation` (the scene contains `Pier`, `Max`, `Astrid`, `Towel`):

```xml
<decomposition canvas="composition" background="#00FF00">
  <comparison blurRadius="1.5" pixelTolerance="20" warnAboveFraction="0.08"/>
  <layer id="pier" output="/my-red-star/04_objects/pier/storyboard/P7W2-pier.png">
    <member ref="Pier"/>
    <instruction>Keep the pier and its supports, remove the people.</instruction>
  </layer>
  <layer id="max" output="/my-red-star/04_objects/max/storyboard/P7W2-max.png">
    <member ref="Max"/>
    <instruction>Preserve Max's pose, outline and facial state.</instruction>
  </layer>
  <layer id="astrid" output="/my-red-star/04_objects/astrid/storyboard/P7W2-astrid.png">
    <member ref="Astrid"/><member ref="Towel"/>
    <instruction>Keep Astrid and her towel as one layer.</instruction>
  </layer>
</decomposition>
```

Choose existing subject libraries for outputs, including a principal character
library for a deliberately inseparable group; the catalog records **all members**.
Use the original window ID and allocate `-02`, `-03`, etc. when a name is already
occupied. The migrated manifests use unused alternatives so running the pipeline
does not replace approved assets. Never target an input `Source` as a layer output.
`allowEmpty="true"` is available for layers representing only negative space with
optional painted marks, such as quiet water. Other layers must contain foreground.

### Canvas and reconstruction

Canonical decomposition reads the frozen scene and one-object outputs in the
selected PNG's `composition/snapshot`, rather than the current scene's plan above.
This prevents later scene additions from becoming phantom extraction requests.

No positions are requested from the image model. Every final RGBA layer has the
**actual composition's full canvas**, untrimmed, and is composed at local `(0, 0)`.
An edited composition may differ from `Window.Size`; extraction preserves that
actual size and reports that page placement requires review.

For the API, the source is uniformly scaled and padded to a supported request
canvas with at least a 16-pixel gutter for green-key samples. The exact padding rectangle is recorded. After extraction the script
reverses this operation for each layer, without a center crop. A response with
an incompatible aspect ratio fails rather than silently cropping the content.
`OPENAI_IMAGE_SIZE=auto` is therefore unsupported for decomposition. This handles
canvas geometry; it does not guarantee the model preserves every painted feature.

For a requested single group, set `OPENAI_DECOMPOSITION_LAYER` to its exact XML
decomposition layer ID. The full plan remains validated, but only that group is
generated and published; unrelated outputs are untouched. Comparison is explicitly
marked partial. The HTTP decomposition operation always uses the full plan.

For each output layer, `make decomposition`:

1. Calls the image edit API for that layer on flat green, appending
   `prompts/background.md` and the layer's content instructions.
2. Calls the real `make background` command on the padded image, then restores
   the composition canvas. Full-frame opaque scenery is supported.
3. Checks dimensions, RGBA and transparency, then stages the cleaned PNG.
4. Recombines all layers using alpha compositing in XML layer order.
5. Writes an advisory comparison, PNG previews and an XML layer proposal.
6. Publishes the canonical PNGs and updates subject YAML catalogs only after all
   layers have completed successfully. A failed layer leaves canon untouched.

The composition is retained. Active page XML and layer sequences are
not overwritten: an existing page can have tuned clipping, frame crossings and
multiple passes that cannot be inferred from generation geometry alone. A proposed
`PnWn.xml` is included in the audit for subsequent integration/review; it contains
explicit layer placement/clips, not bitmap data. Integrate the approved layers
and place them in the page layer sequence, then render and inspect.

### Audit and comparison

Each decomposition has a unique directory:

```text
cache/openai/P7W2/decomposition/<run>/
  manifest.xml, composition.png, attachment.png, request.json
  <layer>.prompt.txt, <layer>.raw.png, <layer>.key.png, <layer>.clean-padded.png, <layer>.png
  recomposed.png, difference.png, comparison.json, P7W2.xml, result.json
```

The comparison displays both images over white paper, blurs them slightly, and
measures the fraction of pixels whose maximum channel difference exceeds
`PixelTolerance` (0–255). It compares within the XML generation aperture when canvas sizes
agree, otherwise the whole source canvas. The warning threshold is advisory:
**it does not reject a result, certify visual quality or approve its integration**.
Inspect the reconstruction for changed gestures, identity, contact and occlusion.
Global pixel scores can miss small but meaningful differences.

Existing destinations are refused before paid calls. Use `OPENAI_OVERWRITE=true`
only to deliberately replace outputs from a previous run; input-reference
collisions remain forbidden. Image generation is nondeterministic. Source
composition and original approved objects are never automatically deleted.

## Camera and object interactions

These optional fields preserve backward compatibility. New manifests authored by
`pages-to-windows` specify `Camera` and relevant object interactions. Structured
fields take precedence over conflicting general prose in generation prompts;
authoring should remove contradictions. They do not change XML placement.

```xml
<camera view="birds_eye" position="above the water, behind Astrid"
        lookingToward="the end of Pier" pitchDownDegrees="70" rollDegrees="0"
        framing="wide shot" perspective="strong foreshortening" horizon="absent"/>
<!-- Fragment: Astrid must also exist in the full scene. -->
<scene>
  <object id="Skinny Swimmer">
    <box x="820" y="65" width="201" height="200"/>
    <description>Immersed to his shoulders, faceless, with local contact ripples.</description>
    <orientation torso="facing Astrid" head="tilted backward with chin raised"/>
    <gaze target="Astrid" targetPart="head" direction="up into the air and toward lower-right in the panel"/>
    <contacts/>
  </object>
</scene>
```

See the [complete attribute vocabulary](../docs/xml-attributes.md) for allowed
camera angles, head/torso/shoulder/movement directions and contact endpoints.
These describe scene biomechanics, independently of a PNG's raster rotation.
An empty `contacts` element excludes contact; omission leaves it unspecified.
Gaze is directed, never automatically reciprocal. Targets are exact scene IDs.

Unknown keys, missing fields, wrong types, non-finite/out-of-range angles and
unknown interaction targets fail validation before generation. These checks do
not prove visual consistency or infer anatomical pose from prose.

Composition prompts include the shared camera and every object's structured fields.
Single-object prompts include the camera and only the selected object's fields;
target names are validated against the original scene, without loading the other
objects' image references. Targets remain context and must not be drawn. Include
explicit directional cues when a target name alone is insufficient. Decomposition
receives these fields as retention context; the approved composition's actual
pixels and visible pose remain authoritative, even if metadata differs.

## Monthly OpenAI usage

Every outbound request from pages, windows, composition, object and decomposition
passes through `orchestrator/openai_usage.py`. Its shared
`orchestrator/usage.json` is intended for Git: one numeric summary per UTC month,
with a fixed start timestamp. No prompts, image data, paths, model responses or
credentials are included. Counters begin at activation; earlier audit directories
are not used to invent historical totals.

| Counter | Meaning |
|---|---|
| `calls` | Attempted API requests, including failures; one per decomposition image |
| `failed_calls` | Calls that raised an SDK/network exception or were interrupted |
| `prompt_bytes` | UTF-8 bytes of prompt/instructions/input text, excluding transport framing and base64 images |
| `input_images` | Number of image attachments (including masks); counted again on each request |
| `image_bytes` | Raw uploaded image bytes before base64 encoding; remote URLs/file IDs have unknown size and contribute zero bytes |
| `input_tokens`, `output_tokens` | Sums of usage returned by the API, not estimates from bytes |
| `calls_with_token_usage` | Calls for which both token totals were reported; missing usage is not zero-cost usage |

Dry runs, skipped completed planning, rendering and background removal make no
request and add nothing. SDK automatic retries are disabled, so one counted call
is one deliberate attempt; an API refusal or unusable output still counts as an
API call. Failed post-processing never removes a completed call from the totals.
The month is fixed at request start, even if the response arrives next month.

Image byte size is not a token conversion formula; model and image processing
matter. See OpenAI's [image token documentation](https://developers.openai.com/api/docs/guides/images-vision#calculating-costs)
and the [image API usage response](https://developers.openai.com/api/reference/cli/resources/images/methods/generate).
This local summary is approximate activity tracking, not an invoice or account-wide
billing report.

Updates are atomic and protected by a local ignored lock in
`cache/locks/openai-usage.lock`. A corrupt/unwritable log blocks the
request before spending. If recording returned usage fails after a paid request,
the response is preserved and a warning is issued; the attempt was already counted.
Tests write only to temporary project roots and never inflate the real counters.

## Flux: assembled storyboard window to watercolor

`make flux` → `scripts/flux.sh` → `orchestrator/flux.py` edits a raster of the
**currently active placed artwork** of one window using the direct Black Forest
Labs API. It does not regenerate from scene prose or upload separate object files.
The built-in prompt requests grayscale watercolor with translucent washes and
paper texture, preserving layout, camera, identities, poses, contacts, negative
space and facial state. Source PNGs and subject catalogs are retained.

```sh
# Put the real key in local .env (never commit it): BFL_API_KEY=...
make flux FLUX_PAGE=10 FLUX_WINDOW=1
# Prepare the exact input/prompt and validate the page without any network call:
make flux FLUX_PAGE=10 FLUX_WINDOW=1 FLUX_DRY_RUN=true
```

Shell/Make settings take precedence over `.env`. Required selectors:
`FLUX_PAGE` and `FLUX_WINDOW`. Required for live calls: `BFL_API_KEY`. Optional:
`FLUX_MODEL=flux-2-pro` (default; also `flux-2-pro-preview`, `flux-2-max`,
`flux-2-flex`), `FLUX_TIMEOUT=600` seconds, `FLUX_DRY_RUN=false`.
`./scripts/flux.sh --dry-run` is equivalent to the dry-run setting.

Output is always `03_composition/watercolor/<spread>/PnWn_Flux.png`, for example
`03_composition/watercolor/010_011/P10W1_Flux.png`. An existing **Flux destination** aborts
before client construction or any network request, with a diagnostic for the
prompt engineer. An ordinary `PnWn.png` does not block conversion. There is no
overwrite switch. A per-window process lock prevents duplicate concurrent calls.

The shared renderer flattens active window artwork in XML paint order, without
frames, disabled alternatives, other windows or description placeholders. The
window rectangle is the canvas; a white paper background fills transparent space.
Crossings outside that rectangle and interleaved active layers belonging to other
artwork/frames fail before the API call, since flattening would change them.
Review geometry/clips or paint order explicitly in those cases. The API reference
is reduced proportionally to at most 2048 pixels per side. Returned artwork is
resized without cropping to the exact XML canvas; a changed aspect ratio (>3%)
is rejected for review.

After validating a staged page render, the command creates a new active
`PnWn_Flux` XML layer in the replaced artwork's paint position, using window
geometry/clips, and disables the original active artwork. Frames, already disabled
alternatives, other windows and story text remain intact. `generation@output`
points at the Flux PNG; composition status becomes `generated`, never `approved`.
An existing decomposition plan is marked `planned` because its old generated
objects do not decompose the new watercolor. The command renders
`06_print/pageN.png`. Inspect both the composition and page before approval.

Each run stores input, prompt, original/proposed XML and successful response/page
PNGs under `cache/flux/PnWn/run-*/`. Dry runs only prepare local audit files.
Concurrent changes to the page, print or active source PNGs stop publication.
Failed requests and invalid images retain canonical XML/PNG/print files. Successful
responses rejected during integration remain in audit for manual review. The API
submission is never automatically retried; a timeout may still have a remote job
running. Flux requests do not enter the OpenAI usage ledger.

Protocol follows [BFL image editing](https://docs.bfl.ai/flux_2/flux2_image_editing):
base64 `input_image`, `x-key` authentication, polling the returned `polling_url`,
and downloading `result.sample` without forwarding the API key.

## Deterministic scene membership edits

The object HTTP operations edit embedded XML under the shared planning lock, with
before/proposed audits and a revision check. `disabled="true"` on a scene object
excludes it from Composition and Decomposition inputs without erasing its box,
source, descriptions or relationships. The generation projection also omits
relationships to disabled members and skips extraction groups with no enabled
members. Single-object generation rejects selecting a disabled object. Empty
active scenes fail before API construction. Existing PNGs/render layers remain
unchanged; the switch applies to the next explicitly requested generation.

Adding uses POST `/page/{page}/window/{window}/object/{id}` with an existing catalog
folder ID in the URL, required `description` and optional `reference: {type, name}`.
Without a reference, the XML member can be authored before any image exists.
When provided, the server resolves the PNG within `04_objects/<id>/<type>/<name>` and validates it before
writing XML. The stored XML source stays an absolute `/my-red-star/` path. The
initial box defaults to the window-local visible bounding rectangle, optionally
overridden by explicit box attributes. No pose or contact is inferred. When an
extraction plan exists, a separate member layer is appended, with a collision-free
canonical output and full-canvas registration. Existing groups stay intact; an
inseparable new contact still requires an authored grouped extraction plan.
Removing deletes the member, incoming gaze/contacts and its extraction membership;
empty groups are dropped. Prose, assets, catalogs and render placements survive.


`GET /page/{page}/window/{window}/missing-objects` lists only `id` and
`description` for enabled scene members without a readable PNG reference.
POST `/object/{id}` with a reference can fill such an existing member, preserving its box,
unspecified fields and extraction group. A member with a valid reference still
conflicts. GET/POST require catalog folders and exact IDs; PATCH/DELETE only
require the exact, case-sensitive scene ID in the selected window, even without
a catalog folder. No aliases or
catalogs are invented. Failed reference validation leaves page XML unchanged.


## HTTP window decomposition

`GET /page/{page}/window/{window}/decomposition` lists the original object IDs and
their reserved `04_objects` destinations. `POST` accepts `objects: ["eli", "mehmet"]`
to extract those objects, or omits `objects` to extract all original members.
Optional `image` selects a specific PNG version; otherwise XML selection and
optional `style` choose the source. Each object has a separate output in its own
library; runtime grouping into an anonymous foreground is not supported.

Both operations use only the hash-bound `generation/composition/snapshot` written
when that PNG was created. Composition generation captures the enabled scene,
descriptions, camera, references and per-object destinations **before** the API
request, then records them with the successful output's SHA-256 in page XML.
CLI composition, standalone canonical XML generation, HTTP carousel and detached
workers share this rule. A conversion inherits the source PNG's snapshot instead
of today's edited scene. A legacy conversion without known inputs records
`unknown="true"` and its origin, never guessed members. Current `scene/object`,
its disabled flags and the live decomposition plan cannot change old membership.
Missing/unknown snapshots, changed PNG hashes and unknown requested IDs fail with
422 before constructing a client. Historical XML is not automatically backfilled.

`POST` runs the same `pipeline.decompose` implementation in an isolated worker.
Canonical XML CLI decomposition also requires the original PNG and snapshot,
including dry runs. Isolated legacy YAML imports retain their compatibility path.
Existing selected outputs conflict, including on dry runs. No caller overwrite or
model options are accepted. Server image model/quality/size settings are preserved.

The worker holds the shared planning lock and checks XML, composition, output and
catalog revisions before publication. All layers are staged before publishing;
failed extraction or changed inputs leave canonical outputs unpublished. SDK errors
are sanitized and exposed as HTTP 502; usage accounting remains shared. The response
contains relative output/audit paths and reconstruction/comparison artifacts.
Generated layers require visual review: composition PNG, active XML and print remain
unchanged. HTTP does not integrate or delete the source composition automatically.


### ChatGPT composition prompt and reference export

`GET /page/{page}/window/{window}/composition/prompt` builds the current XML
scene with `images.build_prompt(reference_names=...)`. References use exported
filenames in prose and `Source.File`, without attachment numbers. The regular API
builder keeps its existing numbered format and shares all scene/camera/dimension
constraints. Source bytes are hash-checked and copied into the same
`~/Downloads/PnWn` directory on the server host on every call.
Filename collisions are resolved case-insensitively, with matching names in prompt
and files. The existing directory is reused; matching reference files are atomically replaced,
and all unrelated files are retained. All copies finish in temporary storage before
publication, so a failed copy preserves the previous export. The HTTP response is plain UTF-8 text containing only the prompt. The URL-encoded
`X-Reference-Directory` header carries the export folder, keeping local metadata
out of the copy-paste body. The internal bundle retains attachment metadata. Tests redirect home to a temporary
directory, never to the user's Downloads.

This GET creates local export files but makes no OpenAI calls or canonical edits.
Missing source attributes remain valid description-only objects. Invalid references
fail before export; disabled objects are excluded. Target dimensions remain in the prompt; output path and API size remain internal. Manual downloads need the XML dimensions before existing
integration accepts them; this GET does not import or generate a composition.

## Composition styles

Composition files use `03_composition/<style>/<spread>/PnWn.png`, where style is
`storyboard` or `watercolor`. `generation@output` selects the default; render layers
select their own PNG independently. `OPENAI_COMPOSITION_STYLE` selects an explicit
medium for composition/decomposition CLI runs. HTTP GET composition and prompt
accept `?style=...`; POST composition and decomposition accept `style` in JSON.
No selector means follow XML. A missing explicit style never falls back to another.
Additional composition-only references are explicit XML
`generation/composition/reference@source` links into `04_objects`. The XML adapter
passes them as `References`; both CLI generation and the selected HTTP carousel
attach them without adding scene objects. Single-object projection retains only
the selected object and does not copy these composition references.
Create-only conflicts and generated-object destinations are per style. Existing
artwork layers stay active until explicitly switched in XML. Audits are per style.
See [composition storage](../03_composition/README.md).

### Wash source bindings

Lazura uses the existing image worker for either one Composition PNG or a saved
Layers stack. Layers input is rasterized directly from the ordered XML objects at
the requested print sampling, excluding the `04_objects/backgrounds/` library,
its `05_masks/backgrounds/` masks, frames, lettering and all existing washes.
Backgrounds are excluded even when visible; other objects' enabled underpaints
remain inputs. The same selection defines the source fingerprint, so background
visibility, transforms and pixels do not invalidate a wash made from this input.
The splattered type still attaches its separate fixed pigment style reference.
The default AI run makes one image call and automatically continues with a local
Python variant in the same detached worker, even after the browser closes. It gently filters
the saved wash alpha (20% median/blur mix, at most 6/255 change), preserving
RGB, transparent paper, dimensions and original sampling. It makes no AI calls.
The parent result links `python_job`; the Python proposal is not exposed until
the parent finishes. Both variants have independent XML visibility controls but
one generation button. A local filter error retains the paid AI wash and reports
`python_error` without repeating the image request.
The explicit legacy `pythonMethod=xml-plan` makes one additional text call;
its archived input PNG remains the reference for the geometric XML plan.
A generated wash is stored immediately as one registered PNG under
`03_composition/lazura/<spread>/PnWn[-02]-layers.png` or
`PnWn[-02]-composition.png`; local Python washes use
`PnWn-python-layers.png` or `PnWn-python-composition.png`. Both sources expose
independent AI/Python visibility controls. The worker adds both PNGs to page XML
before reporting completion, using guarded saves and current source fingerprints.
New washes are disabled; replacements preserve each role's saved visibility.
Checkboxes persist independently through PATCH `/page/{page}/window/{window}/visibility`,
using the registered preview-stack revision (XML and PNGs). The guarded write
updates `disabled`, Layers memory, and the full page proof without placement drafts
or image generation. Explicit reuse of a stale wash records the current input in
`lazuraAcceptedSourceHash`, preserving original generation hashes. Further source
changes invalidate that acceptance. Empty Layers can display an existing wash,
but still cannot generate a new one.
Concurrent prose edits are retained. Changed artwork prevents binding while
retaining the canonical PNG and a readable integration error.
Durable job state, source/settings/hashes and output paths are typed XML records
in `orchestrator/lazura_jobs.xml` (`lazuraJobs version="1"`, jobs by id/kind,
named records using the shared XML value vocabulary). Registry writes are locked
and atomic. `cache/lazura/` is a disposable, Git-ignored worker cache; finished
default bitmap jobs remove it. Old JSON archives remain readable, and the explicit
legacy XML-plan path retains its working references. Smoothing never certifies additional native detail.
No subject catalog or directory discovery activates a wash.

Canonical render layers declare `lazuraSourceMode` and `lazuraSourceHash`.
Composition also retains its explicit source path/hash. The shared renderer checks
the window mode and the current source fingerprint before drawing. For Layers,
the fingerprint covers ordered visible artwork, source bytes, transforms and
window geometry, using the saved `layersDisabled` stack while viewing Composition.
Stale or differently sourced washes remain in XML but do not paint. Local job
archives are not required for rendering a checked-out page. Existing untyped
washes are not migrated automatically.


Object GET returns only `description` and optional `reference: {type, name}`,
matching the POST input shape. PATCH also resolves this compact reference while
retaining unmentioned scene geometry/interactions. POST keeps create-only conflict
semantics for an existing referenced member. GET rejects legacy/cross-subject
source paths that cannot round-trip through the selected catalog ID, rather than
inventing a different reference. PATCH continues to accept explicit `source` for
advanced edits, mutually exclusive with `reference`.


New pages-to-windows plans normalize scene object IDs to lowercase catalog-style
slugs (`eli`, `bedroom`, `bed`) before validation/publication. Gaze/contact targets
and decomposition member refs follow the same mapping. Case-folding collisions or
invalid slugs fail without publishing XML. Window IDs, image paths, descriptions,
and existing skipped plans are unchanged; this is not a migration of old pages.

### Jediný popis okna

Nové zadání používá jeden `window/description` pro scénu, kameru, pózy a kontakty.
`scene/object` obsahuje technická ID a obrazové `source`; podklady zůstávají závazné.
Textový editor ukládá tento jediný popis. U staršího okna odstraní živou kameru,
objektové boxy a texty, staré kompoziční/dekompoziční pokyny a poznámky pouze ve
vybraném okně. Stejný převod používá nové generování z referencí; výchozím textem
je dosavadní hlavní zadání. Historické snapshoty PNG se nikdy nepřepisují.
Parser stále podporuje starší stránky a snapshoty. Je-li přítomen nový Description,
obrazový prompt používá pouze jej, technický otvor a obrazové podklady; staré
kamerové a objektové pokyny do něj nevstupují. Extrakce objektů vychází z hotového
obrazu a technického členství zachyceného v jeho snapshotu.
