"""Shared pre-publication guard for canonical page XML and staged artwork.

Keep existing quality debt readable, but never publish a new invalid placement.
Validation is side-effect free; callers retain their existing transaction/rollback.
"""
from contextlib import contextmanager
import hashlib
import json
import os
import math
from pathlib import Path
import shutil
import tempfile

from . import xml
from .quality import read_policy
from .resolution import audit_page, read_registry


class PrintQualityError(ValueError):
    status = 422
    code = 'print_quality_violation'


def signature(node):
    if node is None:
        return None
    return (node.tag, tuple(sorted(node.attrib.items())),
            (node.text or '').strip(), tuple(signature(child) for child in node))


def layer_signature(node, *, root=None):
    """Remembered visibility, groups and labels do not change painted content."""
    if node is None:
        return None
    metadata = {'layersDisabled', 'group', 'label', 'lazuraType', 'compositionRole', 'compositionJob', 'compositionSource', 'compositionSourceHash'}
    attributes = dict(node.attrib)
    if root is not None and attributes.get('image'):
        from .assets import relocated
        attributes['image'] = relocated(root, attributes['image']).as_posix()
    return (node.tag, tuple(sorted((k, v) for k, v in attributes.items() if k not in metadata)),
            (node.text or '').strip(), tuple(signature(child) for child in node if child.tag != 'creation'))


def render_signature(page):
    return (tuple(page.get(k) for k in ('width', 'height', 'dpi')),
            tuple(layer_signature(node) for node in page.findall('render/layer')),
            tuple((node.get('id'), node.get('renderMode'), signature(node.find('geometry')))
                  for node in page.findall('windows/window')),
            signature(page.find('printQuality')))


def working_placement_fingerprint(page, node, source_sha256):
    """Bind an explicit working-use approval to one source and placement."""
    window = page.find(f"windows/window[@id='{node.get('window')}']")
    payload = (tuple(page.get(k) for k in ('id', 'status', 'width', 'height', 'dpi')),
               read_policy(page)['minimum'],
               signature(window.find('geometry')) if window is not None else None,
               layer_signature(node), source_sha256)
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()


def _approved_working_placement(page, node, measured, approval):
    # Per-transaction author instruction, never print certification.
    if page.get('status') not in ('planned', 'generated') or not isinstance(approval, dict):
        return False
    reason = approval.get('reason')
    expected_ppi = approval.get('minimum_effective_ppi')
    return (isinstance(reason, str) and bool(reason.strip()) and
            isinstance(expected_ppi, (int, float)) and not isinstance(expected_ppi, bool) and
            math.isfinite(expected_ppi) and expected_ppi > 0 and
            math.isclose(measured['minimum_effective_ppi'], expected_ppi, abs_tol=1e-6) and
            approval.get('source_sha256') == measured.get('sha256') and
            approval.get('fingerprint') == working_placement_fingerprint(
                page, node, measured.get('sha256')))


@contextmanager
def staged_root(root, path, proposed, files):
    """Read staged assets without installing them in the live project."""
    if not files:
        yield root, path
        return
    with tempfile.TemporaryDirectory(prefix='print-quality-') as folder:
        stage = Path(folder).resolve()
        page = xml.parse(proposed)
        target = stage / path.relative_to(root)
        target.parent.mkdir(parents=True)
        target.write_bytes(proposed.encode() if isinstance(proposed, str) else proposed)
        refs = {n.get('image') for n in page.findall('render/layer') if n.get('image')}
        for name in refs:
            from .assets import resolve
            source = xml.confined(root, name)
            destination = stage / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            if source in files:
                if files[source] is not None:
                    destination.write_bytes(files[source])
            else:
                if not source.is_file() and name.startswith('05_masks/'):
                    from .masks import ensure
                    ensure(root, name)
                available = resolve(root, source)
                if available.is_file():
                    shutil.copyfile(available, destination)
        yield stage, target


def validate_page_change(root, path, proposed, *, before=None, files=None, working_approvals=None, unprotect_window=None):
    """Raise a readable 422 error before any XML/PNG publication.

    Unchanged low-resolution legacy layers may remain. A changed, newly visible
    or newly introduced deficient layer must be corrected before saving, unless
    the author explicitly approves that exact source/placement for working use.
    Such approvals do not change sampling records or strict print/commit audits.
    """
    root, path = Path(root).resolve(), Path(path).resolve()
    if not path.is_relative_to(root):
        raise ValueError('Stránka musí být uvnitř projektu.')
    page = xml.parse(proposed)
    previous = before if before is not None else (path.read_bytes() if path.exists() else None)
    old = xml.parse(previous) if previous else None
    # Legacy imports remain isolated compatibility paths, not current authoring.
    if page.tag != 'page' or page.get('version') != '2':
        if old is not None and old.get('version') == '2':
            raise PrintQualityError('Změnu nelze uložit: stránka musí zůstat v XML verze 2. XML zůstalo beze změny.')
        return
    from .composition_snapshot import retained
    if not retained(root) and next(page.iter('snapshot'), None) is not None:
        raise ValueError('Historie snapshotů je v tomto projektu vypnutá. Stránka ukládá současný draft, storyboard a kresby; staré snapshoty se neukládají.')
    xml.page_windows(page)
    files = {Path(p).resolve(): data for p, data in (files or {}).items() if Path(p).suffix.lower() == '.png'}
    from .protection import validate_change
    validate_change(root, old, page, files, unprotect=unprotect_window)
    if old is not None and render_signature(old) == render_signature(page) and not files:
        return
    policy = read_policy(page)
    minimum = policy['minimum']
    dpi = float(page.get('dpi', '300'))
    if dpi < minimum:
        raise PrintQualityError(f'Změnu nelze uložit: stránka má při zadané tiskové velikosti {dpi:g} DPI. '
                                f'Minimum je {minimum:g} DPI. XML zůstalo beze změny.')
    old_nodes = {n.get('key'): n for n in old.findall('render/layer')} if old is not None else {}
    new_nodes = {n.get('key'): n for n in page.findall('render/layer')}
    changed = {key for key, node in new_nodes.items() if layer_signature(node, root=root) != layer_signature(old_nodes.get(key), root=root)}
    for key, node in new_nodes.items():
        if key in changed and node.get('disabled') != 'true' and node.find('effects') is not None:
            raise PrintQualityError(f'Změnu vrstvy „{node.get("id", key)}“ nelze uložit: '
                                    'vliv tohoto efektu na rozlišení zatím neumíme ověřit. XML zůstalo beze změny.')
    registry = read_registry(root)
    try:
        baseline_data = previous
        if old is not None:
            baseline_page = xml.parse(previous)
            for node in baseline_page.findall('render/layer'):
                source = node.get('image', '')
                from .assets import resolve
                if source.startswith(('03_composition/', '04_objects/')) and not resolve(root, source).is_file():
                    # An externally deleted raster has no pixels to measure.
                    # The candidate still undergoes the full source/DPI check.
                    node.set('disabled', 'true')
            baseline_data = xml.serialize(baseline_page)
        baseline = audit_page(root, path, documents={path: baseline_data}, registry=registry) if old is not None else {'layers': []}
        with staged_root(root, path, proposed, files) as (candidate_root, candidate_path):
            candidate = audit_page(candidate_root, candidate_path, documents={candidate_path: proposed}, registry=registry)
    except (OSError, ValueError, RuntimeError) as exc:
        raise PrintQualityError('Změnu nelze uložit: nepodařilo se ověřit tiskové podklady. '
                                'Zkontroluj odkazy na PNG a tisková data v XML. XML zůstalo beze změny.') from exc
    prior = {layer['layer']: layer for layer in baseline['layers']}
    errors = []
    for layer in candidate['layers']:
        previous_layer = prior.get(layer['layer'])
        # Newly exposed content is a placement change even if its own XML did not change.
        same = (previous_layer is not None and layer['layer'] not in changed and
                all(previous_layer.get(k) == layer.get(k) for k in
                    ('sha256', 'effective_ppi', 'visible_alpha_sha256')) and
                old is not None and read_policy(old)['minimum'] == minimum)
        if same:
            continue
        worst = layer['minimum_effective_ppi']
        if worst < minimum - 1e-6:
            approval = (working_approvals or {}).get(layer['layer'])
            if _approved_working_placement(page, new_nodes[layer['layer']], layer, approval):
                continue
            factor = worst / minimum
            errors.append(f'Vrstva „{layer["object"]}“ má po změně {worst:.1f} DPI; minimum je {minimum:g} DPI. '
                          f'Zmenši navrženou šířku i výšku nejvýše na {math.floor(factor*10000)/100:.2f} % '
                          'nebo použij podklad s vyšším rozlišením.')
    if errors:
        raise PrintQualityError('Změnu nelze uložit. ' + ' '.join(errors) + ' XML zůstalo beze změny.')


def save_page(root, path, proposed, *, before, working_approvals=None, sync_assets=True, unprotect_window=None):
    """Public Python write API, including optimistic conflict detection."""
    path = Path(path).resolve()
    validate_page_change(root, path, proposed, before=before, working_approvals=working_approvals, unprotect_window=unprotect_window)
    if not sync_assets and (before is None or render_signature(xml.parse(before)) != render_signature(xml.parse(proposed))):
        raise ValueError('Bez synchronizace lze uložit pouze změnu, která nemění malovanou skladbu.')
    if (path.read_bytes() if path.exists() else None) != before:
        raise ValueError('Stránka se mezitím změnila. Načti ji znovu; nic nebylo uloženo.')
    data = proposed.encode() if isinstance(proposed, str) else proposed
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.page-', dir=path.parent)
    rollback = None
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        if path.exists():
            os.chmod(name, path.stat().st_mode)
        from orchestrator.asset_storage import enabled
        if before is not None and sync_assets and enabled(root):
            old_fd, rollback = tempfile.mkstemp(prefix='.page-rollback-', dir=path.parent)
            with os.fdopen(old_fd, 'wb') as stream:
                stream.write(before)
            os.chmod(rollback, path.stat().st_mode)
        if (path.read_bytes() if path.exists() else None) != before:
            raise ValueError('Stránka se mezitím změnila. Načti ji znovu; nic nebylo uloženo.')
        os.replace(name, path)
        try:
            from orchestrator.asset_storage import synchronize
            if sync_assets:
                synchronize(root)
        except Exception:
            # Storage moves are transactional; restore the XML belonging to this save.
            if path.read_bytes() == data:
                if before is None:
                    path.unlink()
                else:
                    os.replace(rollback, path)
            raise
    finally:
        Path(name).unlink(missing_ok=True)
        if rollback:
            Path(rollback).unlink(missing_ok=True)
