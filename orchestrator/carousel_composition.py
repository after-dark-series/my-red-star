"""New inactive variants from scene references or one XML-selected composition."""
import copy
from dataclasses import replace
import os
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

from PIL import Image
from render import xml
from render import composition_snapshot
from render.composition import scene_basename
from . import layer_editor, planning


def prepare(root, page, window, request, style, gen):
    if not isinstance(request, dict) or set(request) not in ({'revision', 'layers'}, {'revision', 'composition'}):
        raise ValueError('carousel vyžaduje revision a buď layers, nebo composition.')
    direct = 'composition' in request
    selected = request.get('layers', [])
    if not isinstance(selected, list) or not 0 <= len(selected) <= 64:
        raise ValueError('Zadej nejvýše 64 referencí (nejvýše 16 různých obrázků).')
    path, before, doc = layer_editor.load(root, page, window)
    if request['revision'] != layer_editor.revision(before):
        raise planning.ResourceConflict('page_changed', 'Stránka se změnila. Obnov ji před generováním.', [page])
    identifier = f'P{page}W{window}'
    from .creation_inputs import enabled
    if enabled(root):
        from render.creation import read as read_creation
        panel = doc.find(f"windows/window[@id='{identifier}']")
        if read_creation(panel) is None:
            raise ValueError('Kompozice vyžaduje vlastní stručný draft a storyboard.')
        raw = xml.window_manifest(panel)[identifier]
        entry = gen.validate_entry(path, identifier, raw, root=root, composition_style=style)
        if not entry.output_path.is_relative_to(root/'03_composition'):
            raise ValueError('Kompozice musí být v 03_composition.')
        from render.assets import occupied
        reserved = {n.get(k, '').removeprefix('/my-red-star/') for n in doc.iter() for k in ('image','output')}
        number = 2
        basename = scene_basename(identifier, entry.raw)
        output = entry.output_path.parent / f'{basename}-{number:02d}.png'
        while occupied(root, output) or output.is_symlink() or output.relative_to(root).as_posix() in reserved:
            number += 1
            output = entry.output_path.parent / f'{basename}-{number:02d}.png'
        raw = copy.deepcopy(entry.raw)
        raw['Output'] = '/my-red-star/' + output.relative_to(root).as_posix()
        frozen = composition_snapshot.capture(root, doc, identifier, raw, output)
        return path, before, doc, replace(entry, raw=raw, output_path=output, scene_context=None, composition_inputs=frozen)
    from .composition_drafts import reset_missing
    reset_missing(root, doc, identifier)
    from .composition_references import items
    scene_refs = {} if direct else {r['key']: r for r in items(root, doc, identifier)}
    references, seen_keys, seen_images = [], set(), set()
    for item in selected:
        if (not isinstance(item, dict) or set(item) != {'key', 'image'}
                or not isinstance(item['key'], str) or not isinstance(item['image'], str)):
            raise ValueError('Každý podklad vyžaduje key a image.')
        key, source = item['key'], item['image']
        if key not in scene_refs or key in seen_keys:
            raise ValueError('Reference nepatří do scény tohoto okna nebo je uvedena vícekrát.')
        seen_keys.add(key)
        if source != scene_refs[key]['image']:
            raise ValueError('Obrázek nepatří k referenci tohoto objektu.')
        name = ', '.join(scene_refs[key]['objects']) or scene_refs[key]['name']
        if source in seen_images:
            continue
        seen_images.add(source)
        references.append(gen.inspect_reference('/my-red-star/' + source,
                          f'podklad-{len(references) + 1}: {name}', 'carousel', root=root))
    if len(references) > 16:
        raise ValueError('OpenAI kompozice podporuje nejvýše 16 různých podkladů.')
    panel = doc.find(f"windows/window[@id='{identifier}']")
    if not direct:
        from render.scene_description import simplify
        simplify(panel)
    raw = xml.window_manifest(panel)[identifier]
    context = None
    inherited = None
    if direct:
        from .composition_components import display_drawing
        from .object_style import safe_path
        source = request['composition']
        if (style != 'foglar' or not isinstance(source, dict) or set(source) != {'image','sha256'}
                or not isinstance(source['image'], str) or not isinstance(source['sha256'], str)):
            raise ValueError('Přímý převod vyžaduje Foglar a image/sha256 uložené kompozice.')
        current = display_drawing(root,doc,identifier)
        if current is None or current.get('image') != source['image']:
            raise planning.ResourceConflict('composition_changed','Vybraná kompozice v XML se změnila. Obnov detail.',[page])
        from render.assets import resolve
        if layer_editor.revision(resolve(root, safe_path(root,source['image'])).read_bytes()) != source['sha256']:
            raise planning.ResourceConflict('composition_changed','Obrázek kompozice se změnil. Obnov detail.',[page])
        context = gen.inspect_reference('/my-red-star/'+source['image'], 'existing-composition', 'composition', root=root)
        references = [context]
        inherited = composition_snapshot.find(doc.find(f"windows/window[@id='{identifier}']"),
                                               source['image'], context.sha256, root=root)
        if inherited and inherited['Entry'] is not None:
            raw = inherited['Entry']
    entry = gen.validate_entry(path, identifier, raw, resolve_sources=False,
                               root=root, composition_style=style)
    if not entry.output_path.is_relative_to(root/'03_composition'):
        raise ValueError('Kompozice musí být v 03_composition.')
    directory = entry.output_path.parent
    number = 2
    basename = scene_basename(identifier, entry.raw)
    output = directory / f'{basename}-{number:02d}.png'
    # Keep even unrendered files and reserved XML output paths intact.
    reserved = {n.get('image', '').removeprefix('/my-red-star/') for n in doc.iter()}
    reserved.update(n.get('output', '').removeprefix('/my-red-star/') for n in doc.iter())
    from render.assets import occupied
    while occupied(root, output) or output.is_symlink() or output.relative_to(root).as_posix() in reserved:
        number += 1
        output = directory / f'{basename}-{number:02d}.png'
    frozen = (composition_snapshot.capture(root, doc, identifier, entry.raw, output)
              if not direct or (inherited and inherited['Entry'] is not None) else None)
    raw = copy.deepcopy(entry.raw)
    raw['Output'] = '/my-red-star/' + output.relative_to(root).as_posix()
    # Only selected carousel files are uploaded. Retain each selected Source's
    # object binding, including several objects sharing one deduplicated file.
    by_source = {ref.manifest_path: ref for ref in references} if not direct else {}
    objects = []
    for original_object, obj in zip(entry.objects, raw['Objects'], strict=True):
        reference = by_source.get(obj.get('Source'))
        if reference is None:
            obj.pop('Source', None)
        objects.append(replace(original_object, raw=obj, reference=reference))
    instructions = entry.composition if 'Description' in raw else ([
        'Převeď přiloženou hotovou kompozici do Foglaru podle společné definice média. '
        'Zachovej původní scénu, kameru, výřez, proporce, polohy, pózy, kontakty, překryvy '
        'a stav obličeje postav. Měň pouze výtvarný rukopis. '
        'XML popisuje totožnost objektů; hotový obraz určuje jejich geometrii.'
    ] if direct else entry.composition + [
        'Přiložené podklady pocházejí z karuzelu tohoto okna. Všechny použij v jejich přidělených rolích '
        'podle společných pravidel závaznosti předloh: u postav je dovolena zadaná změna pózy, '
        'u pevných objektů a prostředí změna pohledu při zachování jejich fyzické geometrie. '
        'Source u objektu přímo určuje jeho konkrétní přiložený obrázek. Doplňkové přílohy upřesňují '
        'identitu, vzhled a prostředí scény. Mohou obsahovat alternativní kresby stejného '
        'objektu nebo celé předchozí kompozice: neduplikuj proto postavy ani scény. '
        'Sestav jednu novou soudržnou kompozici podle Objects, Camera a zadání. '
        'Samostatné obrázky nejsou koláž ani další objekty. Jejich původní rozlišení a '
        'rozměry neurčují vzájemné měřítko postav.'
    ])
    raw['Composition'] = instructions
    entry = replace(entry, raw=raw, objects=objects, output_path=output, references=references,
                    composition=instructions, scene_context=context, composition_inputs=frozen)
    from .foglar import attach_style_references
    entry = attach_style_references(entry, gen.inspect_reference, root)
    return path, before, doc, entry


def generate(root, page, window, request, style, dry_run, gen):
    root = Path(root).resolve()
    with planning.locked(root):
        path, before, doc, entry = prepare(root, page, window, request, style, gen)
        audit_parent = root/'cache/openai'/entry.name
        audit_parent.mkdir(parents=True, exist_ok=True)
        os.environ['OPENAI_AUDIT_DIR'] = tempfile.mkdtemp(prefix='carousel-', dir=audit_parent)
        gen.main(['--dry-run'] if dry_run else [], prepared_entry=entry)
        result = {'status': 'dry-run' if dry_run else 'generated',
                  'output': entry.output_path.relative_to(root).as_posix(),
                  'references': [r.manifest_path for r in entry.references],
                  'audit': gen.audit_root(entry).relative_to(root).as_posix()}
        if dry_run:
            return result
        if path.read_bytes() != before:
            raise planning.ResourceConflict('page_changed', 'Stránka se během generování změnila. Nový PNG je uložen, XML zůstalo beze změny.', [page])
        panel = doc.find(f"windows/window[@id='{entry.name}']")
        geometry = panel.find('geometry')
        position = geometry.find('position')
        with Image.open(entry.output_path) as image:
            width, height = image.size
        factor = width / entry.width
        if factor < 2 or abs(height / entry.height - factor) > 1e-9:
            raise ValueError('Nová kompozice nemá požadované rozlišení nebo poměr stran.')
        render = doc.find('render')
        key = entry.output_path.stem + '-composition'
        used = {n.get('key') for n in render} | {n.get('id') for n in render}
        while key in used:
            key += '-new'
        layer = ET.Element('layer', key=key, id=key, window=entry.name, kind='object',
                           image=result['output'], disabled='true', anchor='top_left',
                           x=position.get('x'), y=position.get('y'), scale=format(1/factor, '.15g'))
        ET.SubElement(layer, 'nativeSize', width=str(width), height=str(height))
        if entry.raw.get('Creation'):
            from render.creation import write as write_creation
            write_creation(layer,entry.raw['Creation'])
        for tag in ('clip', 'clipPolygon'):
            if geometry.find(tag) is not None:
                layer.append(copy.deepcopy(geometry.find(tag)))
        frame = next((n for n in render if n.get('window') == entry.name
                      and n.get('image', '').startswith('04_objects/frames/')), None)
        render.insert(list(render).index(frame) if frame is not None else len(render), layer)
        composition_snapshot.record(root, doc, entry.name, entry.output_path, entry.composition_inputs,
                                    derived_from=entry.scene_context.manifest_path if entry.scene_context else None)
        from render.quality import update_page
        update_page(doc, root, only=[result['output']])
        from .composition_drafts import publish
        publish(root, path, doc, before, entry.name, entry.output_path, gen.audit_root(entry))
        result.update(integration={'status': 'added-disabled', 'key': key},
                      state=layer_editor.state(root, page, window))
        return result
