"""Native transforms stay editable and cannot bypass native print sampling."""
import copy
import io
import hashlib
import json
from unittest import TestCase
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops
import yaml

from render import xml
from render.quality import update_page
from orchestrator.composition import render_preview
from orchestrator.window_render import edit as switch_mode
from server.tests import test_layer_editor


class CompositionTransformTests(TestCase):
    setUp = test_layer_editor.LayerEditorTests.setUp

    def fixture(self):
        doc=xml.read(self.path);panel=doc.find('windows/window');panel.set('renderMode','composition')
        source=doc.find('render/layer');source.set('disabled','true');source.set('layersDisabled','false');source.set('x','30');source.set('y','30');source.set('scale','.5')
        self.flat='03_composition/foglar/001/P1W1-local.png';target=self.root/self.flat;target.parent.mkdir(parents=True)
        native=copy.deepcopy(doc);native.find('render/layer').set('disabled','false')
        target.write_bytes(render_preview(self.root,self.path,xml.serialize(native).encode()))
        ET.SubElement(doc.find('render'),'layer',key='flat',id='flat',window='P1W1',image=self.flat,disabled='false',layersDisabled='true')
        panel.find('generation').set('output','/my-red-star/'+self.flat)
        composition=panel.find('generation/composition');ET.SubElement(composition,'selected',style='foglar',source='/my-red-star/'+self.flat)
        update_page(doc,self.root);raw=xml.serialize(doc).encode()
        self.frozen=(f'<snapshot sha256="{hashlib.sha256(target.read_bytes()).hexdigest()}" unknown="true" source="/my-red-star/{self.flat}" />').encode()
        raw=raw.replace(b'</composition>',self.frozen+b'</composition>',1);self.path.write_bytes(raw)
        self.url='/page/1/window/1/composition/transforms'

    def body(self,**change):
        return {'revision':self.client.get(self.url).json()['revision'],'changes':[{'key':'eli',**change}]}

    def test_preview_save_and_reload_preserve_native_layers_frozen_inputs_and_other_instances(self):
        self.fixture();before=self.path.read_bytes();png=(self.root/self.source).read_bytes()
        self.assertEqual([n['key'] for n in self.client.get(self.url).json()['layers']],['eli'])
        body=self.body(rotation=45,scale=.7)
        response=self.client.post(self.url+'/preview',json=body);self.assertEqual(response.status_code,200,response.text[:100] if response.status_code!=200 else '')
        self.assertEqual(self.path.read_bytes(),before);self.assertFalse((self.root/'06_print').exists())
        result=self.client.patch(self.url,json=body);self.assertEqual(result.status_code,200,result.text)
        after=xml.read(self.path);native=after.find("render/layer[@key='eli']")
        self.assertEqual(native.get('rotation'),'45');self.assertEqual(native.get('scale'),'0.7')
        self.assertEqual(native.get('layersDisabled'),'false');self.assertEqual(native.get('disabled'),'true')
        self.assertIn(self.frozen,self.path.read_bytes());self.assertEqual((self.root/self.source).read_bytes(),png)
        self.assertEqual(after.find("render/layer[@key='other']").attrib,xml.parse(before).find("render/layer[@key='other']").attrib)
        self.assertEqual(self.client.get(self.url).json()['layers'][0]['rotation'],45)
        composition=render_preview(self.root,self.path,self.path.read_bytes())
        revision=self.client.get(self.url).json()['revision'];switch_mode(self.root,1,1,{'revision':revision,'mode':'layers'})
        layers=render_preview(self.root,self.path,self.path.read_bytes())
        with Image.open(io.BytesIO(composition)) as a,Image.open(io.BytesIO(layers)) as b:self.assertIsNone(ImageChops.difference(a,b).getbbox())
        self.factory.assert_not_called()

    def test_validation_stale_revision_and_low_native_ppi_never_publish_a_flattened_bypass(self):
        self.fixture();before=self.path.read_bytes();files={p:p.read_bytes() for p in (self.root/'03_composition').rglob('*.png')}
        for change in [{'rotation':True},{'rotation':36001},{'scale':0},{'scale':-1},{'image':self.other},{'key':'flat','rotation':2}]:
            body=self.body(rotation=10);body['changes']=[{'key':'eli',**change}]
            self.assertIn(self.client.patch(self.url,json=body).status_code,(400,422))
        body=self.body(scale=3);self.assertEqual(self.client.post(self.url+'/preview',json=body).status_code,200)
        result=self.client.patch(self.url,json=body);self.assertEqual(result.status_code,422,result.text)
        body=self.body(rotation=10);body['revision']='0'*64;self.assertEqual(self.client.patch(self.url,json=body).status_code,409)
        self.assertEqual(self.path.read_bytes(),before);self.assertEqual({p:p.read_bytes() for p in (self.root/'03_composition').rglob('*.png')},files)
        self.assertFalse((self.root/'00_draft').exists());self.factory.assert_not_called()

    def test_catalog_records_local_assembly_without_model_call_or_modified_original_provenance(self):
        self.fixture();catalog=self.root/'04_objects/eli/eli.yaml';catalog.write_text(yaml.safe_dump({'styles':{'foglar':{'original':{'image':self.flat,'provenance':{'actual_model_calls':7}}}}}))
        response=self.client.patch(self.url,json=self.body(rotation=5));self.assertEqual(response.status_code,200,response.text)
        data=yaml.safe_load(catalog.read_text())['styles']['foglar'];self.assertEqual(data['original']['provenance'],{'actual_model_calls':7})
        new=next(v for k,v in data.items() if k!='original');self.assertEqual(new['provenance']['actual_model_calls'],0)
        record=json.loads((self.root/new['provenance']['recipe']).read_text());self.assertEqual(record['raster_views'],1);self.assertEqual(record['TTF_operations'],0)
        self.assertEqual(record['source_hashes'][self.source],hashlib.sha256((self.root/self.source).read_bytes()).hexdigest())

    def test_project_without_snapshot_history_can_save_transforms_without_recreating_it(self):
        self.fixture()
        self.path.write_bytes(self.path.read_bytes().replace(self.frozen,b''))
        policy=self.root/'orchestrator/creation-policy.yaml';policy.parent.mkdir(exist_ok=True)
        policy.write_text('retain_composition_snapshots: false\n')
        response=self.client.patch(self.url,json=self.body(rotation=5))
        self.assertEqual(response.status_code,200,response.text)
        self.assertFalse(list(xml.read(self.path).iter('snapshot')))
        self.assertEqual(xml.read(self.path).find("render/layer[@key='eli']").get('rotation'),'5')

    def test_layers_api_supports_rotation_with_actual_preview_and_persistence(self):
        doc=xml.read(self.path);doc.find('render/layer').set('x','30');doc.find('render/layer').set('y','30');self.path.write_text(xml.serialize(doc));url='/page/1/window/1/layers';before=self.path.read_bytes()
        state=self.client.get(url).json();self.assertEqual(state['layers'][0]['rotation'],0)
        body={'revision':state['revision'],'changes':[{'key':'eli','rotation':45}]}
        preview=self.client.post(url+'/preview',json=body);self.assertEqual(preview.status_code,200);self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(self.client.patch(url,json=body).status_code,200)
        self.assertEqual(self.client.get(url).json()['layers'][0]['rotation'],45)

    def test_composition_controls_and_script_are_delivered(self):
        self.fixture()
        response=self.client.get('/mac/page/1/window/1/composition?style=foglar')
        self.assertEqual(response.status_code,200)
        self.assertIn('data-composition-transforms',response.text)
        self.assertIn('Otočení a měřítko vložených vrstev',response.text)
        script=self.client.get('/assets/composition-transforms.js')
        self.assertEqual(script.status_code,200)
        self.assertIn('application/javascript',script.headers['content-type'])
