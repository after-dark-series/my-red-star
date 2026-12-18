# My Red Star

2026-12-17 — Aktuální sazba: **57 stran a všech 118 oken**, souvisle1–57. Od strany8 jsou převážně dvě větší okna na stránce; první sedm stran zůstává přesných. Stejné kresby, dialogy, vrstvy i historie, bez nového generování. [Nové rozložení a srovnání](exports/Larger-panels-from-P8-2026-12-17/index.html) · [Převod původních adres oken](00_draft/archive/Larger-panels-from-P8-2026-12-17/routing.json). Starší počty a číslování níže jsou historie.

2026-12-16 — Oprava návaznosti a současných vlastních podob podle zadání „Oprav to“. Nová P17 výslovně otevře Spikovo zmizení a zahájení hledání; pachatel/motiv/výsledek nejsou vymyšlené. Hospoda začíná o dva dny později. Daniel při koupeli u pronajaté chalupy zůstává venku a připomene svůj zákaz, titulek zní Večer u chalupy. Závěrečné P32W3 vrací knihu a společnou dohodu navštívit Petru. Starší celé kresby mají současné vlastní podoby, P13W4 používá již existující02. Obě hvězdy naP29 zůstávají přesné a aktivní k pozdějšímu výběru; původní varianta záměrně uchovává starší kresbu. Celkem29 čtenářských stran a118 oken včetně této varianty. Nové kresby jsou pracovní generated/ACTIVE BOTH, nikoli nové přesné autorské nebo tiskové schválení. Čtení: exports/Chapter-story-canon-fix-2026-12-16/index.html; ověření: 00_draft/archive/Chapter-story-canon-fix-2026-12-16/verification-final.json.

Current comparison: both existing star-painting versions are active side by side on P29 for the author to choose later.28 reader pages/114 windows including one alternative. No artwork regenerated or deleted. [Current chapter](exports/P29-both-star-versions-2026-12-16/index.html). Earlier state summaries below are historical.

Current chapter: all113 windows on28 reader pages are illustrated. The final14 roadside/rental/private-cottage scenes are working-integrated in both render modes; original accepted bathing pages30–32 remain exact. [Read the complete chapter](exports/Chapter-completion-2026-12-16/index.html) · [Verification](00_draft/archive/Chapter-completion-2026-12-16/verification-final.json). New drawings remain generated working art, with print approval separate.

Graphic novel authoring pipeline adapted from the neighboring `graphic-novel`
project, with this book's own artwork, state and desktop/mobile frontend.

Unused image variants stay on disk in the ignored mirrored `_local_assets/` store.
Saving a page restores needed variants and archives inactive ones; logical XML paths
stay unchanged. See [local asset storage](docs/local-assets.md).

`make purge` runs one complete maintenance policy and reports protected files,
manual decisions and deferred work separately. See [deterministic cleanup](docs/purge.md).

Current P6W5 uses the exact author-approved raised07 framing. Daniel's right-profile artwork and the rear-facing nurse with sponge are separate editable native layers; the full available torso and navel remain visible. The nurse's instruction to wash lightly and then lie down stays editable in a smaller balloon with the original font size. The selected LOCAL12 context records seven actual raster views and one TTF operation, with frame and paper separate. Petra, towel handoff and P6W6 stay off. The existing background remains at 212 PPI, below the unchanged 300 PPI strict print minimum. Details: [approved independent layers](00_draft/archive/P6W5-approved-raised-rear-nurse-2026-12-06/approval.json).

```text
00_draft/         Plot and visual story research
01_chapters/      Authored chapter prose: chapterN.md
02_pages/         One canonical XML document per page: pageN.xml
03_composition/   Complete scenes by style/spread, plus pigment layers
04_objects/       Shared artwork, reusable frames and subject YAML catalogs
05_masks/         Object underpaints and reproducible mask recipes
06_print/         Generated page renders (ignored by Git)
render/           Shared deterministic raster engine and print checks
orchestrator/     Planning, generation, asset handling and persistent job state
server/           OpenAPI-driven API and desktop/mobile frontend
marker/           Standalone layer placement and annotation editor
scripts/          CLI entry points, sandbox tools and print commit gate
postman/          Canonical OpenAPI contract and matching request collection
prompts/          Drawing/conversion directions and optional style references
docs/             XML format, attributes and print/sandbox documentation
```

The flow is `01_chapters → 02_pages → 03_composition → 04_objects → 05_masks →
06_print`. A complete composition can render directly; decomposition is optional.
The current plot and visual sketches remain in `00_draft`. The complete illustrated
chapter follows the brigade arrival, bicycle fall and treatment, shared camp life,
pub incident, Daniel's expulsion and the couple's private cottage stay. The reader
contains28 pages and113 illustrated windows, with no active description placeholders.
Earlier implementation notes below describe the historical assembly. Page 2 has six working
interior views with separate tent, chair, preparation-table and foreground-canvas
layers, without outdoor scenery. P2W1 adds one joined Daniel object containing
Daniel, Petra and Spike: Petra and the taller Spike support Daniel as they enter the tent;
the nurse is not yet in this window.
P2W2 has four independent character layers: Daniel supports himself against the
cot, Petra and Spike face him, and the nurse enters behind them. Spike's subject
library is `04_objects/spike`; the original four-person PNG remains an extraction source.
P2W3 uses the accepted Daniel-and-Spike pointing pose. The single `nurse` object
contains the nurse washing her hands and her basin; the preparation table has
its own basin-free asset, and the departing Petra remains independent.
The page story remains a working proposal. Exterior Layers variants are prepared
in page 1 windows 1, 4 and 6. Open the
[layered tent workspace](http://my-red-star.localhost/mac/page/2/window/1/layers?style=foglar)
or see the [asset manifest](docs/tent-layers.md). No chapter prose has been installed.

## Start the workspace

```sh
make install
make setup
# For a fresh clone, copy .env.example to .env and configure it locally.
make server
```

Open [My Red Star](http://my-red-star.localhost/),
[Objects](http://my-red-star.localhost/objects), or the explicit
[phone workspace](http://my-red-star.localhost/iphone).
Direct access at [127.0.0.1:8770](http://127.0.0.1:8770/) also works.
`make server` starts the API in the background and returns after it is listening.
If this checkout already has a server on the configured port, it reports the
running instance without restarting it. Output goes to
`cache/server/server-<port>.log`. Use `make restart` to explicitly restart this
checkout's server in the background; a port owned by another process or checkout
is left alone. Defaults are API **8770**,
standalone Marker **4180**, and browser tests **8880**, so the reference project
can run alongside this book. An optional named-host proxy snippet is in
[server/Caddyfile](server/Caddyfile); direct localhost access needs no proxy.

The frontend includes page navigation, Composition/Layers, the object library,
layer transforms/order/visibility, text proposals, lettering, Marker annotations,
composition review, decomposition and AI/Python pigment controls. The Git panel
uses the current checkout and performs writes only through explicit actions.
On Mac the reader shows facing pages (2–3, 4–5, etc.) with shared spread
navigation; the cover and page 1 stay single. iPhone reads one page at a time.
The [Export screen](http://my-red-star.localhost/export) downloads the current
drawn comic as PDF, or page stories and selected window scripts as UTF-8 TXT.
Choose the format and an inclusive range; it works on computers and phones.
PDF preserves the visible artwork, lettering, warm paper and physical page sizes
with lossless images. It is a reading proof, including unfinished pages, and
does not grant print approval. `make pdf` saves the whole book and its input
fingerprint manifest to `exports/my-red-star.pdf` / `.json`; use
`make pdf PDF_FROM=2 PDF_TO=5` for a range.

## Authoring and production

Start a page from [the XML template](docs/page-template.xml), using
[the authoring contract](AGENTS.md), [XML format](docs/xml-format.md) and
[attribute reference](docs/xml-attributes.md). One page XML owns story text,
window descriptions, asset references and the ordered render layers.
Scene references and generation outputs use `/my-red-star/...`; render images
and catalog paths are repository-relative.

| Command | Purpose |
| --- | --- |
| `make pages ORCHESTRATOR_CHAPTER=chapter1.md ORCHESTRATOR_START_PAGE=1` | Split authored chapter prose into page stories |
| `make windows ORCHESTRATOR_PAGE=1` | Plan windows and frames from page prose |
| `make composition OPENAI_PAGE=1 OPENAI_WINDOW=1` | Generate a complete scene |
| `make object OPENAI_PAGE=1 OPENAI_WINDOW=1 OPENAI_OBJECT=daniel OPENAI_OBJECT_OUTPUT=04_objects/daniel/storyboard/P1W1-daniel.png` | Generate the selected scene object |
| `make decomposition OPENAI_PAGE=1 OPENAI_WINDOW=1` | Extract objects from a composition's frozen inventory |
| `make render RENDER_PAGE=page1` | Render a working proof from XML and existing artwork |
| `make masks MASK_PAGE=1` | Materialize deterministic object underpaints |
| `make print-check PRINT_PAGE=1` | Check effective source resolution |
| `make frame-check FRAME_PAGE=1` | Check actual framed panel coverage |
| `make print` | Render prepared pages with strict print checks |
| `make sandbox SANDBOX_PAGE=1` | Export a portable page workspace |
| `MARKER_PAGE=1 MARKER_WINDOW=1 make marker` | Open the standalone placement/annotation editor |

Text planning and image generation require a locally configured API key; text
planning also requires an explicit `ORCHESTRATOR_MODEL`. `.env.example` contains
no credentials. No key, usage history or historical jobs were copied from the
reference project. Dry-run switches are `ORCHESTRATOR_DRY_RUN=true` and
`OPENAI_DRY_RUN=true`. Rendering, object browsing, masks and annotations are local.

New artwork uses the template's 600 effective PPI generation target. A working
proof does not establish print approval. See [print resolution](docs/print-resolution.md).
The optional [pre-commit hook](.githooks/pre-commit) checks changed content; enable
it explicitly with `git config core.hooksPath .githooks` if desired.

## Verification

```sh
make test                  # Python and JavaScript component/integration tests
make test-browser-install  # Pinned Playwright and Chromium in ignored local cache
make test-browser          # Desktop, laptop, phone and landscape interaction tests
```

Tests use temporary books and mocked generation. Logs, browser traces and other
working files belong in ignored `cache/` and `exports/`. Page PNGs in `06_print/`
are generated. Persistent job records, numeric monthly usage and hash-bound
raster provenance are versioned under `orchestrator/`.

See [API/frontend documentation](server/README.md),
[renderer](render/README.md), [planning and generation](orchestrator/README.md),
[Marker](marker/README.md) and [sandbox workflow](docs/sandbox.md).

## Existing material

The structural migration preserved existing artwork and prose byte-for-byte:
`plot.md` moved to `00_draft/plot.md`, `storyplot/` to `00_draft/storyplot/`, and
`01_objects/` to `04_objects/` with lowercase subject folders. Artwork without a
recorded medium is under `unclassified`; existing filenames are retained.
The 46 original PNGs remain cataloged under `adela`, `daniel`, `ewa`, `max` and
`tent`. Eight reusable frames were added separately for page planning. Existing
collection ownership does not establish a character's place in the current plot.

The book’s active drawing style is **Foglar** (`foglar/`). Its primary reference
is recorded in [the style brief](prompts/foglar.md). A separate multiply layer
applies gentle warm paper to each page, preserving native PNGs and alpha.

Nová kresba kompozic i samostatných Layers vychází z XML `creation`: krátký draft + skutečný obrazový storyboard (zjednodušená obrysová kresba, případně bez tváře; souřadnice/klouby jsou jen pomocná osnova), styl `tent_ink` a vlastní kanonické avatary. Hotové staré kresby zůstávají v historii. Podklady upravuje tlačítko **Draft a storyboard**. [Formát a export vstupů](docs/xml-format.md), [skill My Red Star generation](docs/skills/my-red-star-generation/SKILL.md).
