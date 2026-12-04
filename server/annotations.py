"""HTTP adapter for separate review annotations."""
from starlette.responses import Response
from orchestrator import annotations


class Annotations:
    def __init__(self, service):
        self.service = service

    def get(self, page, window, view=None):
        return annotations.state(self.service.root, page, window, view)

    def save(self, page, window, body):
        return annotations.save(self.service.root, page, window, body)

    def source(self, page, window, revision, view=None):
        return Response(annotations.source(self.service.root, page, window, revision, view), media_type='image/png')
