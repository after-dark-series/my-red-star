"""Extract registered layers from a window composition through the shared pipeline."""
class Decomposition:
    def __init__(self, service):
        self.service = service

    def create(self, page, window, body):
        result = self.service.create_decomposition(page, window, body)
        return result, 200 if result['status'] == 'dry-run' else 201

    def get(self, page, window, style=None, image=None):
        from orchestrator.decomposition import state
        return state(self.service.root, page, window, style, image)
