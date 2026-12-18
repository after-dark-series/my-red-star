"""Bounded, dependency-aware cache of native page proofs for workspace previews."""
from collections import OrderedDict
from functools import lru_cache
import hashlib
import importlib
from pathlib import Path
import threading

from render import xml


_proofs = OrderedDict()
_lock = threading.RLock()
_limit_bytes = 96 * 1024 * 1024
_limit_pages = 6


@lru_cache(maxsize=1)
def engine_revision():
    """Renderer changes invalidate persistent images even when artwork is unchanged."""
    base = Path(__file__).resolve().parents[1]
    files = sorted((base / 'render').glob('*.py')) + [Path(__file__),
        base / 'orchestrator/preview_images.py', base / 'orchestrator/composition.py',
        base / 'orchestrator/visibility_preview.py']
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.name.encode()); digest.update(path.read_bytes())
    return digest.hexdigest()


def _dependencies(root, page):
    names = {node.get(attr) for node in page.iter()
             for attr in ('image', 'compositionSource') if node.get(attr)}
    fonts = {node.get('font') for node in page.iter() if node.get('font')}
    from render.paper import CONFIG
    names.add(CONFIG)
    from render.filmstrip import CONFIG as FRAME_CONFIG
    names.add(FRAME_CONFIG)
    result = []
    for name in sorted(names | fonts):
        from render.assets import resolve
        path = Path(name) if name in fonts and Path(name).is_absolute() else resolve(root, name)
        try:
            stat = path.stat()
            stamp = stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size, stat.st_ino
        except FileNotFoundError:
            stamp = None
        result.append((name, stamp))
    return tuple(result)


def page_proof(root, path, document):
    """Return an independent canvas; crop/thumbnail callers cannot alter the cache."""
    root, path = Path(root).resolve(), Path(path).resolve()
    raw = document.encode() if isinstance(document, str) else document
    page = xml.parse(raw)
    # Legacy imports can depend on separate manifests; do not cache those readers.
    cacheable = page.tag == 'page' and page.get('version') == '2'
    with _lock:
        dependencies = _dependencies(root, page) if cacheable else ()
        key = root, path, hashlib.sha256(raw).digest(), dependencies
        if cacheable and key in _proofs:
            _proofs.move_to_end(key)
            image, dpi = _proofs[key]
            return image.copy(), dpi
        page, _, snapshots = xml.page_documents(root, path, {path: raw})
        renderer = importlib.import_module('render.print')
        api = importlib.import_module('render')
        previous = renderer.ROOT
        try:
            renderer.ROOT = root
            dpi = float(page.get('dpi', '300'))
            from render.filmstrip import windows
            with api.Page(size=(int(page.get('width')), int(page.get('height'))), dpi=dpi,
                          frame_windows=windows(page,path)) as canvas:
                for item in snapshots:
                    canvas.draw(item['object'])
            image = canvas.canvas
        finally:
            renderer.ROOT = previous
        size = image.width * image.height * len(image.getbands())
        if cacheable and size <= _limit_bytes and dependencies == _dependencies(root, page):
            _proofs[key] = image.copy(), dpi
            while (len(_proofs) > _limit_pages or sum(
                    i.width * i.height * len(i.getbands()) for i, _ in _proofs.values()) > _limit_bytes):
                _proofs.popitem(last=False)
        return image, dpi


def screen_key(root, path, document, *, max_size, crop=None, image_format='PNG'):
    if not max_size:
        return None  # Print-sized proofs never come from the disposable disk cache.
    root, path = Path(root).resolve(), Path(path).resolve()
    raw = document.encode() if isinstance(document, str) else document
    page = xml.parse(raw)
    if page.tag != 'page' or page.get('version') != '2':
        return None
    from .preview_cache import key
    return key('page-v1', str(root), str(path), hashlib.sha256(raw).hexdigest(),
               _dependencies(root, page), engine_revision(), max_size, crop, image_format)
