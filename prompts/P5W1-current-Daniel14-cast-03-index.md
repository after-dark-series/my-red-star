# P5W1 — současný Daniel14, zdravotnice14 a Petra03

Aktuální P5W1 je původní P3W1. Autor požádal o doplnění ostatních postav nad nové společné pozadí se Spikem a především o nového Daniela podle současného kánonu14.

Výsledek: dvě nové nativní vrstvy, obě zatím vypnuté v obou režimech. Původní aktivní scéna zůstává stejná.

- **Daniel14 + zdravotnice14, kontaktní dvojice04:** `04_objects/daniel/foglar/P5W1-current-Daniel14-nurse14-contact-layer-04.png`, nativní1254×1254RGBA. [Přesný prompt04](P5W1-current-Daniel14-nurse14-contact-no-support-04.md). Pět přímých vstupů: celý současný schválený Daniel14, přesný nativní výřez jeho nosu/úst, celá vybraná zdravotnice14, nepostavová technika pera, nová původní abstraktní geometrie. Žádné dřívější lidi nebo scény jako obrazový vstup. Daniel má zapnuté tmavé kraťasy, boty a suché pravé oděrky; vlastní zdravá levá dlaň se v lokálním náhledu opírá o původní lehátko. Zdravotničina rukavice a skutečný úchop vnějšího lemu jeho kraťasů zůstávají ve stejné celé vrstvě. Měřítko celého páru je.44, x975/y195.4.
- **Samostatná Petra03 s lahvičkou03:** `04_objects/petra/foglar/P5W1-current-Petra03-bottle-layer-03.png`, nativní1024×1536RGBA. [Přesný prompt](P5W1-current-Petra03-independent-bottle-03.md). Tři přímé vstupy: celý současný schválený avatar03, stejné nepostavové pero, nová abstraktní geometrie. Celá vlastní postava s tmavou sukní/šátkem a dvěma holými úchopy jedné lahvičky/víčka. Celé uniformní měřítko.53, x525/y311.6; spodní část zakrývá jen rám a přední stolek.

První skutečný modelový návrh dvojice03 obsahoval nevyžádaný kus dřevěné podpěry. Je uložený bez změny jako interní QA historie: `04_objects/daniel/foglar/P5W1-current-Daniel14-nurse14-contact-layer-03.png` a [původní skutečný prompt03](P5W1-current-Daniel14-nurse14-contact-03.md). Není novým kánonem, není vložený, nebyl použit jako vstup04 a nebyl označen za autorem odmítnutý. Celkem tři skutečná volání vestavěného ImageGenu a13přímých užití vstupů; žádné volání pro nové prostředí.

Nativní PNG jsou byteexact kopie výstupů, bez retuše, změny rozměrů, opravy alphy, lepení hlavy či natahování těla. Modelové vstupy jsou uvedeny přesně včetně hashů, crop receptů a rolí. Aktuální globální kánony se nemění.

Náhled používá stejné společné pozadí Spike02 a původní přední stolek02. Je to poctivý lokální XML render11skutečných operandů, nikoli nová celková modelová kresba nebo primární plochá vrstva. V soukromém náhledu se staré osoby vypnou. Bubliny mají stále původní PNG/font/slova: první pár se jen posune+4,+2, druhý se jednotně zmenší.5→.45 a umístí mimo Danielovy vlasy. Přesné transformy jsou v `lettering03.json`; živé aktuální bubliny se touto nabídkou nemění.

Pro budoucí výslovný výběr tohoto náhledu: zapnout pouze P5W1-Spike03-whole-background-proposal02, P5W1-current-Daniel14-nurse14-contact04, P5W1-current-Petra03-bottle03 a P5W1-original-foreground-table-preserved02. Vypnout původní P5W1-foglar-P3W5-02 a P5W1-nurse14-proposal; staré lokální01 a zachované osoby02 ponechat vypnuté. Použít posouzené čtyři transformy bublin/TTF z lettering03.json a synchronizovat živá metadata/vybranou poctivou lokální referenci. Toto není schválení neviděných variant nebo výrobního tisku.

Náhled: `exports/P5W1-current-Daniel14-cast-2026-12-01-03/P5W1-current-Daniel14-cast-proposal03.png`. Podklady: `00_draft/storyplot/P5W1-current-Daniel14-cast-2026-12-01-03/`, zejména creation03.json, placements03.json, lettering03.json, composition-assembly03.json, visual-review03.json, lineage-append03.json a verification-final03.json.
