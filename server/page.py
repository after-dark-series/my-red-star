"""Page HTTP adapter."""
from .display import Display


class Page:
    def __init__(self, service, display=None):
        self.service = service
        self.display = display or Display()

    def preview(self, page, max_size=1000, format=None):
        from connexion import request
        from werkzeug.http import parse_accept_header
        from werkzeug.datastructures import MIMEAccept
        from . import web, web_views
        accepts = parse_accept_header(request.headers.get('Accept', ''), MIMEAccept)
        wants_html = 'text/html' in request.headers.get('Accept', '') and accepts['text/html'] >= accepts['image/png'] and accepts['text/html'] > 0
        if format == 'html' or (format is None and wants_html):
            profile = self.display.resolve()
            return web.html(web_views.page(self.service.workspace_reader(page, spread=profile == 'mac'), profile))
        if format == 'webp':
            return web.cached_response(self.service.page_png(page, max_size, image_format='WEBP'), 'image/webp', vary=True)
        return web.cached_response(self.service.page_png(page, max_size), 'image/png', vary=True)

    def print_quality(self, page):
        return self.service.page_print_quality(page)

    def paper_get(self):
        from orchestrator.paper_filter import get
        return get(self.service.root)

    def paper_save(self, body):
        from orchestrator.paper_filter import save
        return save(self.service.root, body)
