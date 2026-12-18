"""Local source switching restores actual layers, never calls image generation."""
import io
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image
from starlette.testclient import TestClient
from render import xml
from orchestrator.composition import render_preview
from orchestrator.service import PlanningService
from server.app import create_app
from server.tests.test_window_views import PAGE


class WindowRenderTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path = self.root/'02_pages/page1.xml'; self.path.parent.mkdir()
        self.object = '04_objects/eli/storyboard/reference.png'
        self.alternative = '04_objects/eli/watercolor/other.png'
        self.composition = '03_composition/storyboard/001/P1W1.png'
        self.second = '03_composition/watercolor/001/P1W1.png'
        self.frame = '04_objects/frames/storyboard/frame.png'
        for source, size, color in ((self.object, (20,20), 'red'), (self.alternative, (20,20), 'cyan'),
                                    (self.composition, (100,100), 'blue'), (self.second, (200,200), 'yellow')):
            target = self.root/source; target.parent.mkdir(parents=True, exist_ok=True)
            Image.new('RGBA', size, color).save(target)
        frame = self.root/self.frame; frame.parent.mkdir(parents=True)
        border = Image.new('RGBA', (100,100)); border.putpixel((0,0), (0,0,0,255)); border.save(frame)
        self.path.write_text(PAGE.replace('<render/>', f'''<render>
<layer key="object" id="object" window="P1W1" image="{self.object}" x="10" y="10"/>
<layer key="alternative" id="alternative" window="P1W1" image="{self.alternative}" x="10" y="10" disabled="true"/>
<layer key="composition" id="composition" window="P1W1" image="{self.composition}" disabled="true"/>
<layer key="frame" id="frame" window="P1W1" image="{self.frame}"/>
<layer key="rule" id="rule" window="P1W1" x="0" y="95"><rule width="100" thickness="2" fill="#000000"/></layer>
<layer key="other-window" id="other-window" window="P1W2" image="{self.object}" x="75" y="75"/>
</render>''').replace('</windows>', '<window id="P1W2" version="1"><geometry type="rectangle"><position x="75" y="75"/><size width="20" height="20"/><clip x0="75" y0="75" x1="95" y1="95"/></geometry></window></windows>'))
        self.factory = Mock(side_effect=AssertionError('Local selection must not call OpenAI'))
        self.runner = Mock(side_effect=AssertionError('Local selection must not generate'))
        self.client = self.enterContext(TestClient(create_app(self.root, {},
            service=PlanningService(self.root, {}, self.factory, self.runner)), base_url='http://127.0.0.1:8770'))
        self.url = '/page/1/window/1/render-source'

    def state(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def body(self, mode='composition', image=None):
        return {'revision': self.state()['revision'], 'mode': mode,
                **({'image': image or self.composition} if mode == 'composition' else {})}

    def save(self, mode='composition', image=None):
        response = self.client.patch(self.url, json=self.body(mode, image))
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def pixels(self, data):
        with Image.open(io.BytesIO(data)) as image:
            return image.size, image.convert('RGBA').tobytes()

    def test_state_is_inferred_from_real_layers_and_reads_no_generation(self):
        before = self.path.read_bytes()
        state = self.state()
        self.assertEqual(state['mode'], 'layers')
        self.assertTrue(state['layers_available'])
        self.assertEqual({c['image'] for c in state['compositions']}, {self.composition, self.second})
        self.assertEqual(before, self.path.read_bytes())
        self.assertFalse((self.root/'06_print').exists())
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_preview_is_actual_page_render_and_never_saves_xml_print_or_return_state(self):
        before = self.path.read_bytes()
        output = self.root/'06_print/page1.png'; output.parent.mkdir(); output.write_bytes(b'old proof')
        response = self.client.post(self.url+'/preview', json=self.body())
        self.assertEqual(response.status_code, 200, response.text[:200] if response.status_code != 200 else '')
        with Image.open(io.BytesIO(response.content)) as image:
            self.assertEqual(image.getpixel((15,15))[:3], (0,0,255))
            self.assertEqual(image.getpixel((0,0))[:3], (0,0,0))
            self.assertEqual(image.getpixel((80,80))[:3], (255,0,0))
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(output.read_bytes(), b'old proof')
        self.assertNotIn(b'layersDisabled', before)
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_round_trip_multiple_compositions_restores_pixels_and_disabled_alternatives(self):
        before = xml.read(self.path)
        baseline = render_preview(self.root, self.path, self.path.read_bytes())
        self.save(); self.save(image=self.second)
        self.assertEqual(self.state()['mode'], 'composition')
        self.assertTrue(self.state()['layers_available'])
        self.save('layers')
        after = xml.read(self.path)
        self.assertEqual(after.find('windows/window').get('renderMode'), 'layers')
        self.assertEqual(after.find("render/layer[@key='object']").get('disabled'), 'false')
        self.assertEqual(after.find("render/layer[@key='alternative']").get('disabled'), 'true')
        for key in ('object', 'alternative', 'composition', 'frame', 'rule', 'other-window'):
            old = before.find(f"render/layer[@key='{key}']")
            new = after.find(f"render/layer[@key='{key}']")
            self.assertEqual({k:v for k,v in old.attrib.items() if k != 'disabled'},
                             {k:v for k,v in new.attrib.items() if k not in ('disabled','layersDisabled')})
        self.assertEqual(self.pixels(baseline), self.pixels((self.root/'06_print/page1.png').read_bytes()))
        self.assertEqual(self.state()['mode'], 'layers')
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_existing_composition_save_also_remembers_layers(self):
        payload = self.body(); payload.pop('mode')
        response = self.client.patch('/page/1/window/1/composition', json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        self.save('layers')
        self.assertEqual(xml.read(self.path).find("render/layer[@key='object']").get('disabled'), 'false')

    def test_auxiliary_rule_in_layers_stack_never_covers_complete_composition(self):
        doc = xml.read(self.path)
        helper = xml.ET.Element('layer', key='helper', id='helper', window='P1W1', x='40', y='40', layersDisabled='false')
        xml.ET.SubElement(helper, 'rule', width='20', thickness='20', fill='#FFFFFF')
        doc.find('render').append(helper)
        self.path.write_text(xml.serialize(doc))
        baseline = render_preview(self.root, self.path, self.path.read_bytes())
        self.save()
        with Image.open(self.root/'06_print/page1.png') as composed:
            self.assertEqual(composed.getpixel((45,45))[:3], (0,0,255))
            self.assertEqual(composed.getpixel((5,95))[:3], (0,0,0))
        self.save('layers')
        self.assertEqual(self.pixels(baseline), self.pixels((self.root/'06_print/page1.png').read_bytes()))

    def test_empty_layers_can_be_selected_before_adding_first_object(self):
        doc = xml.read(self.path)
        doc.find("render/layer[@key='object']").set('disabled', 'true')
        doc.find("render/layer[@key='composition']").set('disabled', 'false')
        self.path.write_text(xml.serialize(doc))
        state = self.state()
        self.assertEqual(state['mode'], 'composition'); self.assertFalse(state['layers_available'])
        self.assertEqual(self.client.patch(self.url, json=self.body('layers')).status_code, 200)
        response = self.client.patch('/page/1/window/1/layers', json={
            'revision': self.state()['revision'], 'changes': [{'key':'object','disabled':False}, {'key':'composition','disabled':True}]})
        self.assertEqual(response.status_code, 200, response.text)
        self.save(); self.save('layers')
        self.assertEqual(self.state()['mode'], 'layers')

    def test_stale_preview_and_save_leave_xml_and_print_unchanged(self):
        payload = self.body()
        self.save()
        before = self.path.read_bytes(); output = (self.root/'06_print/page1.png').read_bytes()
        for suffix, method in (('/preview', self.client.post), ('', self.client.patch)):
            self.assertEqual(method(self.url+suffix, json=payload).status_code, 409)
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(output, (self.root/'06_print/page1.png').read_bytes())

    def test_top_tabs_can_save_each_source_without_an_image_picker(self):
        baseline = render_preview(self.root, self.path, self.path.read_bytes())
        for selected in ('composition','layers','composition','layers'):
            response = self.client.patch(self.url,json={'revision':self.state()['revision'],'mode':selected})
            self.assertEqual(response.status_code,200,response.text)
            self.assertEqual(xml.read(self.path).find('windows/window').get('renderMode'),selected)
            self.assertEqual(self.state()['mode'],selected)
        self.assertEqual(self.pixels(baseline),self.pixels((self.root/'06_print/page1.png').read_bytes()))
        self.factory.assert_not_called(); self.runner.assert_not_called()

    def test_deleted_planned_composition_opens_empty_without_choosing_another_style(self):
        (self.root/self.composition).unlink()
        self.assertIsNone(self.state()['image'])
        response=self.client.patch(self.url,json={'revision':self.state()['revision'],'mode':'composition'})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(self.state()['mode'],'composition')
        self.assertIsNone(self.state()['image'])
        self.assertTrue((self.root/self.second).is_file())
        self.assertFalse(any(item['active'] for item in self.state()['compositions']))
        description=xml.read(self.path).find("render/layer[@description='true']")
        self.assertIsNotNone(description)
        self.assertEqual(description.get('disabled'),'false')
        # The fallback is Composition-only, not a new visible Layers member.
        self.save('layers')
        self.assertEqual(xml.read(self.path).find("render/layer[@description='true']").get('disabled'),'true')
        self.factory.assert_not_called();self.runner.assert_not_called()

    def test_dpi_rejection_keeps_xml_and_existing_print_but_allows_draft(self):
        doc = xml.read(self.path)
        doc.find("render/layer[@key='composition']").set('scale', '2')
        self.path.write_text(xml.serialize(doc))
        output = self.root/'06_print/page1.png'; output.parent.mkdir(); output.write_bytes(b'old print')
        before = self.path.read_bytes(); payload = self.body()
        self.assertEqual(self.client.post(self.url+'/preview', json=payload).status_code, 200)
        response = self.client.patch(self.url, json=payload)
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(self.path.read_bytes(), before); self.assertEqual(output.read_bytes(), b'old print')

    def test_failed_print_publication_rolls_back_selection_and_memory(self):
        doc = xml.read(self.path)
        doc.find("render/layer[@key='object']").set('scale', '2')
        self.path.write_text(xml.serialize(doc))
        before = self.path.read_bytes()
        with patch('orchestrator.window_render.atomic_bytes', side_effect=OSError('disk full')):
            response = self.client.patch(self.url, json=self.body())
        self.assertEqual(response.status_code, 500)
        self.assertEqual(self.path.read_bytes(), before)

    def test_rejects_foreign_images_invalid_modes_and_malformed_xml_attributes(self):
        before = self.path.read_bytes()
        for updates in ({'image':self.object}, {'image':'../outside.png'}, {'mode':'unknown'}, {'mode':'layers','image':self.composition}):
            response = self.client.patch(self.url, json={**self.body(), **updates})
            self.assertIn(response.status_code, (400,422), response.text)
            self.assertEqual(self.path.read_bytes(), before)
        for fragment in ('renderMode="invalid"',):
            self.path.write_bytes(before.replace(b'version="1"', ('version="1" '+fragment).encode(), 1))
            self.assertEqual(self.client.get(self.url).status_code, 422)
        self.path.write_bytes(before.replace(b'key="object"', b'key="object" layersDisabled="yes"'))
        self.assertEqual(self.client.post(self.url+'/preview', json={'revision':hashlib.sha256(self.path.read_bytes()).hexdigest(),
                              'mode':'layers'}).status_code, 422)

    def test_real_crop_and_webp_size_are_bounded(self):
        doc = xml.read(self.path)
        geometry = doc.find('windows/window/geometry')
        geometry.find('clip').attrib.update(x0='10', y0='10', x1='60', y1='90')
        self.path.write_text(xml.serialize(doc))
        response = self.client.post(self.url+'/preview?format=webp&max_size=64', json=self.body('layers'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['content-type'], 'image/webp')
        with Image.open(io.BytesIO(response.content)) as image:
            self.assertEqual(image.size, (40,64))

    def test_workspace_has_parent_chooser_and_last_used_mode_stays_in_xml(self):
        for mode in ('layers', 'composition'):
            html = self.client.get('/mac/page/1/window/1/'+mode).text
            self.assertIn('data-workspace-loading', html)
            self.assertIn('aria-busy="true" inert', html)
            self.assertIn('data-ready-parts="' + ('layers' if mode == 'layers' else 'composition') + '"', html)
            if mode == 'layers':
                self.assertIn('data-source-url=', html)
            else:
                self.assertIn('data-components-url=',html)
                self.assertNotIn('data-render-open',html)
            self.assertNotIn('data-render-open', html)
            self.assertNotIn('data-render-mode', html)
            self.assertNotIn('data-component-view', html)
            self.assertNotIn('data-source-mode=', html)
            self.assertIn('data-workspace-chooser href="/mac/page/1/window/1"', html)
        html = self.client.get('/mac/page/1').text
        self.assertIn('href="/mac/page/1/window/1"', html)
        before = self.path.read_bytes()
        chooser = self.client.get('/mac/page/1/window/1').text
        self.assertIn('data-source-mode="layers" href="/mac/page/1/window/1/storyboard"', chooser)
        self.assertEqual(self.path.read_bytes(), before)
        self.save()
        self.assertIn('href="/mac/page/1/window/1"', self.client.get('/mac/page/1').text)
        chooser = self.client.get('/mac/page/1/window/1').text
        self.assertIn('<strong>Composition</strong><small>Naposledy použito</small>', chooser)
        script = self.client.get('/assets/window-render.js')
        self.assertEqual(script.status_code, 200)
        self.factory.assert_not_called(); self.runner.assert_not_called()


if __name__ == '__main__':
    unittest.main()
