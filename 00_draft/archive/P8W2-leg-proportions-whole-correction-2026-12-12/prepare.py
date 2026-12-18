from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import hashlib, json

R=Path.cwd(); T='P8W2-leg-proportions-whole-correction-2026-12-12'
A=R/'00_draft/archive'/T; C=R/'cache/codex'/T; P=R/'prompts'/T
for p in (A,C,P): p.mkdir(parents=True,exist_ok=True)
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d: p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
paths=list((R/'02_pages').glob('*.xml'))+list((R/'04_objects').glob('*/*.yaml'))+list((R/'04_objects').glob('*/lineage.xml'))+[R/'layout.xml']
write(A/'baseline.json',dict(author_request='oprav',scope='Correct whole connected Daniel seated and Petra kneeling proportions in unplaced P8W2; preview only, no activation or other panel.',controlled={str(p.relative_to(R)):sha(p) for p in paths if p.exists()}))

# Newly drawn abstract whole-pose guide, never final artwork or a pixel repair.
# Long calf axes and folded thighs/shins are made explicit instead of reusing
# the earlier compressed schematic. Coordinates are composition suggestions.
im=Image.new('RGB',(1296,1214),'white'); d=ImageDraw.Draw(im)
f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',19)
def line(points,color,width=6): d.line(points,fill=color,width=width)
def joint(xy,color,r=8):
 x,y=xy;d.ellipse((x-r,y-r,x+r,y+r),outline=color,width=3)
d.text((20,12),'NEW WHOLE-POSE GEOMETRY ONLY. NOT AN IDENTITY OR STYLE SOURCE.',font=f,fill='black')
# Seated Daniel: adult normal torso, knees project forward, long shins drop.
g='#248248'; d.ellipse((916,133,1069,301),outline=g,width=5)
line([(992,301),(1000,350),(1003,490),(1015,643)],g)
line([(913,363),(1092,366)],g);line([(950,654),(1070,663)],g)
for path in [[(916,364),(886,527),(1043,393)],[(1091,368),(1179,550),(1210,734)],[(963,663),(801,817),(810,1085),(855,1131)],[(1063,670),(1092,815),(1083,1088),(1145,1133)]]:
 line(path,g)
for q in [(963,663),(1063,670),(801,817),(1092,815),(810,1085),(1083,1088)]:joint(q,g)
d.polygon([(888,727),(1245,731),(1278,764),(872,760)],outline='gray',width=4)
line([(896,763),(861,1100)],'gray',4);line([(1230,765),(1260,1100)],'gray',4)
d.text((855,70),'Daniel: ordinary adult seated proportions',font=f,fill=g)
d.text((870,103),'KNEES -> ANKLES are long, not stubby.',font=f,fill=g)
# Petra: normal-size foreground head; connected bent torso and two folded legs.
b='#215fa4';d.ellipse((323,441,493,630),outline=b,width=5)
line([(403,632),(373,709),(312,811),(220,908)],b)
line([(304,689),(447,672)],b)
for path in [[(304,690),(264,819),(446,804)],[(447,674),(497,798),(507,921)],[(193,915),(343,1136),(73,1055),(33,1126)],[(247,904),(404,1100),(143,1023),(110,1084)]]:
 line(path,b)
for q in [(193,915),(247,904),(343,1136),(404,1100),(73,1055),(143,1023)]:joint(q,b)
d.text((20,384),'Petra: connected pelvis/thighs/knees/folded shins.',font=f,fill=b)
d.text((20,412),'Normal head/torso; short skirt covers pelvis.',font=f,fill=b)
# Single jug, continuous stream, basin in front; no figure hidden in water.
o='#bd7024';d.polygon([(439,801),(514,816),(573,892),(491,947),(425,883)],outline=o,width=4)
d.arc((397,799,466,877),60,285,fill=o,width=4)
line([(572,891),(636,959),(663,1090)],'#259aaa',4)
d.ellipse((439,1054,916,1173),outline='black',width=4)
d.arc((440,1054,915,1200),0,180,fill='black',width=4)
# Nurse: unchanged smaller standing background figure, two own dish contacts.
n='#795093';d.ellipse((480,43,614,196),outline=n,width=4)
line([(548,196),(553,278),(559,415),(570,650)],n,4)
for path in [[(491,273),(464,362),(574,389)],[(610,274),(644,374),(591,408)],[(539,655),(515,968),(488,1014)],[(593,656),(612,967),(652,1010)]]:line(path,n,4)
d.ellipse((543,391,623,424),outline=n,width=4)
d.text((665,210),'Nurse stays behind; small dish / gauze.',font=f,fill=n)
d.text((20,1180),'Rough placement only. Final keeps original room, own faces/clothes and ordinary soft anatomy.',font=f,fill='black')
guide=C/'LOCAL-new-adult-seated-and-kneeling-whole-pose-guide.png';im.save(guide)
write(A/'reference-preparation.json',dict(operation='LOCAL newly drawn abstract whole-pose guide, no source pixels or model use',model_calls=0,guide=dict(path=str(guide.relative_to(R)),sha256=sha(guide),size=list(im.size)),not_final_artwork=True,not_calibrated_anatomy=True))

lead='Kresli fotograficky věrohodného člověka přímo podle rukopisu `tent_ink.png`, jemnou, nepravidelnou a místy přerušenou konturou. Objem vytvářej hrubšími, nestejnoměrně seskupenými šrafami a několika výraznými černými stíny, s velkými bílými plochami a minimem drobných detailů. Zachovej přirozené asymetrie, proměnlivý přítlak a drobná zaváhání pera.'
prompt=lead+'''

Použití: precise-object-edit / komiksové P8W2. OPRAV PROPORCE CELÝCH DVOU SPOJENÝCH POSTAV v obrázku1. Autor upozornil na nepřirozeně krátké Danielovy nohy a stlačený Petřin klek. Nejde o nové dějové okno ani stylizaci do fotografie. Zachovej tentýž tichý okamžik v ošetřovně, původní téměř čtvercovou kameru a půdorys. Výsledek souvisle překresli perem, nikoli natažením dolní poloviny rastrového obrázku.

PĚT VSTUPŮ A JEJICH ROLE:
1 — přesná celá DOSAVADNÍ NEUMÍSTĚNÁ SCÉNA, edit target pro děj/místnost/oblečení/kontakty. Její krátké nohy a velké hlavy NEJSOU správná anatomická předloha.
2 — skutečný původní tent_ink, PRIMÁRNÍ RUKOPIS PERA; jeho lidé, nábytek, barva papíru a fotografie nejsou náhradní obsah.
3 — vlastní současní CELÍ Daniel/Petra/Spike se STEJNÝMI vlastními hlavami. Pouze vlastní identita a normální poměr hlavy/trupu/končetin; stojící pózy se nepřenášejí. Spike ani Adéla se NEKRESLÍ.
4 — vlastní CELÁ zdravotnice15 a její STEJNÁ hlava vpravo původní/níže přesně zrcadlená. Zachovat vlastní pěšinku/nízký drdol/normální nos a vyvážený poměr celé hlavy/krku/těla, žádná vkládaná hlava.
5 — NOVÝ ABSTRAKTNÍ GEOMETRICKÝ NÁVOD CELÝCH PÓZ. Zeleně Daniel s dospělými delšími holeněmi, modře Petra s rozvinutou délkou obou složených nohou, fialově sestra v hloubce. Jen orientační konstrukce a fyzické kontakty, NE konečné kontury/identita/barvy/text. Nekopíruj jeho popisky a přesné kloubové úhly. Všichni TŘI viditelní lidé jsou přesně18letí dospělí; hladké mladé vlastní tváře, obyčejná měkká těla, nikoli dlouhonozí módní modelové.

DANIEL VPRAVO: rekonstruuj celou sedící postavu včetně pánve/obou stehen/kolen/holení/kotníků a bot. Jeho dosavadní velká horní polovina nesmí stát na krátkých dětských holeních. Přirozená dospělá délka od kolene po kotník má být zřetelně větší než výška vlastní hlavy, orientačně přibližně1,8–2 výšky hlavy v tomto pohledu; ne vzorec pro slepé natažení. Stehna jdou od pánve DOPŘEDU ke kolenům s věrohodným perspektivním zkrácením, holeně od kolen dolů k celé suché podlaze. Vlastní hlavu a trup lze přiměřeně vyvážit jako CELEK a posadit o trochu výše, abychom neřešili místo opětovným zkrácením nohou. Zachovej stejný jednoduchý dřevěný sedák, ale jeho projekci/výšku sezení a oporu chodidel přizpůsob správným rozměrům sedícího dospělého; žádný nový kus nábytku. Obě vlastní plátěné boty zavázané a celou podrážkou na SUCHÉ PODLAZE ZA lavorem; blízký okraj lavoru může částečně zakrýt PRAVOU botu. Žádné chodidlo ve vodě nebo ztracené lýtko. Měkký obyčejný holý trup bez sixpacku, tmavé ZAPNUTÉ neprůhledné potrhané kraťasy/opasek. Dvě celé vlastní paže: anatomická PRAVÁ obrazověVLEVO pokrčená nahoru přes hrudník/vlastní dlaň pod levým klíčkem; LEVÁ obrazověVPRAVO podpírá váhu na sedátku. Vlastní hranaté brýle a volnější vlny, ne Spikeovy pravidelné kudrliny. Uzavřená ústa/pohled dolů vlevo k vodě. Stejná široká suchá nekrvavá PRAVÁ mapa odřenin na rameni/paži/předloktí/boku od dolních žeber k pasu/zevním stehně/koleni/holeni, opačná strana zdravá. Rozsah odřenin zachovat i na prodloužených nohách, nic neobvazovat.

PETRA KLEČÍ VLEVO VPŘEDU: rekonstruuj celou postavu v jednom těle, přirozený hrudník/břicho/pánev a STEHNA běžné dospělé délky od kyčlí k oběma opřeným kolenům; od kolen dozadu věrohodně složená dostatečně dlouhá lýtka k vlastním kotníkům/botám. Kolena jsou na podlaze před pánví a boty složené dozadu, ne krátké pahýly pod velkým trupem. Ukaž přirozené podložení a oba navazující směry nohou, nepřidávej třetí koleno/holeně. Klidně trochu otevři místo doleva nebo přiměřeně srovnej celý poměr hlavy/trupu k nohám, nikdy neprodlužuj pouze rysy nebo holé konce. Vlastní světlé vlny/nízký culík/vlastní tvář; světlá vyhrnutá dvoukapsová košile/šátek/opasek a KRÁTKÁ TMAVÁ ÁČKOVÁ SUKNĚ, přirozené záhyby kleku/zakrytá pánev, skutečně holá kolena/lýtka. Žádné prodloužení sukně/kalhoty/odhalené prádlo. Dvě celé vlastní HOLÉ ruce stále drží JEDEN světlý zaoblený džbán: jedna za UCHO, druhá podpírá DNO/TĚLO. Nakloněný zobáček, JEDEN tenký nepřerušený proud dopadá UVNITŘ JEDNOHO velkého lavoru na PODLAZE, několik kruhů a tenkých stop páry. Voda nikomu neteče na boty, kůži nebo podlahu. Pohled na proud/zavřená ústa.

ZDRAVOTNICE15 ZA PETROU: stejná klidná stojící menší figura v hloubce a vlastní vyvážená hlava/krk/ramena/tělo z4. Stejná světlá uniforma/kříž/opasek. Dvě celé vlastní RUKAVICE: jedna drží JEDNU malou mělkou dezinfekční mističku před vlastním pasem, druhá namáčí BÍLÝ GÁZOVÝ TAMPON do jejího roztoku, oči dolů. Nikoho se právě nedotýká. Žádná další velká mísa nebo třetí ruka. Její nohy smějí být přirozeně zakryté bližší Petrou, nikoli useknuté nebo zakořeněné v lavoru.

STEJNÝ NOVÝ STAN: původní levý vstup NYNÍ ZCELA ZAVŘENÝ, Spike čeká VENKU na zavedené lavičce a není v tomto obrázku vidět. Stejný jediný levý přípravný stolek/kufřík s křížem/DVĚ původní lahvičky/látka; žádný druhý džbán nebo lavor na stole. Stejné zadní truhly/ručníky/vázané tyče/plátno/JEDNA horní pravá petrolejka. Stejný jeden dřevěný sedák. Žádné lehátko, vnitřní lavice, nová okna, nové dveře nebo další pacient. Zachovej osu kamery i rozmístění místnosti; všechny opory a rekvizity musí sdílet jednu podlahovou perspektivu. Při opravě proporcí jsou drobné přirozené posuny celých figur/rekvizit dovolené, ne nové rozmístění stanu.

Výsledkem je JEDNA souvislá dokončená inkoustová kresba všech tří dospělých/šesti vlastních rukou/rekvizit/kontaktů. Žádné lepené hlavy, oddělené části těl nebo digitální deformace. Úsporné původní PERO z2: nepravidelná místy přerušovaná kontura, několik černých akcentů, hrubší ŘÍDCE seskupené šrafy, velké bílé plochy. Bez hladkého fotorealistického mikromodelování/husté gravírované šrafury/šedé malby/AI lesku. Černá na BÍLÉM; bez žlutého papíru, bublin/oválů/ocásků/slov/popisků/rámečku. Poměr1296:1214, pokud možno skutečný nativ2048x1920, bez upscalu.
'''
pp=P/'01-whole-connected-adult-leg-proportion-correction.txt'; pp.write_text(prompt)
refs=[
 ('cache/codex/P8W2-new-tent-silent-water-preparation-2026-12-12/P8W2-silent-water-original-tent-ink-native02.png','Exact prior UNPLACED whole scene/edit target; short legs NOT geometry authority'),
 ('04_objects/tent/ink/tent_ink.png','Actual original PRIMARY PEN only'),
 ('cache/codex/P7W1-vs-tent-ink-study-2026-12-10/current-Daniel-Petra-Spike-whole-and-SAME-heads-native-board.png','OWN whole D/P proportions/identity/SAME heads; Spike and Adela NOT depicted'),
 ('cache/codex/P8W1-new-tent-preparation-and-waist-check-2026-12-12/LOCAL-own-nurse15-WHOLE-original-head-and-SAME-RIGHT-head-board.png','OWN nurse15 whole/original SAME head and exact RIGHT mirror'),
 (str(guide.relative_to(R)),'New original abstract whole-pose geometry only; no identity or final contours')]
call=dict(attempt=1,stage='whole-connected-adult-leg-proportion-correction',status='prepared-not-counted',prompt=str(pp.relative_to(R)),submitted_prompt_sha256=hashlib.sha256(prompt.rstrip().encode()).hexdigest(),direct_inputs=[dict(path=p,actual_path=str(R/p),sha256=sha(R/p),native_size=list(Image.open(R/p).size),role=role) for p,role in refs])
write(P/'index.json',dict(task=T,mode='built-in image_gen',author_request='oprav',intent='Whole connected Daniel/Petra leg-proportion correction, same original wordless scene/current tent/own identities/original pen; proposal only.',calls=[call],actual_calls=0,actual_direct_image_uses=0,activation=False,visible_members=['daniel','petra','nurse','tent'],offstage_members=['spike'],spoken_turns=0))
print('Prepared one whole-scene correction / five actual inputs. New guide is 0MODEL. No live artwork or page changes.')
