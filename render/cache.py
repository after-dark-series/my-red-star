"""One project-local home for disposable caches and process locks."""
from pathlib import Path


def path(root, *parts):
    from .xml import confined
    return confined(root, (Path('cache').joinpath(*parts)).as_posix())


def lock_path(root, name):
    target = path(root, 'locks', name)
    target.parent.mkdir(parents=True, exist_ok=True)
    return target
