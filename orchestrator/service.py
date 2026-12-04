"""Transport-independent planning operations; CLI and HTTP share planning.run."""
from pathlib import Path
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from PIL import Image
from . import planning


class RequestError(ValueError):
    pass


class ImageGenerationError(ValueError):
    def __init__(self, error):
        super().__init__(error['message'])
        self.status = error['status']
        self.details = {k: v for k, v in error.items() if k not in ('message', 'status')}


class CompositionError(ImageGenerationError):
    pass


class DecompositionError(ImageGenerationError):
    pass


def integer(value, name, maximum=100000):
    if type(value) is not int or not 1 <= value <= maximum:
        raise RequestError(f'{name} musí být celé číslo od 1 do {maximum}.')
    return value


def run_composition(root, env, page, window, dry_run):
    return run_image_worker('composition', CompositionError, root, env, page, window, dry_run)


def run_decomposition(root, env, page, window, dry_run):
    return run_image_worker('decomposition', DecompositionError, root, env, page, window, dry_run)


def run_image_worker(stage, error_type, root, env, page, window, dry_run):
    audit = root/'cache/openai'/f'P{page}W{window}'
    audit.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix=f'http-{stage}-', dir=audit))
    result_path = run/'result.json'
    command = [sys.executable, '-m', f'orchestrator.{stage}_http', str(root),
               str(page), str(window), str(result_path)]
    if dry_run:
        command.append('--dry-run')
    child_env = {k: v for k, v in os.environ.items()
                 if not k.startswith(('OPENAI_', 'ORCHESTRATOR_'))}
    child_env.update(env)
    child_env['PYTHONPYCACHEPREFIX'] = str(root/'cache/python')
    with (run/'worker.log').open('w') as log:
        completed = subprocess.run(command, cwd=Path(__file__).resolve().parents[1],
                                   env=child_env, stdout=log, stderr=subprocess.STDOUT)
    if completed.returncode or not result_path.is_file():
        raise RuntimeError(f'{stage} worker failed')
    record = json.loads(result_path.read_text())
    if 'error' in record:
        error = record['error']
        if error['status'] == 409:
            raise planning.ResourceConflict(error['code'], error['message'], error['pages'])
        if error['status'] == 404:
            raise FileNotFoundError(error['message'])
        raise error_type(error)
    return record['result']


class PlanningService:
    def __init__(self, root, env, client_factory=None, composition_runner=None, decomposition_runner=None, style_client_factory=None):
        self.root = Path(root).resolve()
        # A request must never inherit unrelated CLI selectors or FORCE from .env.
        self.env = {k: env[k] for k in ('OPENAI_API_KEY', 'ORCHESTRATOR_MODEL',
                    'ORCHESTRATOR_MAX_OUTPUT_TOKENS') if k in env}
        self.client_factory = client_factory
        self.image_env = {k: env[k] for k in ('OPENAI_API_KEY', 'OPENAI_IMAGE_MODEL',
                         'OPENAI_IMAGE_QUALITY', 'OPENAI_IMAGE_SIZE', 'OPENAI_ASSET_PPI') if k in env}
        self.composition_runner = composition_runner or run_composition
        self.decomposition_runner = decomposition_runner or run_decomposition
        from .object_style import ObjectStyleService
        self.object_styles = ObjectStyleService(self.root, self.image_env, style_client_factory)
        self.creation_lock = threading.Lock()

    def convert_object_style(self, object_id, body):
        if not self.creation_lock.acquire(blocking=False):
            raise planning.ResourceConflict('planning_busy', 'Jiné vytváření právě probíhá.')
        try:
            return self.object_styles.convert(object_id, body)
        finally:
            self.creation_lock.release()

    def create_composition(self, page, window, body):
        integer(page, 'page'); integer(window, 'window')
        if type(body) is not dict or set(body) - {'dry_run', 'style', 'carousel', 'async', 'component_mode'}:
            raise RequestError('Povolena jsou pouze pole dry_run, style, carousel a async.')
        if 'carousel' not in body:
            raise RequestError('Vyber podklady v Composition a pošli carousel s revision a layers. Staré generování bez výběru podkladů již není podporováno.')
        from render.composition import validate_style
        style = validate_style(body['style']) if 'style' in body else None
        dry_run = body.get('dry_run', False)
        if type(dry_run) is not bool:
            raise RequestError('dry_run musí být JSON boolean.')
        if type(body.get('async', False)) is not bool:
            raise RequestError('async musí být JSON boolean.')
        if type(body.get('component_mode', False)) is not bool:
            raise RequestError('component_mode musí být JSON boolean.')
        if body.get('async') and not dry_run:
            from .composition_jobs import start
            return start(self.root, self.image_env, page, window, body)
        if not self.creation_lock.acquire(blocking=False):
            raise planning.ResourceConflict('planning_busy', 'Jiné vytváření právě probíhá.')
        try:
            env = {**self.image_env, **({'OPENAI_COMPOSITION_STYLE': style} if style else {})}
            env['OPENAI_CAROUSEL_REQUEST'] = json.dumps(body['carousel'])
            result = self.composition_runner(self.root, env, page, window, dry_run)
            return {**result, 'page': page, 'window': window,
                    'page_url': f'/page/{page}', 'composition_url': f'/page/{page}/window/{window}/composition' + (f'?style={style}' if style else '')}
        finally:
            self.creation_lock.release()

    def composition_references(self, page, window, style=None):
        from .composition_references import state
        return state(self.root, page, window, style)

    def remove_composition_reference(self, page, window, key, revision):
        from .composition_references import remove
        return remove(self.root, page, window, key, revision)

    def activate_composition(self, page, window, body):
        if body.get('action') == 'keep':
            from .composition_jobs import keep
            return keep(self.root, page, window, body)
        from .composition_variants import activate
        return activate(self.root, page, window, body)

    def _composition_style(self, style):
        from render.composition import validate_style
        return validate_style(style) if style is not None else None

    def _remove_composition(self, page, window, style=None, *, backup=False):
        from .composition import remove_composition
        integer(page, 'page'); integer(window, 'window')
        style = self._composition_style(style)
        if not self.creation_lock.acquire(blocking=False):
            raise planning.ResourceConflict('planning_busy', 'Jiné vytváření právě probíhá.')
        try:
            result = remove_composition(self.root, page, window, style, backup=backup)
            suffix = f'?style={style}' if style else ''
            return {**result, 'page_number': page, 'window_number': window,
                    'page_url': f'/page/{page}',
                    'composition_url': f'/page/{page}/window/{window}/composition{suffix}'}
        finally:
            self.creation_lock.release()

    def delete_composition(self, page, window, style=None):
        return self._remove_composition(page, window, style, backup=False)

    def backup_composition(self, page, window, style=None):
        return self._remove_composition(page, window, style, backup=True)

    def read_object(self, page, window, object_id):
        from .window_objects import read_object
        return read_object(self.root, page, window, object_id)

    def read_window_xml(self, page, window):
        from .window_xml import read
        return read(self.root, page, window)

    def write_window_xml(self, page, window, body, *, action):
        from .window_xml import write
        if not self.creation_lock.acquire(blocking=False):
            raise planning.ResourceConflict('planning_busy', 'Jiné vytváření právě probíhá.')
        try:
            return write(self.root, page, window, body, action=action)
        finally:
            self.creation_lock.release()

    def create_decomposition(self, page, window, body):
        from .decomposition import check_creation
        integer(page, 'page'); integer(window, 'window')
        if type(body) is not dict or set(body) - {'dry_run', 'style', 'objects', 'image'}:
            raise RequestError('Povolena jsou pouze pole dry_run, style, objects a image.')
        from render.composition import validate_style
        style = validate_style(body['style']) if 'style' in body else None
        dry_run = body.get('dry_run', False)
        if type(dry_run) is not bool:
            raise RequestError('dry_run musí být JSON boolean.')
        if not self.creation_lock.acquire(blocking=False):
            raise planning.ResourceConflict('planning_busy', 'Jiné vytváření právě probíhá.')
        try:
            check_creation(self.root, page, window, style, body.get('objects'), body.get('image'))
            env = {**self.image_env, **({'OPENAI_COMPOSITION_STYLE': style} if style else {})}
            if 'objects' in body:
                env['OPENAI_DECOMPOSITION_OBJECTS'] = json.dumps(body['objects'])
            if 'image' in body:
                env['OPENAI_DECOMPOSITION_IMAGE'] = body['image']
            result = self.decomposition_runner(self.root, env, page, window, dry_run)
            return {**result, 'page': page, 'window': window,
                    'page_url': f'/page/{page}', 'composition_url': f'/page/{page}/window/{window}/composition' + (f'?style={style}' if style else '')}
        finally:
            self.creation_lock.release()

    def update_object(self, page, window, object_id, body, *, action='update'):
        from .window_objects import update
        if not self.creation_lock.acquire(blocking=False):
            raise planning.ResourceConflict('planning_busy', 'Jiné vytváření právě probíhá.')
        try:
            return update(self.root, page, window, object_id, body, action=action)
        finally:
            self.creation_lock.release()

    def remove_background(self, object_id, body):
        from .background import remove_background
        if not self.creation_lock.acquire(blocking=False):
            raise planning.ResourceConflict('planning_busy', 'Jiné vytváření právě probíhá.')
        try:
            return remove_background(self.root, object_id, body)
        finally:
            self.creation_lock.release()

    def validate(self, operation, body):
        if type(body) is not dict:
            raise RequestError('Tělo musí být JSON objekt.')
        allowed = {'dry_run', 'model'}
        allowed |= {'chapter', 'start_page', 'page_count'} if operation == 'pages' else {'page', 'pages'}
        if operation not in ('pages', 'windows'):
            raise RequestError('Neznámá operace.')
        if set(body) - allowed:
            raise RequestError('Neznámá pole požadavku: ' + ', '.join(sorted(set(body) - allowed)))
        data = {}
        for key in ('dry_run',):
            value = body.get(key, False)
            if type(value) is not bool:
                raise RequestError(f'{key} musí být JSON boolean.')
            data[key] = value
        if 'model' in body:
            if not isinstance(body['model'], str) or not re.fullmatch(r'[A-Za-z0-9._:-]{1,100}', body['model']):
                raise RequestError('Neplatný model.')
            data['model'] = body['model']
        if operation == 'pages':
            chapter = body.get('chapter')
            if type(chapter) is int:
                chapter = f'chapter{integer(chapter, "chapter")}.md'
            if not isinstance(chapter, str) or not re.fullmatch(r'(?:01_chapters/)?chapter[1-9][0-9]*\.md', chapter):
                raise RequestError('chapter musí být číslo kapitoly nebo cesta 01_chapters/chapterN.md.')
            source = planning.chapter_path(self.root, chapter)
            data['chapter'] = source.relative_to(self.root).as_posix()
            if 'start_page' in body:
                data['start_page'] = integer(body['start_page'], 'start_page')
            if 'page_count' in body:
                data['page_count'] = integer(body['page_count'], 'page_count', 100)
        else:
            if ('page' in body) == ('pages' in body):
                raise RequestError('Zadej právě jedno z polí page nebo pages.')
            pages = [body['page']] if 'page' in body else body['pages']
            if type(pages) is not list or not 1 <= len(pages) <= 100:
                raise RequestError('pages musí obsahovat 1 až 100 čísel stran.')
            for page in pages:
                integer(page, 'page')
                path = planning.xml.confined(self.root, f'02_pages/page{page}.xml')
                if not path.is_file():
                    raise RequestError(f'Chybí 02_pages/page{page}.xml.')
            if len(set(pages)) != len(pages):
                raise RequestError('Čísla stran se nesmí opakovat.')
            data['pages'] = pages[:]
        return data

    def environment(self, operation, data):
        env = {**self.env, 'ORCHESTRATOR_DRY_RUN': str(data['dry_run']).lower(),
               'ORCHESTRATOR_FORCE': 'false'}
        if 'model' in data:
            env['ORCHESTRATOR_MODEL'] = data['model']
        if operation == 'pages':
            env.update(ORCHESTRATOR_CHAPTER=data['chapter'],
                       ORCHESTRATOR_START_PAGE=str(data.get('start_page', 'auto')))
            if 'page_count' in data:
                env['ORCHESTRATOR_PAGE_COUNT'] = str(data['page_count'])
        return env

    def check_creation(self, operation, data):
        env = self.environment(operation, data)
        if operation == 'pages':
            planning.check_creation(operation, self.root, env)
        else:
            for number in data['pages']:
                planning.check_creation(operation, self.root, {**env, 'ORCHESTRATOR_PAGE': str(number)})

    def execute(self, operation, data, progress=lambda result: None):
        env = self.environment(operation, data)
        if operation == 'pages':
            result = planning.run('pages', self.root, env, self.client_factory, create_only=True)
            progress(result)
            return
        for number in data['pages']:
            result = planning.run('windows', self.root,
                                  {**env, 'ORCHESTRATOR_PAGE': str(number)}, self.client_factory,
                                  create_only=True)
            progress({'page': number, **result})

    def create(self, operation, body):
        """Synchronous create-only call. Nothing is queued or retried."""
        data = self.validate(operation, body)
        if not self.creation_lock.acquire(blocking=False):
            raise planning.ResourceConflict('planning_busy', 'Jiné vytváření právě probíhá.')
        try:
            self.check_creation(operation, data)
            results = []
            self.execute(operation, data, results.append)
            if data['dry_run']:
                return {'status': 'dry-run', 'results': results}
            if operation == 'pages':
                number = int(Path(data['chapter']).stem.removeprefix('chapter'))
                return {'status': 'generated', 'results': results, **self.chapter_pages(number)}
            return self.page_png(data['pages'][0])
        finally:
            self.creation_lock.release()

    def pages(self):
        return [{'page': n, 'through_page': int(page.get('throughPage', n)),
                 'source': page.find('story').get('source'),
                 'story_status': page.find('story').get('status'),
                 'windows_status': page.find('windows').get('status'),
                 'window_count': len(page.findall('windows/window'))}
                for n, (_, page) in sorted(planning.read_pages(self.root).items())]

    def workspace_pages(self):
        from .workspace import pages
        return pages(self.root)

    def workspace_page(self, page):
        from .workspace import page as page_view
        return page_view(self.root, page)

    def workspace_reader(self, page, *, spread=False):
        from .workspace import reader
        return reader(self.root, page, spread=spread)

    def workspace_window(self, page, window):
        from .workspace import window as window_view
        return window_view(self.root, page, window)

    def window_layer_thumbnail(self, page, window, key, image=None, *, image_format='PNG', max_size=480):
        from .layer_editor import thumbnail
        return thumbnail(self.root, page, window, key, image, image_format=image_format, max_size=max_size)

    def window_layers(self, page, window):
        from .layer_editor import state
        return state(self.root, page, window)

    def delete_window_layer(self, page, window, key, revision):
        from .layer_delete import delete
        return delete(self.root, page, window, key, revision)

    def edit_window_layers(self, page, window, body, *, preview=False, crop='page', max_size=1800, image_format='PNG'):
        from .layer_editor import edit
        return edit(self.root, page, window, body, preview=preview, crop=crop, max_size=max_size, image_format=image_format)

    def window_render_source(self, page, window):
        from .window_render import state
        return state(self.root, page, window)

    def select_window_render_source(self, page, window, body, **options):
        from .window_render import edit
        return edit(self.root, page, window, body, **options)

    def chapter_pages(self, number):
        source = f'01_chapters/chapter{integer(number, "chapter")}.md'
        if not (self.root / source).is_file():
            raise FileNotFoundError('Kapitola neexistuje.')
        documents = planning.read_pages(self.root)
        members = planning.chapter_members(documents, source, (self.root / source).read_text())
        legacy = any((page.find('story').text or '').strip() and not page.find('story').get('source')
                     for _, page in documents.values())
        return {'chapter': number, 'legacy_sources_unassigned': legacy, 'pages': [
            {**page, 'matched_by': members[page['page']], 'url': f'/page/{page["page"]}'}
            for page in self.pages() if page['page'] in members]}

    def page_print_quality(self, number):
        """Read-only sampling audit; shares the strict print calculation, never AI."""
        from render.resolution import audit_page, sha256
        if type(number) is not int or not 0 <= number <= 100000:
            raise RequestError('page musí být celé číslo od 0 do 100000.')
        path = planning.xml.confined(self.root, f'02_pages/page{number}.xml')
        if not path.is_file():
            raise FileNotFoundError('Stránka neexistuje.')
        # audit_page uses the same process-global renderer root as page_png.
        with planning.locked(self.root):
            document = path.read_bytes()
            ledger = self.root / 'orchestrator/raster_provenance.xml'
            evidence = ledger.read_bytes() if ledger.exists() else None
            try:
                report = audit_page(self.root, path, documents={path: document})
            except (OSError, SyntaxError) as exc:
                raise RequestError('Tiskové podklady nelze přečíst. Zkontroluj XML a odkazované PNG.') from exc
            if (path.read_bytes() != document or
                    (ledger.read_bytes() if ledger.exists() else None) != evidence or
                    any(sha256(self.root / layer['path']) != layer['sha256']
                        for layer in report['layers'])):
                raise planning.ResourceConflict('print_sources_changed',
                    'Podklady se během kontroly změnily. Zopakuj kontrolu.', [number])
        return {'status': 'pass' if report['print_quality_pass'] else 'fail', **report}

    def page_png(self, number, max_size=1000, *, image_format='PNG'):
        from .composition import render_preview
        if type(max_size) is not int or not 0 <= max_size <= 4096:
            raise RequestError('max_size musí být celé číslo od 0 do 4096.')
        if type(number) is not int or not 0 <= number <= 100000:
            raise RequestError('page musí být celé číslo od 0 do 100000.')
        path = planning.xml.confined(self.root, f'02_pages/page{number}.xml')
        if not path.is_file():
            raise FileNotFoundError('Stránka neexistuje.')
        from . import preview_cache
        from .proof_cache import screen_key
        document = path.read_bytes()
        if not len(planning.xml.parse(document).find('render')):
            raise planning.ResourceConflict('page_not_renderable',
                                           'Stránka zatím nemá render vrstvy; nejprve naplánuj okna.', [number])
        cached = preview_cache.read(self.root, screen_key(self.root, path, document,
                                    max_size=max_size, image_format=image_format))
        if cached is not None:
            return cached
        # The renderer uses a process-global root: serialize with planning.
        with planning.locked(self.root):
            document = path.read_bytes()
            page = planning.xml.parse(document)
            if not len(page.find('render')):
                raise planning.ResourceConflict('page_not_renderable',
                                               'Stránka zatím nemá render vrstvy; nejprve naplánuj okna.', [number])
            return render_preview(self.root, path, document, max_size=max_size, image_format=image_format)

    def error(self, exc):
        # The planning layer already suppresses raw SDK errors (which may include headers).
        message = str(exc) if isinstance(exc, (ValueError, FileNotFoundError, planning.gen.AppError)) else 'Operace selhala; zkontroluj audit v cache/.'
        key = self.env.get('OPENAI_API_KEY')
        if key:
            message = message.replace(key, '[redacted]')
        result = {'type': type(exc).__name__, 'message': message}
        from render.edit import PrintQualityError
        if isinstance(exc, PrintQualityError):
            result['code'] = exc.code
        if isinstance(exc, ImageGenerationError):
            result.update(exc.details)
        if isinstance(exc, planning.ResourceConflict):
            result.update(code=exc.code, pages=exc.pages,
                          links=[f'/page/{n}' for n in exc.pages])
        return result
