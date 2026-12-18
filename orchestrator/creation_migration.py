"""Backfill editable, explicitly derived blueprints; preserve all painted/history data."""
import copy
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from PIL import Image
from render import xml,creation
from render.assets import resolve
from render.edit import render_signature,save_page
from . import planning
from .creation_inputs import policy

TASK='Creation-blueprints-2026-12-17'
OVERRIDES={
'P1W1':'Československé nádraží v létě 1964. Motorový vůz ČSD M262.0 s velkými čelními okny po stranách středních dveří, horní svítilnou, nárazníky a dvěma dvounápravovými podvozky; světlý horní a tmavý dolní bok. Souprava ubíhá doprava po koleji. Nástupiště, sloupy a zavazadla v popředí. Bez páry.',
'P8W5':'Široký záběr v ošetřovně. Petra vlevo mluví se stojící zdravotnicí uprostřed, Spike vzadu u vstupu poslouchá. Daniel vpravo sedí bez košile v tmavých kraťasech a plátěnkách; levá dlaň podpírá pravý loket, pravé předloktí vede za levou paží přes klín a pravá dlaň spočívá na čistém levém stehně. Staré odřeniny pouze vpravo.',
'P10W5':'Klinický detail pasu a nohou Daniela zezadu; hlava a hruď mimo horní výřez. Daniel stojí u lavoru. Zdravotnice vedle něj vsedě ošetřuje původní pravou stranu, její dvě rukavice patří vlastním pažím. Petra je vzdáleně u vstupu. Neprůhledné bílé slipy zachovávají původní zakrytí.',
'P11W4':'Nízký Danielův pohled z lehu přes dvě pokrčené nohy a bosá chodidla na lehátku. Pravá noha vpravo má drobné suché oděrky, levá je čistá. Petra zprava se předklání: pravá bílá rukavice drží jednu pinzetu u oděrky, levá podpírá blízkou přední pravou nohu. Bílá dvoukapsová košile, šátek, tmavá sukně. Danielova hlava, trup a pánev mimo záběr.',
'P11W5':'Nízký Danielův pohled přes pokrčená kolena na bosá chodidla na bílém lehátku. Pravé lýtko má suché oděrky, levé čisté. Petra za lehátkem mírně předkloněná odpovídá: pravá bílá rukavice se opírá o hranu matrace, levá drží pinzetu u pasu. Bílá dvoukapsová košile, šátek a tmavá sukně. Danielova hlava, trup a pánev mimo výřez.',
'P12W2':'Ošetřovna, bližší rozhovor tří dospělých. Daniel v dlouhé rozepnuté kostkované košili půjčené od Spika, pánev zakrytá, krátce gestikuluje a ptá se na zákaz koupání. Petra vlevo v bílé košili, šátku a tmavé sukni, prázdné ruce nízko. Zdravotnice vpravo u stolku s rukavicemi, miskou a pinzetou vysvětluje, že staré oděrky se nesmějí namočit.',
'P12W3':'Stejná ošetřovna. Daniel se dívá dolů na vlastní ruce a zapíná knoflík dlouhé kostkované košile; pánev zakrytá. Zdravotnice s lehce kyselým výrazem ho napomíná. Petra v bílé košili, šátku a tmavé sukni stojí s oběma rukama prázdnýma. Žádné nové zranění; původní pravé suché oděrky a čistá levá strana.',
'P22W5':'Těsný detail tří plných půllitrů na hospodském stole. V každém je celá malá sklenička panáku uvnitř piva; dvě již ponořené, třetí právě spouští Danielova vlastní pravá ruka. Tři oddělené nádoby, čitelná hladina a sklo. Hlavy a ostatní osoby mimo výřez.',
'P23W3':'Daniel vně vpravo zvedá svůj neporušený půllitr bez panáku vlastní pravou rukou k hrudi a jemně si ťuká horními okraji se sedícím A vlevo v kostkované košili. A drží vlastní pravou rukou své pivo s ponořeným celým panákem; druhá ruka nízko. Dva odlišné celé půllitry, kontakt pod obličeji. Dosud žádný úder ani střepy.',
'P23W5':'Detail ostrých hran ulomeného půllitru v popředí. Danielova pravá dlaň drží za ucho nízko u pasu zbytek s celým dnem a ostrými zuby stěny; horní okraj chybí, bez panáku. Předloktí navazuje do světlého krátkého rukávu vpravo, hlava mimo výřez. B ve světlé košili a C s knírem a vestou vlevo v druhém plánu mají stažené obočí a sevřené čelisti. Žádný nový úder.',
}

def slug(text):
    text=unicodedata.normalize('NFKD',str(text)).encode('ascii','ignore').decode().lower()
    return re.sub('[^a-z0-9-]+','-',text).strip('-')[:100] or 'unit'

def compact(text,limit=600):
    text=re.sub(r'\s+',' ',text).strip()
    for word in ('VLEVO','VPRAVO','PRAVÁ','LEVÁ','PRAVÉ','LEVÉ','PRAVOU','LEVOU','SEDÍ','STOJÍ','JEDNU','JEDEN','DVA','DVĚ','POUZE','STÁLE','VŠICHNI','STEJNÉ','STEJNÝCH','BÍLÝCH','SLIPECH','MIMO','VÝŘEZ','ZA','STOLEM','HNED','NABOSO','PRAVÉ','LEVÉ'):
        text=re.sub(r'\b'+word+r'\b',word.lower(),text)
    sentences=re.split(r'(?<=[.!?])\s+',text);out=[]
    for sentence in sentences:
        if len(' '.join(out+[sentence]))>limit:break
        out.append(sentence)
    if out:return ' '.join(out)
    return text[:limit-1].rsplit(' ',1)[0]+'.'

def scene_draft(panel):
    identifier=panel.get('id')
    if identifier in OVERRIDES:return OVERRIDES[identifier]
    text=panel.findtext('description') or ' '.join(n.text or '' for n in panel.findall('generation/composition/instruction'))
    if 'PŘESNÝ DĚJ OKNA:' in text:text=text.split('PŘESNÝ DĚJ OKNA:')[1].split('\n\n')[0]
    else:
        parts=[p for p in text.split('\n\n') if p.strip() and not p.startswith(('Pracovní celá','Celá pracovní','AKTUÁLNÍ','ROLE','Použití','VŠECHNY'))]
        text=next((p for p in parts if not p.startswith('2026')),parts[0] if parts else text)
    text=re.sub(r'^2026-\d\d-\d\d\s*—.*?\.\s*','',text,flags=re.S)
    text=re.sub(r'^(PŘESNÝ DĚJ TOHOTO OKNA:|HISTORIE PŘED SJEDNOCENÍM PETRY03: Autorská změna zadání P7W4 2026-11-27:|STYL sjednotit při zachování.*?:)\s*','',text)
    text=re.sub(r'Autorem schválená celá kompozice \S+\.\s*','',text)
    text=re.sub(r'\s*Zachovej\b.*','',text,flags=re.S)
    text=re.sub(r'\s*(Aktivována již|Původní bubliny|Nová pracovní|Celý nativní).*','',text,flags=re.S)
    text=text.replace(' dle obrazu1','').replace('podle cíle','').replace('dle cíle','').replace('podle rodiče','').replace('dle aktuálního obrazu1','').replace('jako rodič','')
    return compact(text) or 'Pracovní rozvržení této kompozice podle uvedených samostatných jednotek.'

def pose(text):
    t=text.lower()
    for words,p in [(('detail','hlavy mimo','hlava mimo','kolmý pohled'),'detail'),(('natahuje pas',),'waistband'),(('klečí','kleku'),'kneeling'),(('předkl','sklání','sklání'),'bending'),(('sedí','sedící','vsedě','sedícího'),'seated'),(('jde','jdou','odchází','přichází'),'walking')]:
        if any(w in t for w in words):return p
    return 'none'

def entity(name,kind,w,h,text='',box=None):
    x,y,bw,bh=box or (0,0,w,h)
    x=max(0,min(float(x),w-.01));y=max(0,min(float(y),h-.01));bw=max(.01,min(float(bw),w-x));bh=max(.01,min(float(bh),h-y))
    return dict(id=slug(name),kind=kind,x=round(x,3),y=round(y,3),width=round(bw,3),height=round(bh,3),pose=pose(text) if kind=='character' else 'none',facing='rear' if 'zezadu' in text.lower() else 'front')

def recipe(kind,subject,draft,w,h,entities):
    return creation.validate(dict(version=1,kind=kind,subject=subject,state='derived',draft=compact(draft),storyboard=dict(width=w,height=h,entities=entities)))

def migrate(root):
    root=Path(root).resolve();archive=root/'00_draft/archive'/TASK;archive.mkdir(parents=True,exist_ok=True)
    cfg=policy(root);known=cfg['avatars'];records=[];size_cache={};image_hashes={};catalogs={}
    import yaml
    for catalog in (root/'04_objects').glob('*/*.yaml'):
        data=yaml.safe_load(catalog.read_text())
        if isinstance(data,dict):
            for entries in data.get('styles',{}).values():
                if isinstance(entries,dict):
                    for record in entries.values():
                        if isinstance(record,dict) and record.get('image'):catalogs[record['image']]=record

    def dimensions(source):
        if source not in size_cache:
            path=resolve(root,source)
            if path.is_file():
                raw=path.read_bytes();image_hashes[source]=hashlib.sha256(raw).hexdigest()
                import io
                with Image.open(io.BytesIO(raw)) as im:
                    bbox=im.getchannel('A').getbbox() if 'A' in im.getbands() else (0,0,*im.size)
                    size_cache[source]=(*im.size,bbox)
            else:size_cache[source]=(1000,1000,None)
        return size_cache[source]
    with planning.locked(root):
        for path in sorted((root/'02_pages').glob('page*.xml')):
            before=path.read_bytes();doc=xml.parse(before);signature=render_signature(doc)
            if doc.tag!='page':continue
            original_snapshots=re.findall(rb'<snapshot\b[^>]*?(?:/>|>.*?</snapshot>)',before,re.S)
            windows={w.get('id'):w for w in doc.findall('windows/window')};drafts={k:scene_draft(w) for k,w in windows.items()}
            live=doc.findall('render/layer');added=0
            # Each independent asset receives its own authoring unit, including OFF alternatives.
            for node in live:
                if creation.read(node) is not None:continue
                identifier=node.get('window');text=drafts.get(identifier,'');source=node.get('image','');parts=Path(source).parts
                subject=parts[1] if len(parts)>2 and parts[0]=='04_objects' else slug(node.get('label',node.get('id','layout')))
                w,h,bbox=dimensions(source) if source else (max(1,float(doc.get('width',1754))),max(1,float(doc.get('height',2480))),None)
                label=node.get('label',node.get('id','Vrstva'))
                members=catalogs.get(source,{}).get('members',[])
                joined=isinstance(members,list) and len(members)>1
                location='zdravotnický stan, původní stolek a lehátko' if any(t in text.lower() for t in ('zdravotnick','ošetřov','lavor')) else 'vlakové kupé s lavicemi a oknem' if 'kupé' in text.lower() else 'hospoda s rovnými stoly a lavicemi' if any(t in text.lower() for t in ('hospod','výčep','půllitr')) else 'soukromá chalupa a dvorek' if any(t in text.lower() for t in ('chalup','dvork','světnic','kůln')) else 'tábor s plátěnými stany' if any(t in text.lower() for t in ('tábor','ubikac')) else 'okolní prostředí tohoto okna'
                label=re.sub(r'\s*[—–]\s*(schválen.*|návrh.*|MODEL.*|native.*|working.*)$','',label,flags=re.I)
                if node.find('text') is not None:kind='lettering';draft='Text: '+(node.findtext('text') or '')
                elif node.get('description')=='true':kind='layout';draft='Textová osnova okna. '+text
                elif node.find('rule') is not None or 'frames' in parts or not source:kind='layout';draft='Sazební prvek: '+label+'.'
                elif 'lazura' in source:kind='layout';draft='Barevná lazura pod kresbou: '+label+'.'
                elif source.startswith('03_composition/') or joined:kind='composition';draft=text or label+'.'
                elif subject in known:kind='character';draft=subject+': '+label+'.'
                elif subject in ('backgrounds','tent','hospoda','chalupa'):kind='background';draft='Prázdné prostředí: '+location+'. '+label+'. Bez osob a bez držených rekvizit postav.'
                elif any(s in label.lower() for s in ('daniel a','petra a','spike a','dvojice','trojice','celek')):kind='group';draft=label+'.'
                else:kind='prop';draft='Samostatná rekvizita: '+label+'.'
                entities=[]
                if kind=='character':
                    aliases=[subject,{'nurse':'zdravotnic','adela':'adél','daniel':'daniel','petra':'petr','spike':'spik'}.get(subject,subject)]
                    clauses=[s for s in re.split(r'(?<=[.!?])\s+',text) if any(a in s.lower() for a in aliases)]
                    if clauses:draft=compact(' '.join(clauses),450)
                    box=(bbox[0],bbox[1],bbox[2]-bbox[0],bbox[3]-bbox[1]) if bbox else None
                    entities=[entity(subject,'character',w,h,draft,box)]
                else:entities=[entity(subject,'background' if kind=='background' else 'layout' if kind in ('layout','lettering','group','composition') else 'prop',w,h,draft)]
                creation.write(node,recipe(kind,subject,draft,w,h,entities));added+=1
            for identifier,panel in windows.items():
                if creation.read(panel) is not None:continue
                size=panel.find('geometry/size');w=float(size.get('width'));h=float(size.get('height'));position=panel.find('geometry/position');px=float(position.get('x'));py=float(position.get('y'))
                entities=[entity('environment','background',w,h)]
                active=[n for n in live if n.get('window')==identifier and n.get('disabled')!='true']
                for node in active:
                    own=creation.read(node)
                    if not own or own['kind'] not in ('character','prop'):continue
                    iw,ih,bbox=dimensions(node.get('image',''));scale=float(node.get('scale','1'));bx,by,bx1,by1=bbox or (0,0,iw,ih)
                    box=(float(node.get('x','0'))-px+bx*scale,float(node.get('y','0'))-py+by*scale,(bx1-bx)*scale,(by1-by)*scale)
                    if box[0]>=w or box[1]>=h or box[0]+box[2]<=0 or box[1]+box[3]<=0:continue
                    if any(e['id']==own['subject'] for e in entities):continue
                    entities.append(entity(own['subject'],own['kind'],w,h,own['draft'],box))
                # Whole-scene pages lack separate geometry: derive coarse positions from the factual draft.
                for name in known:
                    if name in [e['id'] for e in entities]:continue
                    alias={'nurse':'zdravotnic','adela':'adél','daniel':'daniel','petra':'petr','spike':'spik'}.get(name,name)
                    if alias not in drafts[identifier].lower():continue
                    clauses=[s for s in re.split(r'(?<=[.!?])\s+',drafts[identifier]) if alias in s.lower()]
                    clause=' '.join(clauses)
                    if re.search(r'(?:'+re.escape(alias)+r'\w*\s+(?:je\s+)?mimo|'+re.escape(alias)+r'\w*\s+není)',clause.lower()):continue
                    x=w*.55 if re.search(alias+r'\w*[^.!?]{0,40}vpravo',clause.lower()) else w*.05 if re.search(alias+r'\w*[^.!?]{0,40}vlevo',clause.lower()) else w*.3
                    entities.append(entity(name,'character',w,h,clause,(x,h*.12,w*.3,h*.8)))
                creation.write(panel,recipe('composition',identifier,drafts[identifier],w,h,entities))
                for node in list(panel.findall('description')):panel.remove(node)
                added+=1
            for node in live:
                own=creation.read(node)
                panel=windows.get(node.get('window'))
                if own and own['kind']=='composition' and panel is not None:
                    whole=creation.read(panel)
                    own['storyboard']=copy.deepcopy(whole['storyboard'])
                    creation.write(node,own)
            proposed=xml.serialize_preserving_snapshots(doc,before).encode()
            assert render_signature(xml.parse(proposed))==signature,path
            assert re.findall(rb'<snapshot\b[^>]*?(?:/>|>.*?</snapshot>)',proposed,re.S)==original_snapshots,path
            backup=archive/path.name
            if not backup.exists():backup.write_bytes(before)
            elif backup.read_bytes()!=before and proposed!=before:raise ValueError('Existující záloha patří jiné revizi; spusť s novým archivem.')
            xml.page_windows(xml.parse(proposed))
            if proposed!=before:save_page(root,path,proposed,before=before,sync_assets=False)
            records.append(dict(page=path.name,added=added,before=hashlib.sha256(before).hexdigest(),after=hashlib.sha256(proposed).hexdigest(),painted_structure_exact=True,snapshots_raw_exact=True,layers=len(live),windows=len(windows)))
    for source,digest in image_hashes.items():assert hashlib.sha256(resolve(root,source).read_bytes()).hexdigest()==digest
    result=dict(status='PASS',pages=len(records),layers=sum(r['layers'] for r in records),windows=sum(r['windows'] for r in records),production_assets_read_only=len(image_hashes),model_calls=0,provenance='derived-vector-layout-not-pixel-exact-pose',records=records)
    (archive/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return result

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);args=p.parse_args()
    result=migrate(args.root);print(json.dumps({k:v for k,v in result.items() if k!='records'},ensure_ascii=False))
