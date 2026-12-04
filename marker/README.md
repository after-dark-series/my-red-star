# Marker

Interactive placement/rotation editor for XML page layers, with optional red annotations.

```sh
MARKER_PAGE=8 MARKER_WINDOW=1 make marker
```

For the cover use `MARKER_PAGE=0 MARKER_WINDOW=1 make marker`. An empty
`page0.xml` opens as a blank canvas. This selection includes page-wide cover
layers without a `window` attribute, as well as layers assigned to `P0W1`.

XML `<layer><text ...>…</text></layer>` lettering is movable, scalable and
rotatable without a PNG asset. Save preserves the exact text and its font/color
attributes. Edit wording and typography in XML and Reload to see those changes.

Open `http://127.0.0.1:4180`. Select a layer, drag to move it, drag the blue corner
to scale around its anchor, or use X/Y, Scale and Angle fields/sliders. Arrow keys
nudge; Shift moves 10 pixels. Positive rotation is counterclockwise. The configured
anchor is preserved, including transparent raster margins.

Preview is in memory. **Save** writes selected attributes to the single page XML
and renders `06_print/pageN.png` plus `06_print/output.png` with annotations. It does
not change PNG assets, camera, scene descriptions or unrelated windows. **Reload**
discards drafts and reads current XML. **Undo** restores earlier drafts/marks.
The entire page XML, including story and all windows, participates in revision checks, so external edits require
Reload before Save. Frame and description-only layers are not movable artwork.

Save also runs the shared print-quality guard. A new or changed visible raster
layer below 300 effective DPI (or the higher XML minimum) returns HTTP 422 with
a readable message naming the layer, measured DPI and required size reduction.
XML and both print PNGs remain unchanged. Unchanged legacy quality debt does not
block edits elsewhere; changing that deficient layer must bring it up to the
minimum. Preview remains an in-memory draft and may show an unsavable scale.

`MARKER_PAGE`, `MARKER_WINDOW`, `RENDER_SOURCE` can come from `.env`; explicit
environment values override them. `HOST` defaults to 127.0.0.1, `PORT` to 4180.
`MARKER_PYTHON` defaults to `.venv/bin/python`. The server uses GET `/api/state`, POST
`/api/preview` and `/api/save`. Save calls are serialized and cross-origin writes rejected.

Run `make test-marker` for backend, actual client event handlers and local HTTP tests.
Legacy Python editing remains only for old imported fixtures; active pages use XML.
