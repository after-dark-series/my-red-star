Vygeneruj vybraná okna P6W1 až P6W8 vložená v 02_pages/page6.xml.
Každému požadavku přilož obrazové reference z scene/object@source v jejich pořadí.
Před generováním zvol podle zamýšleného viditelného obsahu cíl a uprav generation@output:
jeden samostatný objekt do 04_objects/<subject>/<style>/<asset-id>.png,
víceobjektovou scénu do 03_composition/<style>/<spread>/PnWn.png podle ID vybraného okna.
Nerozhoduj jen podle počtu scene/object nebo referenčních obrázků.
PNG uprav na přesné geometry/size. Samostatný objekt generuj na plochém zeleném
pozadí podle prompts/background.md, pak přes make background ověř průhlednost
a teprve čistý PNG ulož do 04_objects/ a zaregistruj v katalogu.
Nativní cestu řídí yaml-to-image, API cestu yaml-to-image-with-openai;
make openai sám cílovou kategorii nevolí ani neodstraňuje pozadí.
Pro integraci použij render/layer přímo v 02_pages/page6.xml,
s atributem window pro příslušné okno. Pořadí elementů je pořadí kreslení. Atributy, ořezy a pořadí ověř přes make render.
Kameru a biomechaniku zapisuj podle docs/xml-attributes.md.
Kompozice může zůstat verzovaná a aktivní neomezeně dlouho; její pozdější rozklad
do 04_objects/ je samostatný úkol pro composition-to-objects.
Dokonči popsaný workflow a změny nech ke kontrole v Gitu.
Commit a push dělej pouze na uživatelův pokyn.

Kapitoly jsou v 01_chapters/chapterN.md a celý text stránky je ve story
v 02_pages/pageN.xml. Agent do téhož XML připravuje windows/window;
make openai čte vybrané hotové okno. Nevytvářej samostatné MD ani XML oken.
Klíče záběrů mají formát P<page>W<window>, například P6W3.
OPENAI_PAGE=6 a OPENAI_WINDOW=3 vyberou vložené P6W3 v 02_pages/page6.xml.
Čísla stránek jsou globální: obrazové výstupy první stránky mají složku 001, další dvojstrany
002_003, 004_005, 006_007 atd. XML se vybírá pouze podle stránky a okna.
