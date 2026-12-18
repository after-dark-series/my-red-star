from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
R=Path.cwd();T='P8W1-new-tent-preparation-and-waist-check-2026-12-12';A=R/'00_draft/archive'/T;C=R/'cache/codex'/T;P=R/'prompts'/T
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
j=json.loads((P/'index.json').read_text());q=j['calls'][1];n=C/'P8W1-preparation-original-ink-native02.png'
q.update(status='successful-ink-internal-QA-wrist-strip-not-fixed',source_file='/Users/landrisek/.codex/generated_images/01a242a6-e24b-7e90-bb8d-6817ddbd0149/exec-88fd1f18-ca0e-4ee1-9e61-9b00be21ed18.png',native_output=str(n.relative_to(R)),native_sha256=sha(n),native_size=list(Image.open(n).size),mode=Image.open(n).mode,native_pixel_alpha_operations=0,qa='Original economical pen/dark wardrobe/right injury map/three actions retained qualitatively, but erroneous waistband-to-wrist strip persists. Retained actual internalQA parent, not final or author-rejected. Next whole-scene edit changes Daniel own RIGHT forearm upward across upper chest to clear the lateral waist completely and separates gloved fingertips at actual side seam.')
write(A/'creation02.json',q)
guide=Image.new('RGB',(1844,853),'white');d=ImageDraw.Draw(guide);f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',22)
d.text((20,12),'NEW WHOLE-PAIR CONTACT GEOMETRY ONLY. NO LABELS IN FINAL.',font=f,fill='black')
d.ellipse((1110,180,1265,350),outline='purple',width=5);d.line([(1180,350),(1070,590)],fill='purple',width=5)
d.line([(1130,360),(1040,480),(1060,570)],fill='purple',width=5)
d.line([(1200,380),(1230,535),(1400,654)],fill='purple',width=5);d.ellipse((1385,644,1415,665),outline='purple',width=4)
d.ellipse((1450,210,1610,390),outline='green',width=5);d.line([(1530,390),(1510,660)],fill='green',width=5)
# Patient RIGHT upperarm is near/imageLEFT; forearm turns UP across chest.
d.line([(1410,400),(1365,535),(1510,450)],fill='red',width=8);d.ellipse((1492,435,1524,462),outline='red',width=5)
d.line([(1620,410),(1690,590),(1715,760)],fill='green',width=5);d.ellipse((1700,745,1740,770),outline='green',width=4)
d.line([(1390,655),(1500,650),(1630,670)],fill='orange',width=5);d.rectangle((1410,750,1745,790),outline='gray',width=4)
d.line([(1480,750),(1410,820)],fill='green',width=5);d.line([(1580,750),(1720,830)],fill='green',width=5)
d.text((1280,80),'RIGHT arm bent UP, own palm on upper chest; wrist far ABOVE belt.',font=f,fill='red')
d.text((1060,690),'NURSE fingertips ON normal outer SIDE hem, no pulling strip.',font=f,fill='purple')
d.text((1430,800),'LEFT palm braces SAME low stool.',font=f,fill='green')
g=C/'LOCAL-new-Daniel-RIGHT-arm-UP-whole-pair-clear-waist-guide03.png';guide.save(g)
write(A/'contact-guide03.json',dict(operation='LOCAL newly drawn whole-pair abstract guide; zero model/no old scene pixels',path=str(g.relative_to(R)),sha256=sha(g),size=list(guide.size),purpose='Lift patient own RIGHT forearm to upper chest so lateral waist contact cannot attach to hanging wrist. Keep own LEFT palm on original stool.'))
lead=(P/'02-contact-refined-original-tent-ink.txt').read_text().split('\n\n')[0]
prompt=lead+'''

Použití: illustration-story. OPRAV CELÝ KONTAKT DANIEL–ZDRAVOTNICE v panoramatické scéně1. Obrázek1 je EDIT TARGET, jinak zachovej právě jeho úsporný inkoust/stejnou scénu. Obrázek2 skutečný původní tent_ink je PERO pouze. Obrázek3 vlastní CELÉ Daniel/Petra/Spike se STEJNÝMI hlavami je vlastní identita/tělesnost, ne stojící póza. Obrázek4 vlastní CELÁ zdravotnice15/VPRAVO STEJNÁ hlava a STEJNÁ hlava zrcadlená DOPRAVA je výhradně její vlastní identita/tělesné proporce, ne hlava k lepení. Obrázek5 je ZCELA NOVÝ abstraktní plán CELÉ DVOJICE, jen geometrie opravených vlastních paží a kontaktu. Všichni čtyři jsou přesně18letí dospělí. BEZ BUBLIN/OVÁLŮ/OCÁSKŮ/TEXTU/RÁMU, černá na bílém, bez žlutého papíru.

NEZACHOVÁVEJ starou visící Danielovu PRAVOU paži z1: změň JEDNU celou vlastní PRAVOU paži na přirozeně pokrčenou před HRUDNÍKEM. Je to paže na OBRAZOVÉ LEVÉ straně jeho těla, vychází z odřeného pravého ramene. Vlastní horní paže jde od ramene níž k lokti u dolních žeber; vlastní předloktí se pak obrací ŠIKMO NAHORU a doprava v obraze před horní trup, vlastní pravá dlaň se volně opře na HORNÍ HRUDNÍK pod levým klíčkem. Přibližně podle červeného celého rameno–loket–předloktí–dlaň řetězce v5. Žádné sevřené pěsti, nezvedej ruku k obličeji. Celé pravé zápěstí a dlaň tak jsou VYSOKO NAD PASEM, nikoli u lemu kraťasů nebo na stehně. Staré visící pravé předloktí/ruku ZCELA ODSTRAŇ, nenakresli třetí paži. Jeho zdravá LEVÁ paže obrazověVPRAVO a vlastní levá dlaň dál podepírají tělo na TÉMŽ nízkém sedátku. Přesně dvě vlastní paže/dvě vlastní ruce. Měkký obyčejný holý trup, žádné svalové destičky, hranaté brýle/vlastní volnější vlny/stejný pohled k Petře.

Tím se ÚPLNĚ UVOLNÍ pravý boční pas pacienta. Odstraň chybný černý kroužek/manžetu kolem starého zápěstí a VEŠKERÝ VYTAŽENÝ pásek/pruh/smyčku látky mezi pasem a starým zápěstím. Nakresli obyčejný přirozeně zapnutý souvislý horní lem tmavých neprůhledných kraťasů s běžným zapnutým opaskem. NIC se nevytahuje, nestahuje dolů, nerozepíná ani nesvléká a žádná nová část těla se neodkrývá. Žádná pouta, obvaz nebo kožený proužek na paži/ruce.

Zdravotnice má OBĚ vlastní rukavice. Pracovní ruka zůstane součástí TÉŽ celkové paže od vlastního ramene přes loket; jemně přiloží POUZE dva prsty PŘÍMO NA LÁTKU BOČNÍHO švu u horního okraje kraťasů na pacientově anatomickyPRAVÉM boku (obrazověVLEVO), těsně u odřeniny. Kontakt u skutečného BOKU přibližněx1390–1410,y650 při nativu1844x853, ne u předního středu oděvu, ne na zápěstí/paži a ne na vymyšleném vytaženém cípu. Zde žádná pacientova ruka nepřekáží, je nahoře na hrudníku. Kontroluje rozsah suché odřeniny u oděvu, nic nečistí/neodhaluje. Druhá celá vlastní rukavice přirozeně u jejího pasu. Její vlastní15 přirozený mírně konvexní NE karikaturní nos/boční pěšinka/kompaktní nízký drdol/čelist/brada, vyvážená menší hlava/krk/ramena/hrudník a předklon od kyčlí. Mluvící ústa a pohled DOPRAVA DOLŮ k místu kontroly.

Obě postavy překresli jako jednu souvislou anatomicky koherentní interakci včetně celých připojených ramen, paží, rukou, pasu a kraťasů. Žádná izolovaná ruka nebo hlava/pixelová vložka, žádné zbytky staré visící paže. Zachovej široké suché nepravidelné PRAVÉ odřeniny na rameni/paži/předloktí/boku od dolních žeber k pasu/stehnu/koleni/holeni, anatomickyPRAVÁ=obrazověVLEVO; opačná strana zdravá, žádná krev. Kraťasy zůstávají tmavé, opasek plně zapnutý, stejné boty a TÝŽ nízký sedák, žádné lehátko.

Petra VLEVO dál otevírá JEDNU dezinfekční lahvičku dvěma vlastníma HOLÝMA rukama, druhá lahvička na TÉMŽ stolku; vlastní světlé vlny/nízký culík/vyhrnutá košile/šátek/přirozeně delší trup/krátká tmavá A-line sukně/krátký lem/pruh stehen. Spike dál menší v hloubce u jediného levého vstupu lehce přivírá TENTÝŽ původní závěs, dvě vlastní ruce drží dva různé sklady, uvolněná ramena/velké káro/světlé kraťasy/strniště. Venkovní lavička/odložená košile venku. Stejná kamera a stejný jediný levý přední stolek/lavor/kufřík/kříž/látka/zbývající lahvička/zadní truhly s ručníky/vázané tyče/JEDNA horní pravá petrolejka. Nic jiného nepřidávej ani nepřemisťuj.

Úsporné původní tent_ink: jemná nepravidelně přerušovaná kontura, hrubší nestejnoměrně ŘÍDCE seskupené šrafy, jen několik černých akcentů a VELKÉ BÍLÉ PLOCHY. Ne fotorealistické mikromodelování, vyhlazené komiksové kontury nebo hustá rytina. ŽÁDNÉ BUBLINY/TEXT/RÁM; celé panoráma1844:853, ideálně skutečný nativ3168x1464, bez upscalu.
'''
p=P/'03-own-RIGHT-arm-up-clear-lateral-waist-contact.txt';p.write_text(prompt)
inputs=[(n,'Whole ink02 EDIT target; replace entire patient RIGHT arm pose and wrong cloth-to-wrist contact'),(R/'04_objects/tent/ink/tent_ink.png','Actual original pen only'),(R/'cache/codex/P7W1-vs-tent-ink-study-2026-12-10/current-Daniel-Petra-Spike-whole-and-SAME-heads-native-board.png','OWN DPS whole/SAME heads identity/body only'),(C/'LOCAL-own-nurse15-WHOLE-original-head-and-SAME-RIGHT-head-board.png','OWN nurse15 whole/SAME original and exact RIGHT mirror head'),(g,'NEW original whole-pair contact geometry: patient RIGHT forearm UP to chest/LEFT palm same stool, nurse fingertips actual outer SIDE seam')]
call=dict(attempt=3,stage='whole-pair-pose-contact-correction',status='prepared-not-counted',prompt=str(p.relative_to(R)),submitted_prompt_sha256=hashlib.sha256(prompt.rstrip('\n').encode()).hexdigest(),direct_inputs=[dict(path=str(p.relative_to(R)),actual_path=str(p),sha256=sha(p),native_size=list(Image.open(p).size),role=role) for p,role in inputs]);j['calls'].append(call);j['actual_calls']=2;j['actual_direct_image_uses']=10;write(P/'index.json',j)
print('Ink02 true QA retained; whole-pair arm-UP/contact correction03 prepared, five direct files, guide0MODEL.')
