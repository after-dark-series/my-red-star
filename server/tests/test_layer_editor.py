"""XML layer edits: actual pixels, confinement, revisions and print guard."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from PIL import Image
from starlette.testclient import TestClient
from render import xml
from server.app import create_app
from orchestrator.service import PlanningService
from server.tests.test_window_views import PAGE


class LayerEditorTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/'02_pages/page1.xml'; self.path.parent.mkdir()
        self.source = '04_objects/eli/storyboard/reference.png'
        self.other = '04_objects/eli/watercolor/other.png'
        for path, color in ((self.source, 'red'), (self.other, 'blue'), ('04_objects/bed/storyboard/bed.png', 'green')):
            target = self.root/path; target.parent.mkdir(parents=True, exist_ok=True)
            Image.new('RGBA', (20, 20), color).save(target)
        self.path.write_text(PAGE.replace('<render/>', f'<render><layer key="eli" id="eli" window="P1W1" image="{self.source}" x="0" y="0" anchor="top_left"/><layer key="other" id="other" image="{self.source}" x="70" y="70" anchor="top_left"/></render>'))
        self.factory = Mock(side_effect=AssertionError('No image generation'))
        self.client = self.enterContext(TestClient(create_app(self.root, {}, service=PlanningService(self.root, {}, self.factory)), base_url='http://127.0.0.1:8770'))
        self.url = '/page/1/window/1/layers'

    def body(self, **changes):
        return {'revision': self.client.get(self.url).json()['revision'], 'changes': [{'key':'eli', **changes}]}

    def test_group_labels_are_read_only_metadata_preserved_by_member_edits(self):
        from copy import deepcopy
        from orchestrator.composition import render_preview
        from render.lazura_source import layers_hash
        doc = xml.read(self.path); layer = doc.find('render/layer')
        second = deepcopy(layer); second.set('key', 'door'); second.set('id', 'door')
        xml.ET.SubElement(layer, 'clip', x0='0', y0='0', x1='10', y1='20')
        xml.ET.SubElement(second, 'clip', x0='10', y0='0', x1='20', y1='20')
        doc.find('render').insert(1, second)
        before = xml.serialize(doc).encode()
        fingerprint = layers_hash(self.root, doc, 'P1W1')
        pixels = render_preview(self.root, self.path, before)
        for node, label in ((layer, 'Okno'), (second, 'Dveře')):
            node.set('group', 'Pozadí'); node.set('label', label)
        grouped = xml.serialize(doc).encode(); self.path.write_bytes(grouped)
        self.assertEqual(layers_hash(self.root, doc, 'P1W1'), fingerprint)
        with Image.open(io.BytesIO(pixels)) as a, Image.open(io.BytesIO(render_preview(self.root, self.path, grouped))) as b:
            self.assertEqual(a.tobytes(), b.tobytes())
        state = self.client.get(self.url).json()
        self.assertEqual([(n['key'], n['name'], n['group']) for n in state['layers']],
                         [('eli', 'Okno', 'Pozadí'), ('door', 'Dveře', 'Pozadí')])
        self.assertEqual(self.path.read_bytes(), grouped)
        response = self.client.patch(self.url, json={'revision':state['revision'], 'changes':[{'key':'door', 'brightness':.2}]})
        self.assertEqual(response.status_code, 200, response.text)
        current = xml.read(self.path)
        self.assertEqual(current.find("render/layer[@key='door']").get('label'), 'Dveře')
        self.assertEqual(current.find("render/layer[@key='eli']").attrib, layer.attrib)
        self.assertEqual(current.find("render/layer[@key='door']").get('group'), 'Pozadí')
        self.factory.assert_not_called()

    def test_brightness_preview_save_reset_and_revisions_keep_png_and_other_instance(self):
        source = self.root/self.source; source_before = source.read_bytes()
        before = self.path.read_bytes()
        self.assertEqual(self.client.get(self.url).json()['layers'][0]['brightness'], 0)
        body = self.body(brightness=.5)
        preview = self.client.post(self.url+'/preview', json=body)
        self.assertEqual(preview.status_code, 200)
        with Image.open(io.BytesIO(preview.content)) as image:
            self.assertEqual(image.getpixel((5,5))[:3], (255,128,128))
            self.assertEqual(image.getpixel((75,75))[:3], (255,0,0))
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse((self.root/'06_print/page1.png').exists())
        result = self.client.patch(self.url, json=body)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(self.client.get(self.url).json()['layers'][0]['brightness'], .5)
        with Image.open(self.root/'06_print/page1.png') as image:
            self.assertEqual(image.getpixel((5,5))[:3], (255,128,128))
        self.assertEqual(self.client.patch(self.url, json=body).status_code, 409)
        self.assertEqual(self.client.patch(self.url, json=self.body(brightness=0)).status_code, 200)
        self.assertIsNone(xml.read(self.path).find('render/layer').get('brightness'))
        self.assertEqual(source.read_bytes(), source_before)
        self.factory.assert_not_called()

    def test_brightness_validation_and_non_artwork_layers(self):
        for value in (-1.01, 1.01, True, '0.2', None):
            with self.subTest(value=value):
                before = self.path.read_bytes()
                response = self.client.patch(self.url, json=self.body(brightness=value))
                self.assertIn(response.status_code, (400,422), response.text)
                self.assertEqual(self.path.read_bytes(), before)
        doc = xml.read(self.path)
        rule = xml.ET.SubElement(doc.find('render'), 'layer', key='rule', id='rule', window='P1W1', y='40')
        xml.ET.SubElement(rule, 'rule', width='20', thickness='4', fill='#000000')
        self.path.write_text(xml.serialize(doc))
        body = self.body(); body['changes'] = [{'key':'rule','brightness':.5}]
        response = self.client.patch(self.url, json=body)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(xml.read(self.path).find("render/layer[@key='rule']").get('brightness'), '0.5')

    def test_carousel_thumbnails_follow_window_membership_and_allowed_variants(self):
        doc = xml.read(self.path)
        import xml.etree.ElementTree as ET
        render = doc.find('render')
        ET.SubElement(render, 'layer', key='frame', id='frame', window='P1W1', image='04_objects/frames/storyboard/frame.png')
        ET.SubElement(render, 'layer', key='description', id='description', window='P1W1', image=self.source, description='true')
        self.path.write_text(xml.serialize(doc))
        before = self.path.read_bytes()
        state = self.client.get(self.url).json()
        self.assertEqual([l['key'] for l in state['layers'] if l['artwork']], ['eli'])
        for source, color in ((self.source, (255, 0, 0)), (self.other, (0, 0, 255))):
            result = self.client.get(self.url+'/image', params={'key':'eli', 'image':source})
            self.assertEqual(result.status_code, 200, result.text if result.status_code != 200 else '')
            with Image.open(io.BytesIO(result.content)) as image:
                self.assertEqual(image.getpixel((0, 0)), (*color, 255))
                self.assertLessEqual(max(image.size), 480)
        for key in ('other', 'missing', 'frame', 'description'):
            self.assertEqual(self.client.get(self.url+'/image', params={'key':key}).status_code, 404)
        for source in ('../outside.png', '04_objects/bed/storyboard/bed.png'):
            self.assertIn(self.client.get(self.url+'/image', params={'key':'eli', 'image':source}).status_code, (400, 422))
        self.assertEqual(before, self.path.read_bytes())
        self.assertFalse((self.root/'06_print').exists())
        self.factory.assert_not_called()

    def test_thumbnail_trims_only_transparency_without_modifying_source_or_xml(self):
        source = self.root/self.source
        original = Image.new('RGBA', (1000, 800))
        original.paste((255, 255, 255, 255), (300, 100, 700, 700))
        original.putpixel((500, 400), (0, 0, 0, 255))
        original.save(source)
        before, page = source.read_bytes(), self.path.read_bytes()
        response = self.client.get(self.url+'/image', params={'key': 'eli'})
        self.assertEqual(response.status_code, 200)
        with Image.open(io.BytesIO(response.content)) as thumbnail:
            self.assertEqual(thumbnail.size, (320, 480))
            self.assertEqual(thumbnail.getpixel((0, 0)), (255, 255, 255, 255))
        self.assertEqual(source.read_bytes(), before)
        self.assertEqual(self.path.read_bytes(), page)

    def test_choices_and_preview_are_read_only_and_render_actual_change(self):
        state = self.client.get(self.url).json()
        self.assertEqual([l['key'] for l in state['layers']], ['eli'])
        self.assertEqual({c['image'] for c in state['layers'][0]['choices']}, {self.source, self.other})
        before = self.path.read_bytes()
        response = self.client.post(self.url+'/preview', json=self.body(image=self.other, x=30))
        self.assertEqual(response.status_code, 200, response.text[:200] if response.status_code != 200 else '')
        with Image.open(io.BytesIO(response.content)) as image:
            self.assertEqual(image.getpixel((35, 5))[:3], (0,0,255))
            self.assertNotEqual(image.getpixel((5, 5))[:3], (255,0,0))
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse((self.root/'06_print/page1.png').exists())
        self.factory.assert_not_called()

    def test_save_preserves_scene_order_other_instances_and_rejects_stale_revision(self):
        body = self.body(image=self.other, x=30, y=15)
        before = xml.read(self.path)
        response = self.client.patch(self.url, json=body)
        self.assertEqual(response.status_code, 200, response.text)
        after = xml.read(self.path)
        from render.edit import signature
        for tag in ('story', 'windows'):
            self.assertEqual(signature(before.find(tag)), signature(after.find(tag)))
        self.assertEqual(signature(before.find("render/layer[@key='other']")), signature(after.find("render/layer[@key='other']")))
        self.assertEqual([l.get('key') for l in after.findall('render/layer')], ['eli','other'])
        self.assertEqual(after.find('render/layer').get('image'), self.other)
        with Image.open(self.root/'06_print/page1.png') as image:
            self.assertEqual(image.getpixel((35,20))[:3], (0,0,255))
        saved = self.path.read_bytes()
        self.assertEqual(self.client.patch(self.url, json=body).status_code, 409)
        self.assertEqual(saved, self.path.read_bytes())

    def test_visibility_preview_changes_pixels_but_reload_keeps_saved_visibility(self):
        before = self.path.read_bytes()
        output = self.root/'06_print/page1.png'
        output.parent.mkdir()
        output.write_bytes(b'unchanged print')
        visible = self.client.post(self.url+'/preview', json=self.body(disabled=False))
        hidden = self.client.post(self.url+'/preview', json=self.body(disabled=True))
        self.assertEqual(visible.status_code, 200)
        self.assertEqual(hidden.status_code, 200)
        with Image.open(io.BytesIO(visible.content)) as shown, Image.open(io.BytesIO(hidden.content)) as omitted:
            self.assertEqual(shown.getpixel((5, 5))[:3], (255, 0, 0))
            self.assertEqual(omitted.getpixel((5, 5))[:3], (255, 255, 255))
            self.assertEqual(shown.getpixel((75, 75)), omitted.getpixel((75, 75)))
        self.assertFalse(self.client.get(self.url).json()['layers'][0]['disabled'])
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(output.read_bytes(), b'unchanged print')

    def test_preview_resizes_before_encoding_without_changing_rendered_pixels(self):
        doc = xml.read(self.path)
        doc.set('width', '2000')
        self.path.write_text(xml.serialize(doc))
        from orchestrator.composition import render_preview
        original = render_preview(self.root, self.path, self.path.read_bytes())
        preview = self.client.post(self.url+'/preview', json=self.body(disabled=False))
        self.assertEqual(preview.status_code, 200)
        with Image.open(io.BytesIO(original)) as full, Image.open(io.BytesIO(preview.content)) as small:
            self.assertEqual(full.width, 2000)
            full.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
            self.assertEqual(small.size, full.size)
            self.assertEqual(small.tobytes(), full.tobytes())

    def test_window_preview_is_exact_page_crop_including_unrelated_overlaps(self):
        doc = xml.read(self.path)
        geometry = doc.find('windows/window/geometry')
        geometry.find('position').attrib.update(x='10.25', y='20.5')
        geometry.find('size').attrib.update(width='80', height='60')
        geometry.find('clip').attrib.update(x0='10.25', y0='20.5', x1='90.25', y1='80.5')
        self.path.write_text(xml.serialize(doc))
        before = self.path.read_bytes()
        body = self.body(x=15, y=25)
        full = self.client.post(self.url+'/preview', json=body)
        cropped = self.client.post(self.url+'/preview?crop=window&max_size=64', json=body)
        self.assertEqual(full.status_code, 200)
        self.assertEqual(cropped.status_code, 200, cropped.text if cropped.status_code != 200 else '')
        with Image.open(io.BytesIO(full.content)) as page, Image.open(io.BytesIO(cropped.content)) as window:
            expected = page.crop((10, 20, 91, 81))
            self.assertEqual(expected.getpixel((65, 55))[:3], (255, 0, 0))
            expected.thumbnail((64, 64), Image.Resampling.LANCZOS)
            self.assertEqual(window.size, expected.size)
            self.assertEqual(window.tobytes(), expected.tobytes())
        self.assertEqual(before, self.path.read_bytes())
        self.assertFalse((self.root/'06_print/page1.png').exists())
        # Save remains a full-resolution page, never a viewport-sized crop.
        saved = self.client.patch(self.url, json=body)
        self.assertEqual(saved.status_code, 200, saved.text)
        with Image.open(self.root/'06_print/page1.png') as printed:
            self.assertEqual(printed.size, (100, 100))
        for query in ('crop=anything', 'max_size=0', 'max_size=1801'):
            self.assertEqual(self.client.post(self.url+'/preview?'+query, json=self.body()).status_code, 400)

    def test_quality_rejection_keeps_xml_and_print_but_draft_can_render(self):
        output = self.root/'06_print/page1.png'; output.parent.mkdir(); output.write_bytes(b'previous print')
        before = self.path.read_bytes()
        body = self.body(scale=2)
        self.assertEqual(self.client.post(self.url+'/preview', json=body).status_code, 200)
        result = self.client.patch(self.url, json=body)
        self.assertEqual(result.status_code, 422, result.text)
        self.assertEqual(result.json()['error']['code'], 'print_quality_violation')
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(output.read_bytes(), b'previous print')

    def test_scope_invalid_assets_and_external_changes_fail_without_writes(self):
        for changes in ({'image':'../outside.png'}, {'image':'04_objects/bed/storyboard/bed.png'}, {'key':'other','x':5}, {'scale':0}, {'x':True}):
            before = self.path.read_bytes()
            body = self.body(); body['changes'][0].update(changes)
            self.assertIn(self.client.patch(self.url, json=body).status_code, (400,422))
            self.assertEqual(before, self.path.read_bytes())
        body = self.body(x=10)
        self.path.write_text(self.path.read_text().replace('PRIVATE FULL STORY','NEW STORY'))
        self.assertEqual(self.client.post(self.url+'/preview', json=body).status_code, 409)

    def test_failed_print_publication_rolls_back_only_our_xml(self):
        from orchestrator.layer_editor import edit
        from orchestrator.composition import atomic_bytes
        before = self.path.read_bytes()
        def publish(path, data):
            if path.suffix == '.png':
                raise OSError('disk failure')
            atomic_bytes(path, data)
        body = self.body(x=10)
        with patch('orchestrator.layer_editor.atomic_bytes', side_effect=publish):
            with self.assertRaises(OSError):
                edit(self.root, 1, 1, body)
        self.assertEqual(self.path.read_bytes(), before)

    def test_variant_updates_native_size_without_stretching_or_changing_clip(self):
        doc = xml.read(self.path)
        import xml.etree.ElementTree as ET
        node = doc.find('render/layer')
        ET.SubElement(node, 'nativeSize', width='20', height='20')
        ET.SubElement(node, 'clip', x0='0', y0='0', x1='100', y1='100')
        self.path.write_text(xml.serialize(doc))
        Image.new('RGBA', (40, 30), 'blue').save(self.root/self.other)
        body = self.body(image=self.other)
        self.assertEqual(self.client.post(self.url+'/preview', json=body).status_code, 200)
        response = self.client.patch(self.url, json=body)
        self.assertEqual(response.status_code, 200, response.text)
        node = xml.read(self.path).find('render/layer')
        self.assertEqual(node.find('nativeSize').attrib, {'width':'40', 'height':'30'})
        self.assertIsNone(node.get('scale'))
        self.assertEqual(node.find('clip').attrib, {'x0':'0', 'y0':'0', 'x1':'100', 'y1':'100'})

    def add_front_layer(self):
        import xml.etree.ElementTree as ET
        doc = xml.read(self.path)
        ET.SubElement(doc.find('render'), 'layer', key='front', id='front', window='P1W1',
                      image=self.other, x='0', y='0', anchor='top_left')
        self.path.write_text(xml.serialize(doc))

    def test_order_preview_and_save_change_pixels_preserve_other_slots(self):
        self.add_front_layer()
        before = self.path.read_bytes()
        body = {'revision':self.body()['revision'], 'changes':[], 'order':['front','eli']}
        response = self.client.post(self.url+'/preview', json=body)
        self.assertEqual(response.status_code, 200)
        with Image.open(io.BytesIO(response.content)) as image:
            self.assertEqual(image.getpixel((5,5))[:3], (255,0,0))
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse((self.root/'06_print/page1.png').exists())
        response = self.client.patch(self.url, json=body)
        self.assertEqual(response.status_code, 200, response.text)
        after = xml.read(self.path)
        self.assertEqual([l.get('key') for l in after.findall('render/layer')], ['front','other','eli'])
        from render.edit import signature
        self.assertEqual(signature(after.find("render/layer[@key='other']")),
                         signature(xml.parse(before).find("render/layer[@key='other']")))
        with Image.open(self.root/'06_print/page1.png') as image:
            self.assertEqual(image.getpixel((5,5))[:3], (255,0,0))
        self.assertEqual(self.client.patch(self.url, json=body).status_code, 409)

    def test_order_must_be_exact_window_permutation(self):
        self.add_front_layer()
        before = self.path.read_bytes()
        for order in (['eli'], ['eli','eli'], ['other','eli'], ['front','eli','other'], [None,'eli']):
            body = {'revision':self.body()['revision'], 'changes':[], 'order':order}
            for suffix, method in (('/preview',self.client.post), ('',self.client.patch)):
                self.assertIn(method(self.url+suffix, json=body).status_code, (400,422))
                self.assertEqual(self.path.read_bytes(), before)

    def test_move_across_retired_variant_preserves_it_other_window_and_raw_history(self):
        import xml.etree.ElementTree as ET
        import re
        from render.edit import signature
        self.add_front_layer()
        doc=xml.read(self.path)
        retired=ET.Element('layer',key='retired',id='retired',window='P1W1',
                           image=self.other,disabled='true',layersDisabled='true')
        doc.find('render').insert(2,retired)
        self.path.write_text(xml.serialize(doc))
        snapshot='<snapshot source="/my-red-star/03_composition/foglar/001/P1W1-history.png" sha256="'+('a'*64)+'" unknown="true" />'
        raw=self.path.read_text().replace('</composition>',snapshot+'</composition>')
        if '<snapshot ' not in raw:raw=raw.replace('<composition />','<composition>'+snapshot+'</composition>')
        self.path.write_text(raw);before=self.path.read_bytes()
        response=self.client.get(self.url);self.assertEqual(response.status_code,200,response.text)
        state=response.json()
        retired_state=next(n for n in state['layers'] if n['key']=='retired')
        self.assertTrue(retired_state['disabled']);self.assertTrue(retired_state['layers_disabled'])
        body={'revision':state['revision'],'changes':[],'order':['front','retired','eli']}
        preview=self.client.post(self.url+'/preview',json=body)
        self.assertEqual(preview.status_code,200,preview.text if preview.status_code!=200 else '')
        self.assertEqual(before,self.path.read_bytes())
        saved=self.client.patch(self.url,json=body);self.assertEqual(saved.status_code,200,saved.text)
        after=xml.read(self.path)
        self.assertEqual([n.get('key') for n in after.findall('render/layer')],['front','other','retired','eli'])
        self.assertEqual(signature(retired),signature(after.find("render/layer[@key='retired']")))
        self.assertEqual(signature(doc.find("render/layer[@key='other']")),signature(after.find("render/layer[@key='other']")))
        pattern=rb'<snapshot\b[^>]*?(?:/>|>.*?</snapshot>)'
        self.assertTrue(re.findall(pattern,before,re.S))
        self.assertEqual(re.findall(pattern,before,re.S),re.findall(pattern,self.path.read_bytes(),re.S))
        with Image.open(self.root/'06_print/page1.png') as image:self.assertEqual(image.getpixel((5,5))[:3],(255,0,0))
        self.factory.assert_not_called()

    def test_reorder_exposing_legacy_low_resolution_is_rejected(self):
        self.add_front_layer()
        doc = xml.read(self.path)
        doc.find("render/layer[@key='eli']").set('scale','2')
        self.path.write_text(xml.serialize(doc))
        Image.new('RGBA',(40,40),'blue').save(self.root/self.other)
        before = self.path.read_bytes()
        body = {'revision':self.body()['revision'], 'changes':[], 'order':['front','eli']}
        self.assertEqual(self.client.post(self.url+'/preview',json=body).status_code, 200)
        response = self.client.patch(self.url,json=body)
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(response.json()['error']['code'],'print_quality_violation')
        self.assertEqual(self.path.read_bytes(),before)
