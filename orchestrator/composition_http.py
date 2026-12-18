"""Isolated HTTP worker for the same composition pipeline used by the CLI.

Image generation uses process-global environment/root settings. Run it in a child
process so an HTTP request cannot alter settings of concurrent requests.
"""
import argparse
import json
from pathlib import Path

from . import composition
from .planning import ResourceConflict


def run(root, page, window, dry_run):
    composition.pipeline.gen.ROOT = Path(root).resolve()
    # Selectors and overwrite are owned by the HTTP operation, not inherited .env.
    import os
    os.environ.update(OPENAI_PAGE=str(page), OPENAI_WINDOW=str(window),
                      OPENAI_OVERWRITE='false', OPENAI_DRY_RUN=str(dry_run).lower())
    os.environ.pop('OPENAI_AUDIT_DIR', None)
    if not os.getenv('OPENAI_CAROUSEL_REQUEST'):
        raise ValueError('Generování vyžaduje výslovný výběr podkladů carousel.')
    from .carousel_composition import generate
    return generate(Path(root).resolve(), page, window,
                    json.loads(os.environ['OPENAI_CAROUSEL_REQUEST']),
                    os.getenv('OPENAI_COMPOSITION_STYLE') or None, dry_run,
                    composition.pipeline.gen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('page', type=int)
    parser.add_argument('window', type=int)
    parser.add_argument('result', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    from .composition_jobs import worker_lease
    with worker_lease(args.result.parent):
        try:
            result = {'result': run(args.root, args.page, args.window, args.dry_run)}
        except ResourceConflict as exc:
            result = {'error': {'status': 409, 'code': exc.code, 'message': str(exc), 'pages': exc.pages}}
        except FileExistsError:
            result = {'error': {'status': 409, 'code': 'composition_exists',
                                'message': 'Kompozice byla mezitím vytvořena.', 'pages': [args.page]}}
        except FileNotFoundError:
            result = {'error': {'status': 404, 'message': 'Stránka, okno nebo vstupní soubor neexistuje.'}}
        except ValueError as exc:
            result = {'error': {'status': 422, 'message': str(exc)}}
        except composition.pipeline.gen.ImageAPIError as exc:
            result = {'error': {'status': 502, 'message': str(exc), **exc.details}}
        except composition.pipeline.gen.AppError as exc:
            result = {'error': {'status': 422, 'message': composition.pipeline.gen.safe_error_text(exc)}}
        except Exception:
            result = {'error': {'status': 500, 'message': 'Generování kompozice selhalo; zkontroluj audit.'}}
        if 'error' in result:
            result['error']['audit'] = str(args.result.parent.relative_to(args.root))
        from .composition_jobs import write
        write(args.result, result)
    if not args.dry_run and 'error' not in result:
        from .asset_storage import synchronize
        from .planning import locked
        with locked(args.root):
            synchronize(args.root)



if __name__ == '__main__':
    main()
