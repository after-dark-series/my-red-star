from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,io
from render import xml
from orchestrator.composition import render_preview
R=Path.cwd();T='P8W3-new-tent-shoe-and-apology-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
for p in (A,C,P):p.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
paths=list((R/'02_pages').glob('*.xml'))+list((R/'04_objects').glob('*/*.yaml'))+list((R/'04_objects').glob('*/lineage.xml'))+[R/'layout.xml']
write(A/'baseline.json',dict(author_request='Dal',scope='Next actual P8W3 original shoe/apology scene, current no-cot tent/own identities/original pen; retain two original separate replies. Preview only.',controlled={str(p.relative_to(R)):sha(p) for p in paths if p.is_file()}))
page=R/'02_pages/page8.xml';raw=page.read_bytes();doc=xml.parse(raw);w=doc.find("windows/window[@id='P8W3']")
assert [n.findtext('text') for n in w.findall('generation/bubbles/bubble')]==['Mimochodem, nejsem si jistý, že jsem slyšel omluvu.','Dobrá, dobrá, omlouvám se']
write(A/'original-lettering.json',dict(semantic_bubbles=[xml.serialize(n) for n in w.findall('generation/bubbles/bubble')],layers=[xml.serialize(n) for n in doc.findall('render/layer') if n.get('window')=='P8W3' and n.get('disabled')!='true' and n.get('group')=='lettering']))
Image.open(io.BytesIO(render_preview(R,page,raw))).crop((892,855,1682,1600)).save(C/'P8W3-before.png')
# New original camera/contact guide. This is not final artwork or a body patch.
im=Image.new('RGB',(1296,1214),'white');d=ImageDraw.Draw(im);f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',19)
d.text((18,10),'NEW GEOMETRY ONLY. FINAL: NO TEXT / NO BUBBLES / NO FRAME.',font=f,fill='black')
d.rectangle((280,30,980,240),outline='lightgray',width=2);d.text((300,70),'Keep this upper area quiet for ORIGINAL separate lettering.',font=f,fill='gray')
d.rectangle((348,265,845,418),outline='lightgray',width=2)
def line(points,color,width=6):d.line(points,fill=color,width=width)
def dot(q,color):x,y=q;d.ellipse((x-8,y-8,x+8,y+8),outline=color,width=3)
g='#248248';d.ellipse((1010,222,1170,393),outline=g,width=5)
line([(1090,394),(1080,472),(1090,614),(1090,714)],g)
line([(975,428),(1190,440)],g);line([(1020,714),(1140,721)],g)
for path in [[(979,431),(947,591),(1110,459)],[(1190,444),(1231,625),(1240,797)],[(1023,716),(950,785),(830,1050)],[(1133,723),(1160,821),(1151,1118),(1243,1164)]]:line(path,g)
for q in [(1023,716),(950,785),(830,1050),(1133,723),(1160,821),(1151,1118)]:dot(q,g)
d.polygon([(959,782),(1263,788),(1282,822),(945,816)],outline='gray',width=4)
line([(967,820),(932,1120)],'gray',4);line([(1260,823),(1280,1120)],'gray',4)
d.text((985,165),'D seated / long adult shins',font=f,fill=g)
# Right shoe half off: two Petra hands touch ONLY heel and outer fore-sole.
o='#bd7024';d.polygon([(804,1037),(837,1062),(750,1130),(695,1117),(720,1083)],outline=o,width=4)
d.text((705,975),'RIGHT shoe: loosened / heel free / toes still inside',font=f,fill=o)
b='#215fa4';d.ellipse((448,451,628,647),outline=b,width=5)
line([(531,648),(501,753),(436,840),(370,927)],b);line([(441,692),(599,702)],b)
for path in [[(440,692),(549,909),(812,1050)],[(600,703),(660,884),(720,1101)],[(341,935),(573,1146),(207,1055),(165,1114)],[(393,926),(632,1119),(275,1031),(232,1085)]]:line(path,b)
for q in [(341,935),(573,1146),(207,1055),(393,926),(632,1119),(275,1031)]:dot(q,b)
d.polygon([(317,876),(435,878),(504,1007),(338,1035),(280,982)],outline=b,width=3)
d.ellipse((10,1080,310,1162),outline='gray',width=3);d.arc((10,1080,310,1205),0,180,fill='gray',width=3)
d.text((18,380),'Petra kneels, normal whole torso / folded thighs and shins.',font=f,fill=b)
d.text((18,408),'Two BARE hands: heel + outside fore-sole. NOT scraped shin.',font=f,fill=b)
d.text((18,1180),'Same low seat / floor basin edge. Nurse OFF-FRAME, Spike OUTSIDE. No cot.',font=f,fill='black')
guide=C/'LOCAL-new-P8W3-whole-seated-shoe-contact-guide.png';im.save(guide)
room=R/'04_objects/tent/foglar/tent-P9W1-empty-environment-canon-native01.png';board=Image.new('RGB',(2832,1214),'white');board.paste(Image.open(room),(0,0));board.paste(im,(1536,0));bp=C/'LOCAL-current-empty-room-LEFT-new-shoe-guide-RIGHT-board.png';board.save(bp)
write(A/'reference-preparation.json',dict(operation='LOCAL newly drawn whole-figure/shoe-contact/camera guide and lossless original empty-room/guide board; zero MODEL, not final scene artwork',guide=dict(path=str(guide.relative_to(R)),sha256=sha(guide),size=list(im.size)),board=dict(path=str(bp.relative_to(R)),sha256=sha(bp),size=list(board.size),sources=[dict(path=str(p.relative_to(R)),sha256=sha(p),placement=xy) for p,xy in [(room,[0,0]),(guide,[1536,0])]])))
lead='Kresli fotograficky věrohodného člověka přímo podle rukopisu `tent_ink.png`, jemnou, nepravidelnou a místy přerušenou konturou. Objem vytvářej hrubšími, nestejnoměrně seskupenými šrafami a několika výraznými černými stíny, s velkými bílými plochami a minimem drobných detailů. Zachovej přirozené asymetrie, proměnlivý přítlak a drobná zaváhání pera.'
prompt=lead+'''

Použití: illustration-story. NOVÉ P8W3 po právě schválené přípravě vody v2. Jedna souvislá kresba dvou vlastních dospělých — Petra sundává Danielovi PRAVOU botu a on si lehce povýšeně říká o omluvu. Rám a dvě PŮVODNÍ REPLIKY se skládají ZVLÁŠŤ v editoru, proto v nativní kresbě NESMÍ BÝT ŽÁDNÉ BUBLINY/OVÁLY/OCÁSKY/PÍSMENA/POPISKY/RÁM! ČERNÁ PEROKRESBA NA ČISTÉM BÍLÉM; jediný původní teplý papír přidá stránka.

PĚT VSTUPŮ:1 skutečný originální tent_ink — PRIMÁRNÍ RUKOPIS PERA, nikdy cizí identita nebo starý nábytek. 2 přesné AKTIVNÍ AUTOREM SCHVÁLENÉ P8W2 — návaznost nového stanu/oblečení/měkké tělesnosti/pravých odřenin/dospělých delších holení a dobrého Petřina trupu, NE jeho předchozí nalévání ani přehnaně drobné pravidelné Danielovy kudrny. 3 vlastní současné CELÉ Daniel/Petra/Spike se STEJNÝMI vlastními hlavami, jen identita/obyčejná tělesnost; Spike a Adéla se NEKRESLÍ. 4 přímo vlastní AUTOREM SCHVÁLENÁ STEJNÁ Danielova hlava z3 — hlavní jeho tvář/hranaté brýle/obrys vlasů a VĚTŠÍ NEPRAVIDELNÉ VOLNÉ VLNY. Nelepit tuto hlavu jako vložku. 5 VLEVO skutečný současný PRÁZDNÝ nový stan / VPRAVO NOVÝ abstraktní plán celých postav a dvou rukou u jedné boty — pouze místnost a orientační konstrukce, ne identita, barvy, texty nebo slepě kopírované kloubové úhly. DVA viditelní lidé jsou přesně18letí dospělí s hladkými mladými vlastními tvářemi a obyčejnými postavami.

KAMERA: bližší lehce šikmý pozorovaný záběr téže strany osy, téměř čtvercový1296:1214. Daniel vpravo SEDÍ na TÉMŽ jednoduchém dřevěném sedátku jako2; nestojí a za ním není lehátko. Petra klečí vlevo vpředu u jeho pravé boty. Nahoře vlevo/uprostřed nech klidné bílou řídce šrafovanou plátěnou stěnu pro DVĚ původní samostatné bubliny; jejich přibližné prostory jsou v5 jen konstrukční značky a v konečné kresbě se NEKRESLÍ. Danielova CELÁ hlava vpravo, orientačně temeno kolem y220/brada kolem y395 při1296x1214; Petřina celá hlava níž vlevo, orientačně y450–650. Obě hlavy/ruce/kontaktní bota i opěrné chodidlo se musí vejít bez useknutí. Nesnaž se místo ušetřit dětsky krátkými holeněmi. Orientační proporční plán není důvod k mechanickému natažení těla.

DANIEL: vlastní měkčí obyčejná postava/holý trup bez svalových destiček, hranaté černé brýle/vlastní rysy z4. KRÁTKÉ ROZCUCHANÉ VĚTŠÍ NEPRAVIDELNÉ VLNY a volná ofina jako4, několik souvislých černých vlasových hmot s řídkými širšími bílými průřezy; nikoli souměrné řady drobných spirálek, kadeřnické kudrlinky, lesklé mikrovlasy nebo Spikeovy těsné opakované kroužky. Celá hlava/krk/ramena/hrudník a tělo vznikají souvisle. Klidný lehce POBAVENĚ POVÝŠENÝ výraz s jedním nepatrně zvednutým koutkem, mírně zvednutá brada, oči dolů na Petru; žádný široký úsměv, zuby, bolest nebo katalogové pózování. Ústa lehce pootevřená při jeho větě, ale žádný text v obrázku. Stejné TMAVÉ ZAPNUTÉ neprůhledné potrhané kraťasy/opasek; nic dalšího nesvléká a prádlo není vidět.

Pořád má přesně DVĚ vlastní paže: poraněná PRAVÁ obrazověVLEVO přirozeně pokrčená nahoru přes hrudník s pravou dlaní pod levým klíčkem jako2; zdravá LEVÁ obrazověVPRAVO podpírá jeho váhu na sedátku. Dospělá souvislá pánev/obě stehna/kolena/dostatečně dlouhá lýtka/kotníky, stejné měkké objemy z3 a opravené2. Zdravá LEVÁ noha obrazověVPRAVO je už BOSÁ a celou podrážkou opřená o SUCHOU PODLAHU, nese jen přirozenou oporu sedícího; jeho levá svlečená plátěná bota leží na podlaze u zadní pravé nohy sedátka mimo průchod. Žádné druhé levé chodidlo nebo bota současně na levé noze. Poraněná PRAVÁ noha obrazověVLEVO je jen NÍZKO přizvednutá směrem k Petře, přirozeně ohnutá v koleni, nikoli vysoko ve vzduchu nebo rovná natažená tyč. Celá pravá holeň navazuje na vlastní pravé koleno a kotník, žádné zmenšené dětské chodidlo. Stejná široká suchá nekrvavá PRAVÁ mapa odřenin rameno/paže/předloktí/bok od dolních žeber k pasu/zevní stehno/koleno/holeň, opačná strana zdravá, žádná krev nebo nové obvazy.

PETRA: vlastní tvář/světlé vlny/nízký culík z3, světlá vyhrnutá dvoukapsová košile/šátek/opasek/KRÁTKÁ TMAVÁ ÁČKOVÁ SUKNĚ, přirozené záhyby kleku/zakrytá pánev/holá kolena a lýtka/vlastní plátěnky. Dospělý souvislý hrudník/břicho/pánev a dostatečně dlouhá složená stehna i lýtka, ne velká hlava na zkráceném trupu a drobných kolínkách. Klečí pevně na podlaze vlevo u jeho PRAVÉ BOTY, mírně se předklání, oči DOLŮ NA BOTU. Lehce rozladěný soustředěný výraz, ústa pootevřená při krátké odpovědi, bez bubliny. Obě její HOLÉ ruce drží POUZE TUTO JEDNU PRAVOU BOTU: jedna patní část, druhá vnější přední bok u podrážky. Netlačí na odřenou holeň/koleno, neobjímá kotník navíc, žádná třetí ruka. Tkaničky POVOLENÉ; bota právě SJÍŽDÍ z paty, odhalená pata už volná a prsty jsou ještě částečně v přední části téže boty. Přirozená stejná osa bota–chodidlo–kotník a jemný tah obou rukou, ne odtržené chodidlo nebo ruka skrz botu. Přesně dvě vlastní boty Petry na jejích složených nohách, jedna Danielova levá bota odložená a jedna jeho pravá stahovaná; žádná hromada dalších bot.

ZDRAVOTNICE je MIMO TENTO BLIŽŠÍ ZÁBĚR vlevo u přípravného místa; nekresli třetí osobu/ženské ruce v kontaktu s botou. Spike stále VENKU na zavedené lavičce za ZAVŘENÝM původním vstupem, v obrázku není. Stejný nový stan: vázané dřevěné tyče/plátno, zadní truhly s ručníky se mohou částečně vejít do pozadí, jedna původní horní pravá petrolejka může být oříznutá. Jeden původní levý pracovní stolek/kufřík/dvě lahvičky jsou dál vlevo mimo tento bližší výřez, nepřidávej druhý stolek. JEDINÝ lavor s již připravenou vodou stojí na podlaze v levém popředí, může být částečně oříznutý, nikomu nepřekrývá klíčový kontakt boty. Džbán už Petra nedrží, je odložený mimo výřez. Žádné nové lehátko/postel/vnitřní lavice/další dveře/mycí místo nebo změna půdorysu. Celé postavy/překryvy/sedátko/obě chodidla a lavor sdílejí jednu věrohodnou podlahovou perspektivu.

Celá SPOJENÁ SCÉNA včetně obou figur, VŠECH ČTYŘ vlastních rukou, kontaktní boty a odkryté paty vznikne jako jedna souvislá kresba; žádné headpaste/oddělené části těl/pixelové opravy nebo deformace. Úsporný původní tent_ink1: proměnlivá přerušovaná kontura/hrubší ŘÍDCE seskupené směrové šrafy/několik výrazných černých akcentů/velké bílé plochy, přirozená asymetrie a zaváhání pera. Bez husté gravírované sítě/fotografického mikromodelování/AI hladkého lesku/šedé malby. ČERNÁ NA BÍLÉM bez žlutého papíru; ŽÁDNÉ BUBLINY/OVÁLY/OCÁSKY/SLOVA/POPISKY/RÁM. Poměr1296:1214, pokud možno skutečný nativ2048x1920 bez upscalu.
'''
pp=P/'01-original-apology-shoe-contact-new-tent-own-wavy-hair.txt';pp.write_text(prompt)
refs=[(R/'04_objects/tent/ink/tent_ink.png','Actual original PRIMARY PEN only'),(R/'03_composition/foglar/008_009/P8W2-whole-leg-proportions-corrected-native02.png','Exact ACTIVE P8W2 continuity/corrected proportions/current room; previous action and fine curl drift NOT copied'),(R/'cache/codex/P7W1-vs-tent-ink-study-2026-12-10/current-Daniel-Petra-Spike-whole-and-SAME-heads-native-board.png','OWN whole D/P body/identity/SAME heads; Spike and Adela NOT depicted'),(R/'04_objects/daniel/foglar/daniel-shared-photo-tent-ink-author-approved-head-native01.png','Direct OWN approved SAME Daniel head/hair authority: larger irregular loose waves, not headpaste'),(bp,'LEFT actual empty current tent / RIGHT new whole-person/shoe-contact/camera guide only')]
call=dict(attempt=1,stage='original-apology-shoe-contact-new-tent-own-wavy-hair',status='prepared-not-counted',prompt=str(pp.relative_to(R)),submitted_prompt_sha256=hashlib.sha256(prompt.rstrip().encode()).hexdigest(),direct_inputs=[dict(path=str(p.relative_to(R)),actual_path=str(p),sha256=sha(p),native_size=list(Image.open(p).size),role=role) for p,role in refs])
write(P/'index.json',dict(task=T,mode='built-in image_gen',author_request='Dal',intent='Next original P8W3 shoe/apology scene, two original separate replies; own identities/corrected proportions/new no-cot tent/economical original pen, own Daniel large irregular wavy hair. Preview only.',calls=[call],actual_calls=0,actual_direct_image_uses=0,activation=False,visible_members=['daniel','petra','tent'],offstage_members=['nurse','spike'],spoken_turns=2))
print('Prepared next actual P8W3 / 5 direct inputs, original two replies recorded, new room/contact guide0MODEL. No live page/source changes.')
