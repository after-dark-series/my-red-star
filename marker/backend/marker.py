"""Marker's in-memory previews and narrowly scoped Python placement edits."""
from __future__ import annotations

import ast
import base64
from contextlib import redirect_stdout
import hashlib
from io import BytesIO, StringIO
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import tokenize

from PIL import Image

from importlib import import_module
from render.xml import default_source

object_module = import_module("render.object")
renderer = import_module("render.print")
RenderObject = object_module.RenderObject
page_module = import_module("render.page")
Page = page_module.Page
DEFAULT_PAGE_SIZE = page_module.DEFAULT_PAGE_SIZE


class Conflict(ValueError):
    pass


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def png_bytes(image, dpi=300):
    stream = BytesIO()
    image.save(stream, format='PNG', dpi=(dpi, dpi))
    return stream.getvalue()


def data_url(data):
    return 'data:image/png;base64,' + base64.b64encode(data).decode('ascii')


def positive_id(value, prefix, name, *, allow_zero=False):
    digits = r'0|[1-9][0-9]*' if allow_zero else r'[1-9][0-9]*'
    match = re.fullmatch(rf'(?:{prefix})?({digits})', str(value))
    if not match:
        kind = 'nonnegative' if allow_zero else 'positive'
        raise ValueError(f'{name} must be a {kind} number or {prefix}N')
    return int(match[1])


def parse_source(text, page_number):
    """Track draw sites, using the existing # PnWn: authoring sections."""
    tree = ast.parse(text)
    tags = []
    for token in tokenize.generate_tokens(StringIO(text).readline):
        if token.type != tokenize.COMMENT:
            continue
        match = re.match(r'#\s*P(\d+)(?:W(\d+))?:', token.string)
        if match and int(match[1]) == page_number:
            tags.append((token.start[0], int(match[2]) if match[2] else None))
    calls = sorted((node for node in ast.walk(tree) if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute) and node.func.attr == 'render'),
                   key=lambda node: (node.lineno, node.col_offset))
    sites = {}
    for index, call in enumerate(calls):
        window = None
        for line, tag in tags:
            if line > call.lineno:
                break
            window = tag
        sites[str(index)] = {'call': call, 'window': window}
    return tree, sites


class Instrument(ast.NodeTransformer):
    def __init__(self, sites):
        self.keys = {id(site['call']): key for key, site in sites.items()}

    def visit_Call(self, node):
        key = self.keys.get(id(node))
        node = self.generic_visit(node)
        if key is None:
            return node
        return ast.copy_location(ast.Call(
            func=ast.Name(id='__marker_draw__', ctx=ast.Load()),
            args=[ast.Constant(key), node.func.value, *node.args], keywords=node.keywords), node)


def transformed_bounds(obj, root):
    if obj.text_enabled:
        from render.text import rasterize
        source = rasterize(obj.text_spec)
    elif obj.rule_enabled:
        from render.lines import rasterize
        source = rasterize(obj.rule_spec)
    else:
        with Image.open(root / obj.png_path) as image:
            source = image.convert('RGBA')
    transformed, anchor = renderer._transform_layer(source, obj.metadata)
    bbox = transformed.getchannel('A').getbbox()
    if bbox is None:
        return None
    x, y = obj.metadata['position']
    left, top = round(x - anchor[0]), round(y - anchor[1])
    bounds = [bbox[0] + left, bbox[1] + top, bbox[2] + left, bbox[3] + top]
    clips = []
    if obj.metadata['clip']:
        clips.append(obj.metadata['clip'])
    if obj.metadata['clip_polygon']:
        xs, ys = zip(*obj.metadata['clip_polygon'])
        clips.append([min(xs), min(ys), max(xs), max(ys)])
    for clip in clips:
        bounds = [max(bounds[0], clip[0]), max(bounds[1], clip[1]),
                  min(bounds[2], clip[2]), min(bounds[3], clip[3])]
    return bounds if bounds[2] > bounds[0] and bounds[3] > bounds[1] else None


class Editor:
    def __new__(cls, root, config):
        if cls is Editor:
            page = positive_id(config.get('page'), 'page', 'MARKER_PAGE', allow_zero=True)
            if (Path(root) / (config.get('source') or default_source(root)) / f'page{page}.xml').is_file():
                from .xml_editor import XmlEditor
                return object.__new__(XmlEditor)
        return object.__new__(cls)

    def __init__(self, root, config):
        self.root = Path(root).resolve()
        self.page_number = positive_id(config.get('page'), 'page', 'MARKER_PAGE', allow_zero=True)
        self.window = positive_id(config.get('window'), 'window', 'MARKER_WINDOW')
        self.page_name = f'page{self.page_number}'
        source = config.get('source') or default_source(root)
        source_root = (self.root / source).resolve()
        if not source_root.is_relative_to(self.root) or source_root == self.root:
            raise ValueError('RENDER_SOURCE must be a subdirectory inside the repository')
        self.path = source_root / (self.page_name + '.py')
        if self.path.is_symlink() or not self.path.resolve().is_relative_to(source_root):
            raise ValueError('Page source must stay inside RENDER_SOURCE without a symlink')
        self.text = self.path.read_text()
        self.revision = digest(self.text)
        object_module.ROOT = renderer.ROOT = self.root

    def evaluate(self, text=None, overrides=None, paint=True):
        text = self.text if text is None else text
        tree, sites = parse_source(text, self.page_number)
        snapshots = []
        seen = set()
        overrides = overrides or {}

        def draw(key, obj, *args, **kwargs):
            if not isinstance(obj, RenderObject):
                raise ValueError('Marker supports RenderObject.render() draw calls only')
            if key in seen:
                raise ValueError('A render() site runs more than once; use explicit independent draw calls for Marker')
            if args or kwargs:
                raise ValueError('Marker page draws must use the active Page context')
            seen.add(key)
            copy = obj.instance(obj.id)
            if key in overrides:
                copy.set_position(*overrides[key]['position']).set_scale(overrides[key]['scale'])
                copy.set_rotation(overrides[key].get('rotation_deg', copy.metadata['rotation_deg']))
            snapshots.append({'key': key, 'window': sites[key]['window'], 'object': copy})
            if paint:
                copy.render()
            # Preview overrides never change the object subsequently inherited by a clone.
            return obj

        tree = ast.fix_missing_locations(Instrument(sites).visit(tree))
        namespace = {'__marker_draw__': draw, '__file__': str(self.path), '__name__': '__marker_page__'}
        with redirect_stdout(StringIO()):
            exec(compile(tree, str(self.path), 'exec'), namespace)
            page = Page(self.page_name, namespace.get('PAGE_SIZE', DEFAULT_PAGE_SIZE), namespace.get('DPI', 300))
            if page.size[0] * page.size[1] > 40_000_000:
                raise ValueError('Page is too large for interactive Marker previews')
            with page:
                namespace['draw']()
        return page, snapshots

    def check_revision(self, revision):
        if revision != self.revision or self.path.read_text() != self.text:
            raise Conflict('Python page changed outside Marker. Reload before saving your edits.')

    def selected_layer(self, item):
        # Window 1 also owns ungrouped cover artwork in the editor. XML keeps
        # those layers page-wide; no artificial scene/window needs to be saved.
        return (item['window'] == self.window or
                (self.page_number == 0 and self.window == 1 and item['window'] is None))

    def validate_transforms(self, transforms, snapshots):
        if not isinstance(transforms, dict):
            raise ValueError('transforms must be an object')
        allowed = {item['key']: item['object'] for item in snapshots
                   if self.selected_layer(item) and not item['object'].disabled
                   and not item['object'].description_enabled
                   and not item['object'].is_frame}
        result = {}
        for key, values in transforms.items():
            if key not in allowed:
                raise ValueError(f'Layer {key} is not editable in P{self.page_number}W{self.window}')
            if not isinstance(values, dict) or not {'position', 'scale'} <= set(values) or set(values) - {'position', 'scale', 'rotation_deg'}:
                raise ValueError('Only position, scale and rotation_deg can be edited')
            obj = allowed[key].instance(allowed[key].id)
            position = values['position']
            if not isinstance(position, list) or len(position) != 2:
                raise ValueError('position must contain x and y')
            obj.set_position(*position).set_scale(values['scale'])
            obj.set_rotation(values.get('rotation_deg', obj.metadata['rotation_deg']))
            metadata = obj.metadata
            scale = metadata['scale']
            sx, sy = scale if isinstance(scale, list) else (scale, scale)
            if min(sx, sy) < 0.001 or max(sx, sy) > 20 or max(map(abs, position)) > 100_000:
                raise ValueError('Position or scale exceeds the interactive editing limits')
            if obj.text_enabled:
                from render.text import measure
                native_width, native_height = measure(obj.text_spec)
            elif obj.rule_enabled:
                spec = obj.rule_spec
                native_width, native_height = spec['width'], spec['thickness']
            else:
                with Image.open(self.root / obj.png_path) as image:
                    native_width, native_height = image.size
            width, height = native_width * sx, native_height * sy
            if max(width, height) > 20_000 or width * height > 64_000_000:
                raise ValueError('Scaled layer is too large for an interactive preview')
            result[key] = {k: metadata[k] for k in ('position', 'scale', 'rotation_deg')}
        return result

    def state(self, overrides=None, revision=None):
        if revision is not None:
            self.check_revision(revision)
        _, baseline = self.evaluate(paint=False)
        overrides = self.validate_transforms(overrides or {}, baseline)
        page, snapshots = self.evaluate(overrides=overrides)
        layers = []
        clips = []
        for item in snapshots:
            obj = item['object']
            if self.selected_layer(item) and obj.description_enabled:
                # Panel descriptions are visible but their geometry is authored
                # through clips in Python, not artwork position/scale handles.
                metadata = obj.metadata
                if metadata['clip']:
                    clips.append(metadata['clip'])
                elif metadata['clip_polygon']:
                    xs, ys = zip(*metadata['clip_polygon'])
                    clips.append([min(xs), min(ys), max(xs), max(ys)])
                continue
            if not self.selected_layer(item) or obj.is_frame:
                continue
            metadata = obj.metadata
            bounds = None if obj.disabled else transformed_bounds(obj, self.root)
            if metadata['clip']:
                clips.append(metadata['clip'])
            elif bounds:
                clips.append(bounds)
            layers.append({'key': item['key'], 'id': obj.id, 'image': '(XML text)' if obj.text_enabled else '(XML rule)' if obj.rule_enabled else obj.png_path,
                           'position': metadata['position'], 'scale': metadata['scale'],
                           'rotation_deg': metadata['rotation_deg'],
                           'disabled': obj.disabled, 'bounds': bounds})
        if clips:
            viewport = [max(0, math.floor(min(c[0] for c in clips) - 20)),
                        max(0, math.floor(min(c[1] for c in clips) - 20)),
                        min(page.size[0], math.ceil(max(c[2] for c in clips) + 20)),
                        min(page.size[1], math.ceil(max(c[3] for c in clips) + 20))]
        else:
            viewport = [0, 0, *page.size]
        if viewport[2] <= viewport[0] or viewport[3] <= viewport[1]:
            viewport = [0, 0, *page.size]
        return {'revision': self.revision, 'source': self.path.relative_to(self.root).as_posix(),
                'page': self.page_number, 'window': self.window,
                'size': list(page.size), 'viewport': viewport, 'layers': layers,
                'image': data_url(png_bytes(page.canvas, page.dpi))}

    def rewrite(self, text, updates):
        """Replace only the final placement setters before the targeted render()."""
        _, sites = parse_source(text, self.page_number)
        raw = text.encode('utf-8')
        lines = raw.splitlines(keepends=True)
        offsets = [0]
        for line in lines:
            offsets.append(offsets[-1] + len(line))

        def span(node):
            return offsets[node.lineno - 1] + node.col_offset, offsets[node.end_lineno - 1] + node.end_col_offset

        edits = []
        for key, values in updates.items():
            call = sites[key]['call']
            node = call.func.value
            setters = {}
            # Calls after instance() affect only this instance; don't edit a parent expression.
            while isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                name = node.func.attr
                if name in {'instance', 'render'}:
                    break
                setters.setdefault(name, node)
                node = node.func.value
            additions = ''
            for field, name in [('position', 'set_position'), ('scale', 'set_scale'),
                                ('rotation_deg', 'set_rotation')]:
                if field not in values:
                    continue
                args = values[field] if field == 'position' else [values[field]]
                rendered = ', '.join(repr(arg) for arg in args)
                existing = setters.get(name)
                if existing and existing.args and not existing.keywords:
                    start = span(existing.args[0])[0]
                    end = span(existing.args[-1])[1]
                    edits.append((start, end, rendered.encode()))
                else:
                    additions += f'.{name}({rendered})'
            if additions:
                offset = span(call.func.value)[1]
                edits.append((offset, offset, additions.encode()))
        for start, end, replacement in sorted(edits, reverse=True):
            raw = raw[:start] + replacement + raw[end:]
        candidate = raw.decode('utf-8')
        ast.parse(candidate)
        return candidate

    def save(self, payload):
        self.check_revision(payload.get('revision'))
        _, baseline = self.evaluate(paint=False)
        updates = self.validate_transforms(payload.get('transforms', {}), baseline)
        desired = {item['key']: item['object'].metadata for item in baseline}
        for key, values in updates.items():
            desired[key] = {**desired[key], **values}
        # Only changed transforms get written. Compensate inheritance so another draw
        # (including a clone of a changed object) retains its previous placement.
        candidate = self.text
        for _ in range(len(baseline) + 1):
            _, current = self.evaluate(candidate, paint=False)
            if [item['key'] for item in current] != [item['key'] for item in baseline]:
                raise ValueError('Editing changed the draw sequence')
            corrections = {}
            for item, original in zip(current, baseline):
                obj, old = item['object'], original['object']
                if obj.id != old.id or obj._png_path != old._png_path or obj.disabled != old.disabled:
                    raise ValueError('Editing changed an unrelated layer property')
                target = desired[item['key']]
                if any(obj.metadata[k] != target[k] for k in ('position', 'scale', 'rotation_deg')):
                    corrections[item['key']] = {k: target[k] for k in ('position', 'scale', 'rotation_deg')
                                                if obj.metadata[k] != target[k]}
                if any(obj.metadata[k] != target[k] for k in target if k not in ('position', 'scale', 'rotation_deg')):
                    raise ValueError('Editing changed a clip or effect')
            if not corrections:
                break
            candidate = self.rewrite(candidate, corrections)
        else:
            raise ValueError('Could not preserve independent layer placements')
        page, _ = self.evaluate(candidate)
        marks = payload.get('annotations', '')
        if not isinstance(marks, str) or not marks.startswith('data:image/png;base64,'):
            raise ValueError('annotations must be a transparent PNG data URL')
        try:
            decoded = base64.b64decode(marks.split(',', 1)[1], validate=True)
            with Image.open(BytesIO(decoded)) as image:
                if image.format != 'PNG' or image.size != page.size or image.mode != 'RGBA':
                    raise ValueError('Annotations must be RGBA PNG with the full page dimensions')
                overlay = image.copy()
        except (OSError, ValueError) as exc:
            raise ValueError(f'Invalid annotations: {exc}') from exc
        marked = Image.alpha_composite(page.canvas, overlay)
        # Fixed output paths: no INPUT_IMAGE or PRINT_ROOT can redirect marks into canon.
        print_dir = self.root / '06_print'
        if print_dir.is_symlink() or print_dir.resolve() != print_dir:
            raise ValueError('06_print/ must be a real directory inside the repository')
        print_dir.mkdir(exist_ok=True)
        clean_path = print_dir / (self.page_name + '.png')
        marked_path = print_dir / 'output.png'
        if clean_path.is_symlink() or marked_path.is_symlink():
            raise ValueError('Print output files must not be symlinks')
        writes = [(clean_path, png_bytes(page.canvas, page.dpi)),
                  (marked_path, png_bytes(marked, page.dpi))]
        if candidate != self.text:
            writes.append((self.path, candidate.encode('utf-8')))
        staged = []
        backups = {}
        try:
            for destination, content in writes:
                backups[destination] = destination.read_bytes() if destination.exists() else None
                fd, name = tempfile.mkstemp(prefix='.marker-', dir=destination.parent)
                staged.append((Path(name), destination))
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(content)
                if destination.exists():
                    os.chmod(name, destination.stat().st_mode)
            self.check_revision(payload.get('revision'))
            installed = []
            try:
                for temporary, destination in staged:
                    os.replace(temporary, destination)
                    installed.append(destination)
            except OSError:
                for destination in reversed(installed):
                    if backups[destination] is None:
                        destination.unlink(missing_ok=True)
                    else:
                        destination.write_bytes(backups[destination])
                raise
        finally:
            for temporary, _ in staged:
                temporary.unlink(missing_ok=True)
        self.text = candidate
        self.revision = digest(candidate)
        return {'revision': self.revision, 'source': self.path.relative_to(self.root).as_posix(),
                'output': '06_print/output.png', 'clean': clean_path.relative_to(self.root).as_posix()}


def main():
    request = json.load(sys.stdin)
    try:
        editor = Editor(request['root'], request['config'])
        operation = request['operation']
        if operation == 'state':
            result = editor.state()
        elif operation == 'preview':
            result = editor.state(request['payload'].get('transforms', {}), request['payload'].get('revision'))
        elif operation == 'save':
            result = editor.save(request['payload'])
        else:
            raise ValueError('Unknown Marker operation')
        print(json.dumps(result))
    except Exception as exc:
        print(json.dumps({'error': str(exc), 'status': 409 if isinstance(exc, Conflict) else getattr(exc, 'status', 400),
                          'code': getattr(exc, 'code', 'invalid_request')}))
        sys.exit(1)


if __name__ == '__main__':
    # Keep Editor/Conflict identities shared with XmlEditor under `python -m`.
    from marker.backend.marker import main as run
    run()
