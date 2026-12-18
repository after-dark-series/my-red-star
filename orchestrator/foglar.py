"""Versioned, hash-bound visual style inputs shared by native and API conversions."""
from pathlib import Path
import hashlib
import io

from PIL import Image
import yaml

ROOT = Path(__file__).resolve().parents[1]


def style_bundle(root=ROOT):
    root = Path(root).resolve()
    manifest = (root/'prompts/foglar.yaml').read_bytes()
    data = yaml.safe_load(manifest)
    if (not isinstance(data, dict) or data.get('schema_version') != 1
            or data.get('style') != 'foglar' or not isinstance(data.get('version'), str)
            or not isinstance(data.get('references'), list) or not 1 <= len(data['references']) <= 8):
        raise ValueError('Neplatný obrazový standard Foglaru.')
    references = []
    for index, item in enumerate(data['references']):
        role = 'style-primary' if index == 0 else 'style-interior'
        relative = Path(item['source'])
        if (relative.is_absolute() or '..' in relative.parts or relative.suffix != '.png'
                or not (relative.parts[:3] == ('prompts', 'references', 'foglar')
                        or relative.parts[:1] == ('04_objects',))
                or item.get('role') != role or not isinstance(item.get('instruction'), str)):
            raise ValueError('Neplatná role nebo cesta vzoru Foglaru.')
        path = (root/relative).resolve()
        allowed = root/('04_objects' if relative.parts[0] == '04_objects' else 'prompts/references/foglar')
        if not path.is_relative_to(allowed):
            raise ValueError('Vzor Foglaru opouští adresář referencí.')
        from render.assets import resolve
        image = resolve(root, path).read_bytes()
        if hashlib.sha256(image).hexdigest() != item['sha256']:
            raise ValueError('Obrazový vzor Foglaru se změnil bez nové verze standardu.')
        with Image.open(io.BytesIO(image)) as png:
            if png.format != 'PNG':
                raise ValueError('Obrazový vzor Foglaru musí být PNG.')
            png.verify()
        references.append({**item, 'data': image})
    return {'version': data['version'], 'manifest_sha256': hashlib.sha256(manifest).hexdigest(),
            'references': references}


def attach_style_references(entry, inspect_reference, root):
    """Freeze the project's real style inputs with each new Foglar request."""
    import copy
    from dataclasses import replace
    root = Path(root).resolve()
    parts = entry.output_path.resolve().relative_to(root).parts
    styled = ((len(parts) == 4 and parts[0] == '03_composition' and parts[1] == 'foglar')
              or (len(parts) == 4 and parts[0] == '04_objects' and parts[2] == 'foglar'))
    if not styled or not (root/'prompts/foglar.yaml').is_file():
        return entry
    bundle = style_bundle(root)
    references = list(entry.references)
    sources = []
    for item in bundle['references']:
        source = '/my-red-star/' + item['source']
        sources.append(source)
        name = item['role'] + ': ' + item['instruction']
        existing = next((r for r in references if r.manifest_path == source), None)
        reference = (replace(existing, object_name=name) if existing is not None else
                     inspect_reference(source, name, 'Foglar style reference', root=root))
        if existing is None:
            references.append(reference)
        else:
            references[references.index(existing)] = reference
    if len(references) > 16:
        raise ValueError('Foglar včetně stylové předlohy vyžaduje nejvýše 16 příloh.')
    raw = copy.deepcopy(entry.raw)
    raw['References'] = list(dict.fromkeys([*raw.get('References', []), *sources]))
    frozen = copy.deepcopy(entry.composition_inputs)
    if frozen is not None:
        frozen['References'] = list(dict.fromkeys([*frozen.get('References', []), *sources]))
    return replace(entry, raw=raw, references=references, composition_inputs=frozen)
