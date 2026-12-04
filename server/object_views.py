"""Dedicated object browsing and deterministic background review workspace."""
from .web_views import document
from html import escape
from pathlib import Path


def objects(profile):
    body = f'''<header class="masthead"><a class="brand" href="/{profile}">MRS<span>Objects</span></a>
<a href="/{profile}">Stránky ↗</a></header>
<main class="objects-workspace" data-objects-workspace>
<section class="objects-browser" aria-label="Knihovna objektů">
<h1>Objects</h1><p class="caption">Postavy, prostředí a další podklady.</p>
<nav data-objects-folders aria-label="Složky Objects"></nav>
<p class="objects-location" data-objects-path></p>
<a class="object-genealogy-link" data-object-genealogy hidden>Genealogie ↗</a>
<p role="status" data-objects-status>Načítám objekty…</p>
<div class="objects-grid" data-objects-grid></div></section>
<section class="objects-detail" data-object-detail aria-label="Detail objektu" hidden>
<button type="button" data-object-close>← Zpět k objektům</button>
<h2 data-object-name></h2><p class="caption" data-object-info></p>
<div class="object-view-controls"><div role="group" aria-label="Verze náhledu">
<button type="button" data-object-original aria-pressed="true">Původní</button>
<button type="button" data-object-result aria-pressed="false" disabled>Bez pozadí</button></div>
<label>Podklad náhledu<select data-object-backdrop aria-label="Podklad náhledu">
<option value="checker">Šachovnice</option><option value="white">Bílý</option><option value="dark">Tmavý</option></select></label></div>
<div class="object-large-preview backdrop-checker" data-object-stage><img data-object-preview alt="" hidden></div>
<a data-object-source target="_blank" rel="noopener" hidden>Otevřít celý PNG ↗</a>
<section class="object-background-tools" aria-label="Odstranění pozadí">
<h3>Zelené pozadí</h3><p class="caption">Měkké klíčování #00FF00 pomocí make background.</p>
<button type="button" data-object-clean>Odstranit zelené pozadí</button>
<p role="status" aria-live="polite" data-object-operation></p>
<button type="button" class="primary" data-object-save hidden>Přepsat původní PNG</button>
<p class="caption">Uložení přepíše původní PNG. Změna se projeví všude, kde je objekt použitý.</p>
</section></section>
<div class="objects-intro" data-objects-intro>Vyber objekt a prohlédni si ho na světlém nebo tmavém podkladu.</div>
</main>'''
    return document('Objects', body, 'objects-page', profile,
        extra_head='<link rel="stylesheet" href="/assets/objects.css"><script src="/assets/objects.js" defer></script>')

def genealogy(profile, subject):
    body = f'''<header class="masthead"><a class="brand" href="/{profile}">MRS<span>Genealogie</span></a>
<a href="/{profile}/objects?path={escape(subject, quote=True)}">← Objects · {escape(subject)}</a></header>'''
    body += Path(__file__).with_name('object_genealogy.html').read_text()
    return document('Genealogie objektů', body, 'genealogy-page', profile,
        extra_head='<link rel="stylesheet" href="/assets/genealogy.css"><script src="/assets/genealogy-construction.js" defer></script><script src="/assets/genealogy.js" defer></script>')
