"""Isolate HTTP decomposition settings and return a sanitized worker result."""
import argparse
import json
import os
from pathlib import Path
from . import decomposition
from .planning import ResourceConflict


def run(root, page, window, dry_run):
    decomposition.pipeline.gen.ROOT = Path(root).resolve()
    os.environ.update(OPENAI_PAGE=str(page), OPENAI_WINDOW=str(window),
                      OPENAI_OVERWRITE='false', OPENAI_DRY_RUN=str(dry_run).lower())
    os.environ.pop('OPENAI_AUDIT_DIR', None)
    return decomposition.generate(root, page, window, dry_run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('page', type=int)
    parser.add_argument('window', type=int)
    parser.add_argument('result', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        result = {'result': run(args.root, args.page, args.window, args.dry_run)}
    except ResourceConflict as exc:
        result = {'error': {'status': 409, 'code': exc.code, 'message': str(exc), 'pages': exc.pages}}
    except FileNotFoundError as exc:
        result = {'error': {'status': 404, 'message': decomposition.pipeline.gen.safe_error_text(exc)}}
    except ValueError as exc:
        result = {'error': {'status': 422, 'message': decomposition.pipeline.gen.safe_error_text(exc)}}
    except decomposition.pipeline.gen.ImageAPIError as exc:
        result = {'error': {'status': 502, 'message': str(exc), **exc.details}}
    except decomposition.pipeline.gen.AppError as exc:
        result = {'error': {'status': 422, 'message': decomposition.pipeline.gen.safe_error_text(exc)}}
    except Exception:
        result = {'error': {'status': 500, 'message': 'Dekompozice selhala; zkontroluj audit.'}}
    if 'error' in result:
        result['error']['audit'] = str(args.result.parent.relative_to(args.root))
    args.result.write_text(json.dumps(result, ensure_ascii=False))
    if not args.dry_run and 'error' not in result:
        from .asset_storage import synchronize
        from .planning import locked
        with locked(args.root):
            synchronize(args.root)


if __name__ == '__main__':
    main()
