"""Check changed-content DPI and framed panel coverage in the Git index."""
import argparse
from pathlib import Path, PurePosixPath
import subprocess
import tempfile
from render import xml
from render.resolution import audit_page, REGISTRY
from render.edit import signature
from render.coverage import audit_frames, protected_windows


def git(root,*args):
    return subprocess.run(['git','-C',str(root),*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE).stdout


def blob(root,ref):
    try:return git(root,'show',ref)
    except subprocess.CalledProcessError:return None


def references(page):
    return {n.get('image') for n in page.findall('render/layer')
            if n.get('image') and n.get('disabled')!='true' and n.get('description')!='true'}


def provenance_changes(root):
    """Ledger-only changes can change source sampling without changing PNG bytes."""
    def records(ref):
        data=blob(root,ref)
        if data is None:return {}
        result={}
        for node in xml.parse(data):
            result.setdefault(node.get('image'),set()).add(tuple(sorted(node.attrib.items())))
        return result
    old,new=records('HEAD:'+REGISTRY),records(':'+REGISTRY)
    return {p for p in old.keys()|new.keys() if old.get(p)!=new.get(p)}


def materialize(root, stage, revision, name, data):
    """Build one immutable revision from Git blobs, including its sampling ledger."""
    page=xml.parse(data)
    target=stage/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    ledger=blob(root,revision+REGISTRY)
    if ledger:
        dest=stage/REGISTRY;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(ledger)
    for source in references(page):
        rel=PurePosixPath(source)
        if rel.is_absolute() or '..' in rel.parts:raise ValueError(f'{name}: neplatná cesta PNG.')
        image=blob(root,revision+source)
        if image is None and source.startswith('05_masks/'):
            from render.masks import reconstruct
            image=reconstruct(source,lambda name:blob(root,revision+name))
        if image is None:
            raise ValueError(f'{name}: {source}: PNG není v kontrolované verzi Gitu (git add).')
        dest=stage/source;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(image)
    return page,audit_page(stage,target,sampling_only=True)


def drawing_signatures(page):
    result={}
    for node in page.findall('render/layer'):
        drawing=xml.parse(xml.serialize(node))
        for attr in ('key','id','window','notes','layersDisabled'):
            drawing.attrib.pop(attr,None)
        result[node.get('key')]=signature(drawing)
    return result


def changed_dpi_errors(page, current, previous_page=None, previous=None):
    """Only new/changed/newly exposed content must meet the current DPI floor."""
    prior={layer['layer']:layer for layer in (previous or {}).get('layers',[])}
    old_drawings=drawing_signatures(previous_page) if previous_page is not None else {}
    drawings=drawing_signatures(page)
    minimum=current['minimum_ppi']
    same_grid=(previous is not None and
               all(current[k]==previous[k] for k in ('output_ppi','minimum_ppi','canvas_px')))
    errors=[]
    for layer in current['layers']:
        old=prior.get(layer['layer'])
        same=(same_grid and old is not None and
              drawings[layer['layer']]==old_drawings.get(layer['layer']) and
              all(layer[k]==old[k] for k in ('sha256','effective_ppi','visible_alpha_sha256')))
        if same:continue
        dpi=min(current['output_ppi'],layer['minimum_effective_ppi'])
        if dpi < minimum-1e-6:
            errors.append(f'{layer["object"]}: {dpi:.1f} DPI < {minimum:g}')
    return errors


def check(root):
    root=Path(root).resolve()
    changed=set(filter(None,git(root,'diff','--cached','--name-only','--no-renames','-z').decode().split('\0')))
    affected_assets=changed | (provenance_changes(root) if REGISTRY in changed else set())
    names=git(root,'ls-files','-z','--','02_pages/*.xml').decode().split('\0')
    selected={}
    for name in filter(None,names):
        data=blob(root,':'+name)
        if data is None:raise ValueError(f'{name}: nevyřešený konflikt v Git indexu.')
        page=xml.parse(data)
        dependencies=references(page)
        for image in list(dependencies):
            if image.startswith('05_masks/'):
                from render.masks import dependencies as mask_dependencies
                dependencies |= mask_dependencies(image,lambda name:blob(root,':'+name))
        if name in changed or dependencies&affected_assets:
            selected[name]=data
    errors=[]
    with tempfile.TemporaryDirectory(prefix='print-commit-') as folder:
        stage=Path(folder).resolve()
        for name,data in selected.items():
            try:
                page,result=materialize(root,stage/'index',':',name,data)
                head=blob(root,'HEAD:'+name)
                old_page,old=(materialize(root,stage/'head','HEAD:',name,head)
                              if head else (None,None))
                errors.extend(f'{name}: {e}' for e in changed_dpi_errors(page,result,old_page,old))
                errors.extend(f'{name}: {e}' for e in audit_frames(
                    stage/'index', stage/'index'/name,
                    required_windows=protected_windows(old_page),
                    baseline=(stage/'head', stage/'head'/name) if head else None))
            except (ValueError,OSError,RuntimeError) as error:
                errors.append(str(error))
    return list(selected),errors


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=Path.cwd());args=parser.parse_args()
    try:
        pages,errors=check(args.root)
        if errors:
            print('Commit zastaven: kontrola DPI nebo pokrytí rámů v Git indexu neprošla.')
            for error in errors:print('- '+error)
            return 1
        print('Kontrola DPI a pokrytí rámů v Git indexu: '+(', '.join(pages)+' — OK' if pages else 'žádné dotčené stránky.'))
        return 0
    except (ValueError,OSError,RuntimeError,subprocess.CalledProcessError) as error:
        print(f'Commit zastaven: tiskovou kontrolu nelze dokončit. {error}')
        return 1


if __name__=='__main__':raise SystemExit(main())
