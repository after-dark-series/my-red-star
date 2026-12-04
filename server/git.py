"""OpenAPI adapters for repository review and explicit publication."""
from orchestrator.git_repository import GitRepository
from .web import html


class Git:
    def __init__(self, root):
        self.repository = GitRepository(root)

    def page(self):
        return html('''<!doctype html><html lang="cs"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Git · My Red Star</title><link rel="stylesheet" href="/assets/git.css">
<script src="/assets/git.js" defer></script></head><body>
<header><a href="/">← Autorská dílna</a><span>My Red Star / Git</span></header>
<main><div class="heading"><div><p class="eyebrow">Verze projektu</p><h1>Změny a publikování</h1></div>
<button id="refresh">Obnovit</button></div><p id="branch">Načítám repozitář…</p>
<p id="feedback" role="status" aria-live="polite"></p>
<div class="layout"><section><h2>Změněné soubory <span id="count"></span></h2>
<p>Commit zahrne všechny níže uvedené změny včetně nových a smazaných souborů.</p>
<div id="files"></div><h2 id="diff-title">Diff proti HEAD</h2><p id="diff-note"></p>
<pre id="diff">Vyber soubor pro zobrazení změn.</pre></section>
<aside><section class="card"><h2>1. Vytvořit commit</h2>
<label for="message">Co se změnilo?</label><textarea id="message" rows="4" maxlength="4000" placeholder="Popiš změnu…"></textarea>
<p id="commit-note"></p><button id="commit" disabled>Commit všech změn</button></section>
<section class="card"><h2>2. Odeslat na remote</h2><p id="push-note"></p>
<pre id="commits"></pre><button id="push" disabled>Push</button>
<p>Push odešle commity z této větve. Lokální necommitnuté změny zůstanou v počítači.</p></section></aside></div>
</main></body></html>''')

    def state(self):
        return self.repository.state()

    def diff(self, path, revision):
        return self.repository.diff(path, revision)

    def commit(self, body):
        return self.repository.commit(body['revision'], body['message'])

    def push(self, body):
        return self.repository.push(body['revision'])
