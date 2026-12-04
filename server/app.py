"""Build the HTTP layer directly from the single OpenAPI YAML contract."""
import json
from pathlib import Path
from connexion import AsyncApp
from connexion.lifecycle import ConnexionResponse
from connexion.resolver import Resolver
from connexion.options import SwaggerUIOptions
from orchestrator.planning import ResourceConflict
from orchestrator.service import PlanningService, ImageGenerationError
from .chapter import Chapter
from .page import Page
from .window import Window
from .composition import Composition
from .decomposition import Decomposition
from .object import Object
from .web import Web
from .layers import Layers
from .display import Display
from .transport import LocalTransport
from .git import Git
from .annotations import Annotations
from .lazura import Lazura
from .components import Components
from .library import Library
from .export import Export

DEFINITION = Path(__file__).resolve().parents[1] / 'postman/specs/my-red-star.yaml'


def create_app(root, env, *, service=None, definition=DEFINITION, port=8770):
    service = service or PlanningService(root, env)
    display = Display(env.get('SERVER_EXTERNAL_ORIGIN', ''))
    controllers = {'components': Components(service), 'lazura': Lazura(service), 'annotations': Annotations(service), 'git': Git(root), 'chapter': Chapter(service), 'page': Page(service, display),
                   'window': Window(service), 'composition': Composition(service, display), 'layers': Layers(service, display),
                   'decomposition': Decomposition(service), 'object': Object(service), 'web': Web(service, display)}
    controllers['library'] = Library(service)
    controllers['export'] = Export(service, display)

    def resolve(operation_id):
        group, name = operation_id.split('.')
        return getattr(controllers[group], name)

    def error(request, exc):
        if isinstance(exc, ImageGenerationError):
            status = exc.status
        elif isinstance(exc, ResourceConflict):
            status = 409
        elif isinstance(exc, FileNotFoundError):
            status = 404
        elif isinstance(exc, ValueError):
            status = 422
        else:
            status = 500
        return ConnexionResponse(status_code=status, mimetype='application/json',
                                 body=json.dumps({'error': service.error(exc)}, ensure_ascii=False))

    app = AsyncApp(__name__, specification_dir=str(Path(definition).parent))
    for kind in (ImageGenerationError, ResourceConflict, FileNotFoundError, ValueError, Exception):
        app.add_error_handler(kind, error)
    app.add_api(Path(definition).name, base_path='', resolver=Resolver(resolve),
                strict_validation=True, validate_responses=True,
                swagger_ui_options=SwaggerUIOptions(serve_spec=False, swagger_ui=False))
    return LocalTransport(app, port, env.get('SERVER_EXTERNAL_ORIGIN', ''))
