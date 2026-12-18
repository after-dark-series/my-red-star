"""Native PNG responses with stable public names and content-based caching."""
from orchestrator import artwork
from .web import cached_response


class Artwork:
    def __init__(self, service):
        self.root = service.root

    @staticmethod
    def response(result):
        data, name = result
        response = cached_response(data, 'image/png')
        response.headers['Content-Disposition'] = f'inline; filename="{name}"'
        return response

    def variant(self, style, object_id, variant):
        return self.response(artwork.variant(self.root, style, object_id, variant))

    def default(self, style, object_id):
        return self.response(artwork.default(self.root, style, object_id))

    def scene(self, style, object_id, page, window):
        return self.response(artwork.scene(self.root, style, object_id, page, window))
