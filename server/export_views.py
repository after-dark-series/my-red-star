"""Export screen matching the book's page/window vocabulary."""
from .web_views import shell


def page(items, profile='mac'):
    body = '''<div class="export-page" data-text-export>
<div class="heading"><div><p class="eyebrow">Aktuální podoba knihy</p><h1>Export komiksu</h1></div>
<button id="export-refresh" type="button">Obnovit seznam</button></div>
<p class="lead">Tlačítko Vytvořit aktuální PDF připraví novou verzi z právě uložených stránek. Po dokončení se níže objeví odkaz ke stažení.</p>
<p id="export-feedback" role="status" aria-live="polite"></p>
<div class="export-layout"><section class="card" aria-labelledby="export-range-title">
<h2 id="export-range-title">Rozsah stránek</h2><form id="export-form">
<fieldset id="export-fields" disabled><legend class="visually-hidden">Formát a rozsah exportu</legend>
<button id="export-download" class="primary" type="submit" disabled>Vytvořit aktuální PDF</button>
<p class="caption">Pokaždé načte aktuální uloženou verzi vybraných stránek. Příprava pokračuje i po odchodu z této obrazovky.</p>
<label for="export-format">Formát<select id="export-format"><option value="pdf">PDF — komiks</option><option value="txt">TXT — scénář</option></select></label>
<label for="export-unit">Výběr podle<select id="export-unit"><option value="pages">Stránek</option><option value="windows">Oken</option></select></label>
<div class="export-range-fields">
<label for="export-from"><span id="export-from-label">Od stránky</span><select id="export-from" required aria-describedby="export-range-help export-range-note"></select></label>
<label for="export-to"><span id="export-to-label">Do stránky</span><select id="export-to" required aria-describedby="export-range-help export-range-note"></select></label></div>
<p id="export-range-help">Obě zvolené stránky budou zahrnuté. Pro jednu stránku zvol stejný začátek a konec.</p>
<button id="export-all" type="button">Vybrat celou knihu</button>
<p id="export-range-note" aria-live="polite">Načítám stránky…</p>
</fieldset></form><div id="export-result" hidden><p id="export-detail"></p>
<a id="export-link" class="export-download-link">Stáhnout připravený TXT</a>
<p class="caption">Pokud se stahování nespustilo, použij tento odkaz. Na iPhonu lze soubor uložit přes Sdílet → Uložit do Souborů.</p></div></section>
<aside class="card"><h2 id="export-selection-title">Vybrané stránky</h2><ul id="export-selection"></ul>
<p class="caption" id="export-format-help">TXT obsahuje příběh stránek nebo úplné popisy, dialogy a popisky vybraných oken. PDF zachovává vzhled a rozměry celých stránek včetně rozpracovaných míst. Příprava načte aktuální obsah, stažení hotového PDF už znovu nevykresluje.</p></aside></div>
<section class="card export-pdf-jobs" aria-labelledby="export-jobs-title">
<h2 id="export-jobs-title">Aktuální PDF</h2>
<p id="export-jobs-feedback" role="status" aria-live="polite">Kontroluji aktuální PDF…</p>
<div id="export-jobs"></div>
<button id="export-jobs-refresh" type="button">Zkontrolovat průběh přípravy</button>
<p class="caption">Na iPhonu lze soubor uložit přes Sdílet → Uložit do Souborů.</p></section>
<noscript><p>Pro výběr rozsahu a stažení souboru zapni JavaScript.</p></noscript></div>'''
    return shell('Export', items, body, profile=profile,
                 extra_head='<link rel="stylesheet" href="/assets/export.css"><script type="module" src="/assets/export.js"></script>')
