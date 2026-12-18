# Souvislý filmový pás

Autor 18.12.2026 schválil návrh na straně25 pokynem „ano, pouzij“.
Aktuální kniha používá společný svislý tmavý pás, boční perforace, návazné
mezery mezi políčky a drobná označení záběrů. Široké a dělené strany sdílejí
vnější lišty a ponechávají svoje původní obrazové otvory.

Profil vybírá `orchestrator/frame-style.json`:

```json
{"version": 1, "style": "vertical-filmstrip"}
```

`film-C` označuje původní vzhled. Chybějící profil také zachová původní vzhled.
Rodina geometrických podkladů v `02_pages/layout.xml` zůstává `film-C`;
její existující nativní PNG a historie vzniku se nepřepisují.

`render/filmstrip.py` sestavuje technickou grafiku přímo na výstupní mřížce.
`Page.finish()` ji použije po sestavení scény. Stejnou cestu používají náhledy
stránek, úplné náhledy editoru, pracovní PNG a aktuální PDF export. Profil a
renderer vstupují do invalidace náhledové cache i fingerprintu PDF.
Samostatné náhledy nativních vrstev dál ukazují jejich skutečné původní bajty.

Renderer má pevnou ochrannou masku přes všechny původní obrazové otvory,
včetně zaokrouhlení zlomkových hran směrem ven. Maska zachovává také původní
texty, řečové bubliny a inkoustové linky mimo otvory. Profil nemá parametr,
který by dovolil malovat uvnitř této oblasti. Zachovává se kompozice, proporce,
lettering a pixely scény. U Protected se neodstraňuje tag, nepřepočítávají se
zdrojové SHA ani se neodemkne kresba. Změna ilustrace dál vyžaduje samostatné
výslovné odemčení autora; sazební profil není cesta k její výměně.

Profil se váže na aktuální `02_pages/page*.xml` s rámy rodinyC. Odložené
stránky si ponechávají svoje historické rámování. Prázdný přebal bez rámů se
nemění. Žádná ilustrace se kvůli novému pásu nepřegeneruje nebo neroztáhne.

Nový vzhled je schválení sazebního směru. Nepřidává schválení nových pixelů
postav, kánonu nebo tiskové kvality. Původní schválené review exporty zůstávají
dohledatelné; aktuální pracovní PNG v `06_print` se sestaví novým profilem.
