"""Removing a render instance preserves reusable assets and all other uses."""
import unittest
from unittest.mock import patch
from render import xml
from render.edit import signature
from server.tests import test_layer_editor
from orchestrator import layer_delete


class LayerDeleteTests(unittest.TestCase):
    setUp = test_layer_editor.LayerEditorTests.setUp

    def remove(self, **params):
        query = {'key':'eli', 'revision':self.client.get(self.url).json()['revision'], **params}
        return self.client.delete(self.url+'/image', params=query)

    def test_removes_only_selected_xml_layer_even_when_png_is_shared(self):
        before = xml.read(self.path)
        source = (self.root/self.source).read_bytes()
        catalog = self.root/'04_objects/eli/eli.yaml'
        catalog.write_text('subject: eli\n')
        response = self.remove()
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['retained_image'],self.source)
        doc = xml.read(self.path)
        self.assertIsNone(doc.find("render/layer[@key='eli']"))
        for query in ('windows', "render/layer[@key='other']"):
            self.assertEqual(signature(before.find(query)),signature(doc.find(query)))
        self.assertEqual((self.root/self.source).read_bytes(),source)
        self.assertEqual(catalog.read_text(),'subject: eli\n')
        self.assertTrue((self.root/'06_print/page1.png').exists())
        self.factory.assert_not_called()

    def test_stale_revision_and_foreign_keys_leave_everything_intact(self):
        before = self.path.read_bytes(); image = (self.root/self.source).read_bytes()
        for fields,status in (({'revision':'0'*64},409),({'key':'other'},404),({'key':'missing'},404)):
            self.assertEqual(self.remove(**fields).status_code,status)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual((self.root/self.source).read_bytes(),image)

    def test_failed_guard_or_print_rolls_back_xml_and_keeps_png(self):
        before = self.path.read_bytes(); image = (self.root/self.source).read_bytes()
        with patch.object(layer_delete,'save_page',side_effect=ValueError('Print guard')):
            self.assertEqual(self.remove().status_code,422)
        with patch.object(layer_delete,'atomic_bytes',side_effect=OSError('disk full')):
            self.assertEqual(self.remove().status_code,500)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual((self.root/self.source).read_bytes(),image)

    def test_discard_in_empty_composition_restores_text_without_changing_layers_memory(self):
        from PIL import Image
        doc=xml.read(self.path);doc.find('windows/window').set('renderMode','composition')
        doc.find("render/layer[@key='eli']").set('disabled','true')
        source='03_composition/foglar/001/P1W1-02.png'
        target=self.root/source;target.parent.mkdir(parents=True)
        Image.new('RGB',(100,100),'white').save(target)
        render=doc.find('render')
        xml.ET.SubElement(render,'layer',key='draft',id='P1W1-composition',window='P1W1',
                          image=source,disabled='true')
        slot=xml.ET.SubElement(render,'layer',key='description',id='P1W1-composition',window='P1W1',
                              description='true',disabled='true',layersDisabled='true')
        xml.ET.SubElement(slot,'clip',x0='0',y0='0',x1='100',y1='100')
        self.path.write_text(xml.serialize(doc))
        response=self.remove(key='draft')
        self.assertEqual(response.status_code,200,response.text)
        current=xml.read(self.path)
        self.assertIsNone(current.find("render/layer[@key='draft']"))
        self.assertEqual(current.find("render/layer[@key='description']").get('disabled'),'false')
        self.assertEqual(current.find("render/layer[@key='description']").get('layersDisabled'),'true')
        self.assertEqual(signature(current.find("render/layer[@key='eli']")),
                         signature(doc.find("render/layer[@key='eli']")))
        self.assertTrue(target.is_file());self.factory.assert_not_called()
