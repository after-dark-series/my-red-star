"""HTTP adapter for separate AI wash proposals."""
from starlette.responses import Response


class Lazura:
    def __init__(self, service):
        self.service = service

    def get(self, page, window):
        from orchestrator.lazura import state
        return state(self.service.root, page, window)

    def create(self, page, window, body):
        from orchestrator.lazura import start
        return start(self.service.root, {**self.service.image_env, **self.service.env}, page, window, body), 202

    def python(self, page, window, body):
        from orchestrator.lazura_python import run
        return run(self.service.root, page, window, body), 201

    def plan(self, page, window, job):
        from orchestrator.lazura import result_plan
        return Response(result_plan(self.service.root, page, window, job), media_type='application/xml')

    def image(self, page, window, job, kind='preview', format='png', max_size=0):
        from orchestrator.lazura import result_image
        from .web import cached_response
        return cached_response(result_image(self.service.root, page, window, job, kind,
                               max_size=max_size, image_format=format.upper()), 'image/'+format)
