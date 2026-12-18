from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
R=Path.cwd();T='P8W2-leg-proportions-whole-correction-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
j=json.loads((P/'index.json').read_text());q=j['calls'][0]
q['status']='successful-native-internal-QA-Petra-refinement-needed'
q['qa']='Daniel longer knee-to-ankle axes/seated lower-body reading succeeds qualitatively. Petra head/torso changes modestly, but pelvis-to-knee folded leg reading changes insufficiently in side-by-side review. Keep whole native as actual parent; second whole-Petra correction needed before final author preview. No author rejection or approval inferred. All 5 actual inputs/usage remain recorded once.'
write(A/'creation01.json',q)
im=Image.new('RGB',(1296,1214),'white');d=ImageDraw.Draw(im);f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',20);b='#215fa4'
d.text((18,10),'NEW WHOLE PETRA GUIDE ONLY. KEEP DANIEL FROM CURRENT TARGET.',font=f,fill='black')
d.text((18,40),'Higher kneeling pelvis, adult thighs AND folded calves, coherent torso.',font=f,fill='black')
def line(points,color=b,w=6):d.line(points,fill=color,width=w)
def dot(x,y):d.ellipse((x-8,y-8,x+8,y+8),outline=b,width=3)
d.ellipse((307,326,472,510),outline=b,width=5)
line([(383,510),(322,638),(250,753),(204,833)])
line([(270,552),(431,557)])
for path in [[(270,553),(200,753),(444,800)],[(430,559),(503,741),(482,921)],[(180,849),(368,1122),(71,1015),(27,1092)],[(244,841),(430,1088),(141,980),(106,1051)]]:line(path)
for x,y in [(180,849),(244,841),(368,1122),(430,1088),(71,1015),(141,980)]:dot(x,y)
# Torso/pelvis envelope: shirt and short skirt cover whole connected body.
d.polygon([(266,558),(338,531),(435,563),(354,726),(270,814),(186,859),(146,818),(200,691)],outline=b,width=3)
d.polygon([(145,805),(273,798),(325,928),(173,956),(110,898)],outline=b,width=3)
o='#bd7024';d.polygon([(440,801),(514,816),(573,892),(491,947),(425,883)],outline=o,width=4);d.arc((397,799,466,877),60,285,fill=o,width=4)
line([(572,891),(636,959),(663,1090)],'#259aaa',4)
d.ellipse((439,1054,916,1173),outline='black',width=4);d.arc((440,1054,915,1200),0,180,fill='black',width=4)
d.text((20,1174),'Knees on floor, shins fold back to own shoes. No extra limbs. No text in final.',font=f,fill='black')
g=C/'LOCAL-new-whole-Petra-higher-kneel-adult-thighs-and-shins-guide02.png';im.save(g)
write(A/'reference-preparation02.json',dict(operation='New original whole-Petra pose/connected torso-pelvis-thigh-shin construction, not final artwork; no source pixel modifications',model_calls=0,guide=dict(path=str(g.relative_to(R)),sha256=sha(g),size=list(im.size)),not_calibrated_anatomy=True))
lead=(P/'01-whole-connected-adult-leg-proportion-correction.txt').read_text().split('\n\n')[0]
prompt=lead+'''

Použití precise-object-edit. Oprav ještě CELÝ PETŘIN KLEK v tomto tichém P8W2, nikoli novou scénu. Vstupy:1 skutečná CELÁ právě opravená scéna — edit target; Danielovy nově DELŠÍ holeně, sed a proporce zachovat. 2 skutečné původní tent_ink — POUZE primární pero. 3 vlastní CELÍ Daniel/Petra/Spike se STEJNÝMI vlastními hlavami — pouze vlastní identity/obyčejná tělesnost, ne stojící póza; Spike a Adéla se NEKRESLÍ. 4 vlastní CELÁ zdravotnice15 a její STEJNÁ hlava původní i přesně zrcadlená — pouze její vlastní identita/normální nos/nízký drdol. 5 NOVÝ celkový geometrický návod JEN PRO PETRU — anatomicky souvislý trup/pánev/dospělá stehna/složené holeně/obě vlastní paže/jug a proud. Žádné popisky/barvy/tyčky z návodu do finálního obrázku. Všichni tři viditelní lidé přesně18letí dospělí s hladkými mladými vlastními tvářemi a obyčejnými postavami.

PRIORITA PETRA: Na1 klečí příliš sedlá na patách s krátkou dolní polovinou pod velkou hlavou. Přestav CELÝ její propojený klečící trup/pánev/nohy, ne samostatné protažení lýtek. Nově má pánev ZŘETELNĚ VÝŠ NAD OPŘENÝMI KOLENY, stehna normální dospělé délky vedou od kyčlí ŠIKMO DOPŘEDU DOLŮ ke kolenům na podlaze, lýtka stejně věrohodné délky se skládají od kolen DOZADU k vlastním kotníkům/botám. Není sedlá přímo na patách. Dvě kolena/dvě vlastní holeně/dvě boty, propojené vlastní kyčle a opory. Celý předkloněný hrudník/břicho/pánev a hlava se spolu přirozeně posunou výše, aby se udržel normální trup místo zkráceného pasu. Hlava včetně vlasů přiměřeně menší vůči celé figuře, vlastní obličej zachovat, ne miniaturní tvář uvnitř starých velkých vlasů. Orientačně při1296x1214 návodu5 hlava od y330do510/pánev kolem y840/kolena kolem y1100 a složené boty dozadu vlevo kolem y1020; jde o konstrukční orientaci, ne slepé souřadnice nebo digitální deformaci. Petra stále vpředu VLEVO klečí a předklání se k témuž džbánu/lavoru. Čitelný dospělý poměr celé hlavy/trupu/obou složených nohou.

Vlastní světlé vlny/nízký culík/tvář z3, světlá vyhrnutá dvoukapsová košile/šátek/opasek/KRÁTKÁ TMAVÁ ÁČKOVÁ SUKNĚ s přirozeným skladem kleku/zakrytá pánev, skutečně holá kolena/lýtka. Žádné prodloužení sukně/kalhoty/odhalené prádlo. Dvě celé vlastní HOLÉ ruce stále drží JEDEN světlý zaoblený džbán v téže akci: jedna za UCHO, druhá podpírá DNO/TĚLO; jejich ramena/lokty/předloktí přizpůsob nové celé figuře. JEDEN nepřerušený proud dopadá UVNITŘ JEDNOHO velkého lavoru na PODLAZE, malé kruhy/několik tenkých stop páry. Voda nikomu neteče na boty/kůži/podlahu. Dívá se na vodu/zavřená ústa. Rozdílné části jejího těla nevkládej přes sebe; jedna jednotná souvislá kresba.

OSTATNÍ ZACHOVAT Z1: Daniel sedí vpravo na stejném dřevěném sedátku se správně prodlouženými holeněmi, normální stehenní projekcí a oběma zavázanými plátěnými botami na SUCHÉ PODLAZE ZA lavorem; nic z něj znovu neudělej krátkonohého. Vlastní hranaté brýle/volnější vlny/měkký obyčejný holý trup/tmavé plně ZAPNUTÉ neprůhledné potrhané kraťasy/opasek. Pravá obrazověVLEVO paže přes hrudník/dlaň pod levým klíčkem, LEVÁ obrazověVPRAVO dlaň opírá sedátko, přesně dvě vlastní paže. Široká SUCHÁ nekrvavá anatomickyPRAVÁ mapa odřenin rameno/paže/předloktí/bok od dolních žeber k pasu/zevní stehno/koleno/holeň, opačná strana zdravá. Zdravotnice15 dále ZA Petrou v hloubce, stejná vyvážená hlava/uniforma/kříž/opasek, dvě celé vlastní RUKAVICE drží jednu MALOU mělkou dezinfekční mističku a namáčejí bílý gázový tampon, oči dolů; nikoho se nedotýká. Její částečné překrytí novou celou Petrou je přirozené.

Stejný jediný levý stolek/kufřík/kříž/DVĚ lahvičky/látka, žádný džbán nebo lavor navíc na stole. Stejné zadní truhly/ručníky/tyče/plátno/JEDNA horní pravá petrolejka. Stejný původní levý vstup NYNÍ ZCELA ZAVŘENÝ; Spike čeká VENKU na lavičce a není vidět. Žádné lehátko, vnitřní lavice, další pacient nebo nové dveře. Stejná osa a téměř čtvercová kamera; fyzické opory sdílejí jednu podlahovou perspektivu. Drobný posun celého lavoru/džbánu kvůli kontaktním rukám je možný, ale zůstane jediný proud do jediného lavoru. Zdravotnice se nesmí změnit v Petru ani se jejich ruce spojit.

Celá scéna jako JEDNA souvislá nová kresba, nikdy vložka hlavy/nohou nebo pixelová deformace. Úsporné původní tent_ink2: proměnlivá přerušovaná kontura/hrubší ŘÍDCE seskupené šrafy/několik černých akcentů/velké bílé plochy, žádné fotografické mikromodelování/hustá gravírovaná síť/AI lesk. ČERNÁ NA BÍLÉM, žádný žlutý papír. ŽÁDNÉ BUBLINY/OVÁLY/OCÁSKY/PÍSMENA/POPISKY/RÁM! Poměr1296:1214, pokud možno skutečný nativ2048x1920 bez upscalu.
'''
pp=P/'02-whole-Petra-higher-kneel-retain-corrected-Daniel.txt';pp.write_text(prompt)
refs=[(C/'P8W2-whole-leg-proportions-corrected-native01.png','Actual whole correction01 edit target; keep corrected Daniel leg proportions'),(R/'04_objects/tent/ink/tent_ink.png','Actual original PRIMARY PEN only'),(R/'cache/codex/P7W1-vs-tent-ink-study-2026-12-10/current-Daniel-Petra-Spike-whole-and-SAME-heads-native-board.png','OWN whole D/P proportions/identity/SAME heads; Spike and Adela NOT depicted'),(R/'cache/codex/P8W1-new-tent-preparation-and-waist-check-2026-12-12/LOCAL-own-nurse15-WHOLE-original-head-and-SAME-RIGHT-head-board.png','OWN nurse15 whole/original SAME head and exact RIGHT mirror'),(g,'New whole-Petra higher-kneel connected geometry only; no identity or final contours')]
call=dict(attempt=2,stage='whole-Petra-higher-kneel-retain-corrected-Daniel',status='prepared-not-counted',prompt=str(pp.relative_to(R)),submitted_prompt_sha256=hashlib.sha256(prompt.rstrip().encode()).hexdigest(),direct_inputs=[dict(path=str(p.relative_to(R)),actual_path=str(p),sha256=sha(p),native_size=list(Image.open(p).size),role=role) for p,role in refs]);j['calls'].append(call);write(P/'index.json',j)
print('Retained actual first creation and its counted usage; prepared targeted whole-Petra refinement02, five actual inputs.')
