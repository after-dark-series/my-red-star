"""Scene previews use current XML and never run generation or publish files."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image
from starlette.testclient import TestClient
from server.app import create_app
from orchestrator.service import PlanningService
from orchestrator import planning
from render import xml

PAGE = '''<page id="page1" version="2" width="100" height="100" dpi="300">
<story format="markdown">PRIVATE FULL STORY</story><windows><window id="P1W1" version="1">
<geometry type="rectangle"><position x="0" y="0"/><size width="100" height="100"/><clip x0="0" y0="0" x1="100" y1="100"/></geometry>
<camera view="front"/><scene>
<object id="eli" source="/my-red-star/04_objects/eli/storyboard/reference.png"><description>Eli &lt;script&gt;alert(1)&lt;/script&gt; čeká.</description><orientation head="dolů"/><contacts><contact part="hand" target="bed" targetPart="edge" type="touching"/></contacts></object>
<object id="bed"><description>Postel.</description></object>
<object id="missing" source="/my-red-star/04_objects/missing.png"><description>Chybějící podklad.</description></object>
</scene><generation output="/my-red-star/03_composition/storyboard/001/P1W1.png"><composition><instruction>Společný pohled.</instruction></composition></generation>
</window></windows><render/></page>'''


class WindowViewsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/'02_pages/page1.xml'
        self.path.parent.mkdir()
        self.path.write_text(PAGE)
        self.source = self.root/'04_objects/eli/storyboard/reference.png'
        self.source.parent.mkdir(parents=True)
        (self.root/'04_objects/bed').mkdir()
        Image.new('RGB', (800, 400), 'red').save(self.source)
        self.factory = Mock(side_effect=AssertionError('GET must not call OpenAI'))
        self.runner = Mock(side_effect=AssertionError('GET must not run generation'))
        service = PlanningService(self.root, {}, self.factory, self.runner)
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=service), base_url='http://127.0.0.1:8770'))
        self.base = '/page/1/window/1'

    def snapshot(self):
        return {p.relative_to(self.root):p.read_bytes() for p in self.root.rglob('*')
                if p.is_file() and not p.is_relative_to(self.root/'cache/previews')}

    def test_legacy_standalone_objects_html_is_removed(self):
        before = self.snapshot()
        response = self.client.get(self.base+'/objects', headers={'Accept': 'text/html'})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(before, self.snapshot())
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_missing_objects_lists_only_objects_without_available_references(self):
        before = self.snapshot()
        response = self.client.get(self.base+'/missing-objects')
        self.assertEqual(response.status_code, 200, response.text)
        expected = [{'id': 'bed', 'description': 'Postel.'},
                    {'id': 'missing', 'description': 'Chybějící podklad.'}]
        self.assertEqual(response.json(), {'objects': expected})
        self.assertEqual([obj['id'] for obj in expected], ['bed', 'missing'])
        self.assertEqual(before, self.snapshot())
        # The next GET reads current XML and filesystem state, without caching.
        self.path.write_text(PAGE.replace('<object id="bed">', '<object id="bed" source="/my-red-star/04_objects/eli/storyboard/reference.png">'))
        Image.new('RGB', (10, 10)).save(self.root/'04_objects/missing.png')
        self.assertEqual(self.client.get(self.base+'/missing-objects').json(), {'objects': []})
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_missing_objects_includes_unreadable_png_and_has_only_id_description(self):
        self.source.write_text('not a PNG')
        before = self.snapshot()
        response = self.client.get(self.base+'/missing-objects')
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual([obj['id'] for obj in response.json()['objects']], ['eli', 'bed', 'missing'])
        for obj in response.json()['objects']:
            self.assertEqual(set(obj), {'id', 'description'})
        self.assertEqual(self.client.get(self.base+'/before-composition').status_code, 404)
        self.assertEqual(before, self.snapshot())

    def test_legacy_input_board_does_not_break_window_or_expand_reference_permissions(self):
        source='/my-red-star/00_draft/storyplot/original/inputs/board.png'
        board=self.root/'00_draft/storyplot/original/inputs/board.png'
        board.parent.mkdir(parents=True)
        Image.new('RGB',(20,20),'white').save(board)
        self.path.write_text(PAGE.replace('/my-red-star/04_objects/eli/storyboard/reference.png',source))
        before=self.snapshot()
        response=self.client.get('/mac/page/1/window/1')
        self.assertEqual(response.status_code,200,response.text)
        missing=self.client.get(self.base+'/missing-objects').json()['objects']
        self.assertIn('eli',[obj['id'] for obj in missing])
        from orchestrator.window_objects import asset
        with self.assertRaises(ValueError):
            asset(self.root,source)
        self.assertEqual(before,self.snapshot())
        self.factory.assert_not_called();self.runner.assert_not_called()

    def test_post_fills_missing_reference_preserving_planned_placement_and_grouping(self):
        reference = self.root/'04_objects/eli/watercolor/reference.png'
        reference.parent.mkdir()
        Image.new('RGB', (20, 20), 'blue').save(reference)
        body = {'description': 'Doplněná Eli.',
                'reference': {'type': 'watercolor', 'name': 'reference.png'}}
        for mode in ('absent', 'missing-file', 'invalid-png'):
            with self.subTest(mode=mode):
                document = xml.parse(PAGE)
                node = document.find('windows/window')
                obj = node.find("scene/object[@id='eli']")
                obj.attrib.pop('source')
                if mode == 'missing-file':
                    obj.set('source', '/my-red-star/04_objects/eli/missing.png')
                elif mode == 'invalid-png':
                    obj.set('source', '/my-red-star/04_objects/eli/storyboard/reference.png')
                    self.source.write_text('invalid PNG')
                xml.ET.SubElement(obj, 'box', x='5', y='8', width='40', height='50')
                plan = xml.ET.SubElement(node.find('generation'), 'decomposition', canvas='composition', background='#00FF00')
                layer = xml.ET.SubElement(plan, 'layer', id='eli-bed', output='/my-red-star/04_objects/eli-bed/storyboard/P1W1-eli-bed.png')
                for member in ('eli', 'bed'):
                    xml.ET.SubElement(layer, 'member', ref=member)
                xml.ET.SubElement(layer, 'instruction').text = 'Preserve contact.'
                self.path.write_text(xml.serialize(document))
                before = xml.read(self.path)
                self.assertIn('eli', [v['id'] for v in self.client.get(self.base+'/missing-objects').json()['objects']])
                response = self.client.post(self.base+'/object/eli', json=body)
                self.assertEqual(response.status_code, 201, response.text)
                after = xml.read(self.path)
                for selector in ('story', 'render', 'windows/window/generation/decomposition',
                                 "windows/window/scene/object[@id='eli']/box",
                                 "windows/window/scene/object[@id='eli']/orientation",
                                 "windows/window/scene/object[@id='eli']/contacts"):
                    self.assertEqual(xml.ET.tostring(before.find(selector)), xml.ET.tostring(after.find(selector)))
                self.assertEqual(response.json()['object']['description'], body['description'])
                self.assertNotIn('eli', [v['id'] for v in self.client.get(self.base+'/missing-objects').json()['objects']])
                current = self.path.read_bytes()
                self.assertEqual(self.client.post(self.base+'/object/eli', json=body).status_code, 409)
                self.assertEqual(current, self.path.read_bytes())
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_failed_fill_keeps_existing_scene_unchanged(self):
        self.path.write_text(PAGE.replace(' source="/my-red-star/04_objects/eli/storyboard/reference.png"', ''))
        before = self.snapshot()
        response = self.client.post(self.base+'/object/eli', json={
            'description': 'Must not save.', 'reference': {'type': 'watercolor', 'name': 'missing.png'}})
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(self.path.read_bytes(), before[Path('02_pages/page1.xml')])
        self.assertFalse((self.root/'cache/orchestrator/object-edits').exists())

    def test_composition_reads_only_generated_image_and_respects_preview_size(self):
        self.assertEqual(self.client.get(self.base+'/composition').status_code, 404)
        output = self.root/'03_composition/storyboard/001/P1W1.png'
        output.parent.mkdir(parents=True)
        Image.new('RGB', (1600,800), 'blue').save(output)
        before = self.snapshot()
        for query, size in [('', (1000,500)), ('?max_size=0',(1600,800)), ('?max_size=200',(200,100))]:
            response = self.client.get(self.base+'/composition'+query)
            self.assertEqual(response.status_code, 200)
            with Image.open(io.BytesIO(response.content)) as image:
                self.assertEqual(image.size, size)
                self.assertEqual(image.getpixel((0,0)), (0,0,255,255))
        for invalid in ('-1','4097','abc'):
            self.assertEqual(self.client.get(self.base+'/composition?max_size='+invalid).status_code, 400)
        self.assertEqual(before, self.snapshot())
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_all_views_check_missing_window(self):
        for suffix in ('/objects', '/composition', '/missing-objects'):
            self.assertEqual(self.client.get('/page/1/window/2'+suffix).status_code, 404)
            self.assertEqual(self.client.get('/page/999/window/1'+suffix).status_code, 404)

    def test_source_paths_cannot_expose_arbitrary_files_or_escape_root(self):
        for source in ('/my-red-star/../outside.png', '/my-red-star/artifacts/secret.png', 'https://example.com/image.png',
                       '/my-red-star/00_draft/storyplot/../../../outside.png'):
            self.path.write_text(PAGE.replace('/my-red-star/04_objects/eli/storyboard/reference.png',source))
            for suffix in ('/missing-objects',):
                self.assertEqual(self.client.get(self.base+suffix).status_code,422)
        outside = self.root.parent/'outside-window-test.png'
        self.source.unlink()
        self.source.symlink_to(outside)
        self.path.write_text(PAGE)
        self.assertEqual(self.client.get(self.base+'/missing-objects').status_code,422)


    def patch_object(self, identifier, body):
        return self.client.patch(self.base+'/object/'+identifier, json=body)

    def test_single_update_preserves_other_objects_story_render_and_images(self):
        document = xml.read(self.path)
        document.find('windows/window/scene/object/orientation').set('torso','forward')
        self.path.write_text(xml.serialize(document))
        original = xml.read(self.path)
        before = self.snapshot()
        response = self.patch_object('eli', {'id':'eli','description':'Nový popis <bezpečně>.','orientation':{'head':'vpravo'}})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['status'],'updated')
        obj = response.json()['object']
        self.assertEqual(obj['id'],'eli')
        self.assertEqual(obj['orientation'],{'head':'vpravo','torso':'forward'})
        self.assertEqual(obj['source'],'/my-red-star/04_objects/eli/storyboard/reference.png')
        self.assertEqual(obj['description'],'Nový popis <bezpečně>.')
        after = xml.read(self.path)
        for selector in ('story','render',"windows/window/scene/object[@id='bed']", "windows/window/scene/object[@id='missing']"):
            self.assertEqual(xml.ET.tostring(after.find(selector)),xml.ET.tostring(original.find(selector)))
        self.assertEqual(self.source.read_bytes(),before[self.source.relative_to(self.root)])
        self.assertEqual((self.root/response.json()['audit']/'before.xml').read_bytes(),before[Path('02_pages/page1.xml')])
        self.assertEqual(self.client.get(self.base+'/object/eli').json()['description'], 'Nový popis <bezpečně>.')
        self.factory.assert_not_called();self.runner.assert_not_called()

    def test_reference_replacement_removal_and_repeated_update(self):
        reference='/my-red-star/04_objects/eli/storyboard/reference.png'
        response=self.patch_object('bed', {'source':reference})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['object']['source'],reference)
        response=self.patch_object('eli', {'source':None})
        self.assertEqual(response.status_code,200,response.text)
        self.assertNotIn('source',response.json()['object'])
        self.assertEqual([o['id'] for o in self.client.get(self.base+'/missing-objects').json()['objects']],['eli','missing'])
        before=self.snapshot()
        response=self.patch_object('eli',{'source':None})
        self.assertEqual(response.json()['status'],'unchanged')
        self.assertEqual(before,self.snapshot())
        self.factory.assert_not_called();self.runner.assert_not_called()

    def test_patch_id_must_match_scene_exactly(self):
        before=self.path.read_bytes()
        (self.root/'04_objects/absent').mkdir()
        self.assertEqual(self.patch_object('absent',{}).status_code,404)
        self.assertEqual(self.patch_object('Eli',{}).status_code,404)
        self.assertEqual(self.patch_object('eli',{'id':'bed'}).status_code,422)
        self.assertEqual(self.patch_object('eli',{'objects':[{'id':'eli'}]}).status_code,400)
        self.assertEqual(self.client.post(self.base+'/object/eli',json={'objects':[{'id':'eli'}]}).status_code,400)
        self.assertEqual(self.path.read_bytes(),before)
        # No implicit case conversion or source-based aliasing of legacy scene IDs.
        self.path.write_bytes(before.replace(b'id="eli"',b'id="Eli"'))
        self.assertEqual(self.patch_object('eli',{}).status_code,404)

    def test_invalid_object_updates_are_atomic(self):
        original=self.path.read_bytes()
        cases=[({'source':'/my-red-star/04_objects/missing.png'},422),
               ({'source':'/my-red-star/../outside.png'},400),
               ({'gaze':{'target':'unknown'}},422),
               ({'contacts':[{'part':'hand','target':'unknown','targetPart':'arm','type':'touching'}]},422),
               ({'description':'\x01'},422),({'description':'   '},400),
               ({'box':{'width':-1}},400),({'box':{'width':1}},422),({'invented':True},400)]
        for edit,status in cases:
            response=self.patch_object('eli',edit)
            self.assertEqual(response.status_code,status,response.text)
            self.assertEqual(self.path.read_bytes(),original)
        self.assertFalse((self.root/'cache/orchestrator/object-edits').exists())
        self.factory.assert_not_called();self.runner.assert_not_called()

    def test_busy_missing_and_concurrent_edit_keep_files(self):
        before=self.path.read_bytes()
        body={'description':'New'}
        with planning.locked(self.root):
            self.assertEqual(self.patch_object('bed',body).status_code,409)
        self.assertEqual(self.path.read_bytes(),before)
        for url in ('/page/1/window/2/object/bed','/page/999/window/1/object/bed'):
            self.assertEqual(self.client.patch(url,json=body).status_code,404)
        atomic=planning.atomic
        concurrent=before.replace(b'PRIVATE FULL STORY',b'Concurrent story')
        def concurrent_write(path,data):
            atomic(path,data)
            if path.name=='proposed.xml':self.path.write_bytes(concurrent)
        with patch.object(planning,'atomic',side_effect=concurrent_write):
            response=self.patch_object('bed',body)
        self.assertEqual(response.status_code,409,response.text)
        self.assertEqual(self.path.read_bytes(),concurrent)

    def test_object_update_retains_existing_composition_and_render_state(self):
        output=self.root/'03_composition/storyboard/001/P1W1.png';output.parent.mkdir(parents=True)
        Image.new('RGBA',(100,100),'blue').save(output)
        document=xml.read(self.path)
        document.find('windows/window/generation/composition').set('status','approved')
        xml.ET.SubElement(document.find('render'),'layer',key='composition',id='P1W1-composition',window='P1W1',image='03_composition/storyboard/001/P1W1.png',x='5',y='7',disabled='true')
        self.path.write_text(xml.serialize(document))
        original=output.read_bytes()
        response=self.patch_object('bed',{'description':'Different bed'})
        self.assertEqual(response.status_code,200,response.text)
        after=xml.read(self.path)
        self.assertEqual(output.read_bytes(),original)
        self.assertEqual(after.find('render/layer').attrib,document.find('render/layer').attrib)
        self.assertEqual(after.find('windows/window/generation/composition').attrib,{'status':'approved'})
        self.assertEqual(self.client.post(self.base+'/composition',json={}).status_code,400)
        self.factory.assert_not_called();self.runner.assert_not_called()

    def test_get_state_round_trips_to_patch(self):
        before=self.snapshot()
        response=self.client.get(self.base+'/object/eli')
        self.assertEqual(response.status_code,200,response.text)
        body=response.json()
        self.assertEqual(body['description'],'Eli <script>alert(1)</script> čeká.')
        self.assertEqual(body, {'description': 'Eli <script>alert(1)</script> čeká.',
                                'reference': {'type': 'storyboard', 'name': 'reference.png'}})
        self.assertNotIn('source_available',body)
        self.assertNotIn('status',body)
        self.assertEqual(before,self.snapshot())
        response=self.patch_object('eli',body)
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['status'],'unchanged')
        body['description']='Upravený popis.'
        response=self.patch_object('eli',body)
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()['status'],'updated')
        self.assertEqual(self.client.get(self.base+'/object/eli').json()['description'],'Upravený popis.')
        self.factory.assert_not_called();self.runner.assert_not_called()

    def test_state_validates_catalog_and_scene_without_writes(self):
        before=self.snapshot()
        for suffix in ('/missing','/absent'):
            self.assertEqual(self.client.get(self.base+'/object'+suffix).status_code,404)
        self.assertEqual(self.client.get('/page/1/window/2/object/eli').status_code,404)
        self.assertEqual(self.client.get(self.base+'/object/Eli').status_code,400)
        self.assertEqual(before,self.snapshot())

    def test_disable_and_reenable_preserve_attributes_and_saved_relationships(self):
        self.path.write_text(xml.serialize(xml.read(self.path)))
        before = xml.read(self.path)
        response = self.patch_object('bed', {'disabled': True})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIs(response.json()['object']['disabled'], True)
        self.assertEqual([obj['id'] for obj in self.client.get(self.base+'/missing-objects').json()['objects']], ['missing'])
        self.assertEqual(xml.ET.tostring(xml.read(self.path).find("windows/window/scene/object[@id='eli']")),
                         xml.ET.tostring(before.find("windows/window/scene/object[@id='eli']")))
        snapshot = self.snapshot()
        self.assertEqual(self.patch_object('bed', {'disabled': True}).json()['status'], 'unchanged')
        self.assertEqual(snapshot, self.snapshot())
        self.assertEqual(self.patch_object('bed', {'disabled': False}).status_code, 200)
        self.assertEqual(xml.ET.tostring(before), xml.ET.tostring(xml.read(self.path)))
        self.assertEqual(self.patch_object('bed', {'disabled': 'true'}).status_code, 400)
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_add_uses_window_local_visible_box_and_keeps_page_and_assets(self):
        document = xml.read(self.path)
        geometry = document.find('windows/window/geometry')
        geometry.find('position').attrib.update(x='20', y='30')
        geometry.find('clip').attrib.update(x0='25', y0='40', x1='115', y1='125')
        self.path.write_text(xml.serialize(document))
        document = xml.read(self.path)
        (self.root/'04_objects/max').mkdir()
        before = self.snapshot()
        body = {'reference': self.new_reference(), 'description': 'Max u dveří.'}
        response = self.client.post(self.base+'/object/max', json=body)
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()['object']['box'], dict(x=5, y=10, width=90, height=85))
        self.assertEqual(response.json()['object']['source'], '/my-red-star/04_objects/max/storyboard/reference.png')
        self.assertNotIn('type', response.json()['object'])
        after = xml.read(self.path)
        for selector in ('story', 'render', 'windows/window/geometry', 'windows/window/camera',
                         "windows/window/scene/object[@id='eli']"):
            self.assertEqual(xml.ET.tostring(document.find(selector)), xml.ET.tostring(after.find(selector)))
        self.assertEqual(self.source.read_bytes(), before[self.source.relative_to(self.root)])
        current = self.path.read_bytes()
        self.assertEqual(self.client.post(self.base+'/object/max', json=body).status_code, 409)
        self.assertEqual(self.path.read_bytes(), current)
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_add_and_remove_maintain_decomposition_and_clear_incoming_relationships(self):
        document = xml.read(self.path)
        node = document.find('windows/window')
        plan = xml.ET.SubElement(node.find('generation'), 'decomposition', canvas='composition', background='#00FF00')
        layer = xml.ET.SubElement(plan, 'layer', id='group', output='/my-red-star/04_objects/eli/storyboard/P1W1-eli.png')
        for member in ('eli', 'bed'):
            xml.ET.SubElement(layer, 'member', ref=member)
        xml.ET.SubElement(layer, 'instruction').text = 'Keep grouped contact.'
        xml.ET.SubElement(node.find("scene/object[@id='eli']"), 'gaze', target='bed')
        self.path.write_text(xml.serialize(document))
        (self.root/'04_objects/max/storyboard').mkdir(parents=True)
        collision = self.root/'04_objects/max/storyboard/P1W1-max.png'
        Image.new('RGB', (10, 10)).save(collision)
        body = {'reference': self.new_reference(), 'description': 'Max.', 'box': {'x': 25}}
        response = self.client.post(self.base+'/object/max', json=body)
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()['object']['box']['x'], 25)
        added = xml.read(self.path).find('windows/window/generation/decomposition')
        self.assertEqual(added[0].attrib, layer.attrib)
        self.assertEqual([n.get('ref') for n in added[0].findall('member')], ['eli', 'bed'])
        self.assertEqual(added[0].findtext('instruction'), 'Keep grouped contact.')
        self.assertTrue(added[1].get('output').endswith('P1W1-max-02.png'))
        self.assertEqual(added[1].find('member').get('ref'), 'max')
        response = self.client.delete(self.base+'/object/bed')
        self.assertEqual(response.status_code, 200, response.text)
        after = xml.read(self.path)
        self.assertIsNone(after.find("windows/window/scene/object[@id='bed']"))
        eli = after.find("windows/window/scene/object[@id='eli']")
        self.assertIsNone(eli.find('gaze'))
        self.assertEqual(eli.findall('contacts/contact'), [])
        self.assertEqual([n.get('ref') for n in after.findall('windows/window/generation/decomposition/layer/member')], ['eli', 'max'])
        self.assertEqual(self.client.delete(self.base+'/object/max').status_code, 200)
        self.assertEqual(len(xml.read(self.path).findall('windows/window/generation/decomposition/layer')), 1)
        self.assertTrue(collision.is_file())
        self.assertTrue((self.root/'04_objects/max').is_dir())
        self.assertEqual(self.client.delete(self.base+'/object/max').status_code, 404)
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_add_remove_fail_atomically_for_invalid_inputs_and_busy_scene(self):
        (self.root/'04_objects/max').mkdir()
        body = {'description': 'Max.', 'reference': self.new_reference()}
        before = self.path.read_bytes()
        for payload, status in [({}, 400), ({**body, 'reference': None}, 400),
                                ({**body, 'reference': {'type': 'storyboard', 'name': 'missing.png'}}, 422),
                                ({**body, 'reference': {'type': '../eli', 'name': 'reference.png'}}, 400),
                                ({**body, 'reference': {'type': 'storyboard', 'name': '../reference.png'}}, 400),
                                ({**body, 'gaze': {'target': 'absent'}}, 422),
                                ({**body, 'description': '\x01'}, 422),
                                ({**body, 'source': '/my-red-star/04_objects/eli/storyboard/reference.png'}, 400),
                                ({**body, 'id': 'max'}, 400)]:
            response = self.client.post(self.base+'/object/max', json=payload)
            self.assertEqual(response.status_code, status, response.text)
            self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.client.post(self.base+'/object/unknown', json=body).status_code, 404)
        self.assertEqual(self.client.request('DELETE', self.base+'/object/eli', json={'description': 'oops'}).status_code, 400)
        self.assertEqual(self.client.request('DELETE', self.base+'/object/eli', json={}).status_code, 400)
        with planning.locked(self.root):
            self.assertEqual(self.client.post(self.base+'/object/max', json=body).status_code, 409)
            self.assertEqual(self.client.delete(self.base+'/object/eli').status_code, 409)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse((self.root/'cache/orchestrator/object-edits').exists())

    def test_old_crud_methods_and_suffixes_are_not_supported(self):
        before = self.snapshot()
        for suffix in ('add', 'remove', 'update'):
            self.assertEqual(self.client.post(self.base+'/object/eli/'+suffix, json={}).status_code, 404)
        self.assertEqual(self.client.post(self.base+'/object/eli', json={}).status_code, 400)
        self.assertEqual(before, self.snapshot())

    def new_reference(self):
        path = self.root/'04_objects/max/storyboard/reference.png'
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', (20, 20), 'blue').save(path)
        return {'type': 'storyboard', 'name': path.name}

    def test_create_rejects_unreadable_and_escaped_reference_without_writes(self):
        reference = self.new_reference()
        path = self.root/'04_objects/max/storyboard/reference.png'
        body = {'description': 'Max.', 'reference': reference}
        before = self.path.read_bytes()
        path.write_text('not a PNG')
        self.assertEqual(self.client.post(self.base+'/object/max', json=body).status_code, 422)
        path.unlink()
        path.symlink_to(self.source)
        self.assertEqual(self.client.post(self.base+'/object/max', json=body).status_code, 422)
        self.assertEqual(before, self.path.read_bytes())
        self.assertFalse((self.root/'cache/orchestrator/object-edits').exists())

    def test_old_preview_and_invalid_object_routes_are_absent(self):
        before = self.snapshot()
        for path in ('/objects/eli', '/object'):
            for method in ('GET', 'POST', 'PATCH', 'DELETE'):
                kwargs = {'json': {}} if method in ('POST', 'PATCH') else {}
                response = self.client.request(method, self.base+path, **kwargs)
                self.assertEqual(response.status_code, 404, (method, path, response.text))
        self.assertEqual(before, self.snapshot())

    def test_add_description_only_then_attach_reference_preserves_xml_geometry(self):
        (self.root/'04_objects/max').mkdir()
        response = self.client.post(self.base+'/object/max', json={'description': 'Max u dveří.'})
        self.assertEqual(response.status_code, 201, response.text)
        obj = response.json()['object']
        self.assertNotIn('source', obj)
        self.assertIn({'id': 'max', 'description': 'Max u dveří.'},
                      self.client.get(self.base+'/missing-objects').json()['objects'])
        before = self.path.read_bytes()
        repeat = self.client.post(self.base+'/object/max', json={'description': 'Other description.'})
        self.assertEqual(repeat.status_code, 409, repeat.text)
        self.assertEqual(self.path.read_bytes(), before)
        response = self.client.post(self.base+'/object/max', json={
            'description': 'Max u dveří.', 'reference': self.new_reference()})
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()['object']['box'], obj['box'])
        self.assertTrue(response.json()['object']['source_available'])
        self.assertEqual(self.client.post(self.base+'/object/unknown',
                         json={'description': 'Unknown.'}).status_code, 404)


    def test_patch_and_delete_uncatalogued_xml_object_keep_case_and_cleanup_relations(self):
        (self.root/'04_objects/bed').rmdir()
        self.path.write_text(PAGE.replace('id="bed"', 'id="Bed"').replace('target="bed"', 'target="Bed"'))
        document = xml.read(self.path)
        plan = xml.ET.SubElement(document.find('windows/window/generation'), 'decomposition',
                                canvas='composition', background='#00FF00')
        layer = xml.ET.SubElement(plan, 'layer', id='p1w1-bed',
                                 output='/my-red-star/04_objects/bed/storyboard/P1W1-bed.png')
        xml.ET.SubElement(layer, 'member', ref='Bed')
        xml.ET.SubElement(layer, 'instruction').text = 'Extract bed.'
        self.path.write_text(xml.serialize(document))
        self.assertFalse((self.root/'04_objects/Bed').exists())
        before = self.path.read_bytes()
        for method in ('patch', 'delete'):
            for url in (self.base+'/object/bed', '/page/1/window/2/object/Bed'):
                kwargs = {'json': {'disabled': True}} if method == 'patch' else {}
                response = getattr(self.client, method)(url, **kwargs)
                self.assertEqual(response.status_code, 404, response.text)
        self.assertEqual(before, self.path.read_bytes())
        response = self.patch_object('Bed', {'id': 'Bed', 'description': 'Nová postel.', 'disabled': True})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['object']['description'], 'Nová postel.')
        self.assertTrue(response.json()['object']['disabled'])
        self.assertEqual(self.patch_object('Bed', {'disabled': False}).status_code, 200)
        before = self.path.read_bytes()
        self.assertEqual(self.patch_object('Bed', {'source': '/my-red-star/04_objects/missing.png'}).status_code, 422)
        self.assertEqual(before, self.path.read_bytes())
        response = self.client.delete(self.base+'/object/Bed')
        self.assertEqual(response.status_code, 200, response.text)
        document = xml.read(self.path)
        self.assertIsNone(document.find("windows/window/scene/object[@id='Bed']"))
        self.assertEqual(document.findall('windows/window/scene/object/contacts/contact'), [])
        self.assertEqual(document.findall('windows/window/generation/decomposition/layer'), [])
        self.assertEqual(document.findtext('story'), 'PRIVATE FULL STORY')
        self.assertTrue(self.source.is_file())
        self.assertFalse((self.root/'04_objects/Bed').exists())
        self.assertEqual(self.client.delete(self.base+'/object/Bed').status_code, 404)
        self.assertEqual(self.client.post(self.base+'/object/missing', json={'description': 'Missing.'}).status_code, 404)
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_get_compact_body_can_create_then_update_without_geometry_loss(self):
        body = self.client.get(self.base+'/object/eli').json()
        self.assertEqual(set(body), {'description', 'reference'})
        self.assertEqual(self.client.post(self.base+'/object/eli', json=body).status_code, 409)
        self.assertEqual(self.client.delete(self.base+'/object/eli').status_code, 200)
        response = self.client.post(self.base+'/object/eli', json=body)
        self.assertEqual(response.status_code, 201, response.text)
        before = response.json()['object']['box']
        image = self.root/'04_objects/eli/watercolor/new.png'
        image.parent.mkdir(); Image.new('RGB', (10, 10), 'blue').save(image)
        body['reference'] = {'type': 'watercolor', 'name': 'new.png'}
        body['description'] = 'New description.'
        response = self.patch_object('eli', body)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['object']['box'], before)
        self.assertEqual(self.client.get(self.base+'/object/eli').json(), body)
        before = self.path.read_bytes()
        for invalid in ({'reference': {'type': 'watercolor', 'name': 'missing.png'}},
                        {'reference': body['reference'], 'source': None}):
            self.assertEqual(self.patch_object('eli', invalid).status_code, 422)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.client.get(self.base+'/object/bed').json(), {'description': 'Postel.'})
        self.assertEqual(self.patch_object('eli', {'source': '/my-red-star/04_objects/eli/storyboard/reference.png'}).status_code, 200)
        self.path.write_text(self.path.read_text().replace('/eli/storyboard/reference.png', '/eli/reference.png'))
        self.assertEqual(self.client.get(self.base+'/object/eli').status_code, 422)
