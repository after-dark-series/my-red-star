"""Freeze storyboard + concise draft + own canon/style, never finished scene art."""
import copy
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import yaml
from render import creation,xml
from render.assets import resolve

POLICY='orchestrator/creation-policy.yaml'
def policy(root):
    p=Path(root)/POLICY
    return yaml.safe_load(p.read_text()) if p.is_file() else {'enabled':False,'avatars':{},'style':None}

def enabled(root):return policy(root).get('enabled') is True

def subject(value,known):
    bits=str(value).lower().replace('adéla','adela').replace('zdravotnice','nurse')
    return next((k for k in known if k in bits),'')

def storyboard_image(root,value):
    """Read an explicitly selected illustrated drawing; never synthesize stick art."""
    value=creation.validate(value)
    source=value['storyboard'].get('image')
    if not source:
        raise ValueError('Chybí obrazový storyboard: vyber zjednodušenou obrysovou kresbu postavy nebo kompozice. Geometrická osnova ani klouby ji nenahrazují.')
    path=resolve(root,xml.confined(root,source))
    if policy(root).get('storyboard_source_style') == 'storyboard':
        from render.assets import relocated
        parts=relocated(root,source).parts
        if not ((len(parts)==4 and parts[0]=='04_objects' and parts[2]=='storyboard')
                or (len(parts)==4 and parts[:2]==('03_composition','storyboard'))):
            raise ValueError('Pro nový Foglar vyber upravenou kresbu ze složky storyboard. Hotový Foglar ani jeho starší verze nejsou storyboard.')
    data=path.read_bytes()
    import io
    from PIL import Image
    with Image.open(io.BytesIO(data)) as im:
        if im.format!='PNG':raise ValueError('Obrazový storyboard musí být PNG kresba.')
        size=im.size;im.verify()
    return data,size

def preview(root,value):
    """Display the real image, or state that no illustrated storyboard is bound."""
    import base64
    value=creation.validate(value)
    if not value['storyboard'].get('image'):
        return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 160"><rect width="640" height="160" fill="white"/><text x="24" y="60" font-size="20">Obrazový storyboard zatím není vybraný.</text><text x="24" y="100" font-size="16">Souřadnice a klouby jsou jen pomocná osnova.</text></svg>'
    data,(w,h)=storyboard_image(root,value)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="white"/><image width="{w}" height="{h}" href="data:image/png;base64,{base64.b64encode(data).decode()}"/></svg>'

def materialize(root,value):
    value=creation.validate(value);root=Path(root).resolve()
    native,size=storyboard_image(root,value)
    digest=hashlib.sha256(json.dumps({'creation':value,'storyboard_sha256':hashlib.sha256(native).hexdigest(),'format':'illustrated-storyboard-v1'},ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    folder=root/'cache/creation-inputs'/digest;folder.mkdir(parents=True,exist_ok=True)
    for name,data in [('storyboard.svg',preview(root,value).encode()),('storyboard.png',native),('creation.json',(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())]:
        p=folder/name
        if p.exists():
            if p.read_bytes()!=data:raise ValueError('Neměnný podklad storyboardu změnil obsah.')
        else:
            from .composition import atomic_bytes
            atomic_bytes(p,data)
    return (folder/'storyboard.png').relative_to(root).as_posix()

def subjects(root,value):
    cfg=policy(root);known=cfg.get('avatars',{});out=[]
    for e in value['storyboard']['entities']:
        if e['kind']!='character':continue
        name=subject(e['id'],known)
        if not name:raise ValueError(f"Pro postavu {e['id']} chybí vlastní kanonický avatar v {POLICY}.")
        if name not in out:out.append(name)
    return out

def manifest(root,raw):
    """Keep only the new recipe; all legacy scene Sources/References are discarded."""
    root=Path(root).resolve();value=creation.validate(raw['Creation']);cfg=policy(root)
    if value['kind'] not in ('composition','character','background','prop'):
        raise ValueError('Sazba a spojená skupina nejsou samostatné obrazové zadání; vyber kompozici nebo jednu postavu/pozadí/rekvizitu.')
    subjects(root,value)  # Reject missing own identity before any model request.
    board=materialize(root,value);objects=[]
    for entity in value['storyboard']['entities']:
        if entity['kind']=='layout':continue
        obj=dict(Name=entity['id'],Type=entity['kind'])
        if entity['kind']=='character':
            name=subject(entity['id'],cfg.get('avatars',{}));avatar=cfg['avatars'][name]
            if not isinstance(avatar,str):raise ValueError('Vlastní avatar musí být relativní PNG cesta.')
            obj['Source']='/my-red-star/'+avatar
        objects.append(obj)
    if not objects:objects=[dict(Name=value.get('subject') or 'environment',Type=value['kind'])]
    references=['/my-red-star/'+board]
    if cfg.get('style'):references.append('/my-red-star/'+cfg['style'])
    out={k:copy.deepcopy(raw[k]) for k in ('Output','Window') if k in raw}
    out.update(Creation=value,Description=value['draft'],Composition=[value['draft']],Objects=objects,References=references)
    return out

def pixel_contract(value, resolution=None):
    board=value['storyboard']
    text=f"Souřadnice storyboardu: {board['width']:g} × {board['height']:g} px (šířka × výška); nejsou automaticky nativním rozlišením výsledku."
    if resolution is not None:
        w,h=resolution['output_px']
        text+=f' Požadovaný nativní výstup PNG: {w} × {h} px (šířka × výška).'
        if resolution.get('achieved_ppi') is not None:
            text+=f" Požadované vzorkování v plánované tiskové velikosti: {resolution['achieved_ppi']:g} PPI."
        text+=' Zachovej tento poměr stran; nepřidávej rám ani okraje. Požadované detaily musí vzniknout při generování, nikoli zvětšením menšího rastru. Skutečné vrácené rozměry se ověřují; samotný údaj DPI v PNG nestačí.'
    else:
        text+=' Cílové nativní rozměry musí být doplněny výstupním kontraktem konkrétního požadavku podle plánované tiskové velikosti; malý rastr se nezvětšuje.'
    return text

def page_resolution(root,page,window,key=None,*,ppi=None):
    """Use current page geometry/whole-layer placement, not the avatar's PNG size."""
    import math,os
    from .layer_editor import load
    from render.quality import read_policy
    _,_,doc=load(root,page,window)
    dpi=float(doc.get('dpi','300'));policy=read_policy(doc)
    floor=max(600,policy['generation'],policy['minimum'])
    requested=ppi if ppi is not None else os.getenv('OPENAI_ASSET_PPI','')
    target=float(requested or max(floor,policy['reserve']))
    if not math.isfinite(target) or target<floor or not math.isfinite(dpi) or dpi<=0:
        raise ValueError(f'OPENAI_ASSET_PPI musí být konečné a alespoň {floor:g} PPI; DPI stránky musí být kladné.')
    factor=max(1,math.ceil(target/dpi));achieved=factor*dpi
    if key is None:
        size=doc.find(f"windows/window[@id='P{page}W{window}']/geometry/size")
        width,height=float(size.get('width')),float(size.get('height'))
        # Match the logical integer window grid used by images.validate_window.
        from .image_resolution import asset_plan
        from types import SimpleNamespace
        return asset_plan(SimpleNamespace(manifest_path=Path(root)/f'02_pages/page{page}.xml',
                          width=int(width),height=int(height),output_path=Path('03_composition/foglar/output.png')),ppi=ppi)
    else:
        node=doc.find(f"render/layer[@key='{key}']")
        if node is None or node.get('window')!=f'P{page}W{window}':raise FileNotFoundError('Podklad nepatří tomuto oknu.')
        from PIL import Image
        if not node.get('image'):raise ValueError('Pro rozměry obrazového výstupu chybí současné plátno vrstvy.')
        with Image.open(resolve(root,node.get('image'))) as image:width,height=image.size
        width*=abs(float(node.get('scaleX',node.get('scale','1'))))
        height*=abs(float(node.get('scaleY',node.get('scale','1'))))
    return dict(output_px=[math.ceil(width*factor),math.ceil(height*factor)],achieved_ppi=achieved,
                target_ppi=target,page_dpi=dpi,factor=factor)

def prompt(value,references,output,reference_names=None,*,resolution=None):
    value=creation.validate(value);lines=[]
    for i,r in enumerate(references,1):
        path=r.manifest_path.removeprefix('/my-red-star/')
        role='STORYBOARD — zjednodušená obrazová kresba: skutečné obrysy, anatomie, póza, oděv a zákryty; tvář může být prázdná, stínování omezené' if path.endswith('/storyboard.png') else 'STYL — pouze výtvarný rukopis, nepřebírat osoby ani děj' if '/ink/' in path else 'VLASTNÍ KANONICKÝ AVATAR — pouze identita/proporce této postavy, ne jeho póza nebo oblečení'
        name=reference_names[r.object_name] if reference_names else r.local_path.name
        lines.append(f'{i}. {name}: {role}.')
    scope='Jediná celá kompozice podle storyboardu.' if value['kind']=='composition' else f"Nakresli pouze jednotku {value['subject']} ({value['kind']}); další osoby ani okolní prostředí se do ní nepřidávají."
    return '\n'.join(['NOVÁ KRESBA Z PODKLADŮ',scope,'PIXELY A TISK:',pixel_contract(value,resolution),'DRAFT:',value['draft'],'PŘÍLOHY:',*lines,
        'Storyboard je konkrétní kresba téměř na úrovni Foglaru, s jednoduššími obrysy a minimem šraf, případně bez rysů tváře. Určuje obrazovou konstrukci; draft upřesňuje děj, oděv, pohledy, vlastní ruce a držené věci. Vlastní avatary určují podobu postav, styl určuje techniku. Čárový panáček ani kloubové schéma nejsou storyboard.',
        'Úsporný tent_ink: přirozené realistické dospělé proporce, živá černá linka, velké bílé plochy, řídké krátké šrafy. Ne zvětšené hlavy, fotorealistická modelace nebo šedý airbrush. Danielovy skutečně viditelné chlupy jsou černé jednotlivé tenké prohnuté tahy; jemnost vzniká bílými mezerami a řidším středem, ne šedým inkoustem.',
        'Pózu, výraz, konkrétní oděv a zákryt převezmi z draftu/storyboardu, nikoli z pózy avatara. Bez nepožadovaných postav, nových zranění, písma, bublin a rámů.',
        'Samostatná postava/rekvizita má průhledné okolí a neprůhledné bílé vnitřní plochy; kompozice a prázdné prostředí mají bílý podklad. Společný papír se přidává až při sestavení stránky.',
        'Barevný základ je neutrální černobílý: R=G=B, světlé plochy RGB255,255,255. Nepřebírat krémový papír, sépii ani žlutý nádech ze stylové reference. Jednotný vypínatelný žlutý filtr patří pouze nad hotovou sestavenou stránku.'])

def get(root,page,window,key=None):
    from .layer_editor import load,revision
    _,before,doc=load(root,page,window);panel=doc.find(f"windows/window[@id='P{page}W{window}']")
    node=panel if key is None else doc.find(f"render/layer[@key='{key}']")
    if node is None or (key is not None and node.get('window')!=panel.get('id')):raise FileNotFoundError('Podklad nepatří tomuto oknu.')
    value=creation.read(node)
    if value is None:raise ValueError('Chybí stručný draft a storyboard této jednotky.')
    return dict(revision=revision(before),creation=value)

def for_source(root,source,value=None):
    if value is not None:return creation.validate(value)
    matches=[];root=Path(root);source=str(source).removeprefix('/my-red-star/')
    for p in (root/'02_pages').glob('page*.xml'):
        doc=xml.read(p)
        for n in doc.findall('render/layer'):
            if n.get('image')==source and n.get('disabled')!='true' and creation.read(n) is not None:matches.append(creation.read(n))
        for w in doc.findall('windows/window'):
            if any(n.get('source','').removeprefix('/my-red-star/')==source for n in w.findall('generation/composition/selected')) and creation.read(w) is not None:matches.append(creation.read(w))
    unique={json.dumps(v,sort_keys=True):v for v in matches}
    if len(unique)!=1:raise ValueError('Vyber konkrétní XML vrstvu nebo kompozici s vlastním draftem a storyboardem; hotový PNG není generační zadání.')
    return next(iter(unique.values()))

def bundle(root,value,*,combined_avatars=False,resolution=None):
    from .images import inspect_reference
    root=Path(root).resolve();raw=manifest(root,dict(Creation=value));refs=[]
    for path in raw['References']:
        refs.append(inspect_reference(path,'storyboard' if path.startswith('/my-red-star/cache/') else 'style','creation',root=root))
    avatars=[inspect_reference(o['Source'],'avatar:'+o['Name'],'creation',root=root) for o in raw['Objects'] if o.get('Source')]
    if combined_avatars and len(avatars)>1:
        import io
        from PIL import Image,ImageDraw
        images=[Image.open(r.local_path).convert('RGBA') for r in avatars]
        board=Image.new('RGBA',(sum(im.width for im in images),max(im.height for im in images)+28),'white');d=ImageDraw.Draw(board);x=0
        for ref,im in zip(avatars,images):board.alpha_composite(im,(x,28));d.text((x+4,4),ref.object_name,fill='black');x+=im.width
        out=io.BytesIO();board.convert('RGB').save(out,format='PNG');data=out.getvalue();folder=root/'cache/creation-inputs'/hashlib.sha256(data).hexdigest();folder.mkdir(parents=True,exist_ok=True);target=folder/'own-avatars.png'
        if target.exists() and target.read_bytes()!=data:raise ValueError('Změněná neměnná tabule avatarů.')
        if not target.exists():target.write_bytes(data)
        refs.append(inspect_reference('/my-red-star/'+target.relative_to(root).as_posix(),'avatars','creation',root=root))
    else:refs.extend(avatars)
    return dict(creation=creation.validate(value),prompt=prompt(value,refs,'',resolution=resolution),references=refs)

def save(root,page,window,key,body):
    from .layer_editor import load,revision
    from . import planning
    from render.edit import save_page
    if not isinstance(body,dict) or set(body)!={'revision','creation'}:raise ValueError('Zadej revision a creation.')
    value=creation.validate(body['creation']);value['state']='authored'
    if value['storyboard'].get('image'):storyboard_image(root,value)
    with planning.locked(root):
        path,before,doc=load(root,page,window)
        if revision(before)!=body['revision']:raise planning.ResourceConflict('page_changed','Stránka se změnila. Obnov podklad.')
        node=doc.find(f"windows/window[@id='P{page}W{window}']") if key is None else doc.find(f"render/layer[@key='{key}']")
        if node is None or (key is not None and node.get('window')!=f'P{page}W{window}'):raise FileNotFoundError('Podklad nepatří tomuto oknu.')
        creation.write(node,value)
        for n in list(node.findall('description')):node.remove(n)
        proposed=xml.serialize_preserving_snapshots(doc,before).encode();save_page(root,path,proposed,before=before,sync_assets=False)
    return dict(revision=revision(proposed),creation=value,status='saved')


def member_recipe(value, member):
    """Project one independent member; other people's prose is not inherited."""
    value=creation.validate(value)
    matches=[e for e in value['storyboard']['entities'] if e['id']==member]
    if len(matches)!=1:raise ValueError('Storyboard neobsahuje právě jednu tuto jednotku.')
    entity=copy.deepcopy(matches[0]);kind=entity['kind']
    clauses=[s.strip() for s in __import__('re').split(r'(?<=[.!?])\s+',value['draft']) if member.lower() in s.lower()]
    draft=(' '.join(clauses) or f'{member}: samostatná jednotka v poloze vyznačené storyboardem.')[:creation.MAX_DRAFT]
    board={**value['storyboard'],'entities':[entity]}
    if value['kind']=='composition' or len(value['storyboard']['entities'])!=1:
        # A joined image cannot masquerade as a separately drawn person.
        board.pop('image',None)
    return creation.validate(dict(version=1,kind=kind,subject=member,state='derived',draft=draft,storyboard=board))


def decomposition_entry(root,path,doc,panel,source,objects,gen):
    from dataclasses import replace
    value=creation.read(panel)
    if value is None:raise ValueError('Okno vyžaduje draft a storyboard.')
    recipes={e['id']:member_recipe(value,e['id']) for e in value['storyboard']['entities'] if e['kind'] in ('character','background','prop')}
    # Prefer the member's own precise live draft over a composition projection.
    for node in doc.findall('render/layer'):
        own=creation.read(node)
        if node.get('window')==panel.get('id') and node.get('disabled')!='true' and own and own['kind'] in ('character','background','prop'):
            if own['subject'] in recipes:
                # Registration remains on the composition canvas.
                recipes[own['subject']]['draft']=own['draft']
                if own['storyboard'].get('image'):
                    recipes[own['subject']]=copy.deepcopy(own)
    if objects is not None:
        if not isinstance(objects,list) or not objects or len(set(objects))!=len(objects) or set(objects)-set(recipes):
            raise ValueError('Vyber jedinečné jednotky z aktuálního storyboardu.')
        recipes={k:v for k,v in recipes.items() if k in objects}
    if not recipes:raise ValueError('Storyboard nemá samostatné obrazové jednotky.')
    identifier=panel.get('id');layers=[]
    from .artwork import output_path
    import re
    for name,recipe in recipes.items():
        slug=re.sub('[^a-z0-9-]+','-',name.lower()).strip('-') or 'object'
        subject_name=recipe['subject'] if recipe['kind']=='character' else 'backgrounds' if recipe['kind']=='background' else slug
        reserved={n.get('image','') for n in doc.findall('render/layer')}
        address=re.fullmatch(r'P([0-9]+)W([0-9]+)',identifier)
        output=output_path(root,'foglar',subject_name,int(address[1]),int(address[2]),reserved=reserved)
        layers.append(dict(Id=slug,Members=[name],Instruction=recipe['draft'],Output='/my-red-star/'+output.relative_to(root).as_posix()))
    scene=xml.window_manifest(panel)[identifier]
    # This adapter validates placement, not a second whole-scene model request.
    # Actual attachments are frozen separately from every person's own recipe.
    raw=dict(Window=scene['Window'],Output='/my-red-star/'+source.relative_to(root).as_posix(),
             Description=value['draft'],Objects=[{'Name':k} for k in recipes])
    entry=gen.validate_entry(path,identifier,raw,resolve_sources=False,root=root)
    raw=copy.deepcopy(entry.raw);raw['Objects']=[{'Name':k} for k in recipes]
    raw['Decomposition']={'Canvas':'composition','Background':'#00FF00','Layers':layers}
    gen.validate_decomposition(identifier,raw,root=root)
    return replace(entry,raw=raw,creation=recipes,source_sha256=hashlib.sha256(resolve(root,source).read_bytes()).hexdigest() if resolve(root,source).is_file() else None)


def export(root,page,window,key=None):
    value=get(root,page,window,key);resolution=page_resolution(root,page,window,key)
    inputs=bundle(root,value['creation'],combined_avatars=True,resolution=resolution)
    board=materialize(root,value['creation']);folder=Path(root)/board;folder=folder.parent
    record={'version':1,'page':page,'window':window,'key':key,'revision':value['revision'],
            'creation':inputs['creation'],'prompt':inputs['prompt'],'raster_resolution':resolution,
            'references':[{'role':r.object_name,'path':str(r.local_path),'sha256':r.sha256} for r in inputs['references']],
            'model_calls':0}
    target=folder/'generation-inputs.json'
    # Scope/revision are mutable export labels; the content-addressed diagram stays immutable.
    from .composition import atomic_bytes
    atomic_bytes(target,(json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode())
    atomic_bytes(folder/'prompt.txt',inputs['prompt'].encode())
    return target

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['export']);parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--page',type=int,required=True);parser.add_argument('--window',type=int,required=True);parser.add_argument('--layer')
    args=parser.parse_args();print(export(args.root,args.page,args.window,args.layer))


def added_asset_recipe(root,doc,identifier,source,width,height):
    """An honest initial input for a newly placed library instance, without model work."""
    from .creation_migration import entity,recipe,slug
    # Reuse an existing unit's own local draft/diagram when the exact native is known.
    candidates=[creation.read(n) for n in doc.findall('render/layer') if n.get('image')==source and creation.read(n) is not None]
    if candidates:return copy.deepcopy(candidates[0])
    parts=Path(source).parts;name=parts[1] if len(parts)>2 else slug(Path(source).stem)
    cfg=policy(root);kind='character' if name in cfg.get('avatars',{}) else 'background' if name in ('backgrounds','tent','hospoda','chalupa') else 'prop'
    draft=f'{name}: samostatná nově umístěná jednotka. Pózu a konkrétní děj upřesni pro toto okno v draftu a storyboardu.'
    return recipe(kind,name,draft,width,height,[entity(name,kind,width,height)])
