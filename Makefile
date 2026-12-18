.DEFAULT_GOAL := help

# All project-managed interpreter and tool caches live under one ignored root.
export PYTHONPYCACHEPREFIX := $(CURDIR)/cache/python
export PIP_CACHE_DIR := $(CURDIR)/cache/pip
export npm_config_cache := $(CURDIR)/cache/npm
export MYPY_CACHE_DIR := $(CURDIR)/cache/mypy
export RUFF_CACHE_DIR := $(CURDIR)/cache/ruff

.PHONY: cache-migrate
cache-migrate:
	@.venv/bin/python -m scripts.cache

.PHONY: purge purge-plan purge-apply purge-status
purge:
	@.venv/bin/python -m scripts.purge run

purge-plan:
	@.venv/bin/python -m scripts.purge plan

purge-apply:
	@.venv/bin/python -m scripts.purge apply

purge-status:
	@.venv/bin/python -m scripts.purge status

MASK_PAGE ?= all
.PHONY: masks
masks:
	@.venv/bin/python -m render.masks --page "$(MASK_PAGE)"

.PHONY: slicer
SLICER_ARGS ?= --help

slicer:
	@bash ./scripts/slicer.sh $(SLICER_ARGS)

.PHONY: lazura
LAZURA_PLAN ?=
LAZURA_OUTPUT ?= exports/lazura
lazura:
	@bash ./scripts/lazura.sh --plan "$(LAZURA_PLAN)" --output "$(LAZURA_OUTPUT)"

.PHONY: setup flux help install render openai composition object xml-to-composition xml-to-object yaml-to-composition yaml-to-object decomposition background sandbox unzip clean marker test test-render test-marker test-openai test-scripts test-orchestrator pages chapter-to-pages chapters-to-pages windows pages-to-windows server restart test-server test-browser test-browser-install

setup:
	@mkdir -p 06_print cache exports

help:
	@printf '%s\n' \
	  'My Red Star — graphic novel authoring pipeline' \
	  '' \
	  'Available commands:' \
	  '  make help        Show this help.' \
	  '  make setup       Create local print, cache and export directories.' \
	  '  make install     Create/repair .venv and install missing dependencies.' \
	  '  make pages       Split ORCHESTRATOR_CHAPTER into page XML stories (chapter-to-pages).' \
	  '  make windows     Plan page windows and frames; settings in .env.' \
	  '  make server      Ensure project API runs in background on SERVER_PORT (default 8770).' \
	  '  make restart     Restart this checkout API in background.' \
	  '  make print       Print all prepared XML pages into 06_print; no OpenAI or .env selection.' \
	  '  make pdf         Export current comic pages to exports/my-red-star.pdf; PDF_FROM/PDF_TO optional.' \
	  '  make render      Compose 02_pages/<page>.xml deterministically into 06_print/.' \
	  '  make frame-check  Check framed scene alpha coverage: FRAME_PAGE=12 or all.' \
	  '  make masks       Save deterministic underpaint PNGs in 05_masks: MASK_PAGE=12 or all.' \
	  '  make sandbox     Export a portable page ZIP: SANDBOX_PAGE=7.' \
	  '  make unzip       Import a returned page ZIP: SANDBOX_ZIP=sandbox-page7-return.zip.' \
	  '  make openai      Generate canonical PNG assets via OpenAI using .env.' \
	  '  make composition   Generate a composition; optional OPENAI_COMPOSITION_STYLE=storyboard|watercolor|foglar.' \
	  '  make xml-to-composition   Alias for composition (OpenAI API).' \
	  '  make object      Generate only OPENAI_OBJECT into OPENAI_OBJECT_OUTPUT; clean alpha and register catalog.' \
	  '  make xml-to-object   Alias for object (OpenAI API).' \
	  '  make flux        Convert a rendered window to Flux watercolor: FLUX_PAGE=N FLUX_WINDOW=N.' \
	  '  make lazura      Render procedural pigment maps: LAZURA_PLAN=path.xml LAZURA_OUTPUT=exports/lazura.' \
	  '  make decomposition Split a composition into objects; settings in .env.' \
	  '  make marker      Run Marker to position/scale/rotate XML layers and annotate output.png.' \
	  '  make background  Remove a green background; input/output in .env.' \
	  '  make slicer      Prepare/stitch ImageGen tiles; SLICER_ARGS="prepare|assemble|repair ...".' \
	  '  make clean       Remove generated PNG files from 06_print/.' \
	  '  make purge       Run the complete safe maintenance policy; report remaining/review/deferred files.' \
	  '  make purge-plan|purge-apply|purge-status  Inspect, apply a frozen plan, or read the last result.' \
	  '  make test        Run all component tests (Python and Marker JavaScript).' \
	  '  make test-render|test-marker|test-orchestrator|test-scripts|test-server  Test one component.' \
	  '  make test-browser-install  Install pinned Playwright and Chromium once.' \
	  '  make test-browser  Run isolated browser regression tests without OpenAI.' \
	  '' \
	  'Typical object render run:' \
	  '  make install' \
	  '  make print'

install:
	@./scripts/install.sh

render:
	@./scripts/render.sh

pages chapter-to-pages chapters-to-pages:
	@./scripts/pages.sh

windows pages-to-windows:
	@./scripts/windows.sh

server:
	@./scripts/server.sh

restart:
	@./scripts/server.sh restart

openai:
	@./scripts/openai.sh

composition xml-to-composition yaml-to-composition:
	@./scripts/composition.sh

object xml-to-object yaml-to-object:
	@./scripts/object.sh

decomposition:
	@./scripts/decomposition.sh

flux:
	@./scripts/flux.sh

marker:
	@npm --prefix marker start

background:
	@./scripts/background.sh

sandbox:
	@./scripts/sandbox.sh

unzip:
	@./scripts/unzip.sh

clean:
	@./scripts/clean.sh

test: test-render test-marker test-orchestrator test-scripts test-server

test-render:
	@.venv/bin/python -m unittest discover -s render/tests -v

test-marker:
	@.venv/bin/python -m unittest discover -s marker/tests -v
	@npm --prefix marker test

test-openai: test-orchestrator

test-orchestrator:
	@.venv/bin/python -m unittest discover -s orchestrator/tests -v

test-scripts:
	@.venv/bin/python -m unittest discover -s scripts/tests -v

test-server:
	@.venv/bin/python -m unittest discover -s server/tests -v
	@node --test server/tests/workspace-scripts.test.mjs

test-browser-install:
	@npm --prefix server/tests/browser ci --ignore-scripts --no-audit --no-fund
	@npm --prefix server/tests/browser run install:browser

test-browser:
	@npm --prefix server/tests/browser test

# Explicit ICC profile; no automatic CMYK conversion or silent low-res approval.
COVER_PYTHON ?= .venv/bin/python
COVER_SOURCE ?= 02_pages/page0.xml
COVER_OUTPUT ?= 06_print/kdp-cover
.PHONY: cover
cover:
	@$(COVER_PYTHON) -m render.cover_pdf --source "$(COVER_SOURCE)" --output "$(COVER_OUTPUT)" --cmyk-profile "$(COVER_CMYK_PROFILE)" $(COVER_FLAGS)

# Deterministic sampling audit. A normal render remains a proof, not print approval.
PRINT_PAGE ?= all
PRINT_REPORT ?=
.PHONY: print-audit print-check
print-audit:
	@.venv/bin/python -m render.resolution --page "$(PRINT_PAGE)" $(if $(PRINT_REPORT),--output "$(PRINT_REPORT)") --inventory

print-check:
	@.venv/bin/python -m render.resolution --page "$(PRINT_PAGE)" $(if $(PRINT_REPORT),--output "$(PRINT_REPORT)") --strict

FRAME_PAGE ?= all
.PHONY: frame-check
frame-check:
	@.venv/bin/python -m render.coverage --page "$(FRAME_PAGE)"

.PHONY: print
print:
	@./scripts/print.sh --page "$(if $(RENDER_PAGE),$(RENDER_PAGE),$(PRINT_PAGE))"

PDF_OUTPUT ?= exports/my-red-star.pdf
PDF_FROM ?=
PDF_TO ?=
.PHONY: pdf
pdf:
	@.venv/bin/python -m orchestrator.pdf_export --output "$(PDF_OUTPUT)" $(if $(PDF_FROM),--page-from "$(PDF_FROM)") $(if $(PDF_TO),--page-to "$(PDF_TO)")

# Whole-book advisory checks are separate from the affected-page commit gate.
.PHONY: test-print-quality test-print-quality-report print-register
test-print-quality:
	@PRINT_PAGE="$(PRINT_PAGE)" .venv/bin/python -m unittest discover -s quality_tests -v

test-print-quality-report:
	-@$(MAKE) test-print-quality PRINT_PAGE="$(PRINT_PAGE)"

print-register:
	@.venv/bin/python -m render.resolution --page "$(PRINT_PAGE)" $(if $(PRINT_REPORT),--output "$(PRINT_REPORT)") --register
