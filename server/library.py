"""Transport for the project Objects folder picker."""
from orchestrator import object_library
from orchestrator import object_background
from orchestrator import object_lineage


class Library:
    def __init__(self, service):
        self.root = service.root

    def get(self, path=''):
        return object_library.browse(self.root, path)

    def image(self, image, max_size=240):
        from .web import cached_response
        return cached_response(object_library.thumbnail(self.root, image, max_size), 'image/webp')

    def info(self, image):
        return object_background.details(self.root, image)

    def source(self, image, revision):
        from .web import cached_response
        return cached_response(object_background.source(self.root, image, revision), 'image/png')

    def background_preview(self, body):
        return object_background.preview(self.root, body)

    def background_image(self, preview):
        from .web import cached_response
        return cached_response(object_background.preview_image(self.root, preview), 'image/png')

    def background_save(self, body):
        return object_background.save(self.root, body)

    def lineage(self, subject):
        return object_lineage.web_graph(self.root, subject)

    def lineage_image(self, subject, node, revision):
        from .web import cached_response
        return cached_response(object_lineage.web_image(self.root, subject, node, revision), 'image/webp')

    def recommend(self, body):
        from orchestrator.object_construction import recommend
        return recommend(object_lineage.web_graph(self.root, body['subject']), body['target'], pose_id=body.get('pose'))
