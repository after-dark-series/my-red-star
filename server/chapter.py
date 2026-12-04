"""Chapter HTTP adapter; application rules live in orchestrator.service."""
class Chapter:
    def __init__(self, service):
        self.service = service

    def create_pages(self, chapter, body):
        result = self.service.create('pages', {**body, 'chapter': chapter})
        return result, 200 if result['status'] == 'dry-run' else 201
