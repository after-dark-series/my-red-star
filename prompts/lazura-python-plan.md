# Geometrický plán lazury pro Python

Vizuálně navrhni konkrétní mapy pigmentu podle první přílohy (závazná kresba)
a druhé přílohy (samostatná AI lazura jako výtvarná reference). Nekopíruj její
pixely, šrafuru ani syntetické vady. Navrhni široké překrývající se materiálové
základy, stíny objemu, záhybů a kontaktů. Zachovej geometrii a beztvářnost postav.
Počet map přizpůsob kresbě, nejvýše 24. Nevytvářej mozaiku ani souvislý lem kolem
siluety. Popisy a pojmenování ploch piš česky. XML není program.

Vrať výhradně celý dokument XML, bez Markdown plotů. Přesné rozměry, id a odkaz
na zdroj jsou připojené za tímto zadáním. Souřadnice x doprava a y dolů jsou
v pixelech tohoto plátna, počátek (0,0). Obě přílohy mají právě toto plátno.

Podporovaný formát:

<lazura version="1" id="ZADANÉ_ID" width="ŠÍŘKA" height="VÝŠKA" rasterScale="1" textureMode="diffuse">
  <notes>Výtvarný záměr a vztah překryvů.</notes>
  <reference image="ZADANÁ_CESTA" sha256="ZADANÝ_HASH" />
  <shape id="cloth"><path d="M 10 10 C 20 5 40 5 50 10 L 50 60 L 10 60 Z" /></shape>
  <shape id="arm"><path d="M 30 10 L 40 10 L 40 40 L 30 40 Z" /></shape>
  <wash id="cloth-base" label="Oděv — základ" gray="110" opacity="0.22" feather="1.2" texture="0.38" pooling="0.10" seed="1201">
    <include ref="cloth" /><exclude ref="arm" /><within ref="cloth" />
  </wash>
</lazura>

Ukázkové souřadnice nejsou návrh této kresby: nahraď je skutečně pozorovanými
obrysy. Každý shape musí mít konkrétní uzavřený path složený z absolutních
příkazů M, L, C a závěrečného Z. Žádné jiné SVG příkazy. Více oddělených ploch
jednoho shape může mít více path. Každý shape musí mít jedinečné id. Nepoužívej
alphaShape ani další reference. Každý wash musí mít jedinečné lowercase id,
smysluplný český label, alespoň jeden include a celočíselný seed. Referuj jen
na existující shape. Pořadí wash je pořadí malování odspodu nahoru.

gray je 0–254, opacity 0.001–1, feather 0–20, texture 0–1, pooling 0–0.5.
include sjednocuje plochy, exclude chrání oblast, within omezí pigment po
změkčení okraje. Samotný název nebo popis oblasti bez geometrie nestačí.
Veškerou geometrii drž uvnitř plátna. Nic nevyplňuj jen kvůli zaplnění prostoru.
