"""A medium path is a real Layers view; Composition stays one resource."""
import io,json,re
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from PIL import Image
from render import xml
from render.edit import signature
from server.tests.test_layer_editor import LayerEditorTests
_base_setup=LayerEditorTests.setUp


class WindowStyleTests(unittest.TestCase):
    def setUp(self):
        _base_setup(self)
        self.base='/page/1/window/1'
        self.foglar='04_objects/eli/foglar/figure.png'
        path=self.root/self.foglar;path.parent.mkdir(parents=True);Image.new('RGBA',(20,20),'blue').save(path)
        doc=xml.read(self.path);ET.SubElement(doc.find('render'),'layer',key='fog',id='Foglar',window='P1W1',image=self.foglar)
        output=doc.find('windows/window/generation').get('output').removeprefix('/my-red-star/')
        path=self.root/output;path.parent.mkdir(parents=True);Image.new('RGB',(20,20),'green').save(path)
        self.path.write_text(xml.serialize(doc));self.before=self.path.read_bytes()

    def state(self,style):
        response=self.client.get(self.base+'/'+style);self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def test_paths_select_real_style_layers_and_previews_without_writes(self):
        for medium,key,color in [('storyboard','eli',(255,0,0)),('foglar','fog',(0,0,255))]:
            state=self.state(medium);self.assertEqual([n['key'] for n in state['layers']],[key])
            response=self.client.post(self.base+'/'+medium+'/preview?crop=window',json={'revision':state['revision'],'changes':[],'order':[key]})
            self.assertEqual(response.status_code,200,response.text if response.status_code!=200 else '')
            self.assertEqual(Image.open(io.BytesIO(response.content)).getpixel((5,5))[:3],color)
            passes=self.client.get(self.base+'/'+medium+'/preview-stack').json()
            self.assertEqual([p['key'] for p in passes['passes'] if p['controlled']],[key])
        self.assertEqual(self.state('watercolor')['style_artwork_count'],0)
        self.assertEqual(self.before,self.path.read_bytes());self.factory.assert_not_called()

    def test_ui_has_style_paths_and_one_composition_link(self):
        chooser=self.client.get('/iphone'+self.base).text
        self.assertEqual(chooser.count('data-source-mode="composition"'),1)
        self.assertIn('href="/iphone'+self.base+'/composition"',chooser)
        for style in ('storyboard','watercolor','foglar'):
            self.assertIn('href="/iphone'+self.base+'/'+style+'"',chooser)
            response=self.client.get('/iphone'+self.base+'/'+style)
            self.assertEqual(response.status_code,200,response.text)
            self.assertIn('data-workspace="layers"',response.text)
            self.assertIn('data-window-style="'+style+'"',response.text)
            self.assertIn('data-layers-url="'+self.base+'/'+style+'"',response.text)
            self.assertNotIn('?style=',response.text)
        response=self.client.get('/iphone'+self.base+'/composition?style=watercolor')
        self.assertEqual(response.status_code,200,response.text)
        self.assertIn('data-window-style=""',response.text);self.assertNotIn('?style=',response.text)
        self.assertEqual(self.before,self.path.read_bytes())

    def test_style_edit_cannot_touch_or_replace_another_medium(self):
        current=self.state('foglar');original=xml.read(self.path).find("render/layer[@key='eli']")
        for change in ({'key':'eli','x':8},{'key':'fog','image':self.source}):
            result=self.client.patch(self.base+'/foglar',json={'revision':current['revision'],'changes':[change]})
            self.assertEqual(result.status_code,422,result.text);self.assertEqual(self.before,self.path.read_bytes())
        result=self.client.patch(self.base+'/foglar',json={'revision':current['revision'],'changes':[{'key':'fog','x':8}],'order':['fog']})
        self.assertEqual(result.status_code,200,result.text)
        after=xml.read(self.path);self.assertEqual(after.find("render/layer[@key='fog']").get('x'),'8')
        self.assertEqual(signature(original),signature(after.find("render/layer[@key='eli']")))

    def test_style_visibility_and_marker_use_the_same_filtered_view(self):
        original=xml.read(self.path).find("render/layer[@key='eli']")
        passes=self.client.get(self.base+'/foglar/preview-stack').json()
        view={'source_mode':'layers','style':'foglar','visibility':{'fog':True}}
        result=self.client.get(self.base+'/annotations',params={'view':json.dumps(view)})
        self.assertEqual(result.status_code,200,result.text)
        image=self.client.get(self.base+'/annotations/source',params={'revision':result.json()['revision'],'view':json.dumps(view)})
        self.assertEqual(image.status_code,200,image.text if image.status_code!=200 else '')
        self.assertEqual(Image.open(io.BytesIO(image.content)).getpixel((5,5))[:3],(0,0,255))
        result=self.client.patch(self.base+'/foglar/visibility',json={'revision':passes['revision'],'source_mode':'layers','visibility':{'fog':False}})
        self.assertEqual(result.status_code,200,result.text)
        self.assertTrue(xml.read(self.path).find("render/layer[@key='fog']").get('disabled')=='true')
        self.assertEqual(signature(original),signature(xml.read(self.path).find("render/layer[@key='eli']")))

    def test_composition_is_current_regardless_of_legacy_style_query(self):
        a=self.client.get(self.base+'/composition?format=png&max_size=0')
        b=self.client.get(self.base+'/composition?format=png&max_size=0&style=foglar')
        self.assertEqual(a.status_code,200,a.text if a.status_code!=200 else '')
        self.assertEqual(a.content,b.content)
        from orchestrator.composition import check_creation
        from orchestrator.planning import ResourceConflict
        with self.assertRaises(ResourceConflict):check_creation(self.root,1,1,'foglar')
        self.factory.assert_not_called()


del LayerEditorTests
