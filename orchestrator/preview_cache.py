"""Disposable screen images, shared across requests and server restarts."""
import hashlib
from pathlib import Path
import tempfile
import threading
import time

_limit_bytes = 256 * 1024 * 1024
_limit_files = 1000
_lock = threading.Lock()


def key(*parts):
    return hashlib.sha256(repr(parts).encode()).hexdigest()


def _folder(root):
    from render.cache import path
    return path(root, 'previews')


def read(root, identifier):
    if identifier is None:
        return None
    try:
        path = _folder(root) / (identifier + '.bin')
        data = path.read_bytes()
        if time.time() - path.stat().st_mtime > 60:
            path.touch()
        return data or None
    except OSError:
        return None


def write(root, identifier, data):
    if identifier is None or len(data) > _limit_bytes:
        return
    temporary = None
    try:
        folder = _folder(root)
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
        temporary.replace(folder / (identifier + '.bin'))
        with _lock:
            files = sorted(((p.stat().st_mtime, p.stat().st_size, p)
                            for p in folder.glob('*.bin')), reverse=True)
            total = 0
            for index, (_, size, path) in enumerate(files):
                total += size
                if index >= _limit_files or total > _limit_bytes:
                    path.unlink(missing_ok=True)
    except OSError:
        # A full/read-only cache must never prevent viewing or editing canon.
        pass
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def image_key(path, *options):
    from .proof_cache import engine_revision
    path = Path(path).resolve()
    stat = path.stat()
    return key('asset-v1', str(path), stat.st_mtime_ns, stat.st_ctime_ns,
               stat.st_size, stat.st_ino, engine_revision(), options)
