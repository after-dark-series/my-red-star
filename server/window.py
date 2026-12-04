"""Window planning, scene data and previews."""
from starlette.responses import Response, JSONResponse
from . import window_views


class Window:
    def __init__(self, service):
        self.service = service

    def missing_objects(self, page, window):
        scene = window_views.data(self.service.root, page, window)
        return {'objects': [{'id': obj['id'], 'description': obj.get('description', '')}
                            for obj in scene['objects']
                            if not obj.get('disabled', False) and not obj.get('source_available', False)]}

    def read_xml(self, page, window):
        return self.service.read_window_xml(page, window)

    def render_source(self, page, window):
        return self.service.window_render_source(page, window)

    def select_render_source(self, page, window, body):
        return self.service.select_window_render_source(page, window, body)

    def preview_render_source(self, page, window, body, crop='window', max_size=1800, format='png'):
        return Response(self.service.select_window_render_source(page, window, body, preview=True,
                        crop=crop, max_size=max_size, image_format=format.upper()), media_type='image/' + format)

    def create_xml(self, page, window, body):
        return JSONResponse(self.service.write_window_xml(page, window, body, action='create'), status_code=201)

    def replace_xml(self, page, window, body):
        return self.service.write_window_xml(page, window, body, action='update')

    def delete_xml(self, page, window, revision):
        return self.service.write_window_xml(page, window, {'revision': revision}, action='delete')

    def object_state(self, page, window, object_id):
        return self.service.read_object(page, window, object_id)

    def update_object(self, page, window, object_id, body):
        return self.service.update_object(page, window, object_id, body)

    def add_object(self, page, window, object_id, body):
        return JSONResponse(self.service.update_object(page, window, object_id, body, action='add'),
                            status_code=201)

    def remove_object(self, page, window, object_id):
        return self.service.update_object(page, window, object_id, {}, action='remove')

    def create(self, page, body):
        result = self.service.create('windows', {**body, 'page': page})
        if isinstance(result, bytes):
            return Response(result, status_code=201, media_type='image/png')
        return JSONResponse(result)
