"""Create one window composition through the shared image pipeline."""
from urllib.parse import quote
from starlette.responses import PlainTextResponse, JSONResponse
from . import window_views
from .display import Display

class Composition:
    def transforms(self, page, window):
        from orchestrator.composition_transforms import state
        return state(self.service.root, page, window)

    def transform_save(self, page, window, body):
        from orchestrator.composition_transforms import edit
        return edit(self.service.root, page, window, body)

    def transform_preview(self, page, window, body):
        from orchestrator.composition_transforms import edit
        from starlette.responses import Response
        return Response(edit(self.service.root, page, window, body, preview=True), media_type='image/png')

    def __init__(self, service, display=None):
        self.service = service
        self.display = display or Display()

    def create(self, page, window, body):
        result = self.service.create_composition(page, window, body)
        return result, 202 if result['status'] == 'accepted' else 200 if result['status'] == 'dry-run' else 201

    def delete(self, page, window, style=None):
        return self.service.delete_composition(page, window, style), 200

    def backup(self, page, window, style=None):
        return self.service.backup_composition(page, window, style), 200

    def activate(self, page, window, body):
        return self.service.activate_composition(page, window, body)

    def remove_reference(self, page, window, key, revision):
        return self.service.remove_composition_reference(page, window, key, revision)

    def add_reference(self, page, window, body):
        from orchestrator.composition_references import add
        return add(self.service.root, page, window, body), 201

    def get(self, page, window, max_size=1000, style=None, format=None, image=None):
        from . import web, web_views
        # A window has one current composition. Explicit historical PNG reviews
        # can still identify their original medium without changing that choice.
        if image is None:style=None
        if web.wants_html(format, 'image/png'):
            info = self.service.workspace_window(page, window)
            if style is not None:
                from render.composition import validate_style
                info['default_style'] = validate_style(style)
            return web.html(web_views.window(self.service.root, info, self.display.resolve(), mode='composition'))
        if format == 'json':
            return JSONResponse(self.service.composition_references(page, window, style), headers={'Vary': 'Accept', 'Cache-Control': 'no-store'})
        image_format = 'WEBP' if format == 'webp' else 'PNG'
        return web.cached_response(window_views.composition(self.service.root, page, window, max_size, style, image,
                                                image_format=image_format),
                        'image/' + image_format.lower(), vary=True)

    def prompt(self, page, window, style=None):
        from orchestrator.composition import prompt_bundle
        bundle = prompt_bundle(self.service.root, page, window, self.service.image_env, style)
        return PlainTextResponse(bundle['prompt'], headers={
            'X-Reference-Directory': quote(bundle['export_directory'], safe='/'),
        })

    def read_proposal(self, page, window):
        from orchestrator.composition_proposal import read
        return read(self.service.root, page, window)

    def write_proposal(self, page, window, body):
        from orchestrator.composition_proposal import write
        return write(self.service.root, page, window, body)
