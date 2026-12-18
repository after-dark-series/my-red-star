"""Author locks for a window's current artwork, independent of pixel approval."""
import copy
import hashlib
from pathlib import Path
import re
from . import assets, xml


class ArtworkProtectedError(ValueError):
    code = 'artwork_protected'


def locked(window):
    return window is not None and window.get('protected') == 'true'


def manifest(window):
    """Strict XML metadata; hashes pin native bytes, never a bitmap snapshot."""
    value = window.get('protected')
    if value not in (None, 'true', 'false'):
        raise ValueError('protected musí být true nebo false.')
    records = window.findall('protection')
    if len(records) > 1:
        raise ValueError('Okno má více záznamů protection.')
    if not locked(window):
        if records:
            raise ValueError('Záznam protection vyžaduje protected="true".')
        return []
    if not records:
        raise ValueError('Chráněné okno vyžaduje otisky podkladů; použij ovládání Protected.')
    record = records[0]
    xml.check(record, ['version'], ['asset'])
    if record.get('version') != '1':
        raise ValueError('Neplatná verze protection.')
    result, seen = [], set()
    for node in record:
        xml.check(node, ['image', 'sha256'])
        name, digest = node.get('image', ''), node.get('sha256', '')
        if (not assets.eligible(name) or Path(name).is_absolute() or '..' in Path(name).parts
                or '\\' in name or name in seen or
                not re.fullmatch('[a-f0-9]{64}', digest)):
            raise ValueError('Neplatný nebo duplicitní chráněný podklad.')
        seen.add(name)
        result.append((name, digest))
    return result


def active_layers(page, identifier):
    # Shared page layers are conservatively protected as well: an unassigned
    # overlay must not silently cover the locked drawing.
    return [n for n in page.findall('render/layer') if n.get('window') in (None, identifier)
            and (n.get('disabled') != 'true' or n.get('layersDisabled', n.get('disabled')) != 'true')]


def sources(root, page, identifier):
    names = {n.get(attr) for n in active_layers(page, identifier)
             for attr in ('image', 'compositionSource') if n.get(attr)}
    window = page.find(f"windows/window[@id='{identifier}']")
    for n in window.findall('generation/composition/selected'):
        if n.get('source'):
            names.add(n.get('source').removeprefix('/my-red-star/'))
    return sorted({assets.relocated(root, n).as_posix() for n in names})


def capture(root, page, identifier):
    window = page.find(f"windows/window[@id='{identifier}']")
    if window is None:
        raise FileNotFoundError('Okno neexistuje.')
    for n in window.findall('protection'):
        window.remove(n)
    record = xml.ET.SubElement(window, 'protection', version='1')
    for name in sources(root, page, identifier):
        path = assets.resolve(root, name)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        xml.ET.SubElement(record, 'asset', image=name, sha256=digest)
    window.set('protected', 'true')
    return manifest(window)


def state(root, page, identifier):
    """Canonical locators permit same-byte asset renames during maintenance."""
    from .edit import signature
    window = page.find(f"windows/window[@id='{identifier}']")
    if window is None:
        return None
    nodes = []
    ignored = {'label', 'group', 'notes', 'compositionJob'}
    for n in active_layers(page, identifier):
        n = copy.deepcopy(n)
        for k in ignored:
            n.attrib.pop(k, None)
        for key in ('image', 'compositionSource'):
            if n.get(key):
                n.set(key, assets.relocated(root, n.get(key)).as_posix())
        nodes.append(signature(n))
    selections = tuple((n.get('style'), assets.relocated(root, n.get('source').removeprefix('/my-red-star/')).as_posix())
                       for n in window.findall('generation/composition/selected'))
    return (tuple(page.get(k) for k in ('width', 'height', 'dpi')),
            window.get('renderMode'), signature(window.find('geometry')),
            signature(window.find('creation')), selections, tuple(nodes))


def assert_unlocked(page, identifier):
    if locked(page.find(f"windows/window[@id='{identifier}']")):
        raise ArtworkProtectedError(f'Okno {identifier} je protected. Před změnou kresby je výslovně odemkni.')


def validate_change(root, previous, candidate, files=None, *, unprotect=None):
    """Run before the print guard's metadata fast path and before publication."""
    def canonical_manifest(window):
        return sorted((assets.relocated(root, name).as_posix(), digest) for name, digest in manifest(window))

    for window in previous.findall('windows/window') if previous is not None else []:
        if not locked(window):
            continue
        identifier = window.get('id')
        new = candidate.find(f"windows/window[@id='{identifier}']")
        if unprotect == identifier:
            if new is None or locked(new) or new.find('protection') is not None or state(root, previous, identifier) != state(root, candidate, identifier):
                raise ArtworkProtectedError('Odemčení nesmí současně měnit kresbu.')
            continue
        if (new is None or not locked(new) or canonical_manifest(new) != canonical_manifest(window)
                or state(root, previous, identifier) != state(root, candidate, identifier)):
            raise ArtworkProtectedError(f'Okno {identifier} je protected; náhrada, překrytí, posun, vypnutí nebo smazání kresby vyžaduje nejprve výslovné odemčení.')
    for window in candidate.findall('windows/window'):
        if not locked(window):
            continue
        identifier = window.get('id')
        records = {assets.relocated(root, name).as_posix(): digest for name, digest in manifest(window)}
        if set(records) != set(sources(root, candidate, identifier)):
            raise ArtworkProtectedError(f'Chráněné podklady okna {identifier} neodpovídají současné kresbě.')
        for name, digest in records.items():
            path = assets.resolve(root, name)
            missing = object()
            staged = (files or {}).get(path.resolve(), missing)
            if staged is missing:
                staged = (files or {}).get((Path(root)/name).resolve(), missing)
            if staged is not missing:
                actual = hashlib.sha256(staged).hexdigest() if staged is not None else None
            else:
                actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
            if actual != digest:
                raise ArtworkProtectedError(f'Podklad {name} je protected; jeho nahrazení nebo smazání vyžaduje výslovné odemčení.')


def protected_sources(root):
    result = set()
    for path in (Path(root)/'02_pages').rglob('*.xml'):
        for window in xml.read(path).findall('windows/window'):
            if locked(window):
                result.update(assets.relocated(root, n).as_posix() for n, _ in manifest(window))
    return result
