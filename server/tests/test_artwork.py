"""Semantic URLs follow current XML while native files and history stay exact."""
import io
import tempfile
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from PIL import Image
from starlette.testclient import TestClient
import yaml
from server.app import create_app


class ArtworkTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root/'02_pages').mkdir()
        (self.root/'04_objects/daniel/foglar').mkdir(parents=True)
        self.canon = '04_objects/daniel/foglar/daniel-shirtless.png'
        self.current = '04_objects/daniel/foglar/old-P9W4.png'
        self.other = '04_objects/daniel/foglar/another-native.png'
        for index, name in enumerate((self.canon, self.current, self.other)):
            data = io.BytesIO()
            Image.new('RGBA', (7, 11), (20+index, 40, 60, 127)).save(data, format='PNG')
            (self.root/name).write_bytes(data.getvalue())
        self.catalog = self.root/'04_objects/daniel/daniel.yaml'
        self.catalog.write_text(yaml.safe_dump({'styles':{'foglar':{'shirtless':{'canonical':True, 'image':self.canon}, 'trial':{'canonical':False, 'image':self.other}}}}))
        self.page = self.root/'02_pages/page1.xml'
        self.page.write_text(f'''<page id="page1" version="2" width="100" height="100" dpi="300"><story format="markdown">Daniel.</story><windows><window id="P1W5" version="1" renderMode="layers"><geometry type="rectangle"><position x="0" y="0"/><size width="100" height="100"/><clip x0="0" y0="0" x1="100" y1="100"/></geometry></window></windows><render>
          <layer key="old" window="P1W5" image="{self.other}" disabled="true"><creation kind="character" subject="daniel"/></layer>
          <layer key="current" window="P1W5" image="{self.current}"><creation kind="character" subject="daniel"/></layer>
        </render></page>''')
        self.client = self.enterContext(TestClient(create_app(self.root, {}), base_url='http://127.0.0.1:8770'))
        self.url = '/foglar/daniel/page/1/window/5'

    def change(self, update):
        doc = ET.fromstring(self.page.read_bytes())
        update(doc)
        self.page.write_bytes(ET.tostring(doc))

    def test_default_and_wardrobe_routes_keep_literal_canon_names(self):
        data = yaml.safe_load(self.catalog.read_text())
        data['styles']['foglar']['shirtless']['download_name'] = 'Canon-Daniel-shirtless.png'
        data['styles']['foglar']['default'] = {'canonical':True, 'image':self.other, 'download_name':'Canon-Daniel.png'}
        data['styles']['foglar']['underwear'] = {'canonical':True, 'image':self.current, 'download_name':'Canon-Daniel-underwear.png'}
        self.catalog.write_text(yaml.safe_dump(data))
        for path, source, name in [('/foglar/daniel',self.other,'Canon-Daniel.png'),('/foglar/daniel/shirtless',self.canon,'Canon-Daniel-shirtless.png'),('/foglar/daniel/underwear',self.current,'Canon-Daniel-underwear.png')]:
            response = self.client.get(path)
            self.assertEqual(response.status_code,200,response.text if response.status_code != 200 else '')
            self.assertEqual(response.content,(self.root/source).read_bytes())
            self.assertEqual(response.headers['content-disposition'],f'inline; filename="{name}"')
        self.assertEqual(self.client.get('/objects/library').status_code,200)

    def test_missing_default_is_not_replaced_by_another_canon(self):
        self.assertEqual(self.client.get('/foglar/daniel').status_code,404)
        self.assertEqual(self.client.get('/foglar/daniel/shirtless').status_code,200)

    def test_download_name_cannot_contain_a_path(self):
        data = yaml.safe_load(self.catalog.read_text())
        data['styles']['foglar']['shirtless']['download_name'] = '../Canon-Daniel.png'
        self.catalog.write_text(yaml.safe_dump(data))
        self.assertEqual(self.client.get('/foglar/daniel/shirtless').status_code,422)

    def test_native_canon_and_scene_bytes_and_filenames_without_writes(self):
        before = {p:p.read_bytes() for p in (self.page, self.catalog, self.root/self.canon, self.root/self.current)}
        for url, source, name in [('/foglar/daniel/shirtless', self.canon, 'daniel-shirtless.png'), (self.url, self.current, 'p1w5-daniel.png')]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, response.text if response.status_code != 200 else '')
            self.assertEqual(response.content, (self.root/source).read_bytes())
            self.assertEqual(response.headers['content-type'], 'image/png')
            self.assertEqual(response.headers['content-disposition'], f'inline; filename="{name}"')
        self.assertEqual(before, {p:p.read_bytes() for p in before})

    def test_conditional_cache_and_new_selection_follow_live_xml(self):
        response = self.client.get(self.url)
        old = response.headers['etag']
        self.assertEqual(self.client.get(self.url, headers={'If-None-Match':old}).status_code, 304)
        self.change(lambda d:d.find("render/layer[@key='current']").set('image', self.other))
        fresh = self.client.get(self.url, headers={'If-None-Match':old})
        self.assertEqual(fresh.status_code, 200)
        self.assertNotEqual(fresh.headers['etag'], old)
        self.assertEqual(fresh.content, (self.root/self.other).read_bytes())
        self.assertEqual(self.client.get('/foglar/daniel/shirtless').content, (self.root/self.canon).read_bytes())

    def test_composition_reads_remembered_individual_layer(self):
        def update(doc):
            doc.find('windows/window').set('renderMode', 'composition')
            current = doc.find("render/layer[@key='current']")
            current.set('disabled', 'true')
            current.set('layersDisabled', 'false')
            doc.find("render/layer[@key='old']").set('layersDisabled', 'true')
        self.change(update)
        self.assertEqual(self.client.get(self.url).content, (self.root/self.current).read_bytes())

    def test_missing_window_hidden_layer_wrong_style_and_unapproved_variant(self):
        for url in ('/foglar/daniel/page/1/window/6', '/storyboard/daniel/page/1/window/5', '/foglar/daniel/trial', '/foglar/petra/shirtless'):
            self.assertEqual(self.client.get(url).status_code, 404, url)
        self.change(lambda d:d.find("render/layer[@key='current']").set('disabled', 'true'))
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_owned_joined_scene_is_never_returned_as_one_person(self):
        def update(doc):
            creation = doc.find("render/layer[@key='current']/creation")
            creation.set('kind', 'group')
            creation.set('subject', 'daniel-nurse')
        self.change(update)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_multiple_current_units_are_conflict_and_foreign_canon_rejected(self):
        self.change(lambda d:d.find("render/layer[@key='old']").set('disabled', 'false'))
        self.assertEqual(self.client.get(self.url).status_code, 409)
        self.catalog.write_text(yaml.safe_dump({'styles':{'foglar':{'shirtless':{'canonical':True, 'image':'04_objects/petra/foglar/petra.png'}}}}))
        self.assertEqual(self.client.get('/foglar/daniel/shirtless').status_code, 422)

    def test_local_store_and_old_relocation_are_supported(self):
        old = self.root/self.current
        current = '04_objects/daniel/foglar/daniel-p1w5.png'
        new = self.root/'_local_assets'/current
        new.parent.mkdir(parents=True)
        native = old.read_bytes()
        old.rename(new)
        folder = self.root/'orchestrator'
        folder.mkdir()
        import json
        (folder/'asset_relocations.json').write_text(json.dumps({'version':1, 'assets':{self.current:{'target':current}}}))
        self.assertEqual(self.client.get(self.url).content, native)

    def test_future_native_names_are_readable_and_never_overwrite_an_image(self):
        from orchestrator.artwork import output_path
        first = output_path(self.root, 'foglar', 'daniel', 1, 5)
        self.assertEqual(first.name, 'p1w5-daniel.png')
        first.write_bytes(b'original native bytes')
        second = output_path(self.root, 'foglar', 'daniel', 1, 5)
        self.assertEqual(second.name, 'p1w5-daniel-02.png')
        self.assertEqual(first.read_bytes(), b'original native bytes')

    def test_lowercase_composition_names_remain_in_window_choices(self):
        from orchestrator.composition_variants import catalog
        from orchestrator.layer_editor import choices
        folder = self.root/'03_composition/foglar/000_001'
        folder.mkdir(parents=True)
        source = '03_composition/foglar/000_001/p1w5-daniel.png'
        (self.root/source).write_bytes((self.root/self.current).read_bytes())
        doc = ET.fromstring(self.page.read_bytes())
        ET.SubElement(doc.find('windows/window'), 'generation', output='/my-red-star/'+source)
        listed = [i['image'] for group in catalog(self.root, doc, 'P1W5') for i in group['items']]
        self.assertIn(source, listed)
        self.assertIn(source, [i['image'] for i in choices(self.root.resolve(), source, 'P1W5')])

    def test_renamed_composition_finds_exact_original_snapshot_without_rewriting_it(self):
        import json
        from render.composition_snapshot import find
        old = '03_composition/foglar/000_001/P1W5-draft-native01.png'
        new = '03_composition/foglar/000_001/p1w5-daniel.png'
        folder = self.root/'orchestrator'
        folder.mkdir()
        (folder/'asset_relocations.json').write_text(json.dumps({'version':1, 'assets':{old:{'target':new}}}))
        panel = ET.fromstring(f'<window id="P1W5"><generation><composition><snapshot source="/my-red-star/{old}" sha256="{"a"*64}" unknown="true"/></composition></generation></window>')
        before = ET.tostring(panel)
        result = find(panel, new, 'a'*64, root=self.root)
        self.assertEqual(result['Source'], '/my-red-star/'+old)
        self.assertEqual(ET.tostring(panel), before)
        with self.assertRaisesRegex(ValueError, 'SHA|PNG kompozice'):
            find(panel, new, 'b'*64, root=self.root)


if __name__ == '__main__':
    unittest.main()
