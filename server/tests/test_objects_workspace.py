"""The Objects UI uses real make-background matting and replaces the source safely."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image
from starlette.testclient import TestClient
import yaml

from orchestrator import object_background
from orchestrator.service import PlanningService
from render import xml
from render.quality import asset_node, read_policy
from render.resolution import read_registry
from server.app import create_app


class ObjectsWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.image = '04_objects/eli/foglar/P1W1-eli.png'
        self.path = self.root/self.image; self.path.parent.mkdir(parents=True)
        bitmap = Image.new('RGBA',(24,20),(0,254,0,255))
        bitmap.paste('white',(6,4,18,16)); bitmap.putpixel((8,8),(15,15,15,255))
        bitmap.save(self.path,dpi=(600,600))
        self.catalog = self.path.parents[1]/'eli.yaml'
        self.catalog.write_text(yaml.safe_dump({'version':2,'styles':{'foglar':{
            'P1W1-eli':{'image':self.image,'description':'Eli','referenced_in':[{'page':'02_pages/page1.xml'}], 'status':'approved'}}}}))
        self.factory = Mock(side_effect=AssertionError('No OpenAI'))
        self.client = self.enterContext(TestClient(create_app(self.root,{},service=PlanningService(self.root,{},self.factory)),base_url='http://127.0.0.1:8770'))
        self.url = '/objects/library/background'

    def info(self):
        return self.client.get('/objects/library/info',params={'image':self.image}).json()

    def preview(self):
        response = self.client.post(self.url,json={'image':self.image,'revision':self.info()['revision']})
        self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def test_standalone_ui_and_native_source_are_read_only(self):
        before = self.path.read_bytes(), self.catalog.read_bytes()
        for url in ('/objects','/mac/objects','/iphone/objects'):
            response = self.client.get(url)
            self.assertEqual(response.status_code,200,response.text)
            self.assertIn('data-objects-workspace',response.text)
            self.assertIn('make background',response.text)
            self.assertIn('objects.js',response.text)
        info = self.info()
        response = self.client.get('/objects/library/source',params={'image':self.image,'revision':info['revision']})
        self.assertEqual(response.content,self.path.read_bytes())
        self.assertEqual((info['width'],info['height']),(24,20))
        self.assertEqual((self.path.read_bytes(),self.catalog.read_bytes()),before)
        self.factory.assert_not_called()

    def test_real_soft_matting_preview_then_save_replaces_source_preserving_usages(self):
        before = self.path.read_bytes(), self.catalog.read_bytes()
        preview = self.preview()
        # Unlike the old exact-RGB endpoint, make background also removes 0,254,0.
        response = self.client.get(preview['preview_url'])
        with Image.open(io.BytesIO(response.content)) as bitmap:
            self.assertEqual(bitmap.size,(24,20))
            self.assertEqual(bitmap.getpixel((0,0)),(0,0,0,0))
            self.assertEqual(bitmap.getpixel((10,10)),(255,255,255,255))
            self.assertEqual(bitmap.getpixel((8,8)),(15,15,15,255))
        self.assertEqual((self.path.read_bytes(),self.catalog.read_bytes()),before)
        body = {k:preview[k] for k in ('image','revision','preview')}
        response = self.client.post(self.url+'/save',json=body)
        self.assertEqual(response.status_code,200,response.text)
        saved = response.json()
        self.assertEqual(saved['image'],self.image)
        self.assertEqual(self.path.read_bytes(),self.client.get(preview['preview_url']).content)
        self.assertNotEqual(self.path.read_bytes(),before[0])
        catalog = yaml.safe_load(self.catalog.read_text())
        self.assertEqual(set(catalog['styles']['foglar']),{'P1W1-eli'})
        entry = catalog['styles']['foglar']['P1W1-eli']
        self.assertEqual(entry['referenced_in'],[{'page':'02_pages/page1.xml'}])
        self.assertEqual(entry['description'],'Eli')
        self.assertEqual(entry['status'],'approved')
        self.assertEqual(entry['sha256'],saved['revision'])
        self.assertEqual(entry['provenance']['method'],'make background')
        again = self.client.post(self.url+'/save',json=body)
        self.assertEqual(again.status_code,200,again.text)
        self.assertEqual(again.json(),saved)
        self.assertEqual(list(self.path.parent.glob('*.png')),[self.path])
        Image.new('RGBA',(24,20),'blue').save(self.path)
        self.assertEqual(self.client.post(self.url+'/save',json=body).status_code,409)
        self.assertFalse((self.root/'02_pages').exists())
        self.assertFalse((self.root/'orchestrator/usage.json').exists())
        self.factory.assert_not_called()

    def test_changed_source_or_preview_rejects_save(self):
        preview = self.preview(); body = {k:preview[k] for k in ('image','revision','preview')}
        original = self.path.read_bytes()
        Image.new('RGBA',(24,20),'blue').save(self.path)
        self.assertEqual(self.client.post(self.url+'/save',json=body).status_code,409)
        self.path.write_bytes(original)
        result = self.root/'cache/object-background'/preview['preview']/'result.png'
        result.write_bytes(b'changed')
        self.assertEqual(self.client.post(self.url+'/save',json=body).status_code,409)
        self.assertFalse((self.path.parent/'P1W1-eli-02.png').exists())

    def test_no_green_and_invalid_paths_do_not_write_canonical_files(self):
        Image.new('RGBA',(24,20),'white').save(self.path)
        before = self.path.read_bytes(), self.catalog.read_bytes()
        response = self.client.post(self.url,json={'image':self.image,'revision':self.info()['revision']})
        self.assertEqual(response.status_code,422,response.text)
        self.assertIn('Zelené pozadí',response.text)
        for image in ('../bad.png','03_composition/foglar/001/P1W1.png','04_objects/eli/eli.yaml'):
            self.assertEqual(self.client.get('/objects/library/info',params={'image':image}).status_code,422)
        linked = self.path.with_name('linked.png'); linked.symlink_to(self.path)
        self.assertEqual(self.client.get('/objects/library/info',params={'image':str(linked.relative_to(self.root))}).status_code,422)
        self.assertEqual((self.path.read_bytes(),self.catalog.read_bytes()),before)

    def test_catalog_failure_restores_original_png(self):
        preview = self.preview(); before = self.catalog.read_bytes(), self.path.read_bytes()
        real = object_background.atomic_bytes
        def fail_catalog(path,data):
            if path == self.catalog: raise OSError('disk full')
            return real(path,data)
        with patch.object(object_background,'atomic_bytes',side_effect=fail_catalog):
            response = self.client.post(self.url+'/save',json={k:preview[k] for k in ('image','revision','preview')})
        self.assertEqual(response.status_code,500)
        self.assertEqual((self.catalog.read_bytes(),self.path.read_bytes()),before)
        self.assertFalse((self.path.parent/'P1W1-eli-02.png').exists())

    def test_sampling_failure_does_not_replace_source_or_catalog(self):
        preview = self.preview(); before = self.catalog.read_bytes(), self.path.read_bytes()
        with patch.object(object_background,'_store_digest',side_effect=OSError('disk full')):
            response = self.client.post(self.url+'/save',json={k:preview[k] for k in ('image','revision','preview')})
        self.assertEqual(response.status_code,500)
        self.assertEqual((self.catalog.read_bytes(),self.path.read_bytes()),before)
        self.assertFalse((self.path.parent/'P1W1-eli-02.png').exists())

    def page(self, number, scale='0.5'):
        path = self.root/f'02_pages/page{number}.xml'; path.parent.mkdir(exist_ok=True)
        page = xml.parse(f'''<page id="page{number}" version="2" width="100" height="100" dpi="300">
<story format="markdown">Původní příběh.</story><windows/><render>
<layer key="eli" id="eli" image="{self.image}" scale="{scale}" x="3" y="4"/>
</render></page>''')
        path.write_text(xml.serialize(page))
        return path

    def test_shared_usages_keep_placement_and_get_current_hash_and_sampling(self):
        pages = [self.page(1),self.page(2)]
        # Sampling may be recorded only in a page, not in the global ledger.
        page = xml.read(pages[0])
        quality = xml.ET.SubElement(page,'printQuality',minimumPpi='300',reservePpi='600',generationPpi='600')
        quality.append(asset_node(self.info()['revision'],dict(path=self.image,output_px=[24,20],
            operation='fit',samples_per_output_pixel=[0.5,0.5],evidence='known-source')))
        pages[0].write_text(xml.serialize(page))
        before = [xml.read(path) for path in pages]
        preview = self.preview()
        response = self.client.post(self.url+'/save',json={k:preview[k] for k in ('image','revision','preview')})
        self.assertEqual(response.status_code,200,response.text)
        saved = response.json()
        for index,path in enumerate(pages):
            after = xml.read(path)
            self.assertEqual(xml.serialize(after.find('render')),xml.serialize(before[index].find('render')))
            self.assertEqual(after.find('story').text,before[index].find('story').text)
            measured = read_policy(after)['assets'][self.image]
            self.assertEqual(measured[0],saved['revision'])
            self.assertEqual(measured[1]['samples_per_output_pixel'],[0.5,0.5])
        self.assertEqual(read_registry(self.root)[saved['revision']]['parent_sha256'],preview['revision'])

    def test_shared_page_quality_rejection_keeps_all_originals(self):
        page = self.page(1,scale='2')
        preview = self.preview(); before = self.path.read_bytes(),self.catalog.read_bytes(),page.read_bytes()
        response = self.client.post(self.url+'/save',json={k:preview[k] for k in ('image','revision','preview')})
        self.assertEqual(response.status_code,422,response.text)
        self.assertIn('DPI',response.text)
        self.assertEqual((self.path.read_bytes(),self.catalog.read_bytes(),page.read_bytes()),before)

    def test_page_write_failure_rolls_back_png_catalog_and_other_pages(self):
        pages = [self.page(1),self.page(2)]
        preview = self.preview()
        files = [self.path,self.catalog,*pages]; before = [path.read_bytes() for path in files]
        real = object_background.atomic_bytes
        def fail_last(path,data):
            if path == pages[-1]: raise OSError('disk full')
            return real(path,data)
        with patch.object(object_background,'atomic_bytes',side_effect=fail_last):
            response = self.client.post(self.url+'/save',json={k:preview[k] for k in ('image','revision','preview')})
        self.assertEqual(response.status_code,500)
        self.assertEqual([path.read_bytes() for path in files],before)
