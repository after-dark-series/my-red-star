"""Render-layer HTTP API and its dedicated editing workspace."""
from starlette.responses import Response, JSONResponse
from .display import Display
from . import web, web_views


class Layers:
    def __init__(self, service, display=None):
        self.service = service
        self.display = display or Display()

    def protection_get(self, page, window):
        from orchestrator.artwork_protection import state
        return state(self.service.root, page, window)

    def protection_save(self, page, window, body):
        from orchestrator.artwork_protection import set_protected
        return set_protected(self.service.root, page, window, body)

    def get(self, page, window, format=None):
        if web.wants_html(format, 'application/json'):
            return web.html(web_views.window(self.service.root, self.service.workspace_window(page, window),
                                            self.display.resolve(), mode='layers'))
        return JSONResponse(self.service.window_layers(page, window), headers={'Vary': 'Accept'})

    def styled_get(self,page,window,style,format=None):
        from render.composition import validate_style
        from orchestrator.layer_editor import state
        style=validate_style(style)
        if web.wants_html(format,'application/json'):
            info=self.service.workspace_window(page,window);info['default_style']=style;info['layer_style']=style
            return web.html(web_views.window(self.service.root,info,self.display.resolve(),mode='layers'))
        return JSONResponse(state(self.service.root,page,window,style=style),headers={'Vary':'Accept'})

    def styled_save(self,page,window,style,body):
        from orchestrator.layer_editor import edit
        return edit(self.service.root,page,window,body,style=style)

    def styled_add(self,page,window,style,body):
        import xml.etree.ElementTree as ET
        from orchestrator.layer_editor import add
        from orchestrator.window_styles import accepts
        if not accepts(ET.Element('layer',image=body.get('image','')),style):
            raise ValueError('Vyber obrázek ve stylu otevřeného editoru.')
        return add(self.service.root,page,window,body),201

    def _style_key(self,page,window,style,key,image=None):
        from orchestrator.layer_editor import load
        from orchestrator.window_styles import accepts
        _,_,doc=load(self.service.root,page,window)
        node=next((n for n in doc.findall('render/layer') if n.get('window')==f'P{page}W{window}' and n.get('key')==key),None)
        if node is None or not accepts(node,style):raise FileNotFoundError('Vrstva tohoto stylu neexistuje.')
        if image:
            node.set('image',image)
            if not accepts(node,style):raise ValueError('Obrázek nepatří vybranému stylu.')

    def styled_image(self,page,window,style,key,image=None,format='png',max_size=480):
        self._style_key(page,window,style,key,image)
        return self.image(page,window,key,image,format,max_size)

    def styled_delete(self,page,window,style,key,revision):
        self._style_key(page,window,style,key)
        return self.delete(page,window,key,revision)

    def styled_preview(self,page,window,style,body,crop='page',max_size=1800,format='png'):
        from orchestrator.layer_editor import edit
        return Response(edit(self.service.root,page,window,body,style=style,preview=True,crop=crop,
                        max_size=max_size,image_format=format.upper()),media_type='image/'+format)

    def styled_preview_stack(self,page,window,style,source_mode='layers'):
        from orchestrator.visibility_preview import state
        if source_mode!='layers':raise ValueError('Styl otevírá vrstvy.')
        return state(self.service.root,page,window,source_mode,style)

    def styled_pass(self,page,window,style,source_mode='layers',key=None,revision=None,visibility=None,max_size=1200):
        from orchestrator.visibility_preview import image
        if source_mode!='layers':raise ValueError('Styl otevírá vrstvy.')
        return web.cached_response(image(self.service.root,page,window,source_mode,key,revision,visibility,max_size,style),'image/png')

    def styled_visibility(self,page,window,style,body):
        from orchestrator.visibility import save
        if body.get('source_mode')!='layers':raise ValueError('Styl otevírá vrstvy.')
        return save(self.service.root,page,window,body,style=style)

    def image(self, page, window, key, image=None, format='png', max_size=480):
        return web.cached_response(self.service.window_layer_thumbnail(page, window, key, image,
                        image_format=format.upper(), max_size=max_size), 'image/' + format)

    def save(self, page, window, body):
        return self.service.edit_window_layers(page, window, body)

    def creation_get(self, page, window, key=None):
        from orchestrator.creation_inputs import get
        return get(self.service.root, page, window, key)

    def creation_save(self, page, window, body, key=None):
        from orchestrator.creation_inputs import save
        return save(self.service.root, page, window, key, body)

    def creation_preview(self, page, window, body):
        from orchestrator.creation_inputs import preview
        return Response(preview(self.service.root,body), media_type='image/svg+xml', headers={'Cache-Control':'no-store'})

    def creation_inputs(self, page, window, key=None):
        from orchestrator.creation_inputs import get, bundle, page_resolution
        value = get(self.service.root, page, window, key)
        resolution = page_resolution(self.service.root, page, window, key,ppi=self.service.image_env.get('OPENAI_ASSET_PPI'))
        inputs = bundle(self.service.root, value['creation'], combined_avatars=True,resolution=resolution)
        return {**value, 'prompt':inputs['prompt'], 'raster_resolution':resolution, 'references':[{'role':r.object_name,
                'image':r.manifest_path, 'sha256':r.sha256} for r in inputs['references']]}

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
