# My Red Star API and frontend

`make server` starts this checkout at [http://127.0.0.1:8770/](http://127.0.0.1:8770/).
`make restart` checks the listening process belongs to this checkout before
replacing it. Configure `SERVER_PORT` in `.env` or the environment; explicit
shell/Make values take precedence. The default differs from `graphic-novel`.

Composition → Nástroje → **Otočení a měřítko vložených vrstev** edits the retained
native stack, with a read-only live preview and explicit save. The
`GET/PATCH /page/{page}/window/{window}/composition/transforms` and
`POST .../composition/transforms/preview` operations share the Python renderer.
Saving first validates native PPI, then retains a new LOCAL composition with its
actual operands and immutable snapshot; the original PNGs remain editable.

## Frontend

- `/`, `/mac`, `/iphone`: page index with desktop or phone presentation.
- `/objects`, `/mac/objects`, `/iphone/objects`: existing shared asset library.
- `/foglar/daniel`: the normal-outfit `Canon-Daniel.png`; `/foglar/daniel/shirtless`: exact approved20 `Canon-Daniel-shirtless.png`; `/foglar/daniel/underwear`: `Canon-Daniel-underwear.png`. All responses retain native bytes and literal filenames.
- `/{style}/{object_id}/page/{page}/window/{window}`: current individual XML artwork as `p<page>w<window>-<object_id>.png`, with byte-based ETag revalidation. Composition mode uses remembered Layers; absent individual art returns404. See [Daniel canon and PNG API](../docs/daniel-canon.md).
- `/page/N` with HTML Accept, or `/mac/page/N`: page reader.
- The Mac reader pairs ordinary pages as 2–3, 4–5, etc., matching `graphic-novel`.
  Cover 0 and opening page 1 stay single. Both page URLs open the same pair;
  navigation turns by pairs, and each panel still links to its own page/window.
  A missing partner stays blank. An authored `throughPage` spread is shown whole
  once. `/iphone/page/N` and explicit PNG/WebP requests keep single-page behavior.
- `/mac/page/N/window/M`: one Composition and three drawing styles.
- `/mac/page/N/window/M/composition`: the one current Composition.
- `/mac/page/N/window/M/foglar`, `/storyboard`, `/watercolor`: Layers filtered by style.
- `/iphone/page/N/window/M/...`: the same tools with phone presentation.
- `/git`: current checkout's changes and explicit commit/push actions.
- `/export`, `/mac/export`, `/iphone/export`: download comic pages as PDF or current scripts as TXT.

The index contains page 1 with six planned windows in a 2 × 3 grid. Its story
and descriptions cover the sauna confrontation, Daniel's bicycle fall and the
nurse's arrival. The proof displays descriptions pending artwork; existing
references can be browsed through Objects.

Composition supports image references, text proposals, reviewed drawing drafts,
original-object decomposition and soft/splattered pigment layers. Layers supports
placement, stacking order, clipping, visibility and brightness. Both include
Marker notes. These controls call the same API/domain logic as CLI commands.
The API uses the same style paths without the device profile. See
[window style routes](../docs/window-style-routes.md) for compatibility and history.
GET does not activate artwork or trigger paid generation. New composition drafts
are applied explicitly after review. XML writes check the whole-page revision
and effective image resolution; conflicting writes retain the existing page.

Reader proofs, window previews, layer thumbnails and Marker all use the authored current artwork. General white masks and underpaint tools remain independent of the drawing style.

## API contract

[postman/specs/my-red-star.yaml](../postman/specs/my-red-star.yaml) is the canonical
OpenAPI document. `server/app.py` resolves its operation IDs to thin controllers;
shared behavior lives in `orchestrator/` and `render/`. JSON, PNG/WebP and HTML
representations share the authored XML and exact selected image references.

The corresponding [Postman collection](../postman/collections/my-red-star) and
[local environment](../postman/environments/my-red-star-localhost.environment.yaml)
default to `http://127.0.0.1:8770` and page/chapter 1. Requests that operate on a
page remain unavailable until that page exists. Example object IDs are editable.
Do not import a remote Postman workspace identity from another project.

The API covers chapter-to-page planning, page-to-window planning, window XML,
composition/reference management, object generation/decomposition, layers and
previews, text/lettering, annotation capture, mask/pigment jobs, object browsing
and background removal, print checks and explicit Git operations.

## Comic and text export

Export follows the selection/download workflow of Sleeping Beauty, using pages
and windows as this book's units. The index and page reader link to Export.
Choose an inclusive range, the same start/end for one item, or the whole book.
Window ranges can cross pages. Refresh reloads the current list.

Choose **PDF — komiks** for drawn whole pages, or **TXT — scénář** for text.
PDF uses the current XML's visible layers and the same native renderer as the
workspace, never old `06_print` PNGs. Each losslessly embedded RGB page retains
its physical size (`width × 72 / dpi`, `height × 72 / dpi`); no JPEG recompression,
page stretching or raster upscaling is performed. This working reading export
includes unfinished page previews and does not replace the strict print gate.

- The export screen defaults to PDF and uses **Vytvořit aktuální PDF**, then **Stáhnout aktuální PDF**. Only the latest preparation is shown; outdated downloads disappear.
  A detached process persists its progress, PDF and source/toolchain manifest
  in `cache/pdf-jobs/<id>/`, surviving navigation, disconnects and HTTP restarts.
- `POST /export/pdf/jobs` with `{}` or page bounds returns202 immediately.
  An identical running request reconnects; a different range returns409.
- `GET /export/pdf/jobs` lists the latest ten jobs, independent of the book lock.
  `GET /export/pdf/jobs/{job_id}` reads one job; `GET /export/pdf/jobs/{job_id}/download`
  verifies the artifact and its source hashes before downloading without rendering again. Outdated or unverified inputs return409.
  The UI polls progress and restores jobs on every visit, with no automatic download.
  Editing the book removes the download link and requires preparing a new PDF. The progress check only reloads state; it does not start a build.
- The synchronous compatibility endpoint `POST /export/pdf/download` with `{}` downloads all pages in numeric order.
- `{"page_from": 2, "page_to": 5}` selects whole pages, including both ends.
- Omitted boundaries default to the beginning/end; window bounds are not accepted.
- The response is `application/pdf`, with attachment filename, no-store,
  `X-Page-Count`, `X-Content-SHA256` and `X-Source-SHA256` headers.
- The planning lock covers capture/render; a manual source edit during generation
  rejects the response with409. Invalid pages and rendering failures return422,
  without a download or a stale fallback file. XML, artwork and print PNGs stay
  unchanged; recreating missing derived masks follows the normal renderer.
- `make pdf PDF_FROM=2 PDF_TO=5 PDF_OUTPUT=exports/reading.pdf` invokes the same
  exporter locally and writes the PDF plus an input/toolchain-hash JSON manifest.
  An unsuccessful build exits nonzero and never advertises a previous file as new.

- `GET /export/index` returns pages and window IDs in book order.
- `POST /export/txt/download` with `{}` downloads all page stories.
- `{"page_from": 2, "page_to": 3}` selects those page stories.
- `{"window_from": "P2W5", "window_to": "P3W3"}` selects current window descriptions,
  dialogue, captions and sounds. Historical composition snapshots are excluded.

Either boundary may be omitted. Page and window bounds cannot be mixed;
unknown or reversed bounds return 422, and invalid JSON/schema returns 400.
The response is `text/plain; charset=utf-8`, an attachment named for the range,
with `Cache-Control: no-store` and a SHA-256 header. It captures current XML under
the shared planning lock and never rereads a shared mutable export file.
Source XML, artwork, print output and approvals remain unchanged. No model or
image generation is involved. A manual download link remains available if the
browser does not start saving automatically, including iPhone Files sharing.

Paid actions require the local `.env` API credentials and model configuration.
Dry runs validate local inputs without a paid request. All actual OpenAI calls
use `orchestrator/openai_usage.py`; monthly counters contain numbers only.
Persistent pigment jobs use `orchestrator/lazura_jobs.xml`. This book begins with
empty state rather than another book's usage, job or approval history.

## Local addresses

The server binds to `127.0.0.1`. Direct localhost access works without Caddy.
[server/Caddyfile](Caddyfile) supplies an optional `my-red-star.localhost` proxy
snippet for port 8770. Adding it to a shared proxy is a separate setup action;
starting this application does not edit or restart a shared proxy.

On this Mac, port 80 is currently owned by Tailscale Serve. The local
`my-red-star.localhost` address routes to `127.0.0.1:8770` through the additional
Serve Web key `my-red-star.localhost.tail9b53ab.ts.net:80`; Tailscale appends the
tailnet suffix when matching HTTP hostnames. Keep the existing tailnet routes
when maintaining this alias, and do not start a competing Caddy listener on
port 80. The saved configuration and successful homepage, editor and asset
checks are in [the routing repair record](../00_draft/archive/localhost-routing-fix-2026-12-06/verification.json).

`SERVER_EXTERNAL_ORIGIN` can authorize an exact external origin for an existing
private proxy. Host and Origin checks remain active; it does not change the
loopback bind address or publish the server.

## Testing

`make test-server` runs HTTP/domain integration checks and frontend script tests.
`make test-browser` uses an isolated fixture book and server on port 8880, with
Chromium at desktop, laptop, phone and phone-landscape sizes. The first install
is `make test-browser-install`. Tests do not call the paid image/text API.


### Genealogie Daniela

`/iphone/objects/genealogy?subject=daniel` a `/mac/objects/genealogy?subject=daniel` čtou `04_objects/daniel/lineage.xml`. `GET /objects/lineage`, `GET /objects/lineage/image` a čtecí `POST /objects/lineage/recommend` jsou v OpenAPI. Obrázky a prompty jsou svázané s hashem; doporučené pózy jsou oddělené od historických vstupů. UI ani doporučení negenerují a neaktivují vrstvy. Staré vypnuté karty se smazaným PNG se hlásí jako historie bez zdroje, neobnovují se.
