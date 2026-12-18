"""Generate a window composition and bind an unconfigured XML render slot."""
from __future__ import annotations

import copy
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET

from PIL import Image
from render import xml
from render.composition import select_path, path_style
from . import pipeline


def plan_binding(root, path, identifier, output, *, before=None):
    """Prepare a first binding only; authored artwork and transforms are authoritative."""
    root,path,output=Path(root).resolve(),Path(path).resolve(),Path(output).resolve()
    before = path.read_bytes() if before is None else before
    if path.suffix != '.xml':
        return None, 'legacy manifest: automatic placement requires page XML version 2'
    page = xml.parse(before)
    if page.tag != 'page' or page.get('version') != '2':
        return None, 'legacy manifest: automatic placement requires page XML version 2'
    windows = xml.page_windows(page)
    window = windows[identifier]
    render = page.find('render')
    image = output.relative_to(root).as_posix()
    members = [layer for layer in render if layer.get('window') == identifier]
    # Even disabled passes are deliberate choices. Never re-enable/reposition them.
    if any(layer.get('image') == image for layer in members):
        return None, 'composition already configured; placement and activation retained'
    is_frame = lambda layer: layer.get('image', '').startswith('04_objects/frames/')
    if any(layer.get('image') and not is_frame(layer) for layer in members):
        return None, 'window already uses artwork; existing layers retained'
    slots = [layer for layer in members if not layer.get('image')
             and layer.get('description') == 'true' and layer.get('disabled') != 'true']
    if len(slots) > 1:
        raise ValueError(f'{identifier}: ambiguous description slots; select the composition layer in XML')
    if members and not slots and any(not is_frame(layer) for layer in members):
        return None, 'window has an explicitly disabled or custom slot; retained'
    if slots:
        layer = slots[0]
    else:
        keys = {layer.get('key') for layer in render}
        ids = {layer.get('id') for layer in render}
        base = f'{identifier}-composition'; key = base; number = 2
        while key in keys or key in ids:
            key = f'{base}-{number:02d}'; number += 1
        layer = ET.Element('layer', key=key, id=key, window=identifier, kind='object')
        # Put first artwork immediately before its frame; keep every other layer in order.
        frame = next((item for item in members if is_frame(item)), None)
        render.insert(list(render).index(frame) if frame is not None else len(render), layer)
    geometry = window.find('geometry')
    position, size = geometry.find('position'), geometry.find('size')
    layer.set('image', image)
    layer.attrib.pop('description', None)
    # Placeholder coordinates are text bounds, not a previously authored image transform.
    for attr in ('anchorX', 'anchorY', 'scale', 'scaleX', 'scaleY'):
        layer.attrib.pop(attr, None)
    layer.set('anchor', 'top_left')
    layer.set('x', position.get('x')); layer.set('y', position.get('y'))
    layer.set('rotation', '0'); layer.set('flipX', 'false'); layer.set('flipY', 'false')
    # Image generation fits the output to this aperture; final native size is checked below.
    layer.set('scale', '1')
    if layer.find('clip') is None and layer.find('clipPolygon') is None:
        for tag in ('clip', 'clipPolygon'):
            if geometry.find(tag) is not None: layer.append(copy.deepcopy(geometry.find(tag)))
    if layer.find('clip') is None and layer.find('clipPolygon') is None:
        x,y = float(position.get('x')),float(position.get('y'))
        ET.SubElement(layer,'clip',x0=str(x),y0=str(y),
                      x1=str(x+float(size.get('width'))),y1=str(y+float(size.get('height'))))
    for child in list(layer):
        if child.tag in ('nativeSize','nineSlice'):layer.remove(child)
    window.find('generation').set('output', '/my-red-star/' + image)
    composition = window.find('generation/composition')
    if composition is not None: composition.set('status','generated')
    return (page, layer), 'composition bound to window'


def render_preview(root, path, document, *, max_size=0, crop=None, image_format='PNG'):
    """Use the shared raster engine, including frame/description paint semantics."""
    from .proof_cache import page_proof, screen_key
    from . import preview_cache
    options = dict(max_size=max_size, crop=crop, image_format=image_format)
    cache_key = screen_key(root, path, document, **options)
    cached = preview_cache.read(root, cache_key)
    if cached is not None:
        return cached
    image, dpi = page_proof(root, path, document)
    if crop is not None:
        image = image.crop(crop)
    if max_size:
        image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    from .preview_images import encode
    result = encode(image, image_format, dpi=dpi)
    if cache_key is not None and cache_key == screen_key(root, path, document, **options):
        preview_cache.write(root, cache_key, result)
    return result


def atomic_bytes(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as file:
        temporary = Path(file.name)
        file.write(data)
    try: temporary.replace(path)
    finally: temporary.unlink(missing_ok=True)


def integrate(root, path, identifier, output, *, before=None, audit=None, generation_inputs=None):
    """Bind/render an existing generated PNG without making another API request."""
    root,path,output = Path(root).resolve(),Path(path).resolve(),Path(output).resolve()
    if not path.is_relative_to(root) or not output.is_relative_to(root/'03_composition'):
        raise ValueError('Composition/page paths must stay in the project')
    before = path.read_bytes() if before is None else before
    if path.read_bytes() != before:
        raise ValueError('Page XML changed during generation; PNG saved, XML not overwritten')
    binding,reason = plan_binding(root,path,identifier,output,before=before)
    if path.suffix != '.xml':return {'status':'image-only','reason':reason}
    page = xml.parse(before)
    if page.tag != 'page' or page.get('version') != '2':
        return {'status':'image-only','reason':reason}
    if binding:
        page,layer = binding
        size = page.find(f"windows/window[@id='{identifier}']/geometry/size")
        with Image.open(output) as image:
            width, height = int(size.get('width')), int(size.get('height'))
            factor = image.width / width
            if factor < 1 or abs(image.height / height - factor) > 1e-9:
                raise ValueError('Generated composition canvas differs from the window aspect/size; review placement before binding')
            layer.set('scale', format(1/factor, '.15g'))
            ET.SubElement(layer, 'nativeSize', width=str(image.width), height=str(image.height))
        from render.quality import update_page
        update_page(page, root)
    if generation_inputs is not None:
        from render.composition_snapshot import record
        record(root, page, identifier, output, generation_inputs['Entry'],
               derived_from=generation_inputs.get('DerivedFrom'))
    proposed = xml.serialize_preserving_snapshots(page,before,allow_new=True).encode() if binding or generation_inputs is not None else before
    from render.edit import validate_page_change
    validate_page_change(root,path,proposed,before=before)
    printed = root/'06_print'/f'{page.get("id")}.png'
    print_before = printed.read_bytes() if printed.exists() else None
    preview = render_preview(root,path,proposed)
    if audit is not None:
        audit.mkdir(parents=True,exist_ok=True)
        (audit/'before-page.xml').write_bytes(before)
        (audit/'proposed-page.xml').write_bytes(proposed)
        (audit/'page.png').write_bytes(preview)
    if path.read_bytes() != before or (printed.read_bytes() if printed.exists() else None) != print_before:
        raise ValueError('Page XML or print changed while rendering; current files retained')
    try:
        if proposed != before: atomic_bytes(path,proposed)
        atomic_bytes(printed,preview)
    except Exception:
        if proposed != before and path.read_bytes() == proposed: atomic_bytes(path,before)
        raise
    result={'status':'integrated' if binding else 'retained','reason':reason,
            'page':str(path.relative_to(root)),'print':str(printed.relative_to(root))}
    if audit is not None:(audit/'integration.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def reference_filenames(references):
    """Keep original filenames where unique, including on case-insensitive filesystems."""
    result, used = {}, set()
    for ref in references:
        name = ref.local_path.name
        stem, suffix = Path(name).stem, Path(name).suffix
        number = 2
        while name.casefold() in used:
            name = f'{stem}-{number:02d}{suffix}'
            number += 1
        result[ref.object_name] = name
        used.add(name.casefold())
    return result


def export_prompt_references(entry, names):
    """Refresh references in the window Downloads folder; retain all other files."""
    # Read and verify before creating a directory. Avoid exporting changed source bytes.
    contents = {}
    for ref in entry.references:
        data = ref.local_path.read_bytes()
        if hashlib.sha256(data).hexdigest() != ref.sha256:
            raise ValueError('Reference se během sestavování promptu změnila; požadavek zopakuj.')
        contents[names[ref.object_name]] = data
    downloads = Path.home()/'Downloads'
    downloads.mkdir(parents=True, exist_ok=True)
    folder = downloads/entry.name
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise ValueError('Cíl exportu musí být běžná složka v Downloads.')
    for name in contents:
        target = folder/name
        if target.is_symlink() or (target.exists() and not target.is_file()):
            raise ValueError(f'Cíl reference není běžný soubor: {name}')
    # Finish every copy before replacing any existing reference. Failed staging
    # leaves the existing folder untouched; replacement of each PNG is atomic.
    with tempfile.TemporaryDirectory(prefix='.composition-', dir=downloads) as staging:
        staged = Path(staging)
        for name, data in contents.items():
            with (staged/name).open('xb') as output:
                output.write(data)
        folder.mkdir(exist_ok=True)
        for name in contents:
            (staged/name).replace(folder/name)
    return folder


def prompt_bundle(root, page, window, env, style=None):
    """Build a ChatGPT prompt and export its named reference images to Downloads."""
    from . import images, window_objects
    root = Path(root).resolve()
    panel = window_objects.panel(root, page, window)
    identifier = panel.get('id')
    path = xml.confined(root, f'02_pages/page{page}.xml')
    try:
        entry = images.validate_entry(path, identifier, xml.window_manifest(panel)[identifier], root=root, composition_style=style)
        if not entry.output_path.is_relative_to((root/'03_composition').resolve()):
            raise ValueError('Výstup kompozice musí být v 03_composition.')
        from .image_resolution import asset_plan
        resolution = asset_plan(entry, ppi=env.get('OPENAI_ASSET_PPI'))
        api_size = images.api_size_for_entry(entry, configured=env.get('OPENAI_IMAGE_SIZE', ''),
                                            target_size=resolution['output_px'], model=env.get('OPENAI_IMAGE_MODEL'))
        names = reference_filenames(entry.references)
        prompt = images.build_prompt(entry, reference_names=names, resolution=resolution)
    except images.AppError as exc:
        raise ValueError(str(exc)) from None
    folder = export_prompt_references(entry, names)
    return {
        'export_directory': str(folder),
        'style': path_style(entry.raw['Output']) or 'storyboard',
        'prompt': prompt,
        'attachments': [
            {'file': names[ref.object_name], 'object': ref.object_name, 'path': ref.manifest_path,
             'width': ref.width, 'height': ref.height, 'sha256': ref.sha256}
            for ref in entry.references
        ],
        'output': {'path': '/my-red-star/' + entry.output_path.relative_to(root).as_posix(),
                   'width': resolution['output_px'][0], 'height': resolution['output_px'][1], 'format': 'png'},
        'raster_resolution': resolution,
        'api_size': api_size,
        'instructions': [
            f'Zkopíruj prompt do ChatGPT a přilož obrázky ze složky {folder}. '
            'Zachovej jejich názvy; pořadí nahrání nerozhoduje.',
            'Výstupní rozměry jsou XML okno násobené rezervou rozlišení; watercolor standardně 600 PPI.',
            'API pipeline převede výsledek na RGBA, pouze zmenší a vystředěně ořízne '
            f"na {resolution['output_px'][0]} × {resolution['output_px'][1]} px. Malý výstup odmítne. "
            'Jiný poměr stran proto může oříznout obsah.',
            'Ruční stažení tento krok automaticky neprovede. Před integrací musí mít PNG rozměry '
            'output.width × output.height; tento GET exportuje jen reference, nevytváří výslednou kompozici.',
        ],
    }


def _composition_state(root, page, window, style=None):
    """Resolve one logical composition across both page XML and raster storage.

    The create-only guard must not be bypassable by deleting only the PNG. A
    composition therefore exists when either its raster exists *or* the page XML
    still records the generated/bound composition for the requested style.
    """
    root = Path(root).resolve()
    path = xml.confined(root, f'02_pages/page{page}.xml')
    if not path.is_file():
        raise FileNotFoundError('Stránka neexistuje.')
    before = path.read_bytes()
    document = xml.parse(before)
    identifier = f'P{page}W{window}'
    panel = document.find(f"windows/window[@id='{identifier}']")
    if panel is None:
        raise FileNotFoundError('Okno neexistuje.')
    generation = panel.find('generation')
    if generation is None or not generation.get('output'):
        raise ValueError(f'{identifier}: chybí generation@output v XML.')
    selected = select_path(generation.get('output'), style).removeprefix('/my-red-star/')
    output = xml.confined(root, selected)
    composition_root = (root/'03_composition').resolve()
    if not output.is_relative_to(composition_root):
        raise ValueError('Výstup kompozice musí být v 03_composition.')
    relative = output.relative_to(root).as_posix()
    selected_style = path_style(relative)

    # A generated composition layer is logical state even when its PNG has been
    # deleted manually. Restrict the check to the requested style so storyboard
    # and watercolor can still be generated independently.
    layers = []
    for layer in document.findall('render/layer'):
        image = layer.get('image', '')
        if layer.get('window') != identifier or not image.startswith('03_composition/'):
            continue
        if path_style(image) != selected_style:
            continue
        primary = image == relative or layer.get('id') == f'{identifier}-composition' \
            or layer.get('key') == f'{identifier}-composition'
        if primary:
            layers.append(layer)

    marker = generation.find('composition')
    generation_output = generation.get('output').removeprefix('/my-red-star/')
    generated_marker = bool(
        marker is not None
        and marker.get('status') in ('generated', 'approved')
        and path_style(generation_output) == selected_style
    )
    candidates = [output]
    for layer in layers:
        image = layer.get('image', '')
        if image:
            candidate = xml.confined(root, image)
            if candidate not in candidates:
                candidates.append(candidate)
    from render.assets import resolve
    physical = [candidate for candidate in candidates if resolve(root,candidate).exists() or candidate.is_symlink()]
    logical = bool(layers or generated_marker)
    return {
        'root': root, 'path': path, 'before': before, 'document': document,
        'identifier': identifier, 'panel': panel, 'generation': generation,
        'marker': marker, 'output': output, 'relative': relative, 'style': selected_style,
        'layers': layers, 'physical': physical, 'logical': logical,
        'exists': bool(physical or logical),
    }


def check_creation(root, page, window, style=None):
    """HTTP create-only preflight using both raster and XML state."""
    from .planning import ResourceConflict
    state = _composition_state(root, page, window, style)
    if not state['exists']:
        from render.composition import STYLES
        existing=None
        for other in STYLES:
            if other==state['style']:continue
            candidate=_composition_state(root,page,window,other)
            if candidate['exists']:existing=candidate;break
        if existing is not None:
            raise ResourceConflict('composition_exists',
                f"Kompozice {state['identifier']} už existuje. Okno má jednu kompozici; výtvarný styl vybírá vrstvy.",[page])
    if state['exists']:
        sources = []
        if state['physical']:
            sources.append('PNG')
        if state['logical']:
            sources.append('XML')
        detail = ' + '.join(sources)
        raise ResourceConflict(
            'composition_exists',
            f"Kompozice {state['identifier']} už existuje ({detail}). "
            'Před novým generováním ji explicitně zazálohuj nebo smaž.',
            [page],
        )
    return state['output']


def _restore_description_slot(document, identifier, target_image, target_style):
    """Remove generated raster metadata and leave a clean generation placeholder."""
    panel = document.find(f"windows/window[@id='{identifier}']")
    render = document.find('render')
    if panel is None or render is None:
        raise ValueError(f'{identifier}: stránka nemá očekávanou strukturu windows/render.')
    geometry = panel.find('geometry')
    if geometry is None:
        raise ValueError(f'{identifier}: chybí geometry.')

    candidates = []
    for layer in list(render):
        image = layer.get('image', '')
        if layer.get('window') != identifier or not image.startswith('03_composition/'):
            continue
        if path_style(image) != target_style:
            continue
        if image == target_image or layer.get('id') == f'{identifier}-composition' \
                or layer.get('key') == f'{identifier}-composition':
            candidates.append(layer)

    # Reuse the first composition slot so its paint-order position stays stable;
    # discard every raster-derived attribute/child instead of carrying stale
    # native size, scale, DPI/provenance-like fields into the next generation.
    if candidates:
        slot = candidates[0]
        for duplicate in candidates[1:]:
            render.remove(duplicate)
        key = slot.get('key') or f'{identifier}-description'
        index = list(render).index(slot)
        render.remove(slot)
        slot = ET.Element('layer', key=key, window=identifier,
                          id=f'{identifier}-composition', description='true')
        render.insert(index, slot)
    else:
        slot = next((layer for layer in render
                     if layer.get('window') == identifier
                     and layer.get('description') == 'true'
                     and layer.get('id') == f'{identifier}-composition'), None)
        if slot is None:
            keys = {layer.get('key') for layer in render}
            key = f'{identifier}-description'
            number = 2
            while key in keys:
                key = f'{identifier}-description-{number:02d}'
                number += 1
            slot = ET.Element('layer', key=key, window=identifier,
                              id=f'{identifier}-composition', description='true')
            members = [layer for layer in render if layer.get('window') == identifier]
            frame = next((layer for layer in members
                          if layer.get('image', '').startswith('04_objects/frames/')), None)
            render.insert(list(render).index(frame) if frame is not None else len(render), slot)
        else:
            # Existing clean placeholder may still carry attributes from an older
            # implementation. Normalize it to the current planner contract.
            key = slot.get('key') or f'{identifier}-description'
            index = list(render).index(slot)
            render.remove(slot)
            slot = ET.Element('layer', key=key, window=identifier,
                              id=f'{identifier}-composition', description='true')
            render.insert(index, slot)

    for tag in ('clip', 'clipPolygon'):
        node = geometry.find(tag)
        if node is not None:
            slot.append(copy.deepcopy(node))
    if slot.find('clip') is None and slot.find('clipPolygon') is None:
        position, size = geometry.find('position'), geometry.find('size')
        if position is None or size is None:
            raise ValueError(f'{identifier}: geometry potřebuje position a size.')
        x, y = float(position.get('x')), float(position.get('y'))
        ET.SubElement(slot, 'clip', x0=str(x), y0=str(y),
                      x1=str(x+float(size.get('width'))),
                      y1=str(y+float(size.get('height'))))
    return slot


def _backup_paths(output):
    """Return the next immutable PnWm_VNN PNG/XML pair; V01 is the live asset."""
    parent = output.parent
    from render.assets import occupied, DIRECTORIES
    root = next((p.parent for p in output.parents if p.name in DIRECTORIES),None)
    stem = output.stem
    pattern = re.compile(re.escape(stem) + r'_V([0-9]+)\.(?:png|xml)$', re.IGNORECASE)
    versions = [1]
    if parent.is_dir():
        for path in parent.iterdir():
            match = pattern.fullmatch(path.name)
            if match:
                versions.append(int(match.group(1)))
    version = max(versions) + 1
    while True:
        label = f'V{version:02d}'
        png = parent/f'{stem}_{label}.png'
        snapshot = parent/f'{stem}_{label}.xml'
        if not ((occupied(root,png) if root else png.exists()) or png.is_symlink() or snapshot.exists() or snapshot.is_symlink()):
            return version, png, snapshot
        version += 1


def remove_composition(root, page, window, style=None, *, backup=False):
    """Explicitly remove a composition, optionally archiving PNG + exact page XML.

    Source instructions and generation@output are retained so a subsequent POST
    can create the composition again. Raster-derived render state is reset to a
    clean description slot and composition status is returned to ``planned``.
    """
    from .planning import ResourceConflict, locked
    root = Path(root).resolve()
    with locked(root):
        state = _composition_state(root, page, window, style)
        if not state['exists']:
            raise FileNotFoundError('Kompozice neexistuje.')
        output = state['output']
        if output.is_symlink():
            raise ValueError('Kompozice nesmí být symbolický odkaz.')
        output_before = output.read_bytes() if output.is_file() else None
        if backup and output_before is None:
            raise ResourceConflict(
                'composition_backup_missing_png',
                f"Kompozice {state['identifier']} je evidovaná v XML, ale její PNG chybí; "
                'pro vyčištění použij delete bez backupu.', [page])

        document = xml.parse(state['before'])
        panel = document.find(f"windows/window[@id='{state['identifier']}']")
        generation = panel.find('generation')
        target_style = state['style']
        _restore_description_slot(document, state['identifier'], state['relative'], target_style)
        marker = generation.find('composition')
        if marker is not None:
            for selected in marker.findall('selected'):
                if selected.get('source', '').removeprefix('/my-red-star/') == state['relative']:
                    marker.remove(selected)
        current_style = path_style(generation.get('output', '').removeprefix('/my-red-star/'))
        if marker is not None and current_style == target_style:
            marker.set('status', 'planned')
        proposed = xml.serialize(document).encode()

        # Validate and render before mutating canonical files. This catches an
        # invalid reset without losing the existing composition.
        from render.edit import validate_page_change
        validate_page_change(root, state['path'], proposed, before=state['before'])
        preview = render_preview(root, state['path'], proposed)
        printed = root/'06_print'/f'{document.get("id")}.png'
        print_before = printed.read_bytes() if printed.is_file() else None

        backup_png = backup_xml = None
        version = None
        if backup:
            version, backup_png, backup_xml = _backup_paths(output)

        written_backups = []
        page_written = print_written = False
        try:
            if backup:
                atomic_bytes(backup_png, output_before)
                written_backups.append(backup_png)
                atomic_bytes(backup_xml, state['before'])
                written_backups.append(backup_xml)
            if state['path'].read_bytes() != state['before']:
                raise ValueError('Page XML se během mazání změnilo; nic nebylo odstraněno.')
            if output_before is None and (output.exists() or output.is_symlink()):
                raise ResourceConflict('composition_changed',
                    'PNG kompozice mezitím vzniklo; nic nebylo odstraněno.', [page])
            if output_before is not None and output.read_bytes() != output_before:
                raise ValueError('PNG kompozice se během mazání změnilo; nic nebylo odstraněno.')
            if proposed != state['before']:
                atomic_bytes(state['path'], proposed)
                page_written = True
            atomic_bytes(printed, preview)
            print_written = True
            if output_before is not None:
                output.unlink()
        except Exception:
            if page_written:
                atomic_bytes(state['path'], state['before'])
            if print_written:
                if print_before is None:
                    printed.unlink(missing_ok=True)
                else:
                    atomic_bytes(printed, print_before)
            for path in reversed(written_backups):
                path.unlink(missing_ok=True)
            raise

        result = {
            'status': 'backed-up-and-deleted' if backup else 'deleted',
            'page': str(state['path'].relative_to(root)),
            'window': state['identifier'],
            'style': target_style,
            'deleted_output': str(output.relative_to(root)),
            'png_deleted': output_before is not None,
            'print': str(printed.relative_to(root)),
        }
        if backup:
            result['backup'] = {
                'version': version,
                'png': str(backup_png.relative_to(root)),
                'xml': str(backup_xml.relative_to(root)),
            }
        return result


def generate(args, *, generator=None):
    from .planning import locked
    gen = generator or pipeline.gen
    with locked(gen.ROOT):
        return _generate(args, generator=gen)


def _generate(args, *, generator):
    gen = generator or pipeline.gen
    page,window=gen.env_positive_int('OPENAI_PAGE', minimum=0),gen.env_positive_int('OPENAI_WINDOW')
    style = os.getenv('OPENAI_COMPOSITION_STYLE') or None
    if getattr(args, 'create_only', False):
        check_creation(gen.ROOT, page, window, style)
    path=gen.window_manifest_path(page,window);identifier=f'P{page}W{window}'
    raw=gen.load_manifest(path)
    if identifier not in raw:gen.fail(f'Missing {identifier} in {path}')
    context_path = os.getenv('OPENAI_COMPOSITION_CONTEXT_IMAGE', '').strip()
    entry=gen.validate_entry(path,identifier,raw[identifier],composition_style=style,
                             resolve_sources=not bool(context_path))
    if context_path:
        context = gen.inspect_reference(context_path, 'rendered-scene', 'OPENAI_COMPOSITION_CONTEXT_IMAGE', root=gen.ROOT)
        if context.width * entry.height != context.height * entry.width:
            gen.fail('Composition context must have the exact window aspect ratio; export the Layers window aperture.')
        entry = replace(entry, references=[context], scene_context=context)
        from .foglar import attach_style_references
        entry = attach_style_references(entry, gen.inspect_reference, gen.ROOT)
    if not entry.output_path.is_relative_to((gen.ROOT/'03_composition').resolve()):
        gen.fail('make composition requires Output in 03_composition')
    before=path.read_bytes()
    generation_inputs = None
    if path.suffix == '.xml':
        from render import composition_snapshot
        document = xml.parse(before)
        from render.protection import assert_unlocked
        assert_unlocked(document, identifier)
        frozen = composition_snapshot.capture(gen.ROOT, document, identifier, entry.raw, entry.output_path)
        if context_path:
            inherited = (composition_snapshot.find(document.find(f"windows/window[@id='{identifier}']"),
                         context.manifest_path, context.sha256, root=gen.ROOT)
                         if context.manifest_path.startswith('/my-red-star/03_composition/') else None)
            frozen = (composition_snapshot.capture(gen.ROOT, document, identifier, inherited['Entry'], entry.output_path)
                      if inherited and inherited['Entry'] is not None else None)
        generation_inputs = {'Entry': frozen}
        if context_path and context.manifest_path.startswith('/my-red-star/03_composition/'):
            generation_inputs['DerivedFrom'] = context.manifest_path
    # Resolve ambiguity before spending an API call. Legacy imports stay image-only.
    plan_binding(gen.ROOT,path,identifier,entry.output_path,before=before)
    flags=(['--dry-run'] if args.dry_run else [])+(['--overwrite'] if args.overwrite else [])
    gen.main(flags, prepared_entry=entry)
    if args.dry_run:
        return {'status': 'dry-run', 'audit': str(gen.audit_root(entry).relative_to(gen.ROOT))}
    audit=gen.audit_root(entry)/'integration'
    result=integrate(gen.ROOT,path,identifier,entry.output_path,before=before,audit=audit,
                     generation_inputs=generation_inputs)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return {'status': 'generated', 'output': str(entry.output_path.relative_to(gen.ROOT)),
            'integration': result, 'audit': str(audit.relative_to(gen.ROOT))}


def main(argv=None):
    from .command import image_main
    image_main(generate,argv)


if __name__ == '__main__':main()
