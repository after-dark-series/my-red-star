"""OpenAPI transport for comic PDF and current-script TXT downloads."""
from starlette.responses import FileResponse, Response
from orchestrator import pdf_jobs
from orchestrator.text_export import TextExport
from orchestrator.pdf_export import PdfExport
from .display import Display
from .web import html


class Export:
    def __init__(self, service, display=None):
        self.service = service
        self.display = display or Display()
        self.export = TextExport(service.root)
        self.pdf_export = PdfExport(service.root)

    def page(self, profile=None):
        from .export_views import page
        return html(page(self.service.workspace_pages(), self.display.resolve(profile)))

    def index(self):
        return self.export.index()

    def profile_page(self, profile):
        return self.page(profile)

    def download_txt(self, body=None):
        result = self.export.download(body)
        return Response(result['data'], media_type='text/plain; charset=utf-8', headers={
            'Content-Disposition': f'attachment; filename="{result["filename"]}"',
            'Cache-Control': 'no-store', 'X-Content-SHA256': result['sha256']})

    def download_pdf(self, body=None):
        result = self.pdf_export.download(body)
        return Response(result['data'], media_type='application/pdf', headers={
            'Content-Disposition': f'attachment; filename="{result["filename"]}"',
            'Cache-Control': 'no-store', 'X-Content-SHA256': result['sha256'],
            'X-Source-SHA256': result['source_sha256'], 'X-Page-Count': str(result['page_count'])})

    def start_pdf(self, body=None):
        return pdf_jobs.start(self.service.root, body), 202

    def pdf_jobs(self):
        return {'jobs': pdf_jobs.list_jobs(self.service.root)}

    def pdf_job(self, job_id):
        return pdf_jobs.read(self.service.root, job_id)

    def download_pdf_job(self, job_id):
        path, job = pdf_jobs.download(self.service.root, job_id)
        return FileResponse(path, media_type='application/pdf', filename=job['filename'], headers={
            'Cache-Control': 'no-store', 'X-Content-SHA256': job['sha256'],
            'X-Source-SHA256': job['source_sha256'], 'X-Page-Count': str(job['page_count'])})
