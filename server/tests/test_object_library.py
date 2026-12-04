"""Folder browsing and explicit XML additions never mutate canonical object files."""
import io
import unittest
from unittest.mock import patch
from PIL import Image
from render import xml
from render.edit import signature
from orchestrator import images, carousel_composition, layer_editor
from server.tests.test_layer_editor import LayerEditorTests


class ObjectLibraryTests(unittest.TestCase):
    setUp = LayerEditorTests.setUp

    def state(self):
        return self.client.get(self.url).json()

    def body(self, image=None):
        return {'revision':self.state()['revision'], 'image':image or self.other}

    def test_browse_and_thumbnails_are_confined_read_only_and_have_parent_folders(self):
        before=self.path.read_bytes(); source=(self.root/self.source).read_bytes()
        response=self.client.get('/objects/library')
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual({e['name'] for e in response.json()['entries']},{'eli','bed'})
        folder=self.client.get('/objects/library',params={'path':'eli/storyboard'}).json()
        self.assertEqual(folder['parent'],'eli')
        self.assertEqual(folder['entries'][0]['image'],self.source)
        response=self.client.get('/objects/library/image',params={'image':self.source})
        self.assertEqual(response.status_code,200,response.text[:150] if response.status_code!=200 else '')
        self.assertEqual(Image.open(io.BytesIO(response.content)).size,(20,20))
        for path in ('../','/etc','eli/../../../','04_objects/../../'):
            self.assertEqual(self.client.get('/objects/library',params={'path':path}).status_code,422)
        link=self.root/'04_objects/linked'; link.symlink_to(self.root/'02_pages',target_is_directory=True)
        self.assertNotIn('linked',{e['name'] for e in self.client.get('/objects/library').json()['entries']})
        self.assertEqual(self.client.get('/objects/library',params={'path':'linked'}).status_code,422)
        self.assertEqual(self.path.read_bytes(),before); self.assertEqual((self.root/self.source).read_bytes(),source)
        self.factory.assert_not_called()

    def test_reference_add_remove_preserves_scene_and_render_and_is_used_as_generation_input(self):
        doc=xml.read(self.path); scene=doc.find('windows/window/scene')
        doc.find('windows/window/geometry').set('anchor','top_left')
        for node in list(scene)[1:]: scene.remove(node)
        scene[0].remove(scene[0].find('contacts'))
        xml.ET.SubElement(scene[0],'box',x='0',y='0',width='100',height='100')
        self.path.write_text(xml.serialize(doc))
        original=xml.read(self.path); before=(self.root/self.other).read_bytes()
        url='/page/1/window/1/composition/references'
        response=self.client.post(url,json=self.body())
        self.assertEqual(response.status_code,201,response.text)
        current=xml.read(self.path)
        self.assertEqual(signature(original.find('render')),signature(current.find('render')))
        self.assertEqual(signature(original.find('windows/window/scene')),signature(current.find('windows/window/scene')))
        refs=self.client.get('/page/1/window/1/composition?format=json').json()['references']
        extra=next(r for r in refs if r['image']==self.other)
        self.assertEqual(extra['objects'],[])
        thumb=self.client.get(self.url+'/image',params={'key':extra['key']})
        self.assertEqual(thumb.status_code,200,thumb.text[:100] if thumb.status_code!=200 else '')
        prepared=carousel_composition.prepare(self.root.resolve(),1,1,
            {'revision':self.state()['revision'],'layers':[{'key':extra['key'],'image':extra['image']}]},'storyboard',images)
        self.assertEqual(len(prepared[3].references),1)
        self.assertEqual(prepared[3].references[0].local_path,(self.root/self.other).resolve())
        decoded=xml.window_manifest(current.find('windows/window'))['P1W1']
        roundtrip=xml.write_window('P1W1',decoded)
        self.assertEqual(roundtrip.find('generation/composition/reference').get('source'),'/my-red-star/'+self.other)
        duplicate=self.client.post(url,json=self.body())
        self.assertEqual(duplicate.status_code,201)
        self.assertEqual(duplicate.json()['status'],'present')
        response=self.client.delete(url,params={'revision':self.state()['revision'],'key':extra['key']})
        self.assertEqual(response.status_code,200,response.text)
        self.assertIsNone(xml.read(self.path).find('windows/window/generation/composition/reference'))
        self.assertEqual((self.root/self.other).read_bytes(),before)
        self.factory.assert_not_called()

    def test_add_layer_is_independent_printable_clipped_and_keeps_sources(self):
        before=xml.read(self.path); source=(self.root/self.other).read_bytes()
        response=self.client.post(self.url,json=self.body())
        self.assertEqual(response.status_code,201,response.text)
        key=response.json()['key']; doc=xml.read(self.path)
        node=doc.find(f"render/layer[@key='{key}']")
        self.assertEqual(node.get('image'),self.other)
        self.assertEqual(float(node.get('scale')),1)
        self.assertIsNotNone(node.find('clip'))
        self.assertEqual(doc.find('windows/window').get('renderMode'),'layers')
        self.assertEqual(signature(before.find('windows/window/scene')),signature(doc.find('windows/window/scene')))
        self.assertEqual((self.root/self.other).read_bytes(),source)
        with Image.open(self.root/'06_print/page1.png') as proof:
            self.assertEqual(proof.getpixel((50,50))[:3],(0,0,255))
        second=self.client.post(self.url,json=self.body())
        self.assertEqual(second.status_code,201,second.text)
        self.assertNotEqual(second.json()['key'],key)
        self.factory.assert_not_called()

    def test_invalid_paths_stale_revision_and_print_failure_never_publish(self):
        before=self.path.read_bytes()
        for image in ('../outside.png','03_composition/storyboard/001/P1W1.png','04_objects/eli/eli.yaml'):
            self.assertEqual(self.client.post(self.url,json=self.body(image)).status_code,422)
        self.assertEqual(self.client.post(self.url,json={**self.body(),'revision':'0'*64}).status_code,409)
        with patch.object(layer_editor,'atomic_bytes',side_effect=OSError('disk full')):
            self.assertEqual(self.client.post(self.url,json=self.body()).status_code,500)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertTrue((self.root/self.other).exists())


del LayerEditorTests
