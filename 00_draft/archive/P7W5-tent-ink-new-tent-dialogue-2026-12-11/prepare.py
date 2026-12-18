from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import hashlib,json
from render import xml
from orchestrator.composition import render_preview
import io
R=Path.cwd();T='P7W5-tent-ink-new-tent-dialogue-2026-12-11'
A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
for d in (A,C,P):d.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
controlled=list((R/'02_pages').glob('*.xml'))+list((R/'04_objects').glob('*/*.yaml'))+list((R/'04_objects').glob('*/lineage.xml'))+[R/'layout.xml']
write(A/'baseline.json',dict(controlled={str(p.relative_to(R)):sha(p) for p in controlled if p.is_file()},author_request='Tohle použij do P7W4 a pojďme na P7W5. Bez bubliny, ta ma byt v samostatne vrstve',baseline_after_P7W4_activation=True))
page=R/'02_pages/page7.xml';doc=xml.read(page)
letters=[n for n in doc.findall('render/layer') if n.get('window')=='P7W5' and n.get('disabled')!='true' and n.get('group')=='lettering']
write(A/'original-lettering.json',dict(layers=[xml.serialize(n) for n in letters],spoken=[dict(speaker=n.get('speaker'),text=n.findtext('text')) for n in doc.findall("windows/window[@id='P7W5']/generation/bubbles/bubble")]))
raw=render_preview(R,page,page.read_bytes());Image.open(io.BytesIO(raw)).crop((68,1635,1680,2380)).save(C/'P7W5-before.png')
# New original geometry only. No old P7W5 actor or scene pixels are an input.
guide=Image.new('RGB',(1800,813),'white');d=ImageDraw.Draw(guide);font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',21)
d.text((20,5),'NEW WIDE NEXT-SCENE GEOMETRY ONLY. NO ELLIPSES/WORDS IN FINAL ART.',fill='black',font=font)
d.line([(30,110),(380,80),(410,730),(0,810)],fill='gray',width=3)
d.text((22,45),'One actual LEFT entrance. Spike deeper at OUTSIDE bench.',fill='black',font=font)
d.line([(25,590),(350,590),(360,645),(35,650)],fill='gray',width=3)
d.rectangle((70,560,170,585),outline='orange',width=4)
def actor(color,head,torso,arms,legs,label,where):
 d.ellipse(head,outline=color,width=5);d.line(torso,fill=color,width=5)
 for points in arms+legs:d.line(points,fill=color,width=5)
 d.text(where,label,fill=color,font=font)
actor('brown',(150,130,220,220),[(190,220),(210,495)], [[(170,280),(145,390),(170,485)],[(215,280),(250,390),(235,485)]], [[(210,495),(175,590),(175,710)],[(210,495),(265,590),(280,700)]], 'SPIKE back-left / free hands / looks inward',(15,745))
actor('blue',(615,180,725,300),[(670,300),(665,535)], [[(625,340),(590,430),(680,425)],[(710,340),(750,425),(720,490)]], [[(640,610),(625,700),(610,790)],[(700,610),(720,710),(740,790)]], 'PETRA front-left / speaks RIGHT / bare hands',(425,745))
d.polygon([(625,500),(710,500),(745,615),(600,615)],outline='blue',width=4)
actor('purple',(1030,165,1140,295),[(1085,295),(1090,585)], [[(1040,335),(990,435),(940,390)],[(1125,335),(1175,430),(1240,425)]], [[(1055,640),(1045,780)],[(1130,640),(1140,780)]], 'NURSE15 LEFT / two low gloved hands',(840,720))
actor('green',(1500,240,1620,365),[(1560,365),(1560,610)], [[(1510,390),(1475,495),(1600,490)],[(1615,390),(1640,480),(1500,480)]], [[(1560,610),(1450,680),(1470,810)],[(1560,610),(1660,675),(1740,810)]], 'DANIEL seated / own low crossed arms',(1340,745))
d.rectangle((1460,610,1650,645),outline='gray',width=3)
d.polygon([(430,525),(825,505),(950,650),(465,813)],outline='black',width=3)
d.ellipse((535,505,690,555),outline='black',width=3)
d.text((460,625),'ONE prep table / basin below hands',(0,0,0),font=font)
d.text((1050,665),'quiet lower foreground, keep faces/hands ABOVE',(90,90,90),font=font)
g=C/'LOCAL-new-wide-P7W5-depth-and-gesture-guide01.png';guide.save(g)
cast=R/'cache/codex/P7W1-vs-tent-ink-study-2026-12-10/current-Daniel-Petra-Spike-whole-and-SAME-heads-native-board.png'
room=R/'04_objects/tent/foglar/tent-P9W1-empty-environment-canon-native01.png'
board=Image.new('RGB',(3336,1837),'white');board.paste(Image.open(cast),(0,0));board.paste(Image.open(room),(1536,0));board.paste(guide,(1536,1024))
b=C/'LOCAL-own-cast-LEFT-room-TOPRIGHT-wide-guide-BOTTOMRIGHT-board01.png';board.save(b)
write(A/'reference-preparation.json',dict(operation='LOCAL newly drawn abstract depth/gesture guide and lossless native three-panel board; no resampling; zero MODEL',guide=dict(path=str(g.relative_to(R)),sha256=sha(g),size=list(guide.size)),board=dict(path=str(b.relative_to(R)),sha256=sha(b),size=list(board.size),sources=[dict(path=str(p.relative_to(R)),sha256=sha(p),placement=xy) for p,xy in [(cast,[0,0]),(room,[1536,0]),(g,[1536,1024])]])))
lead=(R/'prompts/P7W4-tent-ink-new-tent-return-call-2026-12-11/01-original-return-call-new-tent.txt').read_text().split('\n\n')[0]
prompt=lead+'''

Použití: illustration-story. P7W5, JEDEN PANORAMATICKÝ OBRAZ 2,214:1, velká šířka jako geometrický plán vpravo dole na obrázku5. Kresli POUZE SCÉNU BEZ JAKÉKOLI BUBLINY: žádné prázdné bílé ovály, žádné ocásky, žádná písmena, texty, rámy nebo popisky. Veškerý lettering je samostatná pozdější editovatelná vrstva; nepatří do této kresby.

ROLE PĚTI VSTUPŮ: obrázek1 je přesný AUTOREM SCHVÁLENÝ AKTIVNÍ P7W4, pouze bezprostřední návaznost děje/stavu/oděvů. Obrázek2 je skutečný originál tent_ink, PRIMÁRNÍ RUKOPIS PERA, nikdy jeho staré tváře nebo nábytek. Obrázek3 je vlastní schválená CELÁ zdravotnice15 a obrázek4 přesně TÁŽ její vlastní hlava15, jediná autorita její podoby, nikoli nová stojící póza. Obrázek5: VLEVO vlastní současné celé postavy Daniel/Petra/Spike a jejich STEJNÉ hlavy (Adélu nepoužívej), VPRAVO NAHOŘE současný prázdný kánon stanu, VPRAVO DOLE úplně nový abstraktní plán šířky/hloubek/gest, pouze geometrie. Žádné pixely starého P7W5 ani stará produkční lehátka. Daniel, Petra, Spike a zdravotnice jsou všichni přesně18letí dospělí; hladké mladé tváře a běžné mladé postavy.

DALŠÍ OKAMŽIK: Petra se vrátila od skutečného LEVÉHO vchodu k původnímu přípravnému stolku vlevo od středu. Vlastní světlé vlny/nízký culík/tvář z obrázku5, lehce předkloněná obhajoba, tvář DOPRAVA k sestře, přirozeně pootevřená mluvící ústa. Jedna vlastní HOLÁ ruka nízko s otevřenou dlaní doznívajícího vysvětlení, druhá vlastní holá ruka u stehna; žádné rukavice/mytí/ručník. Světlá košile/vyhrnuté rukávy/šátek/opasek, stejná KRÁTKÁ tmavá ÁČKOVÁ SUKNĚ s jedním souvislým lemem a pruhem dolních stehen nad koleny, plátěnky. Oblečení nesmí znovu prodloužit sukni ke kolenům.

Zdravotnice15 stojí vpravo od Petry u TÉHOŽ stolku, obě vlastní rukavice už plně nasazené. Dvě celé propojené vlastní paže/ruce jsou NÍZKO: jedna otevřená dlaň k Petře, druhá volné malé organizační gesto k Danielovi. Nikoho se nedotýká. Hlavu obrací VLEVO k Petře, věcně přísný pohled a viditelně otevřená mluvící ústa, žádný úsměv nebo divadelní hněv. PŘESNÁ vlastní podoba15 z obrázků3/4: tmavá hladká boční pěšinka, kompaktní NÍZKÝ drdol u šíje, stejné obočí/oči/čelist/brada a přirozený mírně konvexní nenadsazený nos. Nekopíruj Petřiny vlny/culík ani karikaturní zahnutý nos. Stejná světlá uniforma/vyhrnuté rukávy/kříž/opasek.

Daniel zůstává vsedě v PRAVÉ třetině na TÉMŽ NÍZKÉM sedátku, hlava přirozeně NÍŽ než stojící ženy, žádné lehátko. Vlastní hranaté černé brýle/volnější vlnité vlasy/měkký obyčejný holý trup; žádné břišní svaly navíc. Vlastní dvě předloktí si nízko zlehka založil: zdravá LEVÁ podpírá poraněnou PRAVOU u lokte, přesně dvě ruce/paže. Pohled VLEVO k Petře/sestře, drobné sebeuspokojení v koutku a zdrženlivě pootevřené mluvící rty, ne široký úsměv. Stejné plně zapnuté tmavé poškozené neprůhledné kraťasy/pásek/boty. Zachovej ŠIROKOU suchou odřeninu anatomicky PRAVÉHO boku od dolních žeber po pas, pravého ramene/paže/předloktí/zevního stehna/kolene/holeně; v tomto předním tříčtvrtečním pohledu PRAVÁ STRANA = OBRAZOVĚ VLEVO. Opačná strana zdravá. Žádná krev nebo nové obvazy.

Spike je menší V HLOUBCE U LEVÉHO skutečného vchodu: právě odložil jedinou svlečenou prázdnou poškozenou bílou košili na již zavedenou VENKOVNÍ lavičku bezprostředně vpravo od vchodu podél vnější čelní stěny. Lavička je pouze částečně zahlédnutá PŘES OTVOR a zůstává VENKU, žádná nová vnitřní lavice. Spike obě vlastní prázdné ruce volně dole, tělo natočené ke vchodu, vlastní hlava zpět k rozhovoru. Vlastní tmavé kudrny/strniště/velké káro/světlé kraťasy/boty, neutrální klidné ramena/lokty, žádná námaha nebo optimistický pózovaný výjev.

ŠIROKÁ KAMERA dále od skupiny, stejná strana osy a mělký šikmý pozorovaný pohled; místnost se jen šíře ukáže, nezmění půdorys. Lidé mají různé hloubky/výšky a přirozeně se překrývají, ne čtyři katalogové postavy v řadě, žádný pohled na čtenáře. Vlevo hlubší menší Spike, před ním Petra, sestra vpravo od ní, sedící Daniel ještě vpravo. Klidnější horní pás plátna; tváře a nízká gesta rukou čitelné ve středním pásu a NAD klidněji kresleným pravým dolním popředím. Jeden levý vchod/tábor venku/stanové šikminy/hrubě vázané tyče/JEDNA pravá horní petrolejka/původní zadní truhly s ručníky/JEDEN nízký sedák/JEDEN původní přípravný stolek s TÍMTÉŽ lavorem/kufříkem/lahvičkami/látkou. Nepřidávej pult/lavor/dveře/okno/lampu/lehátko.

Úsporné původní tent_ink jako schválené P7W4: nepravidelně přerušovaná proměnlivá kontura, hrubší nestejnoměrně ŘÍDCE seskupené šrafy, několik černých akcentů, VELKÉ BÍLÉ PLOCHY kůže/košil/plátna. Vlasy mají bílé průřezy, odřeniny několik hrubších seskupených stop. Ne fotografické mikromodelování, žádné husté mikrošrafy, lesklé vlasy nebo vyhlazené komiksové kontury. ČERNÝ INKOUST NA BÍLÉM; bez žlutého papíru, ten přidá až jedna vrstva stránky. BEZ BUBLIN/OVÁLŮ/OCÁSKŮ/TEXTU/RÁMU! Celá panoramatická scéna 2,214:1, ideálně skutečný nativ3168x1440 bez upscalu; žádný čtverec.
'''
p=P/'01-wide-dialogue-scene-no-balloons.txt';p.write_text(prompt)
inputs=[(R/'03_composition/foglar/004_005/P7W4-return-call-new-tent-native02.png','Exact ACTIVE author-approved P7W4 previous-moment continuity only'),(R/'04_objects/tent/ink/tent_ink.png','Actual original PRIMARY PEN only'),(R/'04_objects/nurse/foglar/nurse-current-shared-ink-new-canon-proposal-native15.png','OWN approved nurse15 WHOLE identity, not standing pose'),(R/'04_objects/nurse/foglar/nurse-shared-ink-author-approved-head-native15.png','Exact SAME own approved nurse15 head/nose/hair'),(b,'LEFT own current DPS whole/SAME heads; TOPRIGHT current empty tent; BOTTOMRIGHT new wide next-scene depth/gesture guide')]
call=dict(attempt=1,status='prepared-not-counted',prompt=str(p.relative_to(R)),submitted_prompt_sha256=hashlib.sha256(prompt.rstrip('\n').encode()).hexdigest(),direct_inputs=[dict(path=str(p.relative_to(R)),actual_path=str(p),sha256=sha(p),native_size=list(Image.open(p).size),role=role) for p,role in inputs])
write(P/'index.json',dict(task=T,mode='built-in image_gen',intent='Next wide P7W5 same tent_ink/current tent/own nurse15 and current cast. Artwork contains no drawn balloons/text. Original three spoken turns separate editable lettering.',calls=[call],actual_calls=0,actual_direct_image_uses=0,LOCAL_geometry_and_board_model_calls=0,activation=False))
print('Prepared five direct files, native guide/board0MODEL, original six lettering layers saved, live baseline after P7W4 activation/registration.')
