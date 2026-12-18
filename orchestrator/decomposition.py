"""CLI entry point and create-only HTTP operation for window decomposition."""
import copy
import hashlib
import json
import os
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from PIL import Image, UnidentifiedImageError
from render import xml
from render.composition import PREFIX, path_style, select_path
from render import composition_snapshot
from .command import image_main
from . import pipeline, planning
from .pipeline import decompose


def prepare(root, page, window, style=None, objects=None, image=None):
    """Resolve only the selected PNG's creation snapshot; never the current scene."""
    root = Path(root).resolve()
    from .creation_inputs import enabled, decomposition_entry
    fresh = enabled(root)
    path = xml.confined(root, f'02_pages/page{page}.xml')
    if not path.is_file():
        raise FileNotFoundError('Stránka neexistuje.')
    identifier = f'P{page}W{window}'
    node = xml.page_windows(xml.read(path)).get(identifier)
    if node is None:
        raise FileNotFoundError('Okno neexistuje.')
    generation = node.find('generation')
    if image is not None:
        if not isinstance(image, str):
            raise ValueError('image musí být cesta konkrétní kompozice.')
        selected = PREFIX + image.removeprefix(PREFIX)
        select_path(selected)
        if style is not None and path_style(selected) != style:
            raise ValueError('image a style musí odkazovat na stejný styl kompozice.')
    else:
        remembered = node.find(f"generation/composition/selected[@style='{style}']") if style else None
        planned = generation.get('output') if generation is not None else None
        if planned is None and fresh:
            first=page//2*2
            planned=f'/my-red-star/03_composition/foglar/{first:03d}_{first+1:03d}/{identifier}.png'
        selected = (remembered.get('source') if remembered is not None else select_path(planned, style))
    source = xml.confined(root, selected.removeprefix(PREFIX))
    if fresh:
        return path, source, decomposition_entry(root,path,xml.read(path),node,source,objects,pipeline.gen)
    from render.assets import resolve
    source = resolve(root, source)
    if not source.is_file():
        raise FileNotFoundError('Kompozice neexistuje; nejprve vytvoř kompozici okna.')
    try:
        with Image.open(source) as image:
            if image.format != 'PNG':
                raise ValueError('Kompozice musí být PNG.')
            image.verify()
    except (OSError, UnidentifiedImageError) as exc:
        raise ValueError('Kompozice není čitelný PNG.') from exc
    snapshot = composition_snapshot.find(node, selected, hashlib.sha256(source.read_bytes()).hexdigest(), root=root)
    if snapshot is None or snapshot['Entry'] is None:
        raise ValueError('Kompozice nemá uložený seznam objektů z doby svého vzniku. '
                         'Dekompozice nemůže použít dnešní scénu jako náhradu; nebylo odesláno žádné OpenAI volání.')
    raw = copy.deepcopy(snapshot['Entry'])
    if (not raw.get('Decomposition', {}).get('Layers')
            or any(len(layer.get('Members', [])) != 1 for layer in raw['Decomposition']['Layers'])):
        raise ValueError('Záznam kompozice vyžaduje samostatný výstup pro každý původní objekt.')
    if objects is not None:
        if (not isinstance(objects, list) or not 1 <= len(objects) <= 64
                or any(not isinstance(n, str) or not n for n in objects) or len(objects) != len(set(objects))):
            raise ValueError('objects musí být neprázdný seznam jedinečných ID objektů kompozice (nejvýše 64).')
        known = {o['Name'] for o in raw['Objects']}
        if set(objects)-known:
            raise ValueError('Objekty nejsou v původním záznamu této kompozice: '+', '.join(sorted(set(objects)-known)))
        for obj in raw['Objects']:
            obj['Disabled'] = obj['Name'] not in objects
    try:
        entry = pipeline.gen.validate_entry(path, identifier, raw, resolve_sources=False, root=root)
    except pipeline.gen.AppError as exc:
        raise ValueError(str(exc)) from None
    return path, source, replace(entry, source_sha256=snapshot['Sha256'])


def check_creation(root, page, window, style=None, objects=None, image=None):
    """Read-only create-only preflight, before starting any paid worker."""
    from .layer_editor import load
    from render.protection import assert_unlocked
    _, _, document = load(root, page, window)
    assert_unlocked(document, f'P{page}W{window}')
    path, source, entry = prepare(root, page, window, style, objects, image)
    outputs = [xml.confined(root, layer['Output'].removeprefix(PREFIX))
               for layer in entry.raw['Decomposition']['Layers']]
    if any(output.exists() for output in outputs):
        raise planning.ResourceConflict('decomposition_exists',
            f'Dekompozice P{page}W{window} už má vytvořené výstupy.', [page])
    return path, source, outputs


def state(root, page, window, style=None, image=None):
    _, source, entry = prepare(root, page, window, style, image=image)
    return {'image': source.relative_to(root).as_posix(), 'sha256': entry.source_sha256,
            'objects': [{'id': layer['Members'][0], 'image': layer['Output'].removeprefix(PREFIX),
                         'exists': xml.confined(root, layer['Output'].removeprefix(PREFIX)).exists()}
                        for layer in entry.raw['Decomposition']['Layers']]}


def generate(root, page, window, dry_run):
    """Called only in an isolated HTTP worker; never integrates unreviewed layers."""
    root = Path(root).resolve()
    with planning.locked(root):
        style = os.getenv('OPENAI_COMPOSITION_STYLE') or None
        objects = json.loads(os.environ['OPENAI_DECOMPOSITION_OBJECTS']) if os.getenv('OPENAI_DECOMPOSITION_OBJECTS') else None
        image = os.getenv('OPENAI_DECOMPOSITION_IMAGE') or None
        path, source, outputs = check_creation(root, page, window, style, objects, image)
        _, _, entry = prepare(root, page, window, style, objects, image)
        catalogs = {output.parent.parent / (output.parent.parent.name+'.yaml') for output in outputs}
        protected = {p: pipeline.gen.sha256_file(p) if p.exists() else None
                     for p in {path, source, *catalogs}}

        def unchanged():
            if any(output.exists() for output in outputs):
                raise planning.ResourceConflict('decomposition_exists',
                    'Výstup dekompozice byl mezitím vytvořen.', [page])
            for file, checksum in protected.items():
                current = pipeline.gen.sha256_file(file) if file.exists() else None
                if current != checksum:
                    raise planning.ResourceConflict('decomposition_inputs_changed',
                        'XML, kompozice nebo katalog se během dekompozice změnily; nové vrstvy nebyly publikovány.', [page])

        run = decompose(SimpleNamespace(dry_run=dry_run, overwrite=False), before_publish=unchanged,
                        selected_layer='', prepared_entry=entry)
        if dry_run:
            unchanged()
            result = {'status': 'dry-run'}
        else:
            result = json.loads((run/'result.json').read_text())
        result.update(outputs=[p.relative_to(root).as_posix() for p in outputs],
                      objects=[{'id': layer['Members'][0], 'image': layer['Output'].removeprefix(PREFIX)}
                               for layer in entry.raw['Decomposition']['Layers']],
                      image=source.relative_to(root).as_posix(),
                      audit=run.relative_to(root).as_posix(),
                      integration={'status': 'retained', 'reason': 'Vrstvy vyžadují vizuální kontrolu před integrací do stránky.'})
        if not dry_run:
            result.update(recomposed=(run/'recomposed.png').relative_to(root).as_posix(),
                          difference=(run/'difference.png').relative_to(root).as_posix(),
                          proposal=(run/f'P{page}W{window}.xml').relative_to(root).as_posix())
        return result

def main(argv=None):
    return image_main(decompose,argv)

if __name__ == '__main__':main()
