"""Real HTTP preflight against disposable images, without generation or writes."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image
from starlette.testclient import TestClient

from orchestrator import planning
from orchestrator.service import PlanningService
from render import xml
from render.quality import update_page
from render.resolution import audit_page, record_generated
from server.app import create_app


class PrintQualityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / '02_pages/page2.xml'
        self.path.parent.mkdir()
        self.image = self.root / '04_objects/max/storyboard/max.png'
        self.image.parent.mkdir(parents=True)
        Image.new('RGBA', (100, 100), 'black').save(self.image, dpi=(1200, 1200))
        self.factory = Mock(side_effect=AssertionError('No OpenAI permitted'))
        service = PlanningService(self.root, {}, client_factory=self.factory)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=service),
                                                   base_url='http://127.0.0.1:8770'))
        self.url = '/page/2/print-quality'
        self.page()

    def page(self, scale=1, extra='', registered=True):
        page = xml.parse(f'<page id="page2" version="2" width="400" height="400" dpi="300">'
                         '<story format="markdown">Test.</story><windows/><render>'
                         f'<layer key="max" id="max" image="04_objects/max/storyboard/max.png" scale="{scale}"/>'
                         f'{extra}</render></page>')
        if registered:
            update_page(page, self.root)
        self.path.write_text(xml.serialize(page))

    def snapshot(self):
        return {p.relative_to(self.root): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.root.rglob('*') if p.is_file()
                and p.name != 'planning.lock'}

    def test_matches_cli_report_repeatable_and_read_only(self):
        record_generated(self.root, self.image, (100, 100))
        self.page(scale=0.5)
        before = self.snapshot()
        first = self.client.get(self.url)
        self.assertEqual(first.status_code, 200, first.text)
        expected = json.loads(json.dumps({'status': 'pass', **audit_page(self.root, self.path)}))
        self.assertEqual(first.json(), expected)
        self.assertEqual(first.json()['layers'][0]['minimum_effective_ppi'], 600)
        self.assertEqual(first.json(), self.client.get(self.url).json())
        self.assertEqual(before, self.snapshot())
        self.factory.assert_not_called()

    def test_tag_cannot_hide_low_resolution_and_xml_scale_is_rechecked(self):
        self.assertTrue(self.client.get(self.url).json()['print_quality_pass'])
        self.page(scale=2)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['status'], 'fail')
        self.assertEqual(response.json()['output_ppi'], 300)
        self.assertEqual(response.json()['layers'][0]['minimum_effective_ppi'], 150)
        self.assertTrue(response.json()['failures'])
        self.page(extra='<layer key="old" id="old" image="04_objects/max/storyboard/max.png" scale="3" disabled="true"/>')
        self.assertEqual(self.client.get(self.url).json()['status'], 'pass')

    def test_metadata_failure_and_unknown_history_are_distinct(self):
        report = self.client.get(self.url).json()
        self.assertEqual(report['status'], 'pass')
        self.assertEqual(report['unverified'], ['max'])
        self.page(registered=False)
        self.assertTrue(self.client.get(self.url).json()['metadata_failures'])
        self.page()
        Image.new('RGBA', (100, 100), 'red').save(self.image)
        report = self.client.get(self.url).json()
        self.assertTrue(report['sampling_minimum_pass'])
        self.assertFalse(report['print_quality_pass'])
        self.assertTrue(report['metadata_failures'])

    def test_known_upscale_cannot_pass_as_native_pixels(self):
        record_generated(self.root, self.image, (50, 50))
        self.page()
        report = self.client.get(self.url).json()
        self.assertEqual(report['status'], 'fail')
        self.assertEqual(report['layers'][0]['minimum_effective_ppi'], 150)

    def test_input_errors_missing_corrupt_and_planned_page(self):
        self.assertEqual(self.client.get('/page/999/print-quality').status_code, 404)
        self.assertEqual(self.client.get('/page/-1/print-quality').status_code, 400)
        self.assertEqual(self.client.get(self.url+'?minimum=1').status_code, 400)
        self.image.write_bytes(b'broken')
        self.assertEqual(self.client.get(self.url).status_code, 422)
        self.path.write_text('<page id="page2" version="2" width="400" height="400" dpi="300"><story format="markdown"/><windows/><render/></page>')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['status'], 'fail')

    def test_conflicts_do_not_return_a_stale_pass(self):
        with planning.locked(self.root):
            self.assertEqual(self.client.get(self.url).status_code, 409)
        original = audit_page
        def changed(*args, **kwargs):
            result = original(*args, **kwargs)
            self.path.write_text(self.path.read_text()+'\n')
            return result
        with patch('render.resolution.audit_page', side_effect=changed):
            response = self.client.get(self.url)
        self.assertEqual(response.status_code, 409, response.text)
        self.assertEqual(response.json()['error']['code'], 'print_sources_changed')
