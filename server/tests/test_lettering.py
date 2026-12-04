"""Lettering stays a read-only overlay over the selected window's live proof."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from starlette.testclient import TestClient

from orchestrator.service import PlanningService
from orchestrator.workspace import lettering_overlay, window_lettering
from render import xml
from server.app import create_app
from server.lettering import layout, svg, wrap
from render.text import DEFAULT_FONT, font_path, load_font


TEXT = '''<labels><label placement="upper left"><text>Eli &amp; &lt;script&gt;</text></label>
<label placement="beneath the name"><text>Šest dní před zmizením.</text></label></labels>
<bubbles><bubble speaker="mehmet" placement="upper right" tail="k Mehmetovi vlevo"><text>Bude horko.</text></bubble></bubbles>'''
PAGE = f'''<page id="page1" version="2" width="1600" height="900" dpi="300">
<story format="markdown">Příběh.</story><windows><window id="P1W1" version="1">
<geometry type="rectangle"><position x="80" y="90"/><size width="1400" height="700"/>
<clip x0="80" y0="90" x1="1480" y1="790"/></geometry><description>Scéna.</description><scene/>
<generation output="/my-red-star/03_composition/storyboard/001/P1W1.png"><composition/>{TEXT}</generation>
</window></windows><render/></page>'''


class LetteringTests(unittest.TestCase):
    def test_native_typesetting_suppresses_only_its_matching_preview_copy(self):
        page = xml.ET.fromstring(PAGE)
        window = page.find('windows/window')
        items = window_lettering(window)
        layer = xml.ET.SubElement(page.find('render'), 'layer',
                                 key='dialogue', id='dialogue', window='P1W1', group='lettering')
        xml.ET.SubElement(layer, 'text').text = 'Bude\nhorko.'
        self.assertEqual(lettering_overlay(page, 'P1W1', items), items[:-1])
        self.assertEqual(window_lettering(window), items)
        layer.set('disabled', 'true')
        self.assertEqual(lettering_overlay(page, 'P1W1', items), items[:-1])
        layer.set('disabled', 'false')
        layer.set('window', 'P1W2')
        self.assertEqual(lettering_overlay(page, 'P1W1', items), items)
        layer.set('window', 'P1W1')
        layer.set('opacity', '0')
        self.assertEqual(lettering_overlay(page, 'P1W1', items), items[:-1])

    def test_typeset_balloon_and_text_stay_in_both_render_modes(self):
        from orchestrator.window_render import managed
        page = xml.ET.fromstring(PAGE)
        for key, image in [('balloon', '04_objects/bublina/foglar/P1W1-bublina.png'), ('text', None)]:
            node = xml.ET.SubElement(page.find('render'), 'layer',
                                     key=key, id=key, window='P1W1', group='lettering')
            if image:
                node.set('image', image)
            else:
                xml.ET.SubElement(node, 'text').text = 'Bude horko.'
        self.assertEqual(managed(page, 'P1W1'), [])

    def test_window_shows_native_dialogue_once_and_keeps_its_text_details(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / '02_pages/page1.xml'
            path.parent.mkdir()
            page = xml.ET.fromstring(PAGE)
            for i, item in enumerate(window_lettering(page.find('windows/window'))):
                layer = xml.ET.SubElement(page.find('render'), 'layer', key=f'text-{i}',
                                         id=f'text-{i}', window='P1W1', group='lettering')
                xml.ET.SubElement(layer, 'text').text = item['text']
            path.write_text(xml.serialize(page))
            before = path.read_bytes()
            factory = Mock(side_effect=AssertionError('Lettering must not call AI'))
            runner = Mock(side_effect=AssertionError('Lettering must not generate'))
            service = PlanningService(root, {}, factory, runner)
            with TestClient(create_app(root, {}, service=service), base_url='http://127.0.0.1:8770') as client:
                for profile in ('mac', 'iphone'):
                    response = client.get(f'/{profile}/page/1/window/1/layers')
                    self.assertEqual(response.status_code, 200, response.text)
                    self.assertNotIn('data-window-lettering=', response.text)
                    self.assertNotIn('data-lettering-toggle', response.text)
                    self.assertEqual(response.text.count('Bude horko.'), 1)
                    self.assertIn('lettering-details', response.text)
            self.assertEqual(path.read_bytes(), before)
            factory.assert_not_called()
            runner.assert_not_called()

    def test_only_live_text_is_read_in_authored_order(self):
        node = xml.ET.fromstring(PAGE).find('windows/window')
        archive = xml.ET.SubElement(node.find('generation/composition'), 'snapshot')
        archive.append(xml.ET.fromstring('<generation><labels><label><text>Starý text.</text></label></labels></generation>'))
        items = window_lettering(node)
        self.assertEqual([item['text'] for item in items], ['Eli & <script>', 'Šest dní před zmizením.', 'Bude horko.'])
        self.assertEqual(items[-1]['speaker'], 'mehmet')
        self.assertEqual(items[-1]['tail'], 'k Mehmetovi vlevo')
        node.find('generation/labels/label/text').text = 'Nový text.'
        self.assertEqual(window_lettering(node)[0]['text'], 'Nový text.')

    def test_text_fits_polygon_and_boxes_do_not_overlap(self):
        window = {'bounds': [80, 90, 1480, 790],
                  'points': [[80, 90], [1480, 90], [1480, 790], [780, 790]]}
        items = window_lettering(xml.ET.fromstring(PAGE).find('windows/window'))
        boxes = layout(items, window)
        self.assertEqual(len(boxes), len(items))
        for box in boxes:
            for x in (box['x'], box['x'] + box['width']):
                for y in (box['y'], box['y'] + box['height']):
                    self.assertGreaterEqual(x, y - 10)
                    self.assertLessEqual(x, 1480)
                    self.assertGreaterEqual(y, 90)
                    self.assertLessEqual(y, 790)
        for i, a in enumerate(boxes):
            for b in boxes[i+1:]:
                self.assertTrue(a['x'] + a['width'] <= b['x'] or b['x'] + b['width'] <= a['x']
                                or a['y'] + a['height'] <= b['y'] or b['y'] + b['height'] <= a['y'])
        self.assertGreater(boxes[1]['y'], boxes[0]['y'])
        markup = svg(items, window)
        self.assertIn('&lt;script&gt;', markup)
        self.assertNotIn('<script>', markup)

    def test_wrapping_preserves_czech_words_paragraphs_and_long_tokens(self):
        font = load_font(str(font_path(DEFAULT_FONT)), 32)
        text = 'Žluťoučký kůň říká: Bude horko.\n\n' + 'a' * 80
        lines = wrap(text, 220, font)
        self.assertEqual(''.join(''.join(lines).split()), ''.join(text.split()))
        self.assertIn('', lines)
        self.assertTrue(all(font.getlength(line) <= 220 for line in lines))

    def test_both_workspaces_show_only_selected_text_without_writes_or_generation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root/'02_pages/page1.xml'
            path.parent.mkdir()
            doc = xml.ET.fromstring(PAGE)
            neighbor = xml.ET.fromstring(xml.ET.tostring(doc.find('windows/window')))
            neighbor.set('id', 'P1W2')
            neighbor.find('generation/labels/label/text').text = 'Text sousedního okna.'
            doc.find('windows').append(neighbor)
            path.write_text(xml.serialize(doc))
            before = path.read_bytes()
            factory = Mock(side_effect=AssertionError('Preview must not call AI'))
            runner = Mock(side_effect=AssertionError('Preview must not generate'))
            service = PlanningService(root, {}, factory, runner)
            with TestClient(create_app(root, {}, service=service), base_url='http://127.0.0.1:8770') as client:
                for mode in ('composition', 'layers'):
                    response = client.get(f'/mac/page/1/window/1/{mode}')
                    self.assertEqual(response.status_code, 200, response.text)
                    self.assertIn('data-window-lettering=""', response.text)
                    self.assertIn('data-lettering-toggle aria-pressed="true"', response.text)
                    self.assertIn('Bude horko.', response.text)
                    self.assertNotIn('Text sousedního okna.', response.text)
                    self.assertIn('Eli &amp; &lt;script&gt;', response.text)
                    self.assertEqual(path.read_bytes(), before)
                self.assertEqual(client.get('/assets/lettering.js').status_code, 200)
                self.assertNotIn('data-window-lettering', client.get('/mac/page/1').text)
            self.assertFalse((root/'06_print').exists())
            self.assertFalse((root/'orchestrator/usage.json').exists())
            factory.assert_not_called()
            runner.assert_not_called()
