"""HTML presentation of workspace read models. No generation or XML writes."""
import math
import hashlib
from pathlib import Path
from html import escape as e
from urllib.parse import urlencode

from .window_views import attributes
from .display import PROFILES
from . import lettering

LABELS = {'storyboard': 'Storyboard', 'watercolor': 'Watercolor', 'foglar': 'Foglar'}


def asset_url(name):
    version=hashlib.sha256((Path(__file__).parent/'static'/name).read_bytes()).hexdigest()[:12]
    return f'/assets/{name}?v={version}'


def title(number, through):
    return 'Obálka' if number == 0 else f'Stránka {number}' + (f'–{through}' if through != number else '')


def header(profile):
    return f'''<header class="masthead"><a class="brand" href="/{profile}">MRS<span>My Red Star</span></a><nav class="project-links" aria-label="Projekt"><label class="paper-filter-control" hidden><input type="checkbox" data-paper-filter> Žlutý filtr</label><span class="paper-filter-status" role="status" hidden></span><a class="header-export" href="/{profile}/export">Export</a><a href="/{profile}/objects">Objects ↗</a></nav></header>'''


def document(name, body, body_class='', profile='mac', extra_head=''):
    if 'reader' in body_class.split() or body_class == 'window-choice-page':
        body = header(profile) + body
    return f'''<!doctype html><html lang="cs"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(name)} · My Red Star</title>
<link rel="stylesheet" href="{asset_url('workspace.css')}"><script src="/assets/page-preview.js" defer></script><script src="/assets/paper-filter.js" defer></script><script src="/assets/window-render.js" defer></script><script src="/assets/object-library.js" defer></script><script src="/assets/visibility-preview.js" defer></script><script src="/assets/layer-foglar.js" defer></script><script src="/assets/creation.js" defer></script><script src="{asset_url('workspace.js')}" defer></script><script src="/assets/lazura-carousel.js" defer></script><script src="/assets/annotations.js" defer></script><script src="/assets/composition.js" defer></script><script src="/assets/composition-transforms.js" defer></script><script src="/assets/layers-lazura.js" defer></script>{extra_head}</head>
<body class="{body_class}" data-profile="{profile}" data-preview-max="{PROFILES[profile]['preview_max']}">{body}</body></html>'''


def shell(name, items, body, active=None, profile='mac', extra_head=''):
    navigation = ''.join(f'<a href="/{profile}/page/{p["number"]}" {"aria-current=page" if p["number"] == active else ""}>'
                         f'<span>{e(title(p["number"], p["through"]))}</span><small>{p["windows"]} oken</small></a>' for p in items)
    return document(name, f'''{header(profile)}
<div class="workspace"><aside class="sidebar"><p class="eyebrow">Rukopis</p><nav aria-label="Stránky">{navigation}</nav></aside>
<main>{body}</main></div>''', profile=profile, extra_head=extra_head)


def feedback():
    return '<div class="feedback" role="status" aria-live="polite" hidden></div><details class="response" hidden><summary>Podrobnosti odpovědi</summary><pre></pre></details>'


def index(items, profile='mac'):
    cards = ''.join(f'<a class="page-card" href="/{profile}/page/{p["number"]}"><span class="folio">{p["number"]:02}</span>'
                    f'<h2>{e(title(p["number"], p["through"]))}</h2><p>{p["windows"]} oken · otevřít stránku ↗</p></a>' for p in items)
    return shell('Stránky', items, f'<p class="eyebrow">My Red Star / Stránky · <a href="/git">Git: změny, commit a push</a></p><h1>Příběh po oknech.</h1>'
                 '<p class="lead">Od rozvržení a textu k hotové kresbě. Otevřete stránku a vyberte okno.</p>'
                 f'<div class="page-grid">{cards or "<p>Zatím nejsou připravené žádné stránky.</p>"}</div>', profile=profile)


def points(window):
    return ' '.join(f'{x:g},{y:g}' for x, y in window['points'])


def number_position(window):
    """Place a label inside the actual polygon, including sloping upper corners."""
    vertices = window['points']
    x0, y0, x1, y1 = window['bounds']
    y = y0 + min(65, (y1 - y0) / 4)
    crossings = []
    for (ax, ay), (bx, by) in zip(vertices, vertices[1:] + vertices[:1]):
        if min(ay, by) <= y < max(ay, by):
            crossings.append(ax + (y - ay) * (bx - ax) / (by - ay))
    if len(crossings) >= 2:
        return max(x0, min(crossings)) + min(24, (max(crossings) - min(crossings)) / 4), y
    return x0 + 24, y


def sheet(info, selected=None, profile='mac', text_items=(), viewport=None):
    n, width, height = info['number'], info['width'], info['height']
    bounds = selected['bounds'] if selected else [0, 0, width, height]
    x0, y0, x1, y1 = bounds
    viewbox = f'{x0:g} {y0:g} {x1-x0:g} {y1-y0:g}'
    visual = (f'<image data-page-image data-preview-url="/page/{n}?format=webp&amp;max_size={PROFILES[profile]["page_max"]}" width="{width}" height="{height}"/>'
              if info['renderable'] else '')
    if selected and info['renderable']:
        # The client requests only this aperture, after measuring its display size.
        left, top, right, bottom = math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1)
        visual = (f'<image x="{left}" y="{top}" width="{right-left}" height="{bottom-top}" '
                  'preserveAspectRatio="none"/>')
    shapes = ''
    for item in ([selected] if selected else info['windows']):
        a, b, c, d = item['bounds']
        pts = points(item)
        clip_id = f'clip-{item["id"]}'
        shapes += f'<defs><clipPath id="{clip_id}"><rect x="{a:g}" y="{b:g}" width="{c-a:g}" height="{d-b:g}"/></clipPath></defs>'
        if selected:
            # Crop the live page proof; transforms and layer order stay in the shared renderer.
            visual = f'<defs><clipPath id="window-crop"><polygon points="{pts}"/></clipPath></defs><g clip-path="url(#window-crop)">{visual}{lettering.svg(text_items, selected)}</g>'
        else:
            label_x, label_y = number_position(item)
            shapes += (f'<a href="/{profile}/page/{n}/window/{item["number"]}" aria-label="Otevřít okno {item["number"]}">'
                       f'<g clip-path="url(#{clip_id})"><polygon class="hit" points="{pts}"/>'
                       f'<text class="window-number" x="{label_x:g}" y="{label_y:g}">{item["number"]:02}</text></g>'
                       f'<title>{e(item["description"][:220])}</title></a>')
    placement = (f' x="{viewport[0]:g}" y="0" width="{viewport[1]:g}" height="{viewport[2]:g}"'
                 if viewport else '')
    label = f'Stránka {n}' if viewport else 'Výřez okna' if selected else 'Klikací náhled stránky'
    svg = f'<svg xmlns="http://www.w3.org/2000/svg"{placement} viewBox="{viewbox}" role="group" aria-label="{e(label)}" data-reader-page="{n}">{visual}{shapes}</svg>'
    return svg if viewport else f'<div class="sheet">{svg}</div>'


def book_sheet(sheets, first, profile):
    """One SVG viewport keeps both pages at the same physical scale, edge to edge."""
    if len(sheets) == 1:
        return sheet(sheets[0], profile=profile)
    sample = next(p for p in sheets if p is not None)
    height = max(p['height'] for p in sheets if p is not None)
    x, drawings = 0, []
    for offset, info in enumerate(sheets):
        geometry = info or sample
        width = geometry['width'] * height / geometry['height']
        if info and (info['renderable'] or info['windows']):
            drawings.append(sheet(info, profile=profile, viewport=(x, width, height)))
        else:
            label = 'Příběh čeká na rozvržení.' if info else 'Stránka zatím není připravená.'
            drawings.append(f'<svg x="{x:g}" y="0" width="{width:g}" height="{height:g}" viewBox="0 0 600 850" role="group" aria-label="Stránka {first+offset}">'
                '<rect class="reader-blank" width="600" height="850"/>'
                f'<text class="reader-placeholder" x="300" y="400">Stránka {first+offset}</text>'
                f'<text class="reader-placeholder reader-placeholder-note" x="300" y="440">{label}</text></svg>')
        x += width
    return f'<div class="sheet book-sheet"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x:g} {height:g}" role="group" aria-label="Klikací náhled dvojstrany">{"".join(drawings)}</svg></div>'


def reader_title(first, through):
    return f'Dvojstrana {first}–{through}' if first != through else title(first, through)


def page(info, profile='mac'):
    n = info['number']
    sheets = info.get('reader_sheets', [info])
    navigation = info.get('reader_navigation', info['pages'])
    first, through = info.get('reader_first', n), info.get('reader_through', info['through'])
    facing = 'reader_sheets' in info
    heading = reader_title(first, through) if facing else title(first, through)
    position = info.get('reader_position')
    if position is None:
        position = next(i for i, item in enumerate(navigation) if item['number'] == n)
    def planning(p):
        if p['windows'] or p['number'] == 0:
            return ''
        return f'''<section class="card action-panel" data-plan-url="/page/{p['number']}/windows"><p class="eyebrow">Další krok</p>
<h2>Rozvrhnout okna</h2><p>Z příběhu vzniknou okna, jejich textové popisy, kamera a podklady pro kresbu.</p>
<button type="button" data-action="plan-dry">Zkontrolovat zadání</button>
<button class="primary" type="button" data-action="plan">Vytvořit okna · placené API</button>{feedback()}</section>'''
    proof = book_sheet(sheets, first, profile) if len(sheets) > 1 or info['renderable'] or info['windows'] else f'<div class="reader-empty"><h1>{e(heading)}</h1><p>Příběh čeká na rozvržení.</p>{planning(info)}</div>'
    def turn(offset, label, arrow, rel):
        target = position + offset
        if not 0 <= target < len(navigation):
            return f'<span class="page-turn" aria-disabled="true" aria-label="{label}">{arrow}</span>'
        number = navigation[target]['number']
        return f'<a class="page-turn" href="/{profile}/page/{number}" rel="{rel}" aria-label="{label}" title="{label}">{arrow}</a>'
    options = ''.join(f'<option value="/{profile}/page/{p["number"]}" {"selected" if i == position else ""}>{e(reader_title(p["first"], p["through"]) if facing else title(p["number"], p["through"]))}</option>' for i, p in enumerate(navigation))
    rendered = [p for p in sheets if p is not None and p['renderable']]
    preview_data = f' data-page-preview-url="/page/{rendered[0]["number"]}?format=webp&amp;max_size={PROFILES[profile]["page_max"]}"' if rendered else ''
    progress = '''<div class="preview-progress" role="status"><span class="preview-spinner" aria-hidden="true"></span>
<span data-preview-message>Načítám náhled…</span><button type="button" data-preview-retry hidden>Zkusit znovu</button></div>''' if rendered else ''
    details = ''.join(f'<section><h2>{e(title(p["number"], p["through"]))}</h2>'
        + (f'<a href="/page/{p["number"]}?format=png&amp;max_size=0">Otevřít PNG ↗</a>' if p['renderable'] else '')
        + f'<h3>Text stránky</h3><div class="prose">{e(p["story"])}</div>{planning(p) if len(sheets) > 1 else ""}</section>'
        for p in sheets if p is not None)
    unit = 'dvojstrana' if facing else 'stránka'
    body = f'''<main class="reader-page" aria-label="{e(heading)}"{preview_data}>{proof}{progress}</main>
<footer class="reader-bar"><a class="reader-home" href="/{profile}" aria-label="Přehled stránek">MRS</a>
<nav class="reader-navigation" aria-label="Listování {'dvojstranami' if facing else 'stránkami'}">{turn(-1, f'Předchozí {unit}', '←', 'prev')}
<select class="page-picker" aria-label="Vybrat {'dvojstranu' if facing else 'stránku'}">{options}</select>{turn(1, f'Další {unit}', '→', 'next')}</nav>
<details class="reader-details"><summary>Podklady</summary><section class="reader-panel"><h2>{e(heading)}</h2>
<p class="caption">Kliknutím do okna otevřete jeho podklady a možnosti generování.</p><p><a href="/{profile}/export">Export komiksu do PDF nebo scénáře do TXT ↗</a></p>{details}</section></details></footer>'''
    return document(heading, body, 'reader', profile)


def object_cards(scene, base):
    cards = []
    for obj in scene['objects']:
        visual = '<div class="reference-missing">Zadáno textem</div>'
        if obj.get('thumbnail_key'):
            url = base + '/layers/image?' + urlencode({'key': obj['thumbnail_key'], 'format': 'webp'})
            visual = f'<img loading="lazy" decoding="async" data-detail-src="{e(url)}" alt="Podklad: {e(obj["id"])}">'
        state = '<span class="badge">Vypnuto</span>' if obj.get('disabled') else ''
        description = ''.join(f'<p>{e(obj[k])}</p>' for k in ('description', 'appearance', 'crop') if obj.get(k))
        cards.append(f'<article class="reference card"><div class="reference-image">{visual}</div><div class="reference-text"><h3>{e(obj["id"])} {state}</h3>{description}</div></article>')
    return ''.join(cards) or '<p>Okno zatím nemá zadané objekty.</p>'


def window_choice(info, profile='mac'):
    n, selected = info['number'], info['selected']
    w = selected['number']
    base = f'/page/{n}/window/{w}'
    last='<small>Naposledy použito</small>' if selected['render_mode']=='composition' else ''
    choices=f'<a data-source-mode="composition" href="/{profile}{base}/composition"><strong>Composition</strong>{last}</a>'
    choices+=''.join(f'<a data-source-mode="layers" href="/{profile}{base}/{medium}"><strong>{LABELS[medium]}</strong><small>Vrstvy · {LABELS[medium]}</small></a>'
                     for medium in ('storyboard','watercolor','foglar'))
    body = f'''<main class="window-mode-choice" data-source-choice-url="{base}/render-source" aria-label="Režim okna {w}">
<a class="choice-back" href="/{profile}/page/{n}">← {e(title(n, info['through']))}</a>
<h1>Okno {w}</h1><nav class="workspace-choices" aria-label="Vybrat pracovní režim">{choices}</nav>
<p class="source-status" data-source-status role="status" aria-live="polite" hidden></p></main>'''
    return document(f'Stránka {n} · Okno {w}', body, 'window-choice-page', profile)


def window(root, info, profile='mac', mode='composition'):
    if mode not in ('composition', 'layers'):
        raise ValueError('Neplatný pracovní režim.')
    n, selected, scene = info['number'], info['selected'], info['scene']
    w = selected['number']
    if n == 0:
        mode = 'layers'
    base = f'/page/{n}/window/{w}'
    default = info['default_style'] or 'storyboard'
    layer_style=info.get('layer_style',default) if mode=='layers' else None
    route=layer_style if mode=='layers' else 'composition'
    layer_api=f'{base}/{layer_style}' if layer_style else base+'/layers'
    position = info['windows'].index(selected)
    def turn(offset, label, arrow, rel):
        target = position + offset
        if not 0 <= target < len(info['windows']):
            return f'<span class="page-turn" aria-disabled="true" aria-label="{label}">{arrow}</span>'
        number = info['windows'][target]['number']
        return f'<a class="page-turn" data-window-link href="/{profile}/page/{n}/window/{number}/{route}" rel="{rel}" aria-label="{label}">{arrow}</a>'
    siblings = ''.join(f'<option value="/{profile}/page/{n}/window/{v["number"]}/{route}" {"selected" if v["number"] == w else ""}>Okno {v["number"]}</option>' for v in info['windows'])
    text_items = info.get('lettering', [])
    overlay_items = info.get('lettering_overlay', text_items)
    proof = sheet({**info, 'renderable': True}, selected, profile, overlay_items)
    lettering_toggle = ('<button type="button" class="lettering-toggle" data-lettering-toggle aria-pressed="true" '
                        'title="Orientační sazba podle slovního umístění v XML">Bubliny a popisky</button>') if overlay_items else ''
    has_layer_washes=mode=='layers' and layer_style=='foglar'
    compose_bar = (composition_controls(base) if mode == 'composition' else layers_lazura_controls(base) if has_layer_washes else '') if n else ''
    compose_bar += f'<button type="button" data-creation-url="{base}/creation">Draft a storyboard kompozice</button>'
    compose_bar += f'<span data-artwork-protection="{base}/protection"><strong data-protection-status role="status"></strong> <button type="button" data-protection-toggle disabled>Protected</button></span>'
    layer_editor = f'''<section class="layer-editor" data-layers-url="{layer_api}" data-window-base="{base}">
<p class="caption">Pás ukazuje samostatné objekty včetně vypnutých. Celé kompozice najdeš v Composition. X a Y jsou pixely stránky.</p>
<p class="layer-status" role="status" aria-live="polite">Načítám vrstvy…</p>
<form hidden><fieldset class="layer-fields">
<label for="layer-picker">Vrstva okna</label><select id="layer-picker"></select>
<button type="button" data-layer-brightness-open>Světlost vrstvy</button>
<div class="layer-position"><label for="layer-x">Posun X<input id="layer-x" type="number" required step="any" min="-100000" max="100000"></label>
<label for="layer-y">Posun Y<input id="layer-y" type="number" required step="any" min="-100000" max="100000"></label>
<label for="layer-scale">Scale<input id="layer-scale" type="number" required step="any" min="0.000001" max="100"></label></div>
<label for="layer-rotation">Otočení (°)<input id="layer-rotation" type="number" required step="any" min="-36000" max="36000"></label>
<div class="layer-buttons"><button type="button" data-layer-step="-1">← Dozadu</button><button type="button" data-layer-step="1">Dopředu →</button></div>
<p class="caption" data-layer-order>Pořadí vrstev: od pozadí k popředí.</p>
<label class="layer-visible"><input type="checkbox" id="layer-visible"> Zobrazit vrstvu</label>
<label for="layer-style">Styl obrázku</label><select id="layer-style"></select>
<label for="layer-image">Obrázek</label><select id="layer-image"></select>

<div class="layer-buttons"><button type="button" data-layer-reset disabled>Zrušit změny</button><button type="submit" class="primary" data-layer-save disabled>Uložit do XML</button></div>
</fieldset></form>
<section class="layer-brightness-panel" popover="auto" role="dialog" aria-label="Světlost vrstvy" data-layer-brightness-panel>
<header><strong>Světlost vrstvy</strong><button type="button" data-layer-brightness-close aria-label="Zavřít světlost">Zavřít ×</button></header>
<label for="layer-brightness-picker">Vrstva</label><select id="layer-brightness-picker"></select>
<label for="layer-brightness">Světlost <output for="layer-brightness" data-layer-brightness-value>0 %</output></label>
<input id="layer-brightness" type="range" min="-100" max="100" step="1" value="0" aria-describedby="layer-brightness-help">
<p id="layer-brightness-help" class="caption">−100 černá · 0 původní · +100 bílá. Náhled se mění průběžně.</p>
<div class="layer-buttons"><button type="button" data-layer-brightness-neutral>Původní světlost</button><button type="button" class="primary" data-layer-brightness-save disabled>Uložit do XML</button></div>
</section></section>''' if mode == 'layers' else ''
    composition_tools = composition_transform_tools(base) if mode == 'composition' else ''
    reference_details = f'<details class="tool-section"><summary>Objekty a podklady</summary><div class="reference-grid">{object_cards(scene, base)}</div></details>' if mode == 'composition' else ''
    carousel_label = 'Reference pro příští generování' if mode == 'composition' else 'Vrstvy XML a uložená viditelnost'
    composition_data = f' data-composition-workspace="{base}"' if mode == 'composition' else ''
    ready_parts = 'composition' if mode == 'composition' else 'layers lazura' if n and has_layer_washes else 'layers'
    body = f'''<div class="workspace-loading" data-workspace-loading role="status" aria-live="polite"><span class="preview-spinner" aria-hidden="true"></span><span data-workspace-loading-message>Načítám {'Layers' if mode == 'layers' else 'Composition'}…</span></div>
<div class="window-reader" data-workspace="{mode}" data-window-style="{layer_style or ''}" data-ready-parts="{ready_parts}" data-source-url="{base}/render-source" aria-busy="true" inert{composition_data}>
<main class="reader-page" aria-label="Stránka {n}, okno {w}">
<section class="layer-carousel" aria-label="{carousel_label}" data-layer-carousel>
<div class="carousel-header"><p class="carousel-status" role="status" hidden></p><p class="source-status caption" data-source-status role="status" hidden></p>
<p class="caption" data-style-empty hidden>Pro tento styl zatím nejsou umístěné vrstvy.</p>
{lettering_toggle}
{'<button type="button" class="description-toggle" data-description-toggle hidden disabled>Skrýt text v obrázku</button>' if mode == 'layers' else ''}
{layer_draft_controls() if mode == 'layers' else ''}</div>
<div class="layer-track" role="group" aria-label="{carousel_label}">{lazura_cards(mode) if n and (mode=='composition' or has_layer_washes) else ''}</div></section>
<div class="window-stage" data-preview="page">{proof}
<button type="button" class="window-enlarge" data-window-enlarge disabled>Zvětšit okno ↗</button>
<button type="button" class="marker-launch" data-marker-open>✎ Marker</button>
<button type="button" class="proposal-launch" data-proposal-open>Upravit textový návrh</button>
{'<div class="composition-empty" data-composition-empty hidden></div>' if mode == 'composition' else ''}
<div class="preview-progress" role="status" hidden><span class="preview-spinner" aria-hidden="true"></span>
<span data-preview-message>Aktualizuji náhled…</span><button type="button" data-preview-retry hidden>Zkusit znovu</button></div></div>
{compose_bar}
</main>
<footer class="reader-bar"><div class="window-context"><a class="window-back" href="/{profile}/page/{n}" aria-label="Zpět na {e(title(n, info['through']))}">↑ {n}</a>
<a class="workspace-parent" data-workspace-chooser href="/{profile}{base}" aria-label="Vybrat režim okna">{LABELS.get(layer_style,'Composition')} ↥</a></div>
<nav class="reader-navigation" aria-label="Listování okny">{turn(-1, 'Předchozí okno', '←', 'prev')}
<select class="page-picker" aria-label="Vybrat okno">{siblings}</select>{turn(1, 'Další okno', '→', 'next')}</nav>
<details class="reader-details"><summary>Nástroje</summary><section class="reader-panel window-tools">
<header class="window-tools-header"><h2>{mode.title()} · Okno {w}</h2>
<button type="button" data-tools-close>Skrýt nástroje</button></header>
{layer_editor}
{composition_tools}
{lettering.details(text_items)}
<details class="tool-section"><summary>Popis a kamera</summary><div class="prose">{e(chr(10).join(scene['instructions']))}</div>
<h3>Kamera</h3>{attributes(scene['camera']) if scene['camera'] else '<p>Kamera není zadána.</p>'}</details>
{reference_details}
</section></details></footer>
{marker(base)}{text_proposal(base, selected['id'])}{layer_foglar_review() if mode == 'layers' else ''}</div>'''
    return document(f'Stránka {n} · Okno {w}', body, f'reader window-reader-page mode-{mode}', profile,
        extra_head='<link rel="stylesheet" href="/assets/text-proposal.css"><script src="/assets/text-proposal.js" defer></script><script src="/assets/lettering.js" defer></script>')


def layer_foglar_review():
    return '''<dialog class="layer-foglar-review" data-layer-foglar-review aria-labelledby="layer-foglar-heading">
<header><h2 id="layer-foglar-heading">Foglar · <span data-layer-foglar-name></span></h2>
<button type="button" data-layer-foglar-close>Zavřít ×</button></header>
<div class="layer-foglar-comparison"><figure><figcaption>Předloha</figcaption><img data-layer-foglar-source alt="Původní vrstva"></figure>
<figure><figcaption>Nový návrh</figcaption><img data-layer-foglar-result alt="Návrh Foglar"></figure></div>
<p role="status" data-layer-foglar-status></p><footer>
<button type="button" data-layer-foglar-keep>Ponechat v knihovně</button>
<button type="button" class="primary" data-layer-foglar-use>Použít ve vrstvě</button></footer></dialog>'''


def text_proposal(base, identifier):
    return f'''<dialog class="proposal-dialog" data-proposal-url="{base}/composition/proposal" aria-labelledby="proposal-title">
<header><h2 id="proposal-title">Textový návrh · {e(identifier)}</h2><button type="button" data-proposal-close aria-label="Zavřít textový návrh">Zavřít ×</button></header>
<p class="caption">Jediný popis celého okna: scéna, kamera, pózy, pohledy i kontakty. Obrazové podklady upravíš v karuzelu.</p>
<form data-proposal-form><div class="proposal-body"><label for="proposal-text">Textový návrh</label>
<textarea id="proposal-text" data-proposal-text required spellcheck="true" disabled></textarea></div>
<p class="proposal-status" data-proposal-status role="status" aria-live="polite"></p>
<div class="proposal-actions"><button type="button" data-proposal-reload hidden>Zahodit změny a načíst aktuální návrh</button>
<button type="button" data-proposal-cancel>Zrušit</button><button type="submit" class="primary" data-proposal-save disabled>Uložit návrh</button></div></form></dialog>'''


def layer_draft_controls():
    return '''<div class="layer-draft-actions" data-layer-drafts hidden><p role="status">Nejdřív ulož nebo zruš změny vrstev.</p>
<p class="caption">Změny se uloží společně tlačítkem Uložit.</p><div>
<button type="button" data-layer-draft-save>Uložit změny vrstev</button>
<button type="button" data-layer-draft-reset>Zrušit změny vrstev</button></div></div>'''


def composition_transform_tools(base):
    return f'''<section class="composition-transform-tools" data-composition-transforms="{base}/composition/transforms">
<button type="button" data-transform-open>Otočení a měřítko vložených vrstev</button>
<section popover="auto" class="composition-transform-panel" role="dialog" aria-label="Vložené vrstvy" data-transform-panel>
<header><strong>Vložené vrstvy</strong><button type="button" data-transform-close>Zavřít ×</button></header>
<p data-transform-status role="status" aria-live="polite">Vyber vrstvu pro otočení nebo změnu měřítka.</p>
<form hidden><label>Vložená vrstva<select data-transform-picker></select></label>
<div class="layer-position"><label>Posun X<input data-transform-field="x" type="number" step="any" min="-100000" max="100000" required></label>
<label>Posun Y<input data-transform-field="y" type="number" step="any" min="-100000" max="100000" required></label></div>
<div class="layer-position"><label>Měřítko<input data-transform-field="scale" type="number" step="any" min="0.000001" max="100" required></label>
<label>Otočení (°)<input data-transform-field="rotation" type="number" step="any" min="-36000" max="36000" required></label></div>
<p class="caption">Náhled se mění průběžně. Otočení zachová uložený bod napojení vrstvy.</p>
<div class="layer-buttons"><button type="button" data-transform-reset disabled>Zrušit změny</button>
<button type="submit" class="primary" data-transform-save disabled>Uložit do XML</button></div></form>
</section></section>'''


def composition_controls(base):
    return f'''<section class="carousel-compose composition-components" data-components-url="{base}/composition/components" aria-label="Složky kompozice">
<div class="component-generation" aria-label="Generování jednotlivých složek">
<button type="button" class="primary" data-component-generate="foglar" data-component-input="references" disabled>Foglar (z referencí)</button>
<button type="button" data-component-generate="foglar" data-component-input="composition" disabled>Storyboard do Foglaru</button>
<button type="button" data-decomposition-open disabled>Dekompozice</button>
{lazura_type_picker()}<button type="button" data-component-generate="lazura-ai" disabled>Vytvořit lazuru</button></div>
<p class="caption" data-component-status role="status" aria-live="polite" hidden></p>
<dialog class="composition-review" data-composition-review aria-labelledby="composition-review-title">
<header><div><h2 id="composition-review-title">Nový návrh · Foglar</h2><p data-review-name></p></div>
<button type="button" data-review-close>Zavřít ×</button></header>
<div class="composition-review-picture"><img data-review-image alt="Nový návrh kompozice v okně" hidden></div>
<p data-review-status role="status" aria-live="polite"></p>
<footer><a data-review-original target="_blank" rel="noopener">Celý obrázek ↗</a>
<button type="button" data-review-retry hidden>Načíst náhled znovu</button>
<button type="button" data-review-discard>Zahodit návrh</button>
<button type="button" class="primary" data-review-apply disabled>Použít Foglar v XML</button></footer></dialog>
<dialog class="decomposition-dialog" data-decomposition-dialog aria-labelledby="decomposition-title">
<header><h2 id="decomposition-title">Dekompozice</h2><button type="button" data-decomposition-close>Zavřít ×</button></header>
<p class="caption" data-decomposition-source></p>
<p>Vyber objekty, které chceš z kompozice vyjmout do knihovny Objects.</p>
<div class="decomposition-objects" data-decomposition-objects></div>
<p data-decomposition-status role="status" aria-live="polite"></p>
<p class="caption" data-decomposition-result hidden>Výsledky si prohlédni v Objects. Do stránky je přidáš přes Layers → Přidat vrstvu.</p>
<footer><button type="button" data-decomposition-reload>Načíst znovu</button>
<button type="button" class="primary" data-decomposition-run disabled>Rozložit vybrané objekty</button></footer></dialog></section>'''


def layers_lazura_controls(base):
    return f'''<section class="carousel-compose composition-components" data-layers-lazura-url="{base}/composition/components" aria-label="Společná lazura vrstev">
<div class="component-generation">{lazura_type_picker()}<button type="button" data-layers-lazura-generate disabled>Vytvořit lazuru</button></div>
<p class="caption" data-layers-lazura-status role="status" aria-live="polite" hidden></p>
</section>'''


def lazura_type_picker():
    return '''<label class="lazura-type-picker">Typ lazury <select data-lazura-type aria-label="Typ lazury" disabled>
<option value="soft">Jemná</option><option value="splattered">Rozprskaná</option></select></label>'''


def lazura_cards(mode):
    cards = []
    for role, label in (('lazura-ai', 'Lazura · OpenAI'), ('lazura-python', 'Lazura · Python')):
        toggle = (f'data-component-visible="{role}"' if mode == 'composition' else
                  'data-layers-lazura-visible' if role == 'lazura-ai' else 'data-layers-lazura-python-visible')
        cards.append(f'''<div class="layer-card lazura-card" data-lazura-card="{role}" hidden>
<button type="button" class="layer-thumbnail" data-lazura-preview aria-label="Zvětšit {label}" disabled>
<img alt="{label} bez kresby" hidden><span data-lazura-placeholder>Zatím není</span></button>
<label class="composition-toggle"><input type="checkbox" {toggle} aria-label="Zobrazit {label}" disabled>
<span>{label}</span><small data-component-label="{role}" data-lazura-state>Zatím není</small></label></div>''')
    return ''.join(cards)


def marker(base):
    return f'''<dialog class="marker-dialog" data-marker-url="{base}/annotations" aria-labelledby="marker-heading">
<header><h2 id="marker-heading">Marker · aktuální náhled okna</h2><button type="button" data-marker-close>Zavřít</button></header>
<p data-marker-status role="status" aria-live="polite">Načítám podklad…</p>
<div class="marker-canvas"><svg xmlns="http://www.w3.org/2000/svg" aria-label="Kreslit červené označení" role="img"><image/><g data-marker-strokes></g></svg></div>
<div class="marker-actions"><button type="button" data-marker-undo>Zpět tah</button><button type="button" data-marker-clear>Vymazat označení</button><button type="button" data-marker-save class="primary">Uložit označení</button></div>
<label>Poznámka k úpravě<textarea data-marker-note maxlength="2000" rows="2" placeholder="Co mám v označeném místě změnit?"></textarea></label>
<button type="button" data-marker-reload hidden>Zahodit návrh a načíst nový podklad</button>
<p class="caption">Červená je samostatná pomocná vrstva pro asistenta. Do obrázku ani tisku se nezapíše.</p>
</dialog>'''
