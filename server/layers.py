"""Render-layer HTTP API and its dedicated editing workspace."""
from starlette.responses import Response, JSONResponse
from .display import Display
from . import web, web_views


class Layers:
    def __init__(self, service, display=None):
        self.service = service
        self.display = display or Display()

    def get(self, page, window, format=None):
        if web.wants_html(format, 'application/json'):
            return web.html(web_views.window(self.service.root, self.service.workspace_window(page, window),
                                            self.display.resolve(), mode='layers'))
        return JSONResponse(self.service.window_layers(page, window), headers={'Vary': 'Accept'})

    def image(self, page, window, key, image=None, format='png', max_size=480):
        return web.cached_response(self.service.window_layer_thumbnail(page, window, key, image,
                        image_format=format.upper(), max_size=max_size), 'image/' + format)

    def save(self, page, window, body):
        return self.service.edit_window_layers(page, window, body)

    def add(self, page, window, body):
        from orchestrator.layer_editor import add
        return add(self.service.root, page, window, body), 201

    def delete(self, page, window, key, revision):
        return self.service.delete_window_layer(page, window, key, revision)

    def preview(self, page, window, body, crop='page', max_size=1800, format='png'):
        return Response(self.service.edit_window_layers(page, window, body, preview=True,
                        crop=crop, max_size=max_size, image_format=format.upper()), media_type='image/' + format)

    def preview_stack(self, page, window, source_mode='layers'):
        from orchestrator.visibility_preview import state
        return state(self.service.root, page, window, source_mode)

    def foglar_jobs(self, page, window):
        from orchestrator.layer_foglar import jobs
        return jobs(self.service.root, page, window)

    def foglar(self, page, window, body):
        from orchestrator.layer_foglar import start
        return start(self.service.root, self.service.image_env, page, window, body), 202

    def foglar_decision(self, page, window, job, body):
        from orchestrator.layer_foglar import apply
        return apply(self.service.root, page, window, job, body)

    def save_visibility(self, page, window, body):
        from orchestrator.visibility import save
        return save(self.service.root, page, window, body)

    def preview_pass(self, page, window, source_mode='layers', key=None, revision=None, visibility=None, max_size=1200):
        from orchestrator.visibility_preview import image
        return web.cached_response(image(self.service.root, page, window, source_mode, key,
                                         revision, visibility, max_size), 'image/png')
