"""Recommended pose families and reference selection, distinct from PNG history."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from render import xml

FEATURES = ('posture', 'legs', 'arms', 'view', 'contact', 'crop')
WEIGHTS = {'posture': 12, 'legs': 5, 'arms': 5, 'view': 8, 'contact': 10, 'crop': 7}


def zoom_policy(root):
    path = xml.confined(root, '04_objects/zoom-levels.xml')
    doc = xml.read(path)
    xml.check(doc, ['version', 'status'], ['profile'])
    if doc.tag != 'zoomLevels' or doc.get('version') != '1' or doc.get('status') not in ('pilot', 'calibrated'):
        raise ValueError('Neplatná politika Zoom.')
    profiles = {}
    for group in doc:
        xml.check(group, ['id', 'metric'], ['level'])
        key = group.get('id')
        if key in profiles or (key, group.get('metric')) not in {('character', 'head-height-mm'), ('object', 'long-side-mm')}:
            raise ValueError('Neplatný profil Zoom.')
        levels = []
        for item in group:
            xml.check(item, ['id', 'minMm', 'maxMm', 'label'])
            level = {'id': int(item.get('id', '0')), 'minMm': xml.number(item.get('minMm', '')),
                     'maxMm': xml.number(item.get('maxMm')) if item.get('maxMm') else None,
                     'label': item.get('label'), 'description': item.text or ''}
            if level['minMm'] < 0 or not level['label']:
                raise ValueError('Neplatný rozsah Zoom.')
            levels.append(level)
        levels.sort(key=lambda item: item['id'])
        if [n['id'] for n in levels] != [1, 2, 3, 4] or levels[0]['maxMm'] is not None or levels[-1]['minMm'] != 0:
            raise ValueError('Zoom vyžaduje právě čtyři úplné rozsahy.')
        for index, level in enumerate(levels[1:], 1):
            if level['maxMm'] != levels[index-1]['minMm'] or level['minMm'] >= level['maxMm']:
                raise ValueError('Rozsahy Zoom musí navazovat bez překryvu a mezer.')
        profiles[key] = {'id': key, 'metric': group.get('metric'), 'levels': levels}
    if set(profiles) != {'character', 'object'}:
        raise ValueError('Chybí profil Zoom pro postavy nebo objekty.')
    return {'status': doc.get('status'), 'profiles': profiles}


def zoom_for(policy, profile, size_mm):
    if not isinstance(size_mm, (int, float)) or isinstance(size_mm, bool) or not math.isfinite(size_mm) or size_mm <= 0:
        raise ValueError('Měřítko Zoom musí být kladné konečné číslo.')
    return next(n['id'] for n in policy['profiles'][profile]['levels']
                if size_mm >= n['minMm'] and (n['maxMm'] is None or size_mm < n['maxMm']))


def read(node, image_nodes, subject):
    """Validate optional recommended construction in the same lineage XML."""
    if node is None:
        return None
    xml.check(node, ['version', 'style', 'zoomProfile'], ['poses', 'prompts'])
    if node.get('version') != '1' or not __import__('re').fullmatch(r'[a-z][a-z0-9-]*', node.get('style', '')) or node.get('zoomProfile') != 'character':
        raise ValueError('Neplatná doporučená genealogie.')
    if len(node.findall('poses')) != 1 or len(node.findall('prompts')) != 1:
        raise ValueError('Doporučená genealogie vyžaduje poses a prompts.')
    xml.check(node.find('poses'), [], ['pose'])
    poses, assigned = {}, set()
    for item in node.find('poses'):
        xml.check(item, ['id', 'kind', 'parent', *FEATURES], ['label', 'description', 'variant'])
        key, kind = item.get('id'), item.get('kind')
        if not key or key in poses or kind not in ('pose', 'reference', 'detail'):
            raise ValueError('Neplatná nebo duplicitní póza.')
        label = xml.unique(item, 'label')
        description = xml.unique(item, 'description')
        if label is None or not (label.text or '').strip() or description is None or not (description.text or '').strip():
            raise ValueError('Póza potřebuje název a popis použití.')
        value = {**item.attrib, 'label': label.text, 'description': description.text, 'variants': []}
        if any(not value.get(k) for k in FEATURES):
            raise ValueError('Póza nemá úplné vlastnosti pro výběr předlohy.')
        preferred = set()
        for variant in item.findall('variant'):
            xml.check(variant, ['node', 'zoom', 'selection', 'face', 'calibration'], ['note'])
            ref = variant.get('node')
            source = image_nodes.get(ref)
            if not source or source['type'] != 'image' or source['style'] != node.get('style') or not source['source'].startswith(f'04_objects/{subject}/') or ref in assigned:
                raise ValueError('Varianta musí odkazovat na unikátní vlastní obrázek ve správném stylu.')
            assigned.add(ref)
            if variant.get('zoom') not in ('1', '2', '3', '4') or variant.get('selection') not in ('preferred', 'alternative', 'history') or variant.get('face') not in xml_face_values():
                raise ValueError('Neplatná varianta pózy.')
            if variant.get('calibration') not in ('provisional', 'calibrated'):
                raise ValueError('Varianta potřebuje stav kalibrace Zoom.')
            pair = (variant.get('zoom'), variant.get('face'))
            if variant.get('selection') == 'preferred':
                if pair in preferred:
                    raise ValueError('Póza má dvě preferované varianty pro stejný Zoom a tvář.')
                if source.get('review') in ('rejected', 'changes-requested', 'withdrawn-local-qc'):
                    raise ValueError('Vyřazená kresba nemůže být preferovanou předlohou.')
                preferred.add(pair)
            value['variants'].append({**variant.attrib, 'zoom': int(variant.get('zoom')), 'note': variant.findtext('note', '')})
        if not value['variants']:
            raise ValueError('Póza potřebuje alespoň jednu skutečnou variantu.')
        poses[key] = value
    visiting = set()
    def generation(key):
        pose = poses[key]
        if 'generation' in pose:
            return pose['generation']
        if key in visiting:
            raise ValueError('Doporučené pózy obsahují cyklus.')
        visiting.add(key)
        parent = pose.get('parent')
        if parent and (parent not in poses or poses[parent]['kind'] != 'pose'):
            raise ValueError('Doporučený předek musí být existující tělová póza.')
        pose['generation'] = generation(parent) + (pose['kind'] == 'pose') if parent else 0
        visiting.remove(key)
        return pose['generation']
    for key in poses:
        generation(key)
    xml.check(node.find('prompts'), [], ['prompt'])
    prompts, targets, ids = [], set(), set()
    for item in node.find('prompts'):
        xml.check(item, ['id', 'from', 'to', 'origin', 'sha256'], ['label', 'text'])
        text, label = item.findtext('text', ''), item.findtext('label', '')
        target = poses.get(item.get('to'))
        if not item.get('id') or item.get('id') in ids or not text.strip() or not label.strip() or item.get('origin') != 'recommended' or hashlib.sha256(text.encode()).hexdigest() != item.get('sha256'):
            raise ValueError('Neplatný doporučený prompt.')
        if not target or item.get('from') != target.get('parent') or target['id'] in targets:
            raise ValueError('Prompt musí odpovídat jedné doporučené návaznosti.')
        targets.add(target['id']); ids.add(item.get('id'))
        prompts.append({**item.attrib, 'label': label, 'text': text})
    if targets != {p['id'] for p in poses.values() if p.get('parent')}:
        raise ValueError('Každá doporučená návaznost potřebuje vlastní prompt.')
    return {'version': 1, 'style': node.get('style'), 'zoomProfile': node.get('zoomProfile'),
            'poses': list(poses.values()), 'prompts': prompts}


def xml_face_values():
    return {'faceless', 'facial-features', 'not-visible', 'outside-crop'}


def recommend(graph, target, *, pose_id=None):
    construction = graph.get('construction')
    if not construction:
        raise ValueError('Subjekt zatím nemá doporučené pózy.')
    if not isinstance(target, dict) or set(target) - {*FEATURES, 'face', 'zoom'}:
        raise ValueError('Neznámé vlastnosti požadované pózy.')
    if target.get('face') is not None and target['face'] not in xml_face_values():
        raise ValueError('Neplatný požadovaný stav tváře.')
    if 'zoom' in target and (type(target['zoom']) is not int or target['zoom'] not in (1, 2, 3, 4)):
        raise ValueError('Zoom musí být 1–4.')
    if any(not isinstance(v, str) or not v.strip() for k, v in target.items() if k != 'zoom'):
        raise ValueError('Vlastnosti pózy musí být neprázdné texty.')
    images = {n['id']: n for n in graph['nodes'] if n['type'] == 'image'}
    candidates = []
    for pose in construction['poses']:
        if (pose_id is None and pose['kind'] != 'pose') or (pose_id is not None and pose['id'] != pose_id):
            continue
        if target.get('crop') == 'full-body' and pose['crop'] != 'full-body':
            continue
        changes = [key for key in FEATURES if key in target and target[key] != pose[key]]
        score = sum(WEIGHTS[k] for k in changes)
        variants = []
        for variant in pose['variants']:
            image = images[variant['node']]
            if variant['selection'] == 'history' or image.get('review') in ('rejected', 'changes-requested', 'withdrawn-local-qc'):
                continue
            face_change = 'face' in target and target['face'] != variant['face']
            zoom_change = 'zoom' in target and target['zoom'] != variant['zoom']
            variants.append((face_change * 20 + zoom_change * 3 + (variant['selection'] != 'preferred'), variant, image))
        if not variants:
            continue
        _, variant, image = min(variants, key=lambda row: (row[0], row[2]['id']))
        changes = changes + (['face'] if 'face' in target and target['face'] != variant['face'] else [])
        if 'zoom' in target and target['zoom'] != variant['zoom']:
            changes.append('zoom')
        candidates.append({'pose': pose['id'], 'label': pose['label'], 'generation': pose['generation'],
                           'score': score, 'changes': changes, 'node': image['id'], 'source': image['source'],
                           'sha256': image['sha256'], 'variantZoom': variant['zoom'], 'targetZoom': target.get('zoom'),
                           'face': variant['face'], 'calibration': variant['calibration'],
                           'needsGeneration': bool(changes) or variant['calibration'] != 'calibrated',
                           'reason': 'Nejmenší vážená změna polohy, pohledu a kontaktů; Zoom a tvář vybírají variantu uvnitř pózy.'})
    candidates.sort(key=lambda c: (c['score'], len(c['changes']), c['pose']))
    if not candidates:
        raise ValueError('Pro tuto pózu není dostupná použitelná předloha.')
    return {'subject': graph['subject'], 'target': target, 'selected': candidates[0], 'candidates': candidates,
            'identityReferences': [r for r in graph['references'] if r['role'] in ('body-master', 'face-master', 'context-shirt')],
            'note': 'Generace je doporučená návaznost póz. Předběžný Zoom ani dostatek pixelů necertifikují výtvarnou vhodnost nebo přímé použití v tisku.'}


