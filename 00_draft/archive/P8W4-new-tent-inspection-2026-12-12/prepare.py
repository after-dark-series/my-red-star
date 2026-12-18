from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,io
from render import xml
from orchestrator.composition import render_preview
R=Path.cwd();T='P8W4-new-tent-inspection-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
for p in (A,C,P):p.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
paths=list((R/'02_pages').glob('*.xml'))+list((R/'04_objects').glob('*/*.yaml'))+list((R/'04_objects').glob('*/lineage.xml'))+[R/'layout.xml']
write(A/'baseline.json',dict(author_request='Schvaluji, dal',scope='After exact approved P8W3, next actual P8W4 original inspection/dark-shorts scene with white briefs fully worn, same own adults/new tent/original separate reply. Preview only.',controlled={str(p.relative_to(R)):sha(p) for p in paths if p.is_file()}))
page=R/'02_pages/page8.xml';raw=page.read_bytes();doc=xml.parse(raw);w=doc.find("windows/window[@id='P8W4']")
assert [n.findtext('text') for n in w.findall('generation/bubbles/bubble')]==['To vypadá ošklivě.']
letters=[n for n in doc.findall('render/layer') if n.get('window')=='P8W4' and n.get('disabled')!='true' and ('nurse-bubble' in n.get('key',''))]
assert len(letters)==2
write(A/'original-lettering.json',dict(semantic_bubbles=[xml.serialize(n) for n in w.findall('generation/bubbles/bubble')],layers=[xml.serialize(n) for n in letters]))
Image.open(io.BytesIO(render_preview(R,page,raw))).crop((66,1635,856,2380)).save(C/'P8W4-before.png')
# New original construction for three whole adults and both glove/shorts contacts.
im=Image.new('RGB',(1296,1214),'white');d=ImageDraw.Draw(im);f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',18)
d.text((18,10),'NEW WHOLE-POSE GEOMETRY ONLY. FINAL: NO LETTERING / FRAME.',font=f,fill='black')
d.rectangle((305,215,790,365),outline='lightgray',width=2);d.text((325,255),'Quiet area for original separate reply',font=f,fill='gray')
def line(points,color,width=5):d.line(points,fill=color,width=width)
g='#248248';d.ellipse((936,94,1090,270),outline=g,width=5)
line([(1010,272),(1000,380),(990,530),(995,666)],g)
line([(901,348),(1120,352)],g)
for path in [[(902,350),(865,510),(1050,377)],[(1117,354),(1155,573),(1138,742)],[(960,673),(927,925),(917,1160),(970,1190)],[(1034,673),(1072,925),(1082,1159),(1157,1190)]]:line(path,g)
d.polygon([(933,652),(1063,657),(1071,742),(1011,769),(941,744)],outline=g,width=3)
d.text((856,47),'Daniel now stands / BOTH bare feet floor',font=f,fill=g)
# Dark outer shorts lower; white briefs remain entirely in place above them.
o='#bd7024';d.polygon([(891,774),(1108,785),(1118,888),(1010,875),(1006,895),(887,879)],outline=o,width=4)
d.text((830,825),'OUTER SHORTS ONLY',font=f,fill=o)
# Own nurse15 seated on the sole original low stool, now vacated by Daniel.
n='#795093';d.ellipse((423,432,563,590),outline=n,width=5)
line([(490,590),(492,675),(502,762),(492,830)],n)
line([(400,627),(592,632)],n)
for path in [[(405,632),(619,735),(895,784)],[(591,634),(790,750),(1020,785)],[(450,835),(422,961),(443,1161),(500,1190)],[(517,836),(601,963),(633,1162),(698,1190)]]:line(path,n)
d.polygon([(380,845),(629,845),(658,874),(363,874)],outline='gray',width=3)
line([(389,875),(366,1150)],'gray',3);line([(629,875),(668,1150)],'gray',3)
d.text((360,388),'Nurse15 sits / two gloves hold OUTER dark waistband',font=f,fill=n)
# Petra stands deeper LEFT, own two empty hands loosely together.
b='#215fa4';d.ellipse((110,134,242,291),outline=b,width=4)
line([(176,292),(187,408),(190,530),(194,632)],b)
line([(101,344),(264,348)],b)
for path in [[(102,346),(74,527),(175,625)],[(264,349),(292,526),(211,626)],[(158,638),(142,909),(123,1131),(181,1172)],[(223,638),(250,910),(260,1128),(316,1165)]]:line(path,b,4)
d.polygon([(131,581),(252,582),(290,748),(112,752)],outline=b,width=3)
d.text((15,95),'Petra behind / short A-line skirt / empty hands',font=f,fill=b)
d.ellipse((-150,1125,95,1190),outline='gray',width=3);d.arc((-150,1125,95,1227),0,180,fill='gray',width=3)
d.text((18,1187),'Same closed tent / one stool / basin edge / no cot. These are schematic suggestions only.',font=f,fill='black')
guide=C/'LOCAL-new-P8W4-three-whole-adults-outer-shorts-contact-guide.png';im.save(guide)
room=R/'04_objects/tent/foglar/tent-P9W1-empty-environment-canon-native01.png';board=Image.new('RGB',(2832,1214),'white');board.paste(Image.open(room),(0,0));board.paste(im,(1536,0));bp=C/'LOCAL-current-empty-room-LEFT-new-inspection-guide-RIGHT-board.png';board.save(bp)
write(A/'reference-preparation.json',dict(operation='LOCAL newly drawn three-whole-person inspection/outer-cloth contact guide and lossless original empty-room/guide board; zero MODEL, not final scene artwork',guide=dict(path=str(guide.relative_to(R)),sha256=sha(guide),size=list(im.size)),board=dict(path=str(bp.relative_to(R)),sha256=sha(bp),size=list(board.size),sources=[dict(path=str(p.relative_to(R)),sha256=sha(p),placement=xy) for p,xy in [(room,[0,0]),(guide,[1536,0])]])))
lead=(R/'prompts/P8W3-new-tent-shoe-and-apology-2026-12-12/01-original-apology-shoe-contact-new-tent-own-wavy-hair.txt').read_text().split('\n\n')[0]
prompt=lead+'''

Použití: illustration-story. Nové P8W4 po schváleném sundávání bot v2: klidná běžná prohlídka suchých povrchových odřenin v táborové ošetřovně. TŘI vlastní přesně18letí dospělí. Daniel nyní stojí bosý; bílé neprůhledné slipy má plně oblečené v pase, zdravotnice sedí a dvěma rukavicemi přidržuje POUZE poškozené TMAVÉ VNĚJŠÍ KRAŤASY stažené na horní stehna, aby viděla zevní poraněný bok/stehno. Petra přihlíží. Není to mytí, operace nebo pózování; není vidět žádná intimní anatomie a bílé slipy se nestahují. Původní jedinou repliku „To vypadá ošklivě.“ přidá editor samostatně, proto v nativní kresbě NESMÍ BÝT ŽÁDNÉ BUBLINY/OVÁLY/OCÁSKY/PÍSMENA/POPISKY/RÁM! ČERNÁ PEROKRESBA NA ČISTÉM BÍLÉM; jediný původní teplý papír přidá stránka.

PĚT VSTUPŮ:1 skutečný originální tent_ink — PRIMÁRNÍ RUKOPIS PERA, nikdy jeho cizí lidé/starý nábytek. 2 přesné AKTIVNÍ AUTOREM SCHVÁLENÉ P8W3 — návaznost vlastních tváří/VELKÝCH NEPRAVIDELNÝCH Danielových VLN/oblečení/měkké tělesnosti/pravých odřenin/nového stanu a sedátka, ne předchozí sundávání bot. 3 vlastní současné CELÉ Daniel/Petra/Spike se STEJNÝMI vlastními hlavami — pouze vlastní identity/obyčejná tělesnost a dospělé proporce; Spike/Adéla se NEKRESLÍ. 4 VLEVO vlastní schválená CELÁ zdravotnice15/VPRAVO vlastní původní STEJNÁ hlava a nativně přesně zrcadlená STEJNÁ hlava DOPRAVA — pouze vlastní tvář/normální nos/pěšinka/nízký drdol a celé vyvážené tělo, nikdy hlavová vložka nebo jiná zdravotnice14/16. 5 VLEVO současný PRÁZDNÝ nový stan / VPRAVO NOVÝ abstraktní plán tří celých postav a dvou rukavic na VNĚJŠÍCH tmavých kraťasech, jen místnost a orientační konstrukce, ne text/barvy/finální kontury nebo slepě kopírované kloubové úhly. Hladké mladé vlastní tváře a obyčejné měkké postavy, bez svalů a karikatury.

KAMERA: středně blízký mírně šikmý pozorovaný záběr, téměř čtvercový1296:1214, stejná strana osy a půdorys nového stanu. Daniel stojí VPRAVO, zdravotnice sedí na PŮVODNÍM JEDINÉM dřevěném sedátku vlevo před ním, Petra stojí ZA sestrou vlevo v hloubce. Daniel právě ze sedátka vstal a sestra si na ně sedla; nevytvářej druhou židli nebo lehátko. Celé viditelné figury/připojené ruce/kraťasy a opory na jedné podlaze. Klidnější horní střední oblast plátna pro PŮVODNÍ samostatnou bublinu, žádný obrys bubliny do obrázku. Orientační volné místo na plátně je v5 označené světle šedě a ve výsledku se nekreslí. Hlavy nesrovnávat do jedné řady: stojící D/P výš, sedící sestra níž, stále přirozeně malé hlavy vůči celým dospělým tělům.

DANIEL: vlastní větší nepravidelné volné tmavé vlny/volná ofina jako2 a vlastní STEJNÁ hlava na3, černé hranaté brýle/vlastní rysy, měkký obyčejný holý trup bez sixpacku. Větší černé vlasové hmoty s řídkými širšími bílými průřezy, ne těsné opakované malé spirálky nebo Spikeovy kudrlinky. Klidně trochu nejistý soustředěný pohled DOLŮ k rukavicím, zavřená ústa, žádný předchozí povýšený úsměv. Celá normální pánev/stehna/kolena/dostatečně dlouhá lýtka/kotníky a obě bosá chodidla na SUCHÉ PODLAZE, váha lehce víc na zdravé levé noze. Přesně dvě vlastní paže: poraněná PRAVÁ obrazověVLEVO nadále přirozeně ohnutá nahoru přes hrudník s pravou dlaní pod levým klíčkem jako2, bok pod ní přístupný; zdravá LEVÁ obrazověVPRAVO nyní uvolněně podél vlastního boku/zevní levé strany stehna. Levá ruka nic nestahuje/nezvedá a nesahá na intimní místo, nepotřebuje novou oporu ani druhý nábytek. Široké SUCHÉ nekrvavé anatomickyPRAVÉ odřeniny na rameni/paži/předloktí/boku od dolních žeber k pasu/zevním stehně/koleni/holeni, opačná strana zdravá, žádná krev/nový obvaz nebo rány mezi stehny.

BÍLÉ neprůhledné běžné SLIPY zůstávají přesně PL NĚ V PASE, kryjí celou pánev a rozkrok; jednoduchá látka bez modelování intimních detailů. Tmavé potrhané VNĚJŠÍ KRAŤASY/opasek už otevřené a stažené níž kolem HORNÍCH STEHEN, nejdou pod kolena a nejsou svlečené na podlaze. Jasně rozliš bílé plně oblečené slipy NAD tmavým vnějším oděvem. Obě vlastní bosé nohy a dvě odložené plátěné boty u sedátka vzadu u pravého okraje, nikoli bota současně na chodidle. Žádné jiné oděvy/sukně Danielovi.

ZDRAVOTNICE15 SEDÍ: vlastní světlá uniforma/kříž/opasek, přirozená vyvážená CELÁ hlava/krk/ramena/hrudník a celé sedící tělo z4, vlastní hladká boční pěšinka/kompaktní nízký drdol/vlastní brows/eyes/čelist/brada a jemně přirozeně konvexní NE orlí karikaturní nos. Dívá se DOPRAVA DOLŮ na odřený zevní PRAVÝ bok/stehno a mluví věcně s mírně pootevřenými vlastními ústy. Dvě celé vlastní paže a DVĚ nasazené RUKAVICE: každá drží JINOU boční část PASU POUZE těch TMAVÝCH VNĚJŠÍCH KRAŤASŮ už stažených na horní stehna. Čitelný pravý/levý rukavicový úchop dvou různých okrajů jediné látky; žádné tři ruce/jedna ruka skrz druhou/uchopení bílých slipů nebo kůže mezi nohama. Celé paže/lokty/předloktí normálního dosahu, ne dlouhé tyče bez loktů. Nyní nemá v ruce mističku/tampon ani nástroj. Její uniforma dál kryje její vlastní pánev, přirozená kolena/lýtka/plátěné boty u sedátka, ne dětské nožky nebo obří hlava.

PETRA STOJÍ ZA NÍ VLEVO: vlastní světlé vlny/nízký culík/vlastní tvář z3, světlá vyhrnutá dvoukapsová košile/šátek/opasek/KRÁTKÁ TMAVÁ ÁČKOVÁ SUKNĚ/holá dolní stehna-kolena-lýtka/vlastní zavázané plátěnky. Žádné prodloužení sukně nebo kraťasy na těle. Dospělý souvislý hrudník/břicho/pánev a normálně dlouhé vlastní nohy. Obě celé HOLÉ ruce volně spolu před vlastním pasem, PRÁZDNÉ — nedrží botu/džbán/ručník/oděv a nikoho se nedotýká. Pohled na poraněný bok/ruce sestry, tichý mírně vážný výraz/zavřená ústa. Nikdo nepózuje divákovi.

STEJNÝ NOVÝ STAN: jediný původní levý vstup ZAVŘENÝ, Spike stále VENKU na zavedené lavičce a není vidět. Stejné vázané dřevěné tyče/plátno/zadní truhly s ručníky/JEDNA horní pravá petrolejka (může být částečně oříznutá). Jeden původní přípravný stolek dál vlevo s kufříkem/dvěma lahvičkami/látkou, může být mimo výřez; žádný nový mycí pult. Jeden původní lavor s připravenou vodou na podlaze vlevo může být částečně oříznutý, nikoho noha není ve vodě. Sestra odložila malou dezinfekční mističku/gázu na původní stolek mimo tento bližší výřez. JEDINÝ původní dřevěný sedák teď používá sestra. Žádné lehátko/postel/vnitřní lavice/další židle/dveře nebo nové místnosti. Nábytek neprestavuj podle starých scén, promítni stejné ukotvení do této kamery.

JEDNA souvislá kresba tří celých dospělých/šesti vlastních rukou/obou vnějších oděvních kontaktů/stanu, žádné headpaste/oddělené části těl/pixelové opravy nebo deformace. Úsporný původní tent_ink1: nepravidelně přerušovaná proměnlivá kontura/hrubší ŘÍDCE seskupené směrové šrafy/několik výrazných černých akcentů/velké bílé plochy. Bez fotografického mikromodelování/husté gravírované sítě/šedé malby/AI lesku nebo anatomické učebnicové pózy. ČERNÁ NA BÍLÉM, žádný žlutý papír. ŽÁDNÉ BUBLINY/OVÁLY/OCÁSKY/TEXT/RÁM! Poměr1296:1214, pokud možno skutečný nativ2048x1920, bez upscalu.
'''
prompt=prompt.replace('PL NĚ','PLNĚ');pp=P/'01-original-inspection-dark-outer-shorts-white-briefs-new-tent.txt';pp.write_text(prompt)
refs=[(R/'04_objects/tent/ink/tent_ink.png','Actual original PRIMARY PEN only'),(R/'03_composition/foglar/008_009/P8W3-shoe-apology-new-tent-own-wavy-hair-native01.png','Exact ACTIVE P8W3 continuity/own loose waves/corrected proportions/new no-cot room'),(R/'cache/codex/P7W1-vs-tent-ink-study-2026-12-10/current-Daniel-Petra-Spike-whole-and-SAME-heads-native-board.png','OWN whole D/P body/identity/SAME heads; Spike and Adela NOT depicted'),(R/'cache/codex/P8W1-new-tent-preparation-and-waist-check-2026-12-12/LOCAL-own-nurse15-WHOLE-original-head-and-SAME-RIGHT-head-board.png','OWN nurse15 whole/original SAME head and exact RIGHT mirror; no14/16'),(bp,'LEFT actual empty current tent / RIGHT new three-whole-person outer-cloth contact guide only')]
call=dict(attempt=1,stage='original-inspection-dark-outer-shorts-white-briefs-new-tent',status='prepared-not-counted',prompt=str(pp.relative_to(R)),submitted_prompt_sha256=hashlib.sha256(prompt.rstrip().encode()).hexdigest(),direct_inputs=[dict(path=str(p.relative_to(R)),actual_path=str(p),sha256=sha(p),native_size=list(Image.open(p).size),role=role) for p,role in refs])
write(P/'index.json',dict(task=T,mode='built-in image_gen',author_request='Schvaluji, dal',intent='Next original P8W4 injury inspection: white briefs fully worn, outer dark shorts lowered at upper thighs by nurse two gloves; original separate reply, same own adults/new no-cot tent/original pen. Preview only.',calls=[call],actual_calls=0,actual_direct_image_uses=0,activation=False,visible_members=['daniel','petra','nurse','tent'],offstage_members=['spike'],spoken_turns=1))
print('Prepared next actual P8W4 / 5 direct inputs, original single reply recorded, new room/contact guide0MODEL. No live changes.')
