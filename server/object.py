"""Operations on canonical object images, independent of page/window membership."""
from starlette.responses import Response


class Object:
    def __init__(self, service):
        self.service = service

    def remove_background(self, object_id, body):
        return Response(self.service.remove_background(object_id, body), media_type='image/png')

    def foglar(self, object_id, body):
        result = self.service.convert_object_style(object_id, body)
        return result, 200 if result['status'] == 'dry-run' else 201
