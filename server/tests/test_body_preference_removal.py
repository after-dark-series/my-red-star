"""Retired preferences cannot change authored artwork or review sources."""
import io
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image
from starlette.testclient import TestClient

from orchestrator.service import PlanningService
from orchestrator import annotations
from render import xml
from server.app import create_app
from server.tests.test_window_views import PAGE


class BodyPreferenceRemovalTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        # Old optional files deliberately exist: neither their names nor stale
        # browser cookies may substitute them for the selected source.
        for folder, color in [('foglar', 'red'), ('middle', 'orange'), ('fat', 'blue')]:
            path = self.root/f'04_objects/daniel/{folder}/pose.png'
            path.parent.mkdir(parents=True)
            Image.new('RGBA', (20, 20), color).save(path)
        pages = self.root/'02_pages'; pages.mkdir()
        for number in (1, 2):
            content = PAGE.replace('<render/>', '''<render><layer key="daniel" id="daniel" window="P1W1"
image="04_objects/daniel/foglar/pose.png" x="2" y="3"/></render>''')
            (pages/f'page{number}.xml').write_text(content.replace('page1', f'page{number}').replace('P1W', f'P{number}W'))
        self.originals = {p:p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=PlanningService(self.root, {})),
                                                   base_url='http://127.0.0.1:8770'))
        self.base = '/page/1/window/1'

    def red(self, response):
        self.assertEqual(response.status_code, 200, response.text if response.status_code != 200 else '')
        with Image.open(io.BytesIO(response.content)) as image:
            self.assertEqual(image.getpixel((5, 5))[:3], (255, 0, 0))

    def test_legacy_cookies_and_matching_files_do_not_change_pages_or_etags(self):
        original = self.client.get('/page/1?max_size=100')
        self.red(original)
        for preference in ['fat', 'middle', 'skinny', 'invalid-old-value']:
            self.client.cookies.set('daniel_body', preference)
            for number in (1, 2):
                response = self.client.get(f'/page/{number}?max_size=100')
                self.red(response)
                self.assertEqual(response.content, original.content)
                self.assertEqual(response.headers['etag'], original.headers['etag'])
                self.assertNotIn('Cookie', response.headers.get('vary', ''))
        for path, content in self.originals.items():
            self.assertEqual(path.read_bytes(), content)

    def test_editor_thumbnails_visibility_and_marker_use_the_selected_source(self):
        self.client.cookies.set('daniel_body', 'fat')
        self.red(self.client.get(self.base+'/layers/image?key=daniel&max_size=100'))
        stack = self.client.get(self.base+'/preview-stack').json()
        self.red(self.client.get(self.base+'/preview-stack/image', params={
            'revision':stack['revision'], 'key':'daniel', 'max_size':100}))
        state = self.client.get(self.base+'/layers').json()
        self.red(self.client.post(self.base+'/layers/preview?crop=window&max_size=100', json={
            'revision':state['revision'], 'changes':[{'key':'daniel','x':3}]}))
        view = {'source_mode':'layers','visibility':{'daniel':True}}
        marker = self.client.get(self.base+'/annotations', params={'view':json.dumps(view)}).json()
        self.assertIn('04_objects/daniel/foglar/pose.png', marker['assets'])
        self.assertNotIn('04_objects/daniel/fat/pose.png', marker['assets'])
        self.red(self.client.get(self.base+'/annotations/source', params={
            'view':json.dumps(view), 'revision':marker['revision']}))
        saved = self.client.patch(self.base+'/visibility', json={
            'revision':stack['revision'],'source_mode':'layers','visibility':{'daniel':False}})
        self.assertEqual(saved.status_code, 200, saved.text)
        layer = xml.read(self.root/'02_pages/page1.xml').find('render/layer')
        self.assertEqual(layer.get('disabled'), 'true')
        self.assertFalse(any(k.startswith('danielBody') for k in layer.attrib))

    def test_header_script_and_marker_contract_do_not_offer_body_modes(self):
        response = self.client.get('/mac/page/1')
        self.assertEqual(response.status_code, 200, response.text)
        self.assertNotIn('data-daniel-body', response.text)
        self.assertNotIn('daniel-variants', response.text)
        self.assertIn(self.client.get('/assets/daniel-variants.js').status_code, (400, 404, 422))
        legacy = {'source_mode':'layers','visibility':{'daniel':True},'daniel_body':'fat'}
        self.assertEqual(self.client.get(self.base+'/annotations', params={'view':json.dumps(legacy)}).status_code, 422)

    def test_saved_unsupported_review_view_stays_historical_and_stale(self):
        folder = annotations.folder(self.root, 1, 1); folder.mkdir(parents=True)
        old = {'revision':'old-review','note':'Retained old annotation','strokes':[],
               'view':{'source_mode':'layers','visibility':{'daniel':True},'daniel_body':'middle'}}
        (folder/'latest.json').write_text(json.dumps(old))
        state = annotations.state(self.root, 1, 1)
        self.assertIsNone(state['view'])
        self.assertTrue(state['stale'])
        self.assertEqual(state['annotation'], old)

    def test_retired_layer_attributes_are_rejected_in_new_xml(self):
        path = self.root/'02_pages/page1.xml'
        path.write_text(path.read_text().replace('key="daniel"', 'key="daniel" danielBody="fat"'))
        with self.assertRaises(ValueError):
            xml.page_documents(self.root, path)
