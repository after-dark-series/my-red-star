"""Window XML CRUD preserves artwork and detects concurrent page edits."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from PIL import Image
from starlette.testclient import TestClient
from render import xml
from orchestrator import planning
from orchestrator.service import PlanningService
from server.app import create_app
from server.tests.test_window_views import PAGE


class WindowXmlTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/'02_pages/page1.xml'
        self.path.parent.mkdir()
        self.path.write_text(PAGE)
        self.asset = self.root/'04_objects/eli/storyboard/reference.png'
        self.asset.parent.mkdir(parents=True)
        Image.new('RGBA', (40, 40), 'red').save(self.asset)
        proof = self.root/'06_print/page1.png'
        proof.parent.mkdir()
        Image.new('RGB', (100, 100), 'white').save(proof)
        self.factory = Mock(side_effect=AssertionError('No API calls'))
        self.service = PlanningService(self.root, {}, self.factory)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=self.service),
                                                   base_url='http://127.0.0.1:8770'))
        self.url = '/page/1/window/1/xml'

    def state(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def pngs(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*.png')}

    def test_round_trip_update_and_noop_only_write_page_xml(self):
        before = self.path.read_bytes()
        pngs = self.pngs()
        state = self.state()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse((self.root/'artifacts').exists())
        result = self.client.put(self.url, json=state)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()['status'], 'unchanged')
        self.assertEqual(self.path.read_bytes(), before)
        state['xml'] = state['xml'].replace('Společný pohled.', 'Nový pohled &amp; detail.')
        response = self.client.put(self.url, json=state)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['status'], 'updated')
        self.assertIn('Nový pohled &amp; detail.', self.state()['xml'])
        self.assertNotEqual(response.json()['revision'], state['revision'])
        self.assertEqual(xml.read(self.path).findtext('story'), xml.parse(before).findtext('story'))
        self.assertEqual(self.pngs(), pngs)
        self.factory.assert_not_called()

    def test_create_conflict_and_delete_only_associated_xml_layers(self):
        state = self.state()
        new_xml = state['xml'].replace('P1W1', 'P1W2')
        url = '/page/1/window/2/xml'
        result = self.client.post(url, json={'xml': new_xml})
        self.assertEqual(result.status_code, 201, result.text)
        self.assertEqual(self.state()['xml'], state['xml'])
        self.assertEqual(self.client.post(url, json={'xml': new_xml}).status_code, 409)
        page = xml.read(self.path)
        for key, window, x in [('keep', 'P1W1', '0'), ('remove', 'P1W2', '50')]:
            xml.ET.SubElement(page.find('render'), 'layer', key=key, id=key, window=window,
                              image='04_objects/eli/storyboard/reference.png', x=x, y='0')
        self.path.write_text(xml.serialize(page))
        pngs = self.pngs()
        current = self.client.get(url).json()
        result = self.client.delete(url, params={'revision': current['revision']})
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()['removed_layer_keys'], ['remove'])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual([n.get('key') for n in xml.read(self.path).findall('render/layer')], ['keep'])
        self.assertEqual(self.pngs(), pngs)
        self.factory.assert_not_called()

    def test_full_page_revision_and_lock_conflicts(self):
        state = self.state()
        self.path.write_text(self.path.read_text().replace('PRIVATE FULL STORY', 'Changed story'))
        before = self.path.read_bytes()
        self.assertEqual(self.client.put(self.url, json=state).status_code, 409)
        self.assertEqual(self.client.delete(self.url, params={'revision': state['revision']}).status_code, 409)
        with planning.locked(self.root):
            self.assertEqual(self.client.put(self.url, json=self.state()).status_code, 409)
        self.assertEqual(self.path.read_bytes(), before)

    def test_invalid_xml_and_http_inputs_leave_everything_unchanged(self):
        state = self.state()
        before = self.path.read_bytes()
        invalid = ['<window', '<page/>', state['xml'].replace('id="P1W1"', 'id="P2W1"'),
                   '<!DOCTYPE window [<!ENTITY leak SYSTEM "file:///etc/passwd">]><window/>',
                   state['xml'].replace('<scene>', '<scene><object id="eli"/>'),
                   state['xml'].replace('target="bed"', 'target="absent"'),
                   state['xml'].replace('/my-red-star/04_objects/missing.png', '/my-red-star/../secret.png'),
                   state['xml'].replace('</window>', '<render/></window>'),
                   state['xml'].replace('version="1"', 'version="2"')]
        for content in invalid:
            result = self.client.put(self.url, json={**state, 'xml': content})
            self.assertEqual(result.status_code, 422, result.text)
            self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.client.put(self.url, json={'xml': state['xml']}).status_code, 400)
        self.assertEqual(self.client.delete(self.url).status_code, 400)
        self.assertEqual(self.client.request('DELETE', self.url, content='{}').status_code, 400)
        self.assertEqual(self.client.get('/page/999/window/1/xml').status_code, 404)
        self.assertEqual(self.client.put('/page/1/window/9/xml', json=state).status_code, 404)

    def test_delete_respects_print_guard_for_newly_exposed_artwork(self):
        page = xml.read(self.path)
        render = page.find('render')
        # The low-resolution legacy layer is initially completely covered.
        xml.ET.SubElement(render, 'layer', key='legacy', id='legacy',
                          image='04_objects/eli/storyboard/reference.png', scale='2')
        xml.ET.SubElement(render, 'layer', key='cover', id='cover', window='P1W1',
                          image='04_objects/eli/storyboard/reference.png', scale='2')
        self.path.write_text(xml.serialize(page))
        before = self.path.read_bytes()
        result = self.client.delete(self.url, params={'revision': self.state()['revision']})
        self.assertEqual(result.status_code, 422, result.text)
        self.assertIn('DPI', result.json()['error']['message'])
        self.assertEqual(self.path.read_bytes(), before)
