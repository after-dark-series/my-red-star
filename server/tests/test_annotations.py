"""Annotations retain registration and never alter canon; stale writes fail."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from PIL import Image
from starlette.testclient import TestClient
from orchestrator.service import PlanningService
from server.app import create_app
from server.tests.test_window_views import PAGE


class AnnotationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.page = self.root/'02_pages/page1.xml'; self.page.parent.mkdir()
        self.asset = self.root/'04_objects/eli/storyboard/reference.png'; self.asset.parent.mkdir(parents=True)
        Image.new('RGBA', (100,100), 'white').save(self.asset)
        self.page.write_text(PAGE.replace('<render/>', '<render><layer key="eli" id="eli" window="P1W1" image="04_objects/eli/storyboard/reference.png"/></render>'))
        self.factory = Mock(side_effect=AssertionError('No generation'))
        service = PlanningService(self.root, {}, self.factory)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=service), base_url='http://127.0.0.1:8770'))
        self.url = '/page/1/window/1/annotations'

    def body(self):
        state = self.client.get(self.url).json()
        return {'revision':state['revision'], 'previous':state['annotation']['id'] if state['annotation'] else None,
                'strokes':[{'width':4, 'points':[[20,30],[40,30]]}], 'note':'Odstranit označený přehyb.'}

    def test_save_separate_transparent_layer_and_registered_preview(self):
        before = self.page.read_bytes(), self.asset.read_bytes()
        body = self.body()
        source = self.client.get(self.url+'/source', params={'revision':body['revision']})
        self.assertEqual(source.status_code, 200)
        self.assertFalse((self.root/'exports').exists())
        response = self.client.post(self.url, json=body)
        self.assertEqual(response.status_code, 200, response.text)
        saved = response.json(); directory = self.root/saved['directory']
        with Image.open(directory/'overlay.png') as overlay:
            self.assertEqual(overlay.getpixel((30,30)), (225,25,35,255))
            self.assertEqual(overlay.getpixel((0,0))[3], 0)
        with Image.open(directory/'preview.png') as preview:
            self.assertEqual(preview.getpixel((30,30)), (225,25,35,255))
        with Image.open(directory/'source.png') as clean:
            self.assertEqual(clean.getpixel((30,30)), (255,255,255,255))
        self.assertEqual((self.page.read_bytes(), self.asset.read_bytes()), before)
        self.assertFalse((self.root/'06_print').exists())
        state = self.client.get(self.url).json()
        self.assertEqual(state['annotation']['strokes'], body['strokes'])
        self.assertFalse(state['stale'])
        self.factory.assert_not_called()
        # Another browser cannot overwrite this version with its previous=None.
        self.assertEqual(self.client.post(self.url, json=body).status_code, 409)

    def test_changed_asset_or_xml_rejects_old_annotation_and_source(self):
        body = self.body()
        self.assertEqual(self.client.post(self.url, json=body).status_code, 200)
        Image.new('RGBA', (100,100), 'blue').save(self.asset)
        self.assertTrue(self.client.get(self.url).json()['stale'])
        self.assertEqual(self.client.post(self.url, json=body).status_code, 409)
        self.assertEqual(self.client.get(self.url+'/source', params={'revision':body['revision']}).status_code, 409)
        fresh = self.body()
        self.page.write_text(self.page.read_text().replace('PRIVATE FULL STORY', 'Changed'))
        self.assertEqual(self.client.post(self.url, json=fresh).status_code, 409)

    def test_invalid_points_and_unknown_window_do_not_publish(self):
        body = self.body()
        for points in ([[101,30]], [[True,30]], [[20]], []):
            body['strokes'] = [{'width':4, 'points':points}]
            self.assertIn(self.client.post(self.url, json=body).status_code, (400,422))
        self.assertFalse((self.root/'exports').exists())
        self.assertEqual(self.client.get('/page/1/window/99/annotations').status_code, 404)

    def test_mobile_marker_and_discoverable_layer_controls(self):
        for profile in ('mac', 'iphone'):
            for mode in ('composition', 'layers'):
                with self.subTest(profile=profile, mode=mode):
                    html = self.client.get(f'/{profile}/page/1/window/1/{mode}').text
                    self.assertIn('data-marker-open', html)
                    self.assertIn('data-marker-save', html)
                    self.assertIn('data-marker-url="'+self.url+'"', html)
        layers = self.client.get('/iphone/page/1/window/1/layers').text
        self.assertIn('<summary>Nástroje</summary>', layers)
        self.assertIn('Posun X', layers)
        self.assertEqual(self.client.get('/assets/annotations.js').status_code, 200)

    def test_visible_layer_snapshot_is_saved_without_changing_canon(self):
        Image.new('RGBA', (100,100), 'blue').save(self.asset)
        before = self.page.read_bytes(), self.asset.read_bytes()
        view = {'source_mode':'layers', 'visibility':{'eli':False}}
        params = {'view':json.dumps(view)}
        state = self.client.get(self.url, params=params).json()
        response = self.client.get(self.url+'/source', params={**params, 'revision':state['revision']})
        self.assertEqual(response.status_code, 200, response.text[:100] if response.status_code != 200 else '')
        with Image.open(io.BytesIO(response.content)) as image:
            self.assertEqual(image.getpixel((80,80)), (255,255,255,255))
        body = {**self.body(), 'revision':state['revision'], 'view':view}
        result = self.client.post(self.url, json=body)
        self.assertEqual(result.status_code, 200, result.text)
        record = result.json()
        self.assertEqual(record['view'], view)
        with Image.open(self.root/record['directory']/'source.png') as image:
            self.assertEqual(image.getpixel((80,80)), (255,255,255,255))
        self.assertEqual((self.page.read_bytes(), self.asset.read_bytes()), before)
        self.assertFalse(self.client.get(self.url).json()['stale'])
        # Opening a different visibility shows a different source, not old marks.
        visible = {'source_mode':'layers', 'visibility':{'eli':True}}
        state = self.client.get(self.url, params={'view':json.dumps(visible)}).json()
        self.assertTrue(state['stale'])
        response = self.client.get(self.url+'/source', params={'view':json.dumps(visible), 'revision':state['revision']})
        with Image.open(io.BytesIO(response.content)) as image:
            self.assertEqual(image.getpixel((80,80)), (0,0,255,255))
        self.factory.assert_not_called()

    def test_temporarily_exposed_disabled_asset_is_revision_bound(self):
        self.page.write_text(self.page.read_text().replace('key="eli"', 'key="eli" disabled="true"'))
        view = {'source_mode':'layers', 'visibility':{'eli':True}}
        params = {'view':json.dumps(view)}
        state = self.client.get(self.url, params=params).json()
        body = {**self.body(), 'revision':state['revision'], 'view':view}
        self.assertEqual(self.client.post(self.url, json=body).status_code, 200)
        Image.new('RGBA', (100,100), 'blue').save(self.asset)
        self.assertTrue(self.client.get(self.url).json()['stale'])
        self.assertEqual(self.client.post(self.url, json=body).status_code, 409)
        self.assertEqual(self.client.get(self.url+'/source', params={**params,'revision':body['revision']}).status_code, 409)

    def test_saved_view_remains_readable_after_its_layer_is_removed(self):
        from render import xml
        view = {'source_mode':'layers', 'visibility':{'eli':True}}
        state = self.client.get(self.url, params={'view':json.dumps(view)}).json()
        body = {**self.body(), 'revision':state['revision'], 'view':view}
        self.assertEqual(self.client.post(self.url, json=body).status_code, 200)
        doc = xml.read(self.page)
        doc.find('render').clear()
        self.page.write_text(xml.serialize(doc))
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()['stale'])
        self.assertEqual(response.json()['annotation']['view'], view)
        self.assertEqual(self.client.post(self.url, json=body).status_code, 409)
        self.assertEqual(self.client.get(self.url+'/source', params={'revision':body['revision'], 'view':json.dumps(view)}).status_code, 409)

    def test_invalid_view_cannot_publish(self):
        for view in ({'source_mode':'layers', 'visibility':{'unknown':True}},
                     {'source_mode':'layers', 'visibility':{'eli':1}},
                     {'source_mode':'other', 'visibility':{}}, []):
            response = self.client.get(self.url, params={'view':json.dumps(view)})
            self.assertIn(response.status_code, (400,422), response.text)
        self.assertFalse((self.root/'exports').exists())

    def test_marker_source_is_window_crop_with_page_registered_strokes(self):
        from render import xml
        doc = xml.read(self.page)
        geometry = doc.find('windows/window/geometry')
        geometry.find('position').attrib.update(x='10.25', y='20.5')
        geometry.find('size').attrib.update(width='80', height='60')
        geometry.find('clip').attrib.update(x0='10.25', y0='20.5', x1='90.25', y1='80.5')
        self.page.write_text(xml.serialize(doc))
        body = self.body()
        response = self.client.get(self.url+'/source', params={'revision':body['revision']})
        self.assertEqual(response.status_code, 200)
        with Image.open(io.BytesIO(response.content)) as image:
            self.assertEqual(image.size, (81, 61))
        result = self.client.post(self.url, json=body)
        self.assertEqual(result.status_code, 200, result.text)
        directory = self.root/result.json()['directory']
        with Image.open(directory/'overlay.png') as overlay:
            self.assertEqual(overlay.size, (100,100))
            self.assertEqual(overlay.getpixel((30,30)), (225,25,35,255))
        with Image.open(directory/'preview.png') as preview:
            self.assertEqual(preview.getpixel((20,10)), (225,25,35,255))
