"""Removing generation references never removes artwork or changes the proof."""
import copy
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch
from PIL import Image

from server.tests import test_workspace as workspace_tests


class CompositionReferenceTests(unittest.TestCase):
    setUp = workspace_tests.WorkspaceTests.setUp
    snapshot = workspace_tests.WorkspaceTests.snapshot

    def fixture(self):
        doc = ET.fromstring(self.path.read_bytes())
        doc.find("windows/window/scene/object[@id='bed']").set(
            'source', '/my-red-star/04_objects/eli/storyboard/reference.png')
        render = doc.find('render')
        ET.SubElement(render, 'layer', key='placed-eli', id='placed-eli', window='P1W1',
                      image='04_objects/eli/storyboard/reference.png', x='2', y='3', scale='0.5')
        extra = self.root/'04_objects/eli/storyboard/layer-only.png'
        Image.new('RGB', (100, 100), 'blue').save(extra)
        ET.SubElement(render, 'layer', key='layer-only', id='layer-only', window='P1W1',
                      image=extra.relative_to(self.root).as_posix(), disabled='true')
        output = self.root/'03_composition/storyboard/001/P1W1.png'
        output.parent.mkdir(parents=True)
        Image.new('RGB', (200, 200), 'white').save(output)
        printed = self.root/'06_print/page1.png'
        printed.parent.mkdir(); printed.write_bytes(output.read_bytes())
        other = copy.deepcopy(doc.find('windows/window'))
        other.set('id', 'P1W2'); doc.find('windows').append(other)
        self.path.write_bytes(ET.tostring(doc))
        return '/page/1/window/1/composition'

    def test_every_medium_lists_only_scene_links_deduplicated(self):
        url = self.fixture()
        before = self.snapshot()
        for style in ('storyboard', 'watercolor', 'foglar'):
            response = self.client.get(url, params={'format':'json', 'style':style})
            self.assertEqual(response.status_code, 200, response.text)
            state = response.json()
            self.assertNotIn('layers', state); self.assertNotIn('order', state)
            self.assertEqual(state['references'], [{'key':'scene:eli', 'name':'eli',
                'image':'04_objects/eli/storyboard/reference.png', 'objects':['eli', 'bed']}])
        self.assertEqual(self.snapshot(), before)

    def test_remove_only_source_links_keeps_objects_other_window_layers_and_all_pngs(self):
        url = self.fixture()
        before = self.snapshot()
        original = ET.fromstring(self.path.read_bytes())
        proof = self.client.get(url).content
        state = self.client.get(url+'?format=json').json()
        response = self.client.delete(url+'/references', params={'key':'scene:eli', 'revision':state['revision']})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['objects'], ['eli', 'bed'])
        expected = copy.deepcopy(original)
        for obj in expected.findall("windows/window[@id='P1W1']/scene/object"):
            if obj.get('id') in ('eli', 'bed'):
                del obj.attrib['source']
        actual = ET.fromstring(self.path.read_bytes())
        # Ignore only serializer whitespace; every element/attribute/text is preserved.
        def structural(node):
            return node.tag, node.attrib, (node.text or '').strip(), [structural(c) for c in node]
        self.assertEqual(structural(actual), structural(expected))
        after = self.snapshot()
        after.pop('02_pages/page1.xml'); before.pop('02_pages/page1.xml')
        # The planning lock is runtime bookkeeping, not authored data.
        after = {k:v for k,v in after.items() if not k.endswith('.lock')}
        before = {k:v for k,v in before.items() if not k.endswith('.lock')}
        self.assertEqual(after, before)
        self.assertEqual(self.client.get(url).content, proof)
        self.assertEqual(self.client.get(url+'?format=json').json()['references'], [])
        self.assertTrue(self.client.get('/page/1/window/2/composition?format=json').json()['references'])
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_stale_revision_render_key_and_guard_failure_leave_xml_and_images_intact(self):
        url = self.fixture()
        original = self.path.read_bytes(); png = self.source.read_bytes()
        state = self.client.get(url+'?format=json').json()
        for key, revision, status in [('scene:eli', '0'*64, 409),
                                      ('placed-eli', state['revision'], 404),
                                      ('scene:foreign', state['revision'], 404)]:
            response = self.client.delete(url+'/references', params={'key':key, 'revision':revision})
            self.assertEqual(response.status_code, status, response.text)
            self.assertEqual(self.path.read_bytes(), original)
        with patch('orchestrator.composition_references.save_page', side_effect=ValueError('Guard refused')) as guard:
            response = self.client.delete(url+'/references', params={'key':'scene:eli','revision':state['revision']})
            self.assertEqual(response.status_code, 422)
            guard.assert_called_once()
        self.assertEqual(self.path.read_bytes(), original); self.assertEqual(self.source.read_bytes(), png)
