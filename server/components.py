"""Thin transport for the three independent composition components."""
from orchestrator import composition_components as components


class Components:
    def __init__(self, service):
        self.service = service

    def get(self,page,window,source_mode='composition',wash_type='soft'):
        if source_mode == 'layers':
            from orchestrator import layers_lazura
            return layers_lazura.state(self.service.root,page,window,wash_type)
        return components.state(self.service.root,page,window,wash_type)

    def create(self,page,window,body):
        # A stale browser tab must never generate from the other saved source.
        if 'sourceMode' in body:
            from orchestrator.layer_editor import load
            from orchestrator.window_render import mode
            from orchestrator.planning import ResourceConflict
            _, _, doc = load(self.service.root, page, window)
            if mode(doc, f'P{page}W{window}') != body['sourceMode']:
                raise ResourceConflict('source_changed', 'Zdroj okna se změnil. Obnov detail před generováním.', [page])
        if body.get('sourceMode') == 'layers':
            from orchestrator import layers_lazura
            result = layers_lazura.generate(self.service,page,window,body)
        else:
            body = dict(body)
            if body.pop('sourceMode', 'composition') != 'composition':
                raise ValueError('Neplatný zdroj lazury.')
            result = components.generate(self.service,page,window,body)
        return result, 202 if result['status'] == 'accepted' else 201

    def save(self,page,window,body):
        if body.get('sourceMode') == 'layers':
            from orchestrator import layers_lazura
            return layers_lazura.save(self.service.root,page,window,body)
        body = dict(body)
        if body.pop('sourceMode', 'composition') != 'composition':
            raise ValueError('Neplatný zdroj lazury.')
        return components.save(self.service.root,page,window,body)

    def preview(self,page,window,view='composite',max_size=1800,format='webp',wash_type='soft'):
        from .web import cached_response
        return cached_response(components.preview(self.service.root,page,window,view,max_size,format.upper(),wash_type),
                               'image/'+format)
