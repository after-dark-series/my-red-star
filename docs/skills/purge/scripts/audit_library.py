#!/usr/bin/env python3
"""Read-only inventory of a My Red Star object/style and optional history."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

import yaml
from PIL import Image


def leaves(value, keys=()):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from leaves(child, keys + (str(key),))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from leaves(child, keys + (str(index),))
    else:
        yield keys, value


def audit(root, subject, style, canons=(), extra_keep=(), include_history=False):
    root = Path(root).resolve()
    sys.path.insert(0, str(root))
    from render import assets

    prefix = f'04_objects/{subject}/{style}/'
    history = f'04_objects/{subject}/_history/'

    def normalize(value):
        if not isinstance(value, str):
            return None
        value = value.removeprefix('/my-red-star/').removeprefix(str(root) + '/')
        value = value.removeprefix('_local_assets/')
        if not value.startswith(('03_composition/', '04_objects/', '05_masks/')):
            return None
        if not value.lower().endswith('.png'):
            return None
        return assets.relocated(root, value).as_posix()

    def in_scope(name):
        return bool(name and (name.startswith(prefix) or
                              (include_history and name.startswith(history))))

    catalog_path = root / '04_objects' / subject / f'{subject}.yaml'
    catalog = yaml.safe_load(catalog_path.read_text()) or {}
    if not canons:
        selected = catalog.get('styles', {}).get(style, {}).get('default', {})
        if not isinstance(selected, dict) or not selected.get('image'):
            raise ValueError('Specify --canon: this style has no default image.')
        canons = [selected['image']]
    canonical = {normalize(name) for name in canons}
    explicit = {normalize(name) for name in extra_keep}
    for name in canonical | explicit:
        if name is None or not assets.resolve(root, name).is_file():
            raise ValueError(f'Explicitly preserved PNG is missing or invalid: {name}')

    inventory = {}
    issues = []
    extras = []
    for store in [root, root / '_local_assets']:
        bases = [store / prefix]
        if include_history:
            bases.append(store / history)
        for base in bases:
            if base.is_symlink():
                issues.append({'path': str(base), 'reason': 'symlinked inventory directory'})
                continue
            if not base.exists():
                continue
            for path in sorted(base.rglob('*')):
                if path.is_symlink():
                    issues.append({'path': str(path), 'reason': 'symlinked inventory entry'})
                    continue
                if path.is_dir():
                    continue
                relative = path.relative_to(store).as_posix()
                if not path.resolve().is_relative_to(root) or any(
                        p.is_symlink() for p in path.parents if p != root):
                    issues.append({'path': str(path), 'reason': 'symlink or escaped root'})
                    continue
                if path.suffix.lower() != '.png':
                    extras.append(str(path.relative_to(root)))
                    continue
                raw = path.read_bytes()
                digest = hashlib.sha256(raw).hexdigest()
                row = inventory.setdefault(relative, {
                    'path': relative, 'sha256': digest, 'bytes': len(raw),
                    'physical_files': [], 'uses': [], 'disabled_uses': [],
                    'xml_references': [], 'catalog_references': [],
                    'dependency_review': [], 'issues': [],
                })
                physical = {'path': str(path.relative_to(root)), 'sha256': digest,
                            'bytes': len(raw)}
                row['physical_files'].append(physical)
                if digest != row['sha256']:
                    row['issues'].append('main/local copies have different bytes')
                if normalize(relative) != relative:
                    row['issues'].append('physical filename is itself a relocation alias')
                with Image.open(path) as image:
                    row['native_size'] = list(image.size)
                    row['mode'] = image.mode

    usage = defaultdict(list)
    missing = defaultdict(list)
    page_hashes = {}
    for path in sorted((root / '02_pages').rglob('*.xml')):
        raw = path.read_bytes()
        doc = ET.fromstring(raw)
        page_name = str(path.relative_to(root))
        page_hashes[page_name] = hashlib.sha256(raw).hexdigest()
        for window in doc.findall('windows/window'):
            if window.get('protected') == 'true':
                for node in window.findall('protection/asset'):
                    name = normalize(node.get('image'))
                    if name:
                        usage[name].append({'page': page_name, 'window': window.get('id'),
                                            'role': 'protected-artwork-native'})
        render = doc.find('render')
        for node in list(render) if render is not None else []:
            active = node.get('disabled') != 'true' or node.get('layersDisabled') == 'false'
            for attr in ('image', 'compositionSource'):
                name = normalize(node.get(attr))
                if name is None:
                    continue
                row = {'page': page_name, 'window': node.get('window'),
                       'key': node.get('key'), 'attr': attr,
                       'disabled': node.get('disabled'),
                       'layersDisabled': node.get('layersDisabled')}
                if active:
                    usage[name].append(dict(row, role='active-or-remembered-render'))
                elif name in inventory:
                    inventory[name]['disabled_uses'].append(row)
        for node in doc.findall('.//generation/composition/selected'):
            name = normalize(node.get('source'))
            if name:
                usage[name].append({'page': page_name, 'role': 'selected-composition'})
        for node in doc.iter('storyboard'):
            name = normalize(node.get('image'))
            if name:
                usage[name].append({'page': page_name, 'role': 'storyboard-image-binding'})
        for node in doc.iter():
            for attr, value in node.attrib.items():
                name = normalize(value)
                ref = {'page': page_name, 'tag': node.tag, 'attr': attr, 'value': value}
                if name in inventory:
                    inventory[name]['xml_references'].append(ref)
                elif in_scope(name) and not assets.resolve(root, name).is_file():
                    missing[name].append(ref)

    catalog_hashes = {}
    for path in sorted([*(root / '04_objects').glob('*/*.yaml'),
                        *(root / '05_masks').glob('*/*.yaml')]):
        raw = path.read_bytes()
        data = yaml.safe_load(raw) or {}
        name = str(path.relative_to(root))
        catalog_hashes[name] = hashlib.sha256(raw).hexdigest()
        for keys, value in leaves(data):
            normalized = normalize(value)
            if normalized in inventory:
                historical = any('history' in k.lower() or k in (
                    'provenance', 'archived_styles') or k.startswith('actual_') for k in keys)
                inventory[normalized]['catalog_references'].append({
                    'catalog': name, 'keys': list(keys), 'value': value,
                    'historical_context': historical,
                })
        if path.parts[-3] == '05_masks' and isinstance(data, dict):
            for entries in data.get('styles', {}).values():
                if not isinstance(entries, dict):
                    continue
                for key, entry in entries.items():
                    if not isinstance(entry, dict):
                        continue
                    source = normalize(entry.get('source_image'))
                    output = normalize(entry.get('image'))
                    if source in inventory:
                        dependency = {'catalog': name, 'key': key,
                                      'mask': output, 'mask_uses': usage.get(output, [])}
                        inventory[source]['dependency_review'].append(dependency)
                        if output in usage:
                            usage[source].append({'role': 'used-mask-source',
                                                  'mask': output, 'catalog': name})

    for name, row in inventory.items():
        row['uses'] = usage.get(name, [])
        reasons = []
        if name in canonical:
            reasons.append('selected current canon')
        if name in explicit:
            reasons.append('explicit preservation')
        if row['uses']:
            reasons.append('live, remembered, storyboard or selected-composition use')
        row['preserve_reasons'] = reasons
        row['status'] = ('needs_review' if row['issues'] else 'preserve' if reasons else
                         'needs_review' if row['dependency_review'] else 'candidate_unused')
    counts = Counter(row['status'] for row in inventory.values())
    physical = [p for row in inventory.values() for p in row['physical_files']]
    return {
        'root': str(root), 'subject': subject, 'style': style,
        'include_history': include_history, 'read_only_audit': True,
        'selected_canons': sorted(canonical), 'explicit_keep': sorted(explicit),
        'summary': dict(counts, logical_PNGs=len(inventory), physical_PNGs=len(physical),
                        physical_logical_bytes=sum(p['bytes'] for p in physical)),
        'files': [inventory[name] for name in sorted(inventory)],
        'already_missing_XML_references': dict(missing),
        'unclassified_non_PNG_files': extras, 'issues': issues,
        'page_sha256': page_hashes, 'catalog_sha256': catalog_hashes,
        'limits': ['candidate_unused requires dependency and authorization review',
                   'review runtime configuration, masks outside YAML recipes and author exceptions',
                   'historical input mentions are not automatically live dependencies'],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--subject', required=True)
    parser.add_argument('--style', default='foglar')
    parser.add_argument('--canon', action='append', default=[])
    parser.add_argument('--keep', action='append', default=[])
    parser.add_argument('--include-history', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    for value in (args.subject, args.style):
        if not re.fullmatch(r'[a-z][a-z0-9-]*', value):
            parser.error('subject and style must be directory slugs')
    report = audit(args.root, args.subject, args.style, args.canon,
                   args.keep, args.include_history)
    text = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        target = (args.root.resolve() / args.output).resolve()
        if not target.is_relative_to(args.root.resolve() / 'cache' / 'codex'):
            parser.error('write audit output under the project cache/codex directory')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        print(json.dumps({'output': str(target), **report['summary']}, ensure_ascii=False))
    else:
        print(text, end='')


if __name__ == '__main__':
    main()
