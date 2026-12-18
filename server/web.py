"""Thin HTML/static transport; mutations go through existing OpenAPI operations."""
from pathlib import Path
import hashlib
from starlette.responses import HTMLResponse, Response
from . import web_views
from .display import Display

CSP = ("default-src 'none'; img-src 'self' data: blob:; style-src 'self'; script-src 'self'; "
       "connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")


def html(body):
    return HTMLResponse(body, headers={'Content-Security-Policy': CSP, 'Vary': 'Accept'})



def cached_response(data, media_type, *, vary=False):
    """Store screen images locally in the browser, revalidating every use."""
    from connexion import request
    from werkzeug.http import parse_etags
    digest = hashlib.sha256(data).hexdigest()
    headers = {'Cache-Control':'private, no-cache', 'ETag':'"' + digest + '"'}
    if vary:
        headers['Vary'] = 'Accept'
    if parse_etags(request.headers.get('If-None-Match', '')).contains_weak(digest):
        return Response(status_code=304, headers=headers)
    return Response(data, media_type=media_type, headers=headers)


def wants_html(format, api_type):
    from connexion import request
    from werkzeug.http import parse_accept_header
    from werkzeug.datastructures import MIMEAccept
    value = request.headers.get('Accept', '')
    accepts = parse_accept_header(value, MIMEAccept)
    return format == 'html' or (format is None and 'text/html' in value
                               and accepts['text/html'] > 0 and accepts['text/html'] >= accepts[api_type])


class Web:
    def __init__(self, service, display=None):
        self.service = service
        self.display = display or Display()

    def index(self, profile=None):
        return html(web_views.index(self.service.workspace_pages(), self.display.resolve(profile)))

    def profile_index(self, profile):
        return self.index(profile)

    def objects(self, profile=None, path='', image=None):
        from .object_views import objects
        return html(objects(self.display.resolve(profile)))

    def profile_objects(self, profile, path='', image=None):
        return self.objects(profile)

    def genealogy(self, subject, profile=None, image=None, view=None, pose=None):
        from orchestrator.object_lineage import subject_path
        from .object_views import genealogy
        subject_path(self.service.root, subject)
        return html(genealogy(self.display.resolve(profile), subject))

    def profile_genealogy(self, profile, subject, image=None, view=None, pose=None):
        return self.genealogy(subject, profile, image, view, pose)

    def profile_page(self, page, profile):
        profile = self.display.resolve(profile)
        return html(web_views.page(self.service.workspace_reader(page, spread=profile == 'mac'), profile))

    def profile_window(self, page, window, profile, style=None):
        return self.window(page, window, style, profile)

    def profile_workspace(self, page, window, profile, workspace, style=None):
        from render.composition import STYLES
        if workspace in STYLES:
            return self.window(page,window,workspace,profile,mode='layers')
        return self.window(page, window, style, profile, mode=workspace)

    def window(self, page, window, style=None, profile=None, mode=None):
        state = self.service.workspace_window(page, window)
        if style is not None and mode!='composition':
            from render.composition import validate_style
            state['default_style'] = validate_style(style)
        if mode is None and page != 0:
            return html(web_views.window_choice(state, self.display.resolve(profile)))
        mode = mode or state['selected']['render_mode']
        if mode=='layers':state['layer_style']=state['default_style']
        return html(web_views.window(self.service.root, state, self.display.resolve(profile), mode=mode))

    def static(self, name, v=None):
        types = {'workspace.css': 'text/css', 'workspace.js': 'application/javascript',
                 'creation.js': 'application/javascript',
                 'page-preview.js': 'application/javascript',
                 'paper-filter.js': 'application/javascript',
                 'annotations.js': 'application/javascript', 'window-render.js': 'application/javascript',
                 'composition.js': 'application/javascript',
                 'composition-transforms.js': 'application/javascript',
                 'layers-lazura.js': 'application/javascript',
                 'visibility-preview.js': 'application/javascript',
                 'lazura-carousel.js': 'application/javascript',
                 'object-library.js': 'application/javascript',
                 'objects.js': 'application/javascript', 'objects.css': 'text/css',
                 'genealogy.css': 'text/css', 'genealogy.js': 'application/javascript',
                 'genealogy-construction.js': 'application/javascript',
                 'text-proposal.js': 'application/javascript', 'text-proposal.css': 'text/css',
                 'lettering.js': 'application/javascript',
                 'layer-foglar.js': 'application/javascript',
                 'git.css': 'text/css', 'git.js': 'application/javascript',
                 'export.css': 'text/css', 'export.js': 'application/javascript'}
        if name not in types:
            raise FileNotFoundError('Soubor neexistuje.')
        return cached_response((Path(__file__).parent / 'static' / name).read_bytes(), types[name])
