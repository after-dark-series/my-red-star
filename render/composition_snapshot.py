"""Hash-bound creation inputs of individual composition PNGs, stored in page XML."""
from copy import deepcopy
import hashlib
from pathlib import PurePosixPath
import re
import xml.etree.ElementTree as ET

from .composition import PREFIX, path_style, select_path


def retained(root):
    """Legacy readers remain available; this project can disable page history."""
    from pathlib import Path
    import yaml
    path = Path(root)/'orchestrator/creation-policy.yaml'
    policy = yaml.safe_load(path.read_text()) if path.is_file() else {}
    return (policy or {}).get('retain_composition_snapshots', True) is not False


def read(node, identifier):
    from . import xml
    xml.check(node, ['source', 'sha256', 'unknown', 'derivedFrom'],
              ['geometry', 'description', 'camera', 'scene', 'generation', 'creation'])
    source = node.get('source', '')
    if not source.startswith(PREFIX) or select_path(source) != source:
        raise ValueError('Snapshot vyžaduje kanonickou cestu kompozice.')
    if not re.fullmatch('[0-9a-f]{64}', node.get('sha256', '')):
        raise ValueError('Snapshot vyžaduje SHA-256 kompozice.')
    result = {'Source': source, 'Sha256': node.get('sha256')}
    if node.get('derivedFrom'):
        original = node.get('derivedFrom')
        if not original.startswith(PREFIX) or select_path(original) != original:
            raise ValueError('Neplatný zdroj převodu kompozice.')
        result['DerivedFrom'] = original
    if node.get('unknown') is not None:
        if node.get('unknown') != 'true' or len(node):
            raise ValueError('Neznámé vstupy kompozice nesmějí obsahovat odhad scény.')
        result['Entry'] = None
        return result
    window = ET.Element('window', id=identifier, version='1')
    if node.find('.//snapshot') is not None:
        raise ValueError('Snapshot nesmí obsahovat další snapshoty.')
    window.extend(deepcopy(list(node)))
    entry = xml.window_manifest(window)[identifier]
    if (entry.get('Output') != source or (not entry.get('Objects') and not entry.get('Description'))
            or 'CompositionSnapshots' in entry):
        raise ValueError('Snapshot musí obsahovat původní scénu daného PNG, bez vnořených snapshotů.')
    result['Entry'] = entry
    return result


def write(parent, identifier, record):
    from . import xml
    node = ET.SubElement(parent, 'snapshot', source=record['Source'], sha256=record['Sha256'])
    if record.get('DerivedFrom'):
        node.set('derivedFrom', record['DerivedFrom'])
    if record['Entry'] is None:
        node.set('unknown', 'true')
    else:
        window = xml.write_window(identifier, record['Entry'])
        node.extend(list(window))
    read(node, identifier)
    return node


def find(panel, source, sha256=None, *, root=None):
    if root is not None and not retained(root):
        return None
    source = PREFIX + source.removeprefix(PREFIX)
    def same_source(value):
        if value == source:
            return True
        if root is None:
            return False
        from .assets import relocated
        return relocated(root, value.removeprefix(PREFIX)) == relocated(root, source.removeprefix(PREFIX))
    matches = [n for n in panel.findall('generation/composition/snapshot') if same_source(n.get('source', ''))]
    if sha256 is not None and matches:
        matches = [n for n in matches if n.get('sha256') == sha256]
        if not matches:
            raise ValueError('PNG kompozice se změnilo; jeho původní záznam vstupů už neodpovídá pixelům.')
    return read(matches[-1], panel.get('id')) if matches else None


def capture(root, document, identifier, entry, output):
    """Freeze enabled generation inputs and reserve one library output per object."""
    from . import xml
    frozen = {k: deepcopy(entry[k]) for k in
              ('Window', 'Creation', 'Description', 'Camera', 'Objects', 'Composition', 'References') if k in entry}
    frozen['Output'] = PREFIX + output.relative_to(root).as_posix()
    style = path_style(frozen['Output'])
    occupied = {n.get(field).removeprefix(PREFIX) for n in document.iter()
                for field in ('output', 'source', 'image') if n.get(field)}
    occupied.update(obj.get('Source', '').removeprefix(PREFIX) for obj in frozen['Objects'])
    layers = []
    used_ids = set()
    for obj in frozen['Objects']:
        name = obj['Name']
        subject = name.lower()
        reference = PurePosixPath(obj.get('Source', '').removeprefix(PREFIX))
        if not (root/'04_objects'/subject).is_dir() and len(reference.parts) == 4 and reference.parts[0] == '04_objects':
            subject = reference.parts[1]
        if not re.fullmatch('[a-z][a-z0-9-]*', subject):
            raise ValueError(f'Objekt {name} nemá jednoznačnou knihovnu v 04_objects.')
        number = 1
        while True:
            suffix = '' if number == 1 else f'-{number:02d}'
            relative = f'04_objects/{subject}/{style}/{identifier.lower()}-{subject}{suffix}.png'
            if relative not in occupied and not xml.confined(root, relative).exists() and not (root/relative).is_symlink():
                break
            number += 1
        occupied.add(relative)
        layer_id = name.lower()
        if not re.fullmatch('[a-z][a-z0-9-]*', layer_id):
            layer_id = f'object-{len(layers)+1}'
        base = layer_id; number = 2
        while layer_id in used_ids:
            layer_id = f'{base}-{number}'; number += 1
        used_ids.add(layer_id)
        layers.append({'Id': layer_id, 'Members': [name], 'Output': PREFIX+relative,
                       'Instruction': f'Vyjmi pouze objekt {name} z přiložené kompozice. '
                       'Zachovej jeho přesnou kresbu, původní polohu, velikost, prázdné obličeje '
                       'a bílé neprůhledné vnitřky. Ostatní objekty a mezery nahraď zelenou #00FF00. '
                       'Celé plátno a registraci neměň; nevytvářej společnou skupinu dalších objektů.'})
        if entry.get('Creation'):
            from orchestrator.creation_inputs import member_recipe
            layers[-1]['Instruction'] = member_recipe(entry['Creation'], name)['draft']
    if layers:
        frozen['Decomposition'] = {'Canvas': 'composition', 'Background': '#00FF00', 'Layers': layers}
    return frozen


def record(root, document, identifier, output, frozen, *, derived_from=None):
    """Only a successful generation may bind its captured inputs to returned bytes."""
    if not retained(root):
        return None
    panel = document.find(f"windows/window[@id='{identifier}']")
    composition = panel.find('generation/composition')
    if composition is None:
        composition = ET.SubElement(panel.find('generation'), 'composition')
    source = PREFIX + output.relative_to(root).as_posix()
    from .assets import resolve
    value = {'Source': source, 'Sha256': hashlib.sha256(resolve(root, output).read_bytes()).hexdigest(), 'Entry': frozen}
    existing = [n for n in composition.findall('snapshot')
                if (n.get('source'), n.get('sha256')) == (source, value['Sha256'])]
    if existing:
        original = read(existing[0], identifier)['Entry']
        # Identical PNG regeneration may reserve new unused filenames. Keep the
        # original immutable destinations when the actual scene inputs agree.
        inputs = lambda entry: ({k: v for k, v in entry.items() if k != 'Decomposition'}
                                if entry is not None else None)
        if inputs(original) != inputs(frozen):
            raise ValueError('Stejné PNG už má odlišný záznam původních vstupů.')
        return existing[0]
    if derived_from:
        value['DerivedFrom'] = PREFIX + derived_from.removeprefix(PREFIX)
    return write(composition, identifier, value)
