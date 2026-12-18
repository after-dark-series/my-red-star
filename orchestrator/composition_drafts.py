"""Replace unaccepted composition drafts and recover missing scene PNGs."""
from pathlib import Path

from render import xml
from render import assets
from render.composition import path_style, STYLES
from render.edit import save_page, validate_page_change
from .composition import atomic_bytes


def _scene(source):
    return any(source.startswith(f'03_composition/{style}/') for style in STYLES)


def reset_missing(root, doc, identifier):
    """Prepare a text fallback in memory; callers own any canonical publication."""
    root = Path(root)
    panel = doc.find(f"windows/window[@id='{identifier}']")
    render = doc.find('render')
    missing = []
    active = False
    for node in list(render):
        source = node.get('image', '')
        if (node.get('window') == identifier and _scene(source)
                and not assets.resolve(root, source).exists() and not assets.local_record(root, source)):
            missing.append(source)
            active |= node.get('disabled') != 'true'
            render.remove(node)
    composition = panel.find('generation/composition')
    if composition is not None:
        for node in composition.findall('selected'):
            source = node.get('source', '').removeprefix('/my-red-star/')
            if not assets.resolve(root, source).exists() and not assets.local_record(root, source):
                composition.remove(node)
        if active:
            composition.set('status', 'planned')
    for node in render:
        if node.get('window') == identifier and node.get('compositionSource') in missing:
            node.set('disabled', 'true')
    if active and panel.get('renderMode') != 'layers' and not any(
            n.get('window') == identifier and _scene(n.get('image', ''))
            and n.get('disabled') != 'true' for n in render):
        slot = next((n for n in render if n.get('window') == identifier
                     and n.get('description') == 'true'), None)
        if slot is None:
            from .composition import _restore_description_slot
            slot = _restore_description_slot(doc, identifier, missing[0], path_style(missing[0]))
        slot.set('disabled', 'false')
    return missing


def _referenced(doc, source, identifier, *, own=False):
    def visit(node):
        if node.tag in ('snapshot', 'printQuality'):
            return False
        if (own and node.tag == 'layer' and node.get('window') == identifier
                and node.get('image') == source and node.get('disabled') == 'true'
                and not node.get('compositionRole') and node.get('layersDisabled') != 'false'):
            return False
        if any(node.get(k, '').removeprefix('/my-red-star/') == source
               for k in ('source', 'image', 'output', 'compositionSource')):
            return True
        return any(visit(child) for child in node)
    return visit(doc)


def replacements(root, doc, identifier, output):
    """Only local jobs known never to have been used or explicitly kept qualify."""
    from .composition_jobs import records, status
    source = output.relative_to(root).as_posix()
    candidates = []
    for path, job in records(root):
        if (f'P{job["page"]}W{job["window"]}' != identifier
                or job['style'] != path_style(source) or job.get('decision') not in (None, 'discarded')):
            continue
        current = status(path, job)
        old = current.get('image')
        if current['status'] not in ('ready', 'resolved') or not old or old == source or _referenced(doc, old, identifier, own=True):
            continue
        if any(_referenced(xml.read(page), old, identifier) for page in (root/'02_pages').glob('page*.xml')
               if page.stem != doc.get('id')):
            continue
        target = xml.confined(root, old)
        if target.is_symlink():
            continue
        candidates.append((path, job, target, target.read_bytes() if target.is_file() else None))
    return candidates


def publish(root, path, doc, before, identifier, output, audit):
    """Retire old drafts only with a successfully validated new inactive result."""
    from . import composition_jobs as jobs
    with jobs.locked(root):
        from .asset_storage import enabled
        old = [] if enabled(root) else replacements(root, doc, identifier, output)
        sources = {target.relative_to(root).as_posix() for _, _, target, _ in old}
        for node in list(doc.find('render')):
            if node.get('window') == identifier and node.get('image') in sources:
                doc.find('render').remove(node)
        quality = doc.find('printQuality')
        if quality is not None:
            for node in list(quality):
                if node.get('image') in sources:
                    quality.remove(node)
        proposed = xml.serialize_preserving_snapshots(doc,before,allow_new=True).encode()
        validate_page_change(root, path, proposed, before=before,
                             files={target:None for _, _, target, _ in old})
        # Retain a recoverable local copy, separate from the canonical artwork.
        if old:
            atomic_bytes(audit/'replaced/page.xml', before)
            for _, _, target, data in old:
                if data is not None:
                    atomic_bytes(audit/'replaced'/target.name, data)
        removed, changed = [], []
        try:
            for record, job, target, data in old:
                if (target.read_bytes() if target.is_file() else None) != data:
                    raise ValueError('Předchozí návrh se mezitím změnil; nebyl nahrazen.')
            save_page(root, path, proposed, before=before)
            for record, job, target, data in old:
                if data is not None:
                    target.unlink(); removed.append((target, data))
                changed.append((record, record.read_bytes()))
                jobs.write(record, {**job, 'decision':'superseded',
                                    'replaced_by':output.relative_to(root).as_posix()})
        except Exception:
            for target, data in removed:
                atomic_bytes(target, data)
            for record, data in changed:
                atomic_bytes(record, data)
            if path.read_bytes() == proposed:
                validate_page_change(root, path, before, before=before)
                atomic_bytes(path, before)
            raise
