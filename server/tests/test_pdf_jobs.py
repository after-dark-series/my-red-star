"""Background PDF survives requests, reconnects, and serves immutable artifacts."""
from datetime import datetime, timezone
import fcntl
import hashlib
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
import uuid

from PIL import Image
from starlette.testclient import TestClient

from orchestrator import pdf_jobs
from orchestrator.planning import locked
from orchestrator.service import PlanningService
from server.app import create_app


class PdfJobTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / '02_pages').mkdir()
        image = self.root / '04_objects/test/art.png'
        image.parent.mkdir(parents=True)
        Image.new('RGB', (120, 160), 'red').save(image)
        (self.root / '02_pages/page2.xml').write_text('''<page id="page2" version="2" width="120" height="160" dpi="100">
<story format="markdown"># Test PDF</story><windows/>
<render><layer key="art" id="art" image="04_objects/test/art.png"/></render></page>''')
        self.factory = Mock(side_effect=AssertionError('No AI'))
        self.service = PlanningService(self.root, {}, self.factory)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=self.service),
                                                   base_url='http://127.0.0.1:8770'))

    def held_job(self):
        identifier = uuid.uuid4().hex
        target = pdf_jobs.folder(self.root, identifier)
        target.mkdir(parents=True)
        job = {'id': identifier, 'created': datetime.now(timezone.utc).isoformat(),
               'request': {}, 'options': {'page_from': 2, 'page_to': 2},
               'filename': 'my-red-star-stranky-2-2.pdf', 'completed': 0, 'total': 1, 'message': 'Připravuji…'}
        lease = self.enterContext((target / 'worker.lock').open('a'))
        fcntl.flock(lease, fcntl.LOCK_EX)
        pdf_jobs.write(target / 'job.json', job)
        return job, target, lease

    def test_actual_detached_worker_persists_across_app_instances_and_downloads_without_render(self):
        before = (self.root / '02_pages/page2.xml').read_bytes()
        response = self.client.post('/export/pdf/jobs', json={})
        self.assertEqual(response.status_code, 202, response.text)
        identifier = response.json()['id']
        path = f'/export/pdf/jobs/{identifier}'
        # A new HTTP app has no in-memory task state from the submitting request.
        with TestClient(create_app(self.root, {}, service=self.service),
                        base_url='http://127.0.0.1:8770') as other:
            deadline = time.monotonic() + 15
            while True:
                state = other.get(path).json()
                if state['status'] != 'running' or time.monotonic() > deadline:
                    break
                time.sleep(.05)
            self.assertEqual(state['status'], 'ready', state)
            self.assertTrue(state['current'])
            self.assertEqual(state['completed'], state['total'])
            self.assertEqual(other.get('/export/pdf/jobs').json()['jobs'][0]['id'], identifier)
            with patch('orchestrator.pdf_export.page_proof', side_effect=AssertionError('No rerender')):
                first = other.get(state['download_url'])
                second = other.get(state['download_url'])
            self.assertEqual(first.status_code, 200, first.text[:100] if first.status_code != 200 else '')
            self.assertEqual(first.content, second.content)
            self.assertTrue(first.content.startswith(b'%PDF-'))
            self.assertEqual(hashlib.sha256(first.content).hexdigest(), state['sha256'])
            self.assertIn('attachment;', first.headers['content-disposition'])
            self.assertEqual(first.headers['x-page-count'], '1')
            Image.new('RGB', (120, 160), 'blue').save(self.root / '04_objects/test/art.png')
            self.assertFalse(other.get(path).json()['current'])
            self.assertEqual(other.get(state['download_url']).status_code, 409)
        self.assertEqual((self.root / '02_pages/page2.xml').read_bytes(), before)
        self.assertFalse((self.root / 'exports').exists())
        self.factory.assert_not_called()

    def test_changed_sources_hide_old_pdf_and_new_preparation_exports_current_pixels(self):
        job, target, lease = self.held_job()
        lease.close()
        pdf_jobs.run(self.root, job['id'])
        old = pdf_jobs.read(self.root, job['id'])
        self.assertTrue(old['current'])
        old_bytes = self.client.get(old['download_url']).content
        path = self.root / '02_pages/page2.xml'
        original = path.read_text()
        path.write_text(original.replace('<render>', '<render background="#0000ff">'))
        self.assertFalse(pdf_jobs.read(self.root, job['id'])['current'])
        self.assertEqual(self.client.get(old['download_url']).status_code, 409)
        path.write_text(original)
        self.assertTrue(pdf_jobs.read(self.root, job['id'])['current'])
        Image.new('RGB', (120, 160), 'blue').save(self.root / '04_objects/test/art.png')
        self.assertFalse(pdf_jobs.read(self.root, job['id'])['current'])
        new_job, new_target, new_lease = self.held_job()
        new_lease.close()
        pdf_jobs.run(self.root, new_job['id'])
        fresh = pdf_jobs.read(self.root, new_job['id'])
        self.assertTrue(fresh['current'])
        response = self.client.get(fresh['download_url'])
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.content, old_bytes)
        # Whole-book freshness includes newly added pages, even with no old edit.
        (self.root / '02_pages/page3.xml').write_text(original.replace('page2', 'page3'))
        self.assertFalse(pdf_jobs.read(self.root, new_job['id'])['current'])
        self.assertEqual(self.client.get(fresh['download_url']).status_code, 409)

    def test_unknown_manifest_or_changed_renderer_cannot_offer_an_old_download(self):
        job, target, lease = self.held_job()
        lease.close()
        pdf_jobs.run(self.root, job['id'])
        with patch('orchestrator.pdf_jobs.toolchain', return_value={'renderer': 'changed'}):
            self.assertFalse(pdf_jobs.read(self.root, job['id'])['current'])
        (target / 'manifest.json').unlink()
        state = pdf_jobs.read(self.root, job['id'])
        self.assertIsNone(state['current'])
        self.assertEqual(self.client.get(state['download_url']).status_code, 409)

    def test_running_job_reconnects_without_spawning_and_reads_even_under_book_lock(self):
        job, target, lease = self.held_job()
        with patch('orchestrator.pdf_jobs.subprocess.Popen') as spawn:
            for options in ({}, job['options']):
                response = self.client.post('/export/pdf/jobs', json=options)
                self.assertEqual(response.status_code, 202, response.text)
                self.assertEqual(response.json()['id'], job['id'])
            self.assertEqual(self.client.post('/export/pdf/jobs', json={'page_from': 10}).status_code, 409)
            spawn.assert_not_called()
        pdf_jobs.write(target / 'progress.json', {'completed': 0, 'total': 1, 'message': 'Stránka 2…'})
        with locked(self.root):
            response = self.client.get('/export/pdf/jobs')
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json()['jobs'][0]['message'], 'Stránka 2…')
            self.assertEqual(self.client.get('/iphone/export').status_code, 200)
            self.assertEqual(self.client.get(f'/export/pdf/jobs/{job["id"]}/download').status_code, 409)

    def test_interruption_failure_missing_and_damaged_files_never_offer_stale_output(self):
        job, target, lease = self.held_job()
        lease.close()
        self.assertEqual(pdf_jobs.read(self.root, job['id'])['status'], 'failed')
        with patch('orchestrator.pdf_jobs.PdfExport.download', side_effect=ValueError('Chybí kresba.')):
            pdf_jobs.run(self.root, job['id'])
        state = self.client.get(f'/export/pdf/jobs/{job["id"]}').json()
        self.assertEqual(state['status'], 'failed')
        self.assertIn('Chybí kresba.', state['error'])
        self.assertNotIn('download_url', state)
        pdf_jobs.run(self.root, job['id'])
        url = pdf_jobs.read(self.root, job['id'])['download_url']
        (target / 'result.pdf').write_bytes(b'broken')
        self.assertEqual(self.client.get(url).status_code, 409)
        (target / 'result.pdf').unlink()
        self.assertEqual(pdf_jobs.read(self.root, job['id'])['status'], 'failed')
        self.assertEqual(self.client.get(url).status_code, 409)
        self.assertEqual(self.client.get('/export/pdf/jobs/' + 'a' * 32).status_code, 404)
        self.assertEqual(self.client.get('/export/pdf/jobs/invalid').status_code, 400)

    def test_invalid_ranges_or_launch_failure_do_not_leave_a_running_job(self):
        for options, code in [({'page_from': True}, 400), ({'path': '/etc/passwd'}, 400),
                              ({'window_from': 'P2W1'}, 400), ({'page_from': 10}, 422)]:
            self.assertEqual(self.client.post('/export/pdf/jobs', json=options).status_code, code)
        self.assertEqual(self.client.get('/export/pdf/jobs').json(), {'jobs': []})
        with patch('orchestrator.pdf_jobs.subprocess.Popen', side_effect=OSError('launch failed')):
            self.assertEqual(self.client.post('/export/pdf/jobs', json={}).status_code, 500)
        self.assertEqual(self.client.get('/export/pdf/jobs').json()['jobs'][0]['status'], 'failed')
