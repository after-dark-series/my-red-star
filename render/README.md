# Deterministic XML page rendering

Page documents live in `02_pages/`. Implemented pages are `page1.xml` through `page9.xml`; page10.xml holds the
planned 10–11 spread. They contain
embedded window scenes and specify exact paint order through layer element order. Python in this
folder is shared implementation, not page-specific authoring data.

See [XML format](../docs/xml-format.md) and [attribute reference](../docs/xml-attributes.md).

```sh
make render RENDER_PAGE=page8
```

`print.py` reads the page XML through `render/xml.py`, constructs independent
`RenderObject` values and paints them on a single `Page` canvas. Existing raster
transform, clipping, nine-slice, alpha, blur, description and frame-protection
algorithms are unchanged. `render/layer` attributes are authored directly under the
page; the order of these elements is the global paint order. Later layers cover earlier layers.

Position and clip values are page pixels, with x right and y down. Rotation is
counterclockwise around the chosen named/native raster anchor, including transparent
margins. `scale` or `scaleX`/`scaleY` resize independently of the generation camera.
`description="true"` replaces only that layer's PNG with matching scene text;
`disabled="true"` skips it. `nineSlice` retains frame border thickness.

Output is `06_print/pageN.png`, with size/DPI from page XML. Environment overrides
`RENDER_SOURCE` (default `02_pages`) and `RENDER_OUTPUT` still apply. No image generation is performed.

The whole `06_print/` directory is generated and Git-ignored. This includes
page PNGs, annotated previews and printer packages such as `impresta/`.
Rendering runs the source-resolution check immediately and prints diagnostics;
it does not create `pageN.preflight.json`. `make print RENDER_PAGE=pageN` blocks
invalid output and retains the previous PNG. `make print-check PRINT_PAGE=N`
checks the current sources without rendering or creating reports. Explicit audit
files are available only on request, e.g. `PRINT_REPORT=exports/requested-audit`.

The pre-commit hook (`core.hooksPath=.githooks`) checks staged page XML and every
page using a staged changed/deleted image or changed sampling provenance. It reads
the Git index, so unstaged fixes cannot conceal a bad commit. The old
`enforceOnCommit` flag is not needed for affected pages; `true` additionally checks
that page on unrelated commits. Empty planned pages remain authorable.

The internal `RenderObject`, `FrameBox` and `Page` APIs remain available for tools,
scale sheets, isolated renderer tests and legacy imports. Production pages must
not add new Python draw scripts. A legacy Python fallback exists for old test
fixtures/imports; XML takes precedence and is the only production source.

Full original page text lives in `story format="markdown"`. There are no separate
page Markdown or window authoring files. See `docs/page-template.xml` for a blank page.
