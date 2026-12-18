"""Sampling preflight. PNG DPI tags never establish source resolution.

A PPI result is a sampling bound, not a sharpness/optical-detail guarantee.
Older assets without a hash-bound pipeline record remain explicitly unverified.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import io
import json
import math
import os
from pathlib import Path
import tempfile

from PIL import Image, ImageChops

REGISTRY = 'orchestrator/raster_provenance.xml'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_registry(root):
    path = Path(root) / REGISTRY
    if not path.exists():
        return {}
    from .xml import read
    from .quality import read_asset
    document = read(path)
    if document.tag != 'rasterProvenance' or document.attrib != {'version':'1'}:
        raise ValueError('Invalid raster provenance XML')
    records = {}
    for asset in document:
        record = read_asset(asset)
        if asset.get('sha256') in records: raise ValueError('Duplicate raster evidence hash')
        records[asset.get('sha256')] = record
    return records


def record_generated(root, path, raw_size, *, operation='fit'):
    """Persist actual returned/output pixels, not requested size or PNG DPI metadata.

    Records are keyed by output byte hash, so overwrites cannot inherit evidence.
    A pending/orphan record is harmless: it cannot validate different output bytes.
    """
    root, path = Path(root), Path(path)
    from .assets import resolve, logical
    with Image.open(resolve(root, path)) as im:
        size = im.size
    ratios = [size[i] / raw_size[i] for i in range(2)]
    factor = max(ratios) if operation == 'fit' else min(ratios)
    if operation not in ('fit', 'pad'):
        raise ValueError('Unsupported sampling operation')
    density = min(1.0, 1.0 / factor)
    record = {'path': logical(root, path).as_posix(), 'output_px': list(size),
              'returned_px': list(raw_size), 'operation': operation,
              'samples_per_output_pixel': [density, density],
              'evidence': 'decoded-api-response-and-pipeline-transform'}
    return _store_record(root, path, record)


def _store_record(root, path, record):
    from .assets import resolve
    return _store_digest(root, sha256(resolve(root, path)), record)


def _store_digest(root, digest, record):
    registry = root / REGISTRY
    registry.parent.mkdir(parents=True, exist_ok=True)
    # Same local locking convention as the usage ledger. No credentials or prompts.
    from .cache import lock_path
    lock = lock_path(root, 'raster-provenance.lock')
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open('a') as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        assets = read_registry(root)
        assets[digest] = record
        with tempfile.NamedTemporaryFile(mode='w', dir=registry.parent, delete=False) as out:
            tmp = Path(out.name)
            from .quality import asset_node
            from .xml import serialize
            import xml.etree.ElementTree as ET
            document = ET.Element('rasterProvenance', version='1')
            for digest, item in sorted(assets.items()):
                document.append(asset_node(digest, item))
            out.write(serialize(document))
        try:
            tmp.replace(registry)
        finally:
            tmp.unlink(missing_ok=True)
    return record


def record_alpha_mask(root, path, source, data):
    """Carry source sampling through same-canvas alpha extraction, never improve it.

    A pending hash-bound record is safe even if subsequent publication is rejected.
    """
    root, path, source = Path(root), Path(path), Path(source)
    registry = read_registry(root)
    parent = sampling(root, source, registry)
    with Image.open(io.BytesIO(data)) as image:
        size = list(image.size)
    if size != parent['native_px']:
        raise ValueError('An alpha mask must retain the source canvas')
    record = {'path': path.relative_to(root).as_posix(), 'output_px': size,
              'operation': 'alpha-mask' if parent['sampling_verified'] else 'observed',
              'parent_sha256': parent['sha256'],
              'samples_per_output_pixel': parent['samples_per_pixel'],
              'evidence': 'deterministic-same-canvas-source-alpha' if parent['sampling_verified']
                          else 'source-alpha; historical-source-resampling-unknown'}
    digest = hashlib.sha256(data).hexdigest()
    if digest == parent['sha256']:
        # A white opaque source may already be exactly the requested mask.
        # Keep its original evidence instead of replacing it with a self-parent.
        if digest in registry:
            return dict(registry[digest], path=record['path'])
        record.pop('parent_sha256')
    return _store_digest(root, digest, record)


def record_extraction(root, path, parent_sha, api_canvas, box, returned_size):
    """Carry a known source's sampling through registered full-canvas extraction.

    A new API response cannot rehabilitate an unknown/upsampled extraction source.
    """
    root, path = Path(root), Path(path)
    parent = read_registry(root).get(parent_sha)
    if parent is None:
        return None
    with Image.open(path) as image:
        size = image.size
    if list(size) != parent['output_px']:
        raise ValueError('Extraction evidence requires the same canvas as its source')
    extent = [box[2]-box[0], box[3]-box[1]]
    density = [min(1.0, parent['samples_per_output_pixel'][i],
                   returned_size[i]/api_canvas[i]*extent[i]/size[i]) for i in range(2)]
    record = {'path': path.relative_to(root).as_posix(), 'output_px': list(size),
              'returned_px': list(returned_size), 'operation': 'registered-extraction',
              'api_canvas': list(api_canvas), 'source_box': list(box), 'parent_sha256': parent_sha,
              'samples_per_output_pixel': density,
              'evidence': 'verified-parent-and-decoded-extraction-response'}
    return _store_record(root, path, record)


def sampling(root, path, registry):
    from .assets import resolve
    path = resolve(root, path)
    if not path.is_file() and path.is_relative_to(Path(root)/'05_masks'):
        from .masks import ensure
        ensure(root, path)
    encoded = path.read_bytes()
    with Image.open(io.BytesIO(encoded)) as im:
        size = im.size
        bounds = im.convert('RGBA').getchannel('A').getbbox()
    digest = hashlib.sha256(encoded).hexdigest()
    evidence = registry.get(digest)
    density = [1.0, 1.0]
    if evidence:
        if evidence.get('output_px') != list(size):
            raise ValueError(f'Provenance dimensions disagree with decoded PNG: {path}')
        density = evidence['samples_per_output_pixel']
        if len(density) != 2 or any(not math.isfinite(v) or not 0 < v <= 1 for v in density):
            raise ValueError(f'Invalid sample density: {path}')
    from .assets import logical
    return {'path': logical(root, path).as_posix(), 'sha256': digest,
            'native_px': list(size), 'alpha_bounds': bounds,
            'samples_per_pixel': density, 'sampling_verified': bool(evidence and evidence.get('operation') != 'observed'),
            'ppi_interpretation': 'verified-pipeline-sampling' if evidence and evidence.get('operation') != 'observed' else 'upper-bound-from-current-file-grid',
            'evidence': evidence or 'unknown: historical resampling cannot be inferred from PNG pixels'}


def axis_stretch(image, metadata):
    """Worst occupied nine-slice segment, then actual rounded outer resize.

    Rotation and cropping do not increase sampling density. Empty frame interiors
    do not count, but watercolor ink along stretched edges does.
    """
    from .print import _parse_scale
    sx, sy = _parse_scale(metadata.get('scale', 1))
    width, height = image.size
    nine = metadata.get('nine_slice')
    stretch = [1.0, 1.0]
    if nine:
        left, top, right, bottom = nine['borders']
        nw, nh = nine['size']
        xs, ys = [0, left, width-right, width], [0, top, height-bottom, height]
        xd, yd = [0, left, nw-right, nw], [0, top, nh-bottom, nh]
        values = [[], []]
        for r in range(3):
            for c in range(3):
                tile = image.crop((xs[c], ys[r], xs[c+1], ys[r+1]))
                if not tile.width or not tile.height or not tile.getchannel('A').getbbox():
                    continue
                values[0].append((xd[c+1]-xd[c])/tile.width)
                values[1].append((yd[r+1]-yd[r])/tile.height)
        stretch = [max(v, default=1.0) for v in values]
        width, height = nw, nh
    return [stretch[0]*max(1, round(width*sx))/width,
            stretch[1]*max(1, round(height*sy))/height]


def audit_page(root, path, *, minimum=None, target=None, registry=None, documents=None, sampling_only=False):
    from . import xml
    from . import print as renderer
    root, path = Path(root).resolve(), Path(path).resolve()
    registry = read_registry(root) if registry is None else registry
    page, _, snapshots = xml.page_documents(root, path, documents)
    from .quality import read_policy
    policy = read_policy(page)
    minimum = policy['minimum'] if minimum is None else minimum
    target = policy['reserve'] if target is None else target
    size = (int(page.get('width')), int(page.get('height')))
    dpi = float(page.get('dpi', '300'))
    result = {'page': page.get('id'), 'source': path.relative_to(root).as_posix(),
              'canvas_px': list(size), 'physical_mm': [v/dpi*25.4 for v in size],
              'output_ppi': dpi, 'minimum_ppi': minimum, 'target_ppi': target,
              'source_xml_sha256': hashlib.sha256(documents[path].encode() if isinstance(documents[path], str) else documents[path]).hexdigest() if documents and path in documents else sha256(path),
              'layers': [], 'failures': [], 'metadata_failures': [], 'unverified': [], 'reserve_shortfalls': []}
    if dpi < minimum:
        result['failures'].append(f'Output raster is only {dpi:g} DPI at its declared physical size')
    # Visibility is measured using the real renderer (clips, alpha, anchors,
    # rotations, flips, feathering), including opaque paint above each layer.
    uncovered = Image.new('L', size, 255)
    old_root = renderer.ROOT
    try:
        renderer.ROOT = root
        for item in reversed(snapshots):
            obj = item['object']; m = obj.to_metadata()
            if obj.disabled or m.get('opacity', 1) == 0:
                continue
            if m.get('effect'):
                result['unverified'].append(f'{obj.id}: nonlinear effect needs a separate sampling audit')
                continue
            paint = Image.new('RGBA', size)
            renderer.render_object(paint, obj)
            alpha = paint.getchannel('A')
            visible_alpha = ImageChops.multiply(alpha, uncovered)
            visible = visible_alpha.getbbox()
            if m.get('blend_mode', 'normal') == 'normal':
                uncovered = ImageChops.multiply(uncovered, ImageChops.invert(alpha))
            if not visible:
                continue
            if sampling_only and (obj.text_enabled or obj.rule_enabled or obj.description_enabled):
                # Use the same source raster and placement as the renderer.
                # Clipped descriptions fit the page aperture directly; explicit
                # text/rule scales can still enlarge their in-memory raster.
                if obj.description_enabled:
                    from .description import description_source
                    source_image, source_metadata = description_source(obj, root)
                elif obj.text_enabled:
                    from .text import rasterize
                    source_image, source_metadata = rasterize(obj.text_spec), m
                else:
                    from .lines import rasterize
                    source_image, source_metadata = rasterize(obj.rule_spec), m
                stretch = axis_stretch(source_image, source_metadata)
                effective = [dpi / value for value in stretch]
                result['layers'].append({
                    'layer': item['node'].get('key'), 'object': obj.id,
                    'sha256': hashlib.sha256(paint.tobytes()).hexdigest(),
                    'visible_alpha_sha256': hashlib.sha256(visible_alpha.tobytes()).hexdigest(),
                    'effective_ppi': effective, 'minimum_effective_ppi': min(effective),
                })
                if min(effective) < minimum-1e-6:
                    result['failures'].append(f'{obj.id}: {min(effective):.1f} DPI < {minimum:g}')
                continue
            if obj.text_enabled or obj.rule_enabled:
                continue  # generated at the output grid; no imported raster source
            if obj.description_enabled:
                result['failures'].append(f'{obj.id}: description placeholder is still active')
                continue
            from .assets import resolve
            source = resolve(root, obj.png_path)
            declared = policy['assets'].get(obj.png_path)
            evidence = dict(registry)
            if declared:
                known = evidence.get(declared[0])
                if known is None:
                    evidence[declared[0]] = declared[1]
                elif declared[1]['operation'] != 'observed':
                    combined = dict(declared[1])
                    combined['samples_per_output_pixel'] = [min(a,b) for a,b in zip(known['samples_per_output_pixel'],declared[1]['samples_per_output_pixel'])]
                    evidence[declared[0]] = combined
            data = sampling(root, source, evidence)
            if not declared:
                result['metadata_failures'].append(f'{obj.id}: missing XML printQuality asset')
            elif declared[0] != data['sha256'] or declared[1]['output_px'] != data['native_px']:
                result['metadata_failures'].append(f'{obj.id}: XML source hash/dimensions changed; register and review new source')
            with Image.open(source) as im:
                stretch = axis_stretch(im.convert('RGBA'), m)
            effective = [dpi*data['samples_per_pixel'][i]/stretch[i] for i in range(2)]
            worst = min(effective)
            data.update(layer=item['node'].get('key'), object=obj.id,
                        window=item['node'].get('window'), visible_bounds_px=list(visible),
                        visible_alpha_sha256=hashlib.sha256(visible_alpha.tobytes()).hexdigest(),
                        effective_ppi=effective, minimum_effective_ppi=worst,
                        enlargement_headroom_at_300=worst/minimum,
                        required_native_px_at_minimum=[math.ceil(data['native_px'][i]*stretch[i]*minimum/dpi) for i in range(2)],
                        required_native_px_at_target=[math.ceil(data['native_px'][i]*stretch[i]*target/dpi) for i in range(2)])
            if sha256(source) != data['sha256']:
                raise ValueError(f'Source changed during audit: {source}; rerun the preflight')
            result['layers'].append(data)
            if worst < minimum-1e-6:
                result['failures'].append(f'{obj.id}: {worst:.1f} DPI < {minimum:g}')
            if not data['sampling_verified']:
                result['unverified'].append(obj.id)
            if worst < target-1e-6:
                result['reserve_shortfalls'].append(obj.id)
            if m.get('effects') or m.get('effect'):
                result['unverified'].append(f'{obj.id}: nonlinear effect needs a separate sampling audit')
    finally:
        renderer.ROOT = old_root
    result['layers'].reverse()
    result['has_artwork'] = bool(result['layers'])
    if not snapshots and not sampling_only:
        result['failures'].append('Page has no render layers; planned, not ready for print')
    result['sampling_minimum_pass'] = not result['failures']
    result['print_quality_pass'] = result['sampling_minimum_pass'] and not result['metadata_failures']
    result['source_sampling_verified'] = not result['failures'] and not result['unverified']
    result['reserve_pass'] = result['source_sampling_verified'] and not result['reserve_shortfalls']
    return result


def markdown(reports):
    lines = ['# Audit tiskového rozlišení', '',
             'DPI se počítá z dekódovaných pixelů a měřítka v XML. DPI tag PNG se nepoužívá.',
             '600 DPI je rezerva zdroje pro 2× zvětšení; výstupní stránka může zůstat 300 DPI.',
             'Neznámý původ znamená, že historické zvětšení nelze spolehlivě vyloučit; uvedené DPI je pak jen horní mez. DPI není měření ostrosti.', '']
    for report in reports:
        lines += [f"## {report['page']}", '',
                  f"Plátno {report['canvas_px']}, fyzicky {report['physical_mm'][0]:.2f} × {report['physical_mm'][1]:.2f} mm.",
                  f"Výsledek kontroly minima a XML dat: **{'PASS' if report['print_quality_pass'] else 'FAIL'}**. Chyby rozlišení/sazby: {len(report['failures'])}; chyby XML dat: {len(report['metadata_failures'])}.",
                  f"Informativně: nedoložená historie {len(report['unverified'])}; pod rezervou {report['target_ppi']:g} DPI: {len(report['reserve_shortfalls'])}. Tyto dvě položky samy test neshodí.", '',
                  '| Objekt | Zdroj px | DPI (nejhorší osa) | Zvětšení při 300 DPI | Původ vzorkování |',
                  '|---|---:|---:|---:|---|']
        for layer in report['layers']:
            lines.append(f"| {layer['object']} | {' × '.join(map(str, layer['native_px']))} | {layer['minimum_effective_ppi']:.1f} | {layer['enlargement_headroom_at_300']:.2f}× | {'doložený' if layer['sampling_verified'] else 'neověřený'} |")
        lines += ['', *[f'- {failure}' for failure in report['failures'] + report['metadata_failures']], '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--page', default='all')
    parser.add_argument('--source', default='02_pages')
    parser.add_argument('--output', help='Optional directory for explicitly requested audit files; default is console only')
    parser.add_argument('--strict', action='store_true')
    parser.add_argument('--inventory', action='store_true')
    parser.add_argument('--register', action='store_true', help='Explicitly record measured source data in page XML without changing artwork')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    registry = read_registry(root)
    sources = sorted((root/args.source).glob('page*.xml'), key=lambda p: int(p.stem[4:])) if args.page == 'all' else [root/args.source/f"page{args.page.removeprefix('page')}.xml"]
    if args.register:
        from .quality import update_page
        from .xml import read, serialize
        for path in sources:
            before = path.read_bytes()
            page = read(path)
            update_page(page, root, registry=registry)
            if path.read_bytes() != before:
                raise ValueError(f'Page changed during registration: {path}')
            from .edit import save_page
            save_page(root,path,serialize(page).encode(),before=before)
    reports = [audit_page(root, path, registry=registry) for path in sources]
    output = root/args.output if args.output else None
    if output:
        output.mkdir(parents=True, exist_ok=True)
        (output/'pages.json').write_text(json.dumps(reports, ensure_ascii=False, indent=2)+'\n')
        (output/'pages.md').write_text(markdown(reports))
    if args.inventory:
        paths = sorted([*(root/'03_composition').glob('watercolor/**/*.png'),
                        *(root/'04_objects').glob('*/watercolor/**/*.png'),
                        *(root/'05_masks').glob('*/watercolor/**/*.png')])
        assets = []
        for path in paths:
            data = sampling(root, path, registry)
            bounds = data['alpha_bounds']
            content = [bounds[2]-bounds[0],bounds[3]-bounds[1]] if bounds else [0,0]
            data['content_px'] = content
            data['max_content_mm_at_300'] = [content[i]*data['samples_per_pixel'][i]/300*25.4 for i in range(2)]
            data['uses'] = [{'page': r['page'], 'object': l['object'], 'ppi': l['minimum_effective_ppi']} for r in reports for l in r['layers'] if l['path'] == data['path']]
            assets.append(data)
        if output:
            (output/'watercolor-assets.json').write_text(json.dumps(assets, ensure_ascii=False, indent=2)+'\n')
        else:
            for asset in assets:
                print(f"{asset['path']}: {asset['native_px']} px; content at 300 PPI: {asset['max_content_mm_at_300']} mm")
    for report in reports:
        print(f"{report['page']}: {'PASS' if report['print_quality_pass'] else 'FAIL'} — {len(report['failures'])} resolution/layout failures, {len(report['metadata_failures'])} XML metadata failures; {len(report['unverified'])} history warnings")
        for failure in report['failures'] + report['metadata_failures']:
            print('  '+failure)
    if output:
        print(f'Report: {output / "pages.md"}')
    if args.strict and any(not r['print_quality_pass'] for r in reports):
        raise SystemExit(2)


if __name__ == '__main__':
    main()
