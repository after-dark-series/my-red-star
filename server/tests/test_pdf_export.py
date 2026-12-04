"""Comic PDF downloads preserve live pixels, page order and source documents."""
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image
from starlette.testclient import TestClient

from orchestrator.pdf_export import PdfExport
from orchestrator.planning import locked
from orchestrator.proof_cache import page_proof
from orchestrator.service import PlanningService
from server.app import create_app


class PdfExportTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / '02_pages').mkdir()
        (self.root / '04_objects/test/foglar').mkdir(parents=True)
        self.page(2, 'red')
        self.page(10, 'green')
        self.factory = Mock(side_effect=AssertionError('PDF must never call AI'))
        service = PlanningService(self.root, {}, self.factory)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=service),
            base_url='http://127.0.0.1:8770'))

    def page(self, number, color):
        image = f'04_objects/test/foglar/page{number}.png'
        Image.new('RGB', (120, 160), color).save(self.root / image)
        path = self.root / f'02_pages/page{number}.xml'
        path.write_text(f'''<page id="page{number}" version="2" width="120" height="160" dpi="100">
<story format="markdown"># Stránka {number}</story><windows/>
<render><layer key="art" id="art" image="{image}"/>
<layer key="unused" id="unused" image="04_objects/test/foglar/missing-disabled.png" disabled="true"/>
</render></page>''')
        return path

    def sources(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes()
                for folder in ['02_pages', '04_objects']
                for p in (self.root / folder).rglob('*') if p.is_file()}

    def test_api_pdf_is_current_read_only_lossless_and_numerically_ordered(self):
        before = self.sources()
        (self.root / '06_print').mkdir()
        Image.new('RGB', (1, 1), 'blue').save(self.root / '06_print/page2.png')
        response = self.client.post('/export/pdf/download', json={})
        self.assertEqual(response.status_code, 200, response.text[:200] if response.status_code != 200 else '')
        self.assertEqual(response.headers['content-type'], 'application/pdf')
        self.assertTrue(response.content.startswith(b'%PDF-'))
        self.assertTrue(response.content.rstrip().endswith(b'%%EOF'))
        self.assertEqual(response.headers['content-disposition'], 'attachment; filename="my-red-star-stranky-2-10.pdf"')
        self.assertEqual(response.headers['x-page-count'], '2')
        self.assertEqual(response.headers['cache-control'], 'no-store')
        self.assertEqual(response.headers['x-content-sha256'], hashlib.sha256(response.content).hexdigest())
        self.assertRegex(response.headers['x-source-sha256'], r'^[0-9a-f]{64}$')
        self.assertEqual(len(re.findall(rb'/Type\s*/Page\b', response.content)), 2)
        self.assertIn(b'/FlateDecode', response.content)
        self.assertNotIn(b'/DCTDecode', response.content)
        self.assertEqual(self.sources(), before)
        self.assertFalse((self.root / 'exports').exists())
        self.factory.assert_not_called()
        if shutil.which('pdfimages'):
            pdf = self.root / 'result.pdf'; pdf.write_bytes(response.content)
            subprocess.run(['pdfimages', '-png', str(pdf), str(self.root / 'image')], check=True, capture_output=True)
            images = sorted(self.root.glob('image-*.png'))
            self.assertEqual(len(images), 2)
            for path, color in zip(images, ['red', 'green']):
                with Image.open(path) as actual:
                    self.assertEqual(actual.size, (120, 160))
                    self.assertEqual(actual.convert('RGB').tobytes(), Image.new('RGB', (120, 160), color).tobytes())
        if shutil.which('pdfinfo'):
            info = subprocess.run(['pdfinfo', '-'], input=response.content, capture_output=True, check=True).stdout
            self.assertRegex(info, rb'Page size:\s+86\.4 x 115\.2 pts')

    def test_bounds_single_page_repeatability_and_changed_xml_or_asset(self):
        exporter = PdfExport(self.root)
        first = exporter.download({'page_to': 2})
        self.assertEqual(first['data'], exporter.download({'page_to': 2})['data'])
        self.assertEqual(first['page_count'], 1)
        self.assertEqual(exporter.download({'page_from': 10})['filename'], 'my-red-star-stranky-10-10.pdf')
        path = self.root / '02_pages/page2.xml'
        path.write_text(path.read_text().replace('</render>', '<layer key="fresh" id="fresh" x="4" y="4"><text font="LiberationSans-Regular.ttf" fontSize="18">Čerstvé</text></layer></render>'))
        updated = exporter.download({'page_from': 2, 'page_to': 2})
        self.assertNotEqual(first['source_sha256'], updated['source_sha256'])
        self.assertNotEqual(first['data'], updated['data'])
        image = self.root / '04_objects/test/foglar/page2.png'
        Image.new('RGB', (120, 160), 'yellow').save(image)
        fresh = exporter.download({'page_to': 2})
        self.assertNotEqual(first['data'], fresh['data'])
        self.assertNotEqual(updated['source_sha256'], fresh['source_sha256'])

    def test_invalid_selection_busy_book_and_render_failure_return_no_attachment(self):
        for options in [{'page_from': 10, 'page_to': 2}, {'page_from': 3}]:
            response = self.client.post('/export/pdf/download', json=options)
            self.assertEqual(response.status_code, 422)
            self.assertNotIn('content-disposition', response.headers)
        for options in [{'window_from': 'P2W1'}, {'page_from': True}, {'page_from': -1}, {'page_to': '2'}]:
            self.assertEqual(self.client.post('/export/pdf/download', json=options).status_code, 400)
        with locked(self.root):
            self.assertEqual(self.client.post('/export/pdf/download', json={}).status_code, 409)
        self.client.post('/export/pdf/download', json={'page_to': 2})
        (self.root / '04_objects/test/foglar/page2.png').unlink()
        response = self.client.post('/export/pdf/download', json={'page_to': 2})
        self.assertEqual(response.status_code, 422)
        self.assertNotIn('content-disposition', response.headers)

    def test_empty_planned_malformed_or_escaping_source_cannot_masquerade_as_pdf(self):
        path = self.root / '02_pages/page2.xml'
        path.write_text(path.read_text().replace('<layer key="art"', '<layer disabled="true" key="art"'))
        self.assertEqual(self.client.post('/export/pdf/download', json={'page_to': 2}).status_code, 422)
        path.write_text('<broken')
        self.assertEqual(self.client.post('/export/pdf/download', json={}).status_code, 422)
        for path in (self.root / '02_pages').glob('*.xml'):
            path.unlink()
        self.assertEqual(self.client.post('/export/pdf/download', json={}).status_code, 422)
        self.page(0, 'white')
        self.assertEqual(self.client.post('/export/pdf/download', json={}).headers['x-page-count'], '1')
        with tempfile.TemporaryDirectory() as external:
            target = Path(external) / 'page1.xml'
            target.write_text((self.root / '02_pages/page0.xml').read_text())
            (self.root / '02_pages/page1.xml').symlink_to(target)
            self.assertEqual(self.client.post('/export/pdf/download', json={}).status_code, 422)

    def test_edit_during_render_is_rejected_and_does_not_return_old_download(self):
        path = self.root / '02_pages/page2.xml'

        def render_then_edit(*args):
            result = page_proof(*args)
            path.write_text(path.read_text().replace('Stránka 2', 'Novější stránka 2'))
            return result

        with patch('orchestrator.pdf_export.page_proof', side_effect=render_then_edit):
            response = self.client.post('/export/pdf/download', json={'page_to': 2})
        self.assertEqual(response.status_code, 409)
        self.assertNotIn('content-disposition', response.headers)
        self.assertIn('během exportu změnil', response.json()['error']['message'])
